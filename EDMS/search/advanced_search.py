"""
Advanced search features for the EDMS application using Django ORM.
Includes faceted search, suggestions, ranking, and analytics.
"""

import logging
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from django.conf import settings
from django.core.cache import cache
from django.db.models import Q, Count, Case, When, IntegerField
from django.contrib.postgres.search import SearchVector, SearchQuery, SearchRank
from django.db import connection

from .services import search_service

logger = logging.getLogger('edms.search')


class FacetedSearchService:
    """
    Service for faceted search functionality using Django ORM.
    """
    
    def __init__(self):
        """Initialize the faceted search service."""
        self.es_available = False  # Always False since we're using Django ORM
        self.search_service = search_service
    
    def faceted_search(
        self,
        query: str = '',
        selected_facets: Optional[Dict[str, List[str]]] = None,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = 'relevance',
        sort_order: str = 'desc'
    ) -> Dict[str, Any]:
        """
        Perform faceted search using Django ORM.
        
        Args:
            query: Search query string
            selected_facets: Dictionary of selected facet values
            page: Page number for pagination
            page_size: Number of results per page
            sort_by: Field to sort by
            sort_order: Sort order ('asc' or 'desc')
            
        Returns:
            Dictionary containing search results and facet data
        """
        try:
            # Use the main search service for faceted search
            results = self.search_service.search_documents(
                query=query,
                filters=selected_facets or {},
                page=page,
                page_size=page_size,
                sort_by=sort_by,
                sort_order=sort_order
            )
            
            # Rename 'aggregations' to 'facets' for compatibility
            if 'aggregations' in results:
                results['facets'] = results.pop('aggregations')
            
            return results
            
        except Exception as e:
            logger.error(f"Faceted search error: {str(e)}")
            return {
                'results': [],
                'facets': {},
                'total': 0,
                'page': page,
                'page_size': page_size,
                'total_pages': 0,
                'error': str(e),
            }
    



class SuggestionService:
    """
    Service for search suggestions and auto-complete functionality using Django ORM.
    """
    
    def __init__(self):
        """Initialize the suggestion service."""
        self.es_available = False  # Always False since we're using Django ORM
        self.search_service = search_service
    
    def get_suggestions(self, query: str, suggestion_types: List[str] = None) -> Dict[str, List[Dict[str, Any]]]:
        """
        Get comprehensive suggestions for auto-complete using Django ORM.
        
        Args:
            query: Partial query string
            suggestion_types: Types of suggestions to return
            
        Returns:
            Dictionary containing different types of suggestions
        """
        if not query or len(query) < 2:
            return {}
        
        if suggestion_types is None:
            suggestion_types = ['documents', 'categories', 'tags', 'users']
        
        suggestions = {}
        
        # Document title suggestions
        if 'documents' in suggestion_types:
            suggestions['documents'] = self._get_document_suggestions(query)
        
        # Category suggestions
        if 'categories' in suggestion_types:
            suggestions['categories'] = self._get_category_suggestions(query)
        
        # Tag suggestions
        if 'tags' in suggestion_types:
            suggestions['tags'] = self._get_tag_suggestions(query)
        
        # User suggestions
        if 'users' in suggestion_types:
            suggestions['users'] = self._get_user_suggestions(query)
        
        return suggestions
    
    def _get_document_suggestions(self, query: str, size: int = 5) -> List[Dict[str, Any]]:
        """Get document title suggestions using Django ORM."""
        try:
            from documents.models import Document
            
            documents = Document.objects.filter(
                is_active=True,
                title__icontains=query
            ).select_related('category')[:size]
            
            return [
                {
                    'id': doc.id,
                    'title': doc.title,
                    'type': 'document',
                    'file_type': doc.file_type,
                    'category': doc.category.name if doc.category else 'Uncategorized',
                }
                for doc in documents
            ]
            
        except Exception as e:
            logger.error(f"Document suggestion error: {e}")
            return []
    
    def _get_category_suggestions(self, query: str, size: int = 5) -> List[Dict[str, Any]]:
        """Get category suggestions using Django ORM."""
        try:
            from documents.models import Category
            
            categories = Category.objects.filter(
                name__icontains=query
            ).order_by('name')[:size]
            
            return [
                {
                    'id': cat.id,
                    'name': cat.name,
                    'type': 'category',
                    'full_path': cat.get_full_path(),
                    'document_count': cat.documents.filter(is_active=True).count(),
                }
                for cat in categories
            ]
            
        except Exception as e:
            logger.error(f"Category suggestion error: {e}")
            return []
    
    def _get_tag_suggestions(self, query: str, size: int = 5) -> List[Dict[str, Any]]:
        """Get tag suggestions using Django ORM."""
        try:
            from documents.models import Tag
            
            tags = Tag.objects.filter(
                name__icontains=query
            ).annotate(
                document_count=Count('documents', filter=Q(documents__is_active=True))
            ).order_by('-document_count', 'name')[:size]
            
            return [
                {
                    'name': tag.name,
                    'type': 'tag',
                    'document_count': tag.document_count,
                }
                for tag in tags
            ]
            
        except Exception as e:
            logger.error(f"Tag suggestion error: {e}")
            return []
    
    def _get_user_suggestions(self, query: str, size: int = 5) -> List[Dict[str, Any]]:
        """Get user suggestions using Django ORM."""
        try:
            from django.contrib.auth import get_user_model
            
            User = get_user_model()
            
            users = User.objects.filter(
                Q(username__icontains=query) |
                Q(first_name__icontains=query) |
                Q(last_name__icontains=query)
            ).annotate(
                document_count=Count('uploaded_documents', filter=Q(uploaded_documents__is_active=True))
            ).filter(document_count__gt=0).order_by('-document_count', 'username')[:size]
            
            return [
                {
                    'username': user.username,
                    'type': 'user',
                    'document_count': user.document_count,
                }
                for user in users
            ]
            
        except Exception as e:
            logger.error(f"User suggestion error: {e}")
            return []


class SearchRankingService:
    """
    Service for search result ranking and relevance scoring using Django ORM.
    """
    
    def __init__(self):
        """Initialize the ranking service."""
        self.es_available = False  # Always False since we're using Django ORM
        self.search_service = search_service
    
    def search_with_custom_ranking(
        self,
        query: str,
        user_id: Optional[int] = None,
        boost_recent: bool = True,
        boost_popular: bool = True,
        boost_user_content: bool = True
    ) -> Dict[str, Any]:
        """
        Perform search with custom ranking using Django ORM.
        
        Args:
            query: Search query string
            user_id: ID of the user performing the search
            boost_recent: Whether to boost recently created documents
            boost_popular: Whether to boost popular documents
            boost_user_content: Whether to boost user's own content
            
        Returns:
            Dictionary containing ranked search results
        """
        try:
            # Use the main search service with custom filters
            filters = {}
            
            # If boosting user content, we can add it as a filter or sort preference
            if boost_user_content and user_id:
                # This could be implemented as a custom ordering
                pass
            
            results = self.search_service.search_documents(
                query=query,
                filters=filters,
                sort_by='relevance',
                sort_order='desc'
            )
            
            # Add custom ranking information
            for result in results['results']:
                result['is_user_content'] = result.get('uploaded_by_id') == user_id
            
            return results
            
        except Exception as e:
            logger.error(f"Custom ranking search error: {str(e)}")
            return {
                'results': [],
                'total': 0,
                'error': str(e),
            }


class SearchAnalyticsService:
    """
    Service for search analytics and query performance monitoring using Django cache.
    """
    
    def __init__(self):
        """Initialize the analytics service."""
        self.es_available = False  # Always False since we're using Django ORM
    
    def log_search_query(
        self,
        user_id: int,
        query: str,
        filters: Dict[str, Any],
        results_count: int,
        response_time: float,
        clicked_results: List[int] = None
    ):
        """
        Log search query for analytics and performance monitoring.
        
        Args:
            user_id: ID of the user performing the search
            query: Search query string
            filters: Applied filters
            results_count: Number of results returned
            response_time: Query response time in milliseconds
            clicked_results: List of document IDs that were clicked
        """
        try:
            # Cache key for search analytics
            cache_key = f"search_analytics_{datetime.now().strftime('%Y%m%d')}"
            
            # Get existing analytics data
            analytics_data = cache.get(cache_key, {
                'total_searches': 0,
                'queries': {},
                'filters_used': {},
                'avg_response_time': 0,
                'total_response_time': 0,
            })
            
            # Update analytics
            analytics_data['total_searches'] += 1
            analytics_data['total_response_time'] += response_time
            analytics_data['avg_response_time'] = (
                analytics_data['total_response_time'] / analytics_data['total_searches']
            )
            
            # Track query frequency
            if query:
                query_lower = query.lower().strip()
                analytics_data['queries'][query_lower] = (
                    analytics_data['queries'].get(query_lower, 0) + 1
                )
            
            # Track filter usage
            for filter_name, filter_value in filters.items():
                if filter_value:
                    analytics_data['filters_used'][filter_name] = (
                        analytics_data['filters_used'].get(filter_name, 0) + 1
                    )
            
            # Cache updated analytics (expire at end of day)
            cache.set(cache_key, analytics_data, 86400)
            
            # Log for detailed analysis (placeholder for future implementation)
            logger.info(f"Search query logged: user={user_id}, query='{query}', results={results_count}, time={response_time}ms")
            
        except Exception as e:
            logger.error(f"Error logging search analytics: {e}")
    
    def get_search_statistics(self, days: int = 7) -> Dict[str, Any]:
        """
        Get search statistics for the specified number of days.
        
        Args:
            days: Number of days to analyze
            
        Returns:
            Dictionary containing search statistics
        """
        try:
            stats = {
                'total_searches': 0,
                'popular_queries': [],
                'popular_filters': [],
                'avg_response_time': 0,
                'search_trends': [],
            }
            
            # Collect data from cache for each day
            for i in range(days):
                date = datetime.now() - timedelta(days=i)
                cache_key = f"search_analytics_{date.strftime('%Y%m%d')}"
                day_data = cache.get(cache_key, {})
                
                if day_data:
                    stats['total_searches'] += day_data.get('total_searches', 0)
                    
                    # Merge queries
                    for query, count in day_data.get('queries', {}).items():
                        found = False
                        for item in stats['popular_queries']:
                            if item['query'] == query:
                                item['count'] += count
                                found = True
                                break
                        if not found:
                            stats['popular_queries'].append({'query': query, 'count': count})
                    
                    # Merge filters
                    for filter_name, count in day_data.get('filters_used', {}).items():
                        found = False
                        for item in stats['popular_filters']:
                            if item['filter'] == filter_name:
                                item['count'] += count
                                found = True
                                break
                        if not found:
                            stats['popular_filters'].append({'filter': filter_name, 'count': count})
                    
                    # Add to trends
                    stats['search_trends'].append({
                        'date': date.strftime('%Y-%m-%d'),
                        'searches': day_data.get('total_searches', 0),
                        'avg_response_time': day_data.get('avg_response_time', 0),
                    })
            
            # Sort popular items
            stats['popular_queries'].sort(key=lambda x: x['count'], reverse=True)
            stats['popular_filters'].sort(key=lambda x: x['count'], reverse=True)
            
            # Limit results
            stats['popular_queries'] = stats['popular_queries'][:10]
            stats['popular_filters'] = stats['popular_filters'][:10]
            
            # Calculate average response time
            if stats['search_trends']:
                total_time = sum(day['avg_response_time'] for day in stats['search_trends'])
                stats['avg_response_time'] = total_time / len(stats['search_trends'])
            
            return stats
            
        except Exception as e:
            logger.error(f"Error getting search statistics: {e}")
            return {}


# Global service instances
faceted_search_service = FacetedSearchService()
suggestion_service = SuggestionService()
ranking_service = SearchRankingService()
analytics_service = SearchAnalyticsService()