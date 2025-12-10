"""
Search services using Django ORM and PostgreSQL full-text search.
Provides high-level search functionality and query builders.
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, date, timedelta
from django.conf import settings
from django.core.paginator import Paginator
from django.db.models import Q, Count, Case, When, IntegerField
from django.contrib.postgres.search import SearchVector, SearchQuery, SearchRank
from django.db import connection

logger = logging.getLogger('edms.search')


class SearchService:
    """
    Main search service using Django ORM and PostgreSQL full-text search.
    Provides methods for searching documents, categories, and managing search functionality.
    """
    
    def __init__(self):
        """Initialize the search service."""
        self.use_postgres_fts = self._check_postgres_support()
        self.es_available = False  # Always False since we're not using Elasticsearch
    
    def _check_postgres_support(self) -> bool:
        """Check if PostgreSQL full-text search is available."""
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT version()")
                version = cursor.fetchone()[0]
                return 'PostgreSQL' in version
        except Exception:
            return False
    
    def search_documents(
        self,
        query: str = '',
        filters: Optional[Dict[str, Any]] = None,
        page: int = 1,
        page_size: int = 20,
        sort_by: str = 'relevance',
        sort_order: str = 'desc'
    ) -> Dict[str, Any]:
        """
        Search documents using Django ORM with optional filters and pagination.
        
        Args:
            query: Search query string
            filters: Dictionary of filters to apply
            page: Page number for pagination
            page_size: Number of results per page
            sort_by: Field to sort by
            sort_order: Sort order ('asc' or 'desc')
            
        Returns:
            Dictionary containing search results and metadata
        """
        try:
            from documents.models import Document
            
            # Start with all active documents
            queryset = Document.objects.filter(is_active=True).select_related(
                'category', 'uploaded_by'
            ).prefetch_related('tags')
            
            # Apply text search
            if query:
                queryset = self._apply_text_search(queryset, query)
            
            # Apply filters
            if filters:
                queryset = self._apply_filters(queryset, filters)
            
            # Apply sorting
            queryset = self._apply_sorting(queryset, sort_by, sort_order, bool(query))
            
            # Get total count before pagination
            total_count = queryset.count()
            
            # Apply pagination
            paginator = Paginator(queryset, page_size)
            page_obj = paginator.get_page(page)
            
            # Process results
            results = []
            for doc in page_obj:
                result = {
                    'id': doc.id,
                    'title': doc.title,
                    'description': doc.description or '',
                    'file_type': doc.file_type,
                    'file_size': doc.file_size,
                    'file_name': doc.original_filename,
                    'category_name': doc.category.name if doc.category else 'Uncategorized',
                    'category_path': doc.category.get_full_path() if doc.category else 'Uncategorized',
                    'tags': [{'name': tag.name} for tag in doc.tags.all()],
                    'uploaded_by_username': doc.uploaded_by.username,
                    'uploaded_by_full_name': doc.uploaded_by.get_full_name(),
                    'created_at': doc.created_at.isoformat(),
                    'updated_at': doc.updated_at.isoformat(),
                    'version': doc.version,
                    'score': getattr(doc, 'rank', 1.0) if hasattr(doc, 'rank') else 1.0,
                }
                results.append(result)
            
            # Get aggregations for faceted search
            aggregations = self._get_aggregations(filters or {})
            
            return {
                'results': results,
                'total': total_count,
                'page': page,
                'page_size': page_size,
                'total_pages': paginator.num_pages,
                'aggregations': aggregations,
                'took': 0,  # Not applicable for Django ORM
            }
            
        except Exception as e:
            logger.error(f"Search error: {str(e)}")
            return {
                'results': [],
                'total': 0,
                'page': page,
                'page_size': page_size,
                'total_pages': 0,
                'aggregations': {},
                'error': str(e),
            }
    
    def _apply_text_search(self, queryset, query: str):
        """Apply text search to the queryset using PostgreSQL full-text search or basic Django search."""
        if self.use_postgres_fts:
            # Use PostgreSQL full-text search
            search_vector = SearchVector('title', weight='A') + \
                           SearchVector('description', weight='B') + \
                           SearchVector('original_filename', weight='B')
            
            search_query = SearchQuery(query)
            
            return queryset.annotate(
                search=search_vector,
                rank=SearchRank(search_vector, search_query)
            ).filter(search=search_query)
        else:
            # Use basic Django ORM search
            search_terms = query.split()
            q_objects = Q()
            
            for term in search_terms:
                q_objects |= (
                    Q(title__icontains=term) |
                    Q(description__icontains=term) |
                    Q(original_filename__icontains=term) |
                    Q(category__name__icontains=term) |
                    Q(tags__name__icontains=term)
                )
            
            return queryset.filter(q_objects).distinct()
    
    def _apply_filters(self, queryset, filters: Dict[str, Any]):
        """Apply filters to the queryset."""
        
        # File type filter
        if 'file_type' in filters and filters['file_type']:
            file_types = filters['file_type']
            if isinstance(file_types, str):
                file_types = [file_types]
            queryset = queryset.filter(file_type__in=file_types)
        
        # Category filter
        if 'category_id' in filters and filters['category_id']:
            category_ids = filters['category_id']
            if isinstance(category_ids, (int, str)):
                category_ids = [int(category_ids)]
            queryset = queryset.filter(category_id__in=category_ids)
        
        # Tags filter
        if 'tags' in filters and filters['tags']:
            tag_names = filters['tags']
            if isinstance(tag_names, str):
                tag_names = [tag_names]
            queryset = queryset.filter(tags__name__in=tag_names)
        
        # Date range filter
        if 'date_from' in filters and filters['date_from']:
            queryset = queryset.filter(created_at__gte=filters['date_from'])
        if 'date_to' in filters and filters['date_to']:
            queryset = queryset.filter(created_at__lte=filters['date_to'])
        
        # File size filter
        if 'min_size' in filters and filters['min_size']:
            queryset = queryset.filter(file_size__gte=filters['min_size'])
        if 'max_size' in filters and filters['max_size']:
            queryset = queryset.filter(file_size__lte=filters['max_size'])
        
        # Uploader filter
        if 'uploaded_by' in filters and filters['uploaded_by']:
            uploader_ids = filters['uploaded_by']
            if isinstance(uploader_ids, (int, str)):
                uploader_ids = [int(uploader_ids)]
            queryset = queryset.filter(uploaded_by_id__in=uploader_ids)
        
        # Faceted search filters
        if 'file_types' in filters and filters['file_types']:
            queryset = queryset.filter(file_type__in=filters['file_types'])
        
        if 'categories' in filters and filters['categories']:
            queryset = queryset.filter(category__name__in=filters['categories'])
        
        if 'uploaders' in filters and filters['uploaders']:
            queryset = queryset.filter(uploaded_by__username__in=filters['uploaders'])
        
        # Date range facets
        if 'date_ranges' in filters and filters['date_ranges']:
            date_q = Q()
            for date_range in filters['date_ranges']:
                if date_range == 'last_week':
                    date_q |= Q(created_at__gte=datetime.now() - timedelta(weeks=1))
                elif date_range == 'last_month':
                    date_q |= Q(created_at__gte=datetime.now() - timedelta(days=30))
                elif date_range == 'last_3_months':
                    date_q |= Q(created_at__gte=datetime.now() - timedelta(days=90))
                elif date_range == 'last_year':
                    date_q |= Q(created_at__gte=datetime.now() - timedelta(days=365))
                elif date_range == 'older':
                    date_q |= Q(created_at__lt=datetime.now() - timedelta(days=365))
            
            if date_q:
                queryset = queryset.filter(date_q)
        
        # File size facets
        if 'file_sizes' in filters and filters['file_sizes']:
            size_q = Q()
            for size_range in filters['file_sizes']:
                if size_range == 'small':
                    size_q |= Q(file_size__lt=1024 * 1024)  # < 1MB
                elif size_range == 'medium':
                    size_q |= Q(file_size__gte=1024 * 1024, file_size__lt=10 * 1024 * 1024)  # 1-10MB
                elif size_range == 'large':
                    size_q |= Q(file_size__gte=10 * 1024 * 1024, file_size__lt=100 * 1024 * 1024)  # 10-100MB
                elif size_range == 'very_large':
                    size_q |= Q(file_size__gte=100 * 1024 * 1024)  # > 100MB
            
            if size_q:
                queryset = queryset.filter(size_q)
        
        return queryset
    
    def _apply_sorting(self, queryset, sort_by: str, sort_order: str, has_query: bool):
        """Apply sorting to the queryset."""
        
        # Map sort fields
        sort_field_map = {
            'relevance': 'rank' if has_query and self.use_postgres_fts else '-created_at',
            'title': 'title',
            'created_at': 'created_at',
            'updated_at': 'updated_at',
            'file_size': 'file_size',
            'file_type': 'file_type',
            'category': 'category__name',
            'uploader': 'uploaded_by__username',
        }
        
        sort_field = sort_field_map.get(sort_by, '-created_at')
        
        # Handle relevance sorting
        if sort_by == 'relevance':
            if has_query and self.use_postgres_fts:
                # Sort by search rank
                if sort_order == 'desc':
                    return queryset.order_by('-rank', '-created_at')
                else:
                    return queryset.order_by('rank', '-created_at')
            else:
                # Fallback to date sorting
                return queryset.order_by('-created_at')
        
        # Apply regular sorting
        if sort_order == 'desc':
            return queryset.order_by(f'-{sort_field}', '-created_at')
        else:
            return queryset.order_by(sort_field, '-created_at')
    
    def _get_aggregations(self, selected_facets: Dict[str, Any]) -> Dict[str, Any]:
        """Get facet data for the current search."""
        try:
            from documents.models import Document
            
            # Base queryset for facets
            base_queryset = Document.objects.filter(is_active=True)
            
            facets = {}
            
            # File types facet
            file_types = base_queryset.values('file_type').annotate(
                count=Count('id')
            ).order_by('-count')[:20]
            
            facets['file_types'] = [
                {'key': item['file_type'], 'count': item['count']}
                for item in file_types
            ]
            
            # Categories facet
            categories = base_queryset.filter(category__isnull=False).values(
                'category__name'
            ).annotate(count=Count('id')).order_by('-count')[:50]
            
            facets['categories'] = [
                {'key': item['category__name'], 'count': item['count']}
                for item in categories
            ]
            
            # Tags facet
            tags = base_queryset.values('tags__name').annotate(
                count=Count('id')
            ).exclude(tags__name__isnull=True).order_by('-count')[:50]
            
            facets['tags'] = [
                {'key': item['tags__name'], 'count': item['count']}
                for item in tags
            ]
            
            # Uploaders facet
            uploaders = base_queryset.values('uploaded_by__username').annotate(
                count=Count('id')
            ).order_by('-count')[:20]
            
            facets['uploaders'] = [
                {'key': item['uploaded_by__username'], 'count': item['count']}
                for item in uploaders
            ]
            
            # Date ranges facet
            now = datetime.now()
            date_ranges = [
                {
                    'key': 'last_week',
                    'count': base_queryset.filter(
                        created_at__gte=now - timedelta(weeks=1)
                    ).count()
                },
                {
                    'key': 'last_month',
                    'count': base_queryset.filter(
                        created_at__gte=now - timedelta(days=30)
                    ).count()
                },
                {
                    'key': 'last_3_months',
                    'count': base_queryset.filter(
                        created_at__gte=now - timedelta(days=90)
                    ).count()
                },
                {
                    'key': 'last_year',
                    'count': base_queryset.filter(
                        created_at__gte=now - timedelta(days=365)
                    ).count()
                },
                {
                    'key': 'older',
                    'count': base_queryset.filter(
                        created_at__lt=now - timedelta(days=365)
                    ).count()
                },
            ]
            
            facets['created_dates'] = [item for item in date_ranges if item['count'] > 0]
            
            # File size ranges facet
            file_sizes = [
                {
                    'key': 'small',
                    'count': base_queryset.filter(file_size__lt=1024 * 1024).count()
                },
                {
                    'key': 'medium',
                    'count': base_queryset.filter(
                        file_size__gte=1024 * 1024,
                        file_size__lt=10 * 1024 * 1024
                    ).count()
                },
                {
                    'key': 'large',
                    'count': base_queryset.filter(file_size__gte=10 * 1024 * 1024).count()
                },
            ]
            
            facets['file_sizes'] = [item for item in file_sizes if item['count'] > 0]
            
            return facets
            
        except Exception as e:
            logger.error(f"Error getting aggregations: {e}")
            return {}
    
    def suggest_documents(self, query: str, size: int = 10) -> List[Dict[str, Any]]:
        """
        Get document suggestions using Django ORM.
        
        Args:
            query: Partial query string
            size: Number of suggestions to return
            
        Returns:
            List of suggestion dictionaries
        """
        try:
            from documents.models import Document
            
            if len(query) < 2:
                return []
            
            # Search for documents with matching titles
            documents = Document.objects.filter(
                is_active=True,
                title__icontains=query
            ).select_related('category')[:size]
            
            suggestions = []
            for doc in documents:
                suggestions.append({
                    'text': doc.title,
                    'score': 1.0,
                    'id': doc.id,
                })
            
            return suggestions
            
        except Exception as e:
            logger.error(f"Suggestion error: {e}")
            return []
    
    def search_categories(self, query: str = '', size: int = 50) -> List[Dict[str, Any]]:
        """
        Search categories using Django ORM.
        
        Args:
            query: Search query string
            size: Number of results to return
            
        Returns:
            List of category dictionaries
        """
        try:
            from documents.models import Category
            
            queryset = Category.objects.all()
            
            if query:
                queryset = queryset.filter(
                    Q(name__icontains=query) |
                    Q(description__icontains=query)
                )
            
            queryset = queryset.order_by('name')[:size]
            
            categories = []
            for category in queryset:
                categories.append({
                    'id': category.id,
                    'name': category.name,
                    'description': category.description or '',
                    'full_path': category.get_full_path(),
                    'parent_id': category.parent_id,
                    'level': 0,  # Placeholder since level field doesn't exist
                    'document_count': category.documents.filter(is_active=True).count(),
                })
            
            return categories
            
        except Exception as e:
            logger.error(f"Category search error: {str(e)}")
            return []
    
    def reindex_document(self, document_id: int) -> bool:
        """
        Reindex a specific document (no-op for Django ORM search).
        
        Args:
            document_id: ID of the document to reindex
            
        Returns:
            True if successful, False otherwise
        """
        try:
            from documents.models import Document
            
            # Verify document exists
            document = Document.objects.get(id=document_id)
            
            logger.info(f"Document {document_id} verified (no reindexing needed for Django ORM)")
            return True
            
        except Exception as e:
            logger.error(f"Reindex error for document {document_id}: {str(e)}")
            return False
    
    def delete_document_from_index(self, document_id: int) -> bool:
        """
        Remove a document from the search index (no-op for Django ORM search).
        
        Args:
            document_id: ID of the document to remove
            
        Returns:
            True if successful, False otherwise
        """
        try:
            logger.info(f"Document {document_id} removal from index (no action needed for Django ORM)")
            return True
            
        except Exception as e:
            logger.error(f"Delete from index error for document {document_id}: {str(e)}")
            return False
    
    def get_search_analytics(self) -> Dict[str, Any]:
        """
        Get search analytics and statistics using Django ORM.
        
        Returns:
            Dictionary containing search statistics
        """
        try:
            from documents.models import Document, Category
            
            return {
                'documents': {
                    'total_docs': Document.objects.filter(is_active=True).count(),
                    'total_size': Document.objects.filter(is_active=True).aggregate(
                        total_size=Count('file_size')
                    )['total_size'] or 0,
                },
                'categories': {
                    'total_docs': Category.objects.count(),
                    'total_size': 0,  # Not applicable for categories
                },
            }
            
        except Exception as e:
            logger.error(f"Analytics error: {str(e)}")
            return {}


# Global search service instance
search_service = SearchService()