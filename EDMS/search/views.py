"""
Search views for the EDMS application.
Provides REST API endpoints for document search functionality.
"""

import logging
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.views import View
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from .services import search_service

logger = logging.getLogger('edms.search')


@login_required
def search_page(request):
    """
    Render the advanced search page.
    """
    return render(request, 'search/search.html')


@method_decorator([login_required], name='dispatch')
class DocumentSearchView(View):
    """
    Main document search view with filtering and pagination.
    """
    
    def get(self, request):
        """
        Handle GET requests for document search.
        
        Query parameters:
        - q: Search query string
        - file_type: Filter by file type(s)
        - category_id: Filter by category ID(s)
        - tags: Filter by tag name(s)
        - date_from: Filter by creation date (from)
        - date_to: Filter by creation date (to)
        - min_size: Minimum file size in bytes
        - max_size: Maximum file size in bytes
        - uploaded_by: Filter by uploader user ID(s)
        - page: Page number (default: 1)
        - page_size: Results per page (default: 20)
        - sort_by: Sort field (default: _score)
        - sort_order: Sort order - asc/desc (default: desc)
        """
        try:
            # Extract query parameters
            query = request.GET.get('q', '')
            page = int(request.GET.get('page', 1))
            page_size = min(int(request.GET.get('page_size', 20)), 100)  # Max 100 per page
            sort_by = request.GET.get('sort_by', '_score')
            sort_order = request.GET.get('sort_order', 'desc')
            
            # Build filters
            filters = {}
            
            # File type filter
            if request.GET.get('file_type'):
                filters['file_type'] = request.GET.getlist('file_type')
            
            # Category filter
            if request.GET.get('category_id'):
                filters['category_id'] = [
                    int(cid) for cid in request.GET.getlist('category_id')
                ]
            
            # Tags filter
            if request.GET.get('tags'):
                filters['tags'] = request.GET.getlist('tags')
            
            # Date range filters
            if request.GET.get('date_from'):
                filters['date_from'] = request.GET.get('date_from')
            if request.GET.get('date_to'):
                filters['date_to'] = request.GET.get('date_to')
            
            # File size filters
            if request.GET.get('min_size'):
                filters['min_size'] = int(request.GET.get('min_size'))
            if request.GET.get('max_size'):
                filters['max_size'] = int(request.GET.get('max_size'))
            
            # Uploader filter
            if request.GET.get('uploaded_by'):
                filters['uploaded_by'] = [
                    int(uid) for uid in request.GET.getlist('uploaded_by')
                ]
            
            # Include inactive documents filter
            filters['include_inactive'] = request.GET.get('include_inactive', 'false').lower() == 'true'
            
            # Perform search using Django ORM
            results = search_service.search_documents(
                query=query,
                filters=filters,
                page=page,
                page_size=page_size,
                sort_by=sort_by,
                sort_order=sort_order
            )
            
            return JsonResponse(results)
            
        except ValueError as e:
            return JsonResponse({
                'error': f'Invalid parameter: {str(e)}'
            }, status=400)
        except Exception as e:
            logger.error(f"Search error: {str(e)}")
            return JsonResponse({
                'error': 'Search service unavailable'
            }, status=500)


@method_decorator([login_required], name='dispatch')
class DocumentSuggestView(View):
    """
    Document suggestion view for auto-complete functionality.
    """
    
    def get(self, request):
        """
        Handle GET requests for document suggestions.
        
        Query parameters:
        - q: Partial query string
        - size: Number of suggestions (default: 10, max: 20)
        """
        try:
            query = request.GET.get('q', '')
            size = min(int(request.GET.get('size', 10)), 20)
            
            if not query or len(query) < 2:
                return JsonResponse({
                    'suggestions': []
                })
            
            # Get suggestions using Django ORM
            suggestions = search_service.suggest_documents(query, size)
            
            return JsonResponse({
                'suggestions': suggestions
            })
            
        except Exception as e:
            logger.error(f"Suggestion error: {str(e)}")
            return JsonResponse({
                'suggestions': []
            })


@method_decorator([login_required], name='dispatch')
class CategorySearchView(View):
    """
    Category search view for filtering and organization.
    """
    
    def get(self, request):
        """
        Handle GET requests for category search.
        
        Query parameters:
        - q: Search query string
        - size: Number of results (default: 50, max: 100)
        """
        try:
            query = request.GET.get('q', '')
            size = min(int(request.GET.get('size', 50)), 100)
            
            categories = search_service.search_categories(query, size)
            
            return JsonResponse({
                'categories': categories
            })
            
        except Exception as e:
            logger.error(f"Category search error: {str(e)}")
            return JsonResponse({
                'categories': []
            })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def search_analytics(request):
    """
    Get search analytics and statistics.
    Requires authentication and appropriate permissions.
    """
    try:
        # Check if user has permission to view analytics
        if not request.user.is_staff and not getattr(request.user, 'is_document_admin', False):
            return Response({
                'error': 'Permission denied'
            }, status=status.HTTP_403_FORBIDDEN)
        
        analytics = search_service.get_search_analytics()
        
        return Response(analytics)
        
    except Exception as e:
        logger.error(f"Analytics error: {str(e)}")
        return Response({
            'error': 'Analytics service unavailable'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def reindex_document(request, document_id):
    """
    Manually reindex a specific document.
    Requires authentication and appropriate permissions.
    """
    try:
        # Check if user has permission to reindex
        if not request.user.is_staff and not getattr(request.user, 'is_document_admin', False):
            return Response({
                'error': 'Permission denied'
            }, status=status.HTTP_403_FORBIDDEN)
        
        success = search_service.reindex_document(document_id)
        
        if success:
            return Response({
                'message': f'Document {document_id} reindexed successfully'
            })
        else:
            return Response({
                'error': f'Failed to reindex document {document_id}'
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
    except Exception as e:
        logger.error(f"Reindex error: {str(e)}")
        return Response({
            'error': 'Reindex service unavailable'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@method_decorator([login_required], name='dispatch')
class FacetedSearchView(View):
    """
    Advanced faceted search view with dynamic filtering.
    """
    
    def get(self, request):
        """
        Handle GET requests for faceted search.
        
        Query parameters:
        - q: Search query string
        - facets: JSON string of selected facets
        - page: Page number (default: 1)
        - page_size: Results per page (default: 20)
        - sort_by: Sort field (default: relevance)
        - sort_order: Sort order - asc/desc (default: desc)
        """
        try:
            from .advanced_search import faceted_search_service
            import json
            
            # Extract query parameters
            query = request.GET.get('q', '')
            page = int(request.GET.get('page', 1))
            page_size = min(int(request.GET.get('page_size', 20)), 100)
            sort_by = request.GET.get('sort_by', 'relevance')
            sort_order = request.GET.get('sort_order', 'desc')
            
            # Parse selected facets
            selected_facets = {}
            facets_param = request.GET.get('facets', '{}')
            try:
                selected_facets = json.loads(facets_param)
            except json.JSONDecodeError:
                # Handle individual facet parameters for backward compatibility
                if request.GET.getlist('file_types'):
                    selected_facets['file_types'] = request.GET.getlist('file_types')
                if request.GET.getlist('categories'):
                    selected_facets['categories'] = request.GET.getlist('categories')
                if request.GET.getlist('tags'):
                    selected_facets['tags'] = request.GET.getlist('tags')
                if request.GET.getlist('date_ranges'):
                    selected_facets['date_ranges'] = request.GET.getlist('date_ranges')
                if request.GET.getlist('file_sizes'):
                    selected_facets['file_sizes'] = request.GET.getlist('file_sizes')
                if request.GET.getlist('uploaders'):
                    selected_facets['uploaders'] = request.GET.getlist('uploaders')
            
            # Perform faceted search using Django ORM
            results = search_service.search_documents(
                query=query,
                filters=selected_facets,
                page=page,
                page_size=page_size,
                sort_by=sort_by,
                sort_order=sort_order
            )
            
            # Log search for analytics
            from .advanced_search import analytics_service
            analytics_service.log_search_query(
                user_id=request.user.id,
                query=query,
                filters=selected_facets,
                results_count=results.get('total', 0),
                response_time=results.get('took', 0)
            )
            
            return JsonResponse(results)
            
        except ValueError as e:
            return JsonResponse({
                'error': f'Invalid parameter: {str(e)}'
            }, status=400)
        except Exception as e:
            logger.error(f"Faceted search error: {str(e)}")
            return JsonResponse({
                'error': 'Faceted search service unavailable'
            }, status=500)


@method_decorator([login_required], name='dispatch')
class AdvancedSuggestView(View):
    """
    Advanced suggestion view with multiple suggestion types.
    """
    
    def get(self, request):
        """
        Handle GET requests for advanced suggestions.
        
        Query parameters:
        - q: Partial query string
        - types: Comma-separated list of suggestion types
        """
        try:
            from .advanced_search import suggestion_service
            
            query = request.GET.get('q', '')
            suggestion_types = request.GET.get('types', 'documents,categories,tags,users').split(',')
            
            if not query or len(query) < 2:
                return JsonResponse({
                    'suggestions': {}
                })
            
            # Get comprehensive suggestions using Django ORM
            doc_suggestions = search_service.suggest_documents(query, 5)
            
            # Get category suggestions
            categories = search_service.search_categories(query, 5)
            category_suggestions = [
                {
                    'id': cat['id'],
                    'name': cat['name'],
                    'type': 'category',
                    'full_path': cat['full_path'],
                    'document_count': cat['document_count'],
                }
                for cat in categories
            ]
            
            suggestions = {
                'documents': doc_suggestions,
                'categories': category_suggestions,
                'tags': [],  # Could be implemented if needed
                'users': []  # Could be implemented if needed
            }
            
            return JsonResponse({
                'suggestions': suggestions
            })
            
        except Exception as e:
            logger.error(f"Advanced suggestion error: {str(e)}")
            return JsonResponse({
                'suggestions': {}
            })


@method_decorator([login_required], name='dispatch')
class RankedSearchView(View):
    """
    Search view with custom ranking and relevance scoring.
    """
    
    def get(self, request):
        """
        Handle GET requests for ranked search.
        
        Query parameters:
        - q: Search query string
        - boost_recent: Whether to boost recent documents (default: true)
        - boost_popular: Whether to boost popular documents (default: true)
        - boost_user_content: Whether to boost user's content (default: true)
        """
        try:
            from .advanced_search import ranking_service
            
            query = request.GET.get('q', '')
            boost_recent = request.GET.get('boost_recent', 'true').lower() == 'true'
            boost_popular = request.GET.get('boost_popular', 'true').lower() == 'true'
            boost_user_content = request.GET.get('boost_user_content', 'true').lower() == 'true'
            
            if not query:
                return JsonResponse({
                    'error': 'Query parameter is required'
                }, status=400)
            
            results = ranking_service.search_with_custom_ranking(
                query=query,
                user_id=request.user.id,
                boost_recent=boost_recent,
                boost_popular=boost_popular,
                boost_user_content=boost_user_content
            )
            
            return JsonResponse(results)
            
        except Exception as e:
            logger.error(f"Ranked search error: {str(e)}")
            return JsonResponse({
                'error': 'Ranked search service unavailable'
            }, status=500)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def search_statistics(request):
    """
    Get search statistics and analytics.
    Requires authentication and appropriate permissions.
    """
    try:
        from .advanced_search import analytics_service
        
        # Check if user has permission to view statistics
        if not request.user.is_staff and not getattr(request.user, 'is_document_admin', False):
            return Response({
                'error': 'Permission denied'
            }, status=status.HTTP_403_FORBIDDEN)
        
        days = int(request.GET.get('days', 7))
        days = min(days, 30)  # Limit to 30 days
        
        statistics = analytics_service.get_search_statistics(days)
        
        return Response(statistics)
        
    except Exception as e:
        logger.error(f"Search statistics error: {str(e)}")
        return Response({
            'error': 'Statistics service unavailable'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@method_decorator([login_required], name='dispatch')
class SavedSearchView(View):
    """
    View for managing saved searches.
    """
    
    def get(self, request):
        """Get user's saved searches."""
        try:
            from .models import SavedSearch
            
            saved_searches = SavedSearch.objects.filter(user=request.user)
            
            searches_data = []
            for search in saved_searches:
                searches_data.append({
                    'id': search.id,
                    'name': search.name,
                    'description': search.description,
                    'query': search.query,
                    'filters': search.filters,
                    'sort': {
                        'by': search.sort_by,
                        'order': search.sort_order
                    },
                    'created_at': search.created_at.isoformat(),
                    'updated_at': search.updated_at.isoformat(),
                })
            
            return JsonResponse({
                'searches': searches_data
            })
            
        except Exception as e:
            logger.error(f"Error getting saved searches: {e}")
            return JsonResponse({
                'error': 'Failed to load saved searches'
            }, status=500)
    
    def post(self, request):
        """Save a new search."""
        try:
            import json
            from .models import SavedSearch
            
            data = json.loads(request.body)
            
            # Validate required fields
            if not data.get('name'):
                return JsonResponse({
                    'error': 'Search name is required'
                }, status=400)
            
            # Check if name already exists for this user
            if SavedSearch.objects.filter(user=request.user, name=data['name']).exists():
                return JsonResponse({
                    'error': 'A search with this name already exists'
                }, status=400)
            
            # Create saved search
            saved_search = SavedSearch.objects.create(
                user=request.user,
                name=data['name'],
                description=data.get('description', ''),
                query=data.get('query', ''),
                filters=data.get('filters', {}),
                sort_by=data.get('sort', {}).get('by', 'relevance'),
                sort_order=data.get('sort', {}).get('order', 'desc'),
            )
            
            return JsonResponse({
                'id': saved_search.id,
                'message': 'Search saved successfully'
            })
            
        except json.JSONDecodeError:
            return JsonResponse({
                'error': 'Invalid JSON data'
            }, status=400)
        except Exception as e:
            logger.error(f"Error saving search: {e}")
            return JsonResponse({
                'error': 'Failed to save search'
            }, status=500)


@method_decorator([login_required], name='dispatch')
class SavedSearchDetailView(View):
    """
    View for managing individual saved searches.
    """
    
    def get(self, request, search_id):
        """Get a specific saved search."""
        try:
            from .models import SavedSearch
            
            search = SavedSearch.objects.get(id=search_id, user=request.user)
            
            return JsonResponse({
                'id': search.id,
                'name': search.name,
                'description': search.description,
                'query': search.query,
                'filters': search.filters,
                'sort': {
                    'by': search.sort_by,
                    'order': search.sort_order
                },
                'created_at': search.created_at.isoformat(),
                'updated_at': search.updated_at.isoformat(),
            })
            
        except SavedSearch.DoesNotExist:
            return JsonResponse({
                'error': 'Saved search not found'
            }, status=404)
        except Exception as e:
            logger.error(f"Error getting saved search: {e}")
            return JsonResponse({
                'error': 'Failed to load saved search'
            }, status=500)
    
    def put(self, request, search_id):
        """Update a saved search."""
        try:
            import json
            from .models import SavedSearch
            
            search = SavedSearch.objects.get(id=search_id, user=request.user)
            data = json.loads(request.body)
            
            # Update fields
            if 'name' in data:
                # Check if new name conflicts with existing searches
                if (data['name'] != search.name and 
                    SavedSearch.objects.filter(user=request.user, name=data['name']).exists()):
                    return JsonResponse({
                        'error': 'A search with this name already exists'
                    }, status=400)
                search.name = data['name']
            
            if 'description' in data:
                search.description = data['description']
            if 'query' in data:
                search.query = data['query']
            if 'filters' in data:
                search.filters = data['filters']
            if 'sort' in data:
                search.sort_by = data['sort'].get('by', search.sort_by)
                search.sort_order = data['sort'].get('order', search.sort_order)
            
            search.save()
            
            return JsonResponse({
                'message': 'Search updated successfully'
            })
            
        except SavedSearch.DoesNotExist:
            return JsonResponse({
                'error': 'Saved search not found'
            }, status=404)
        except json.JSONDecodeError:
            return JsonResponse({
                'error': 'Invalid JSON data'
            }, status=400)
        except Exception as e:
            logger.error(f"Error updating saved search: {e}")
            return JsonResponse({
                'error': 'Failed to update search'
            }, status=500)
    
    def delete(self, request, search_id):
        """Delete a saved search."""
        try:
            from .models import SavedSearch
            
            search = SavedSearch.objects.get(id=search_id, user=request.user)
            search.delete()
            
            return JsonResponse({
                'message': 'Search deleted successfully'
            })
            
        except SavedSearch.DoesNotExist:
            return JsonResponse({
                'error': 'Saved search not found'
            }, status=404)
        except Exception as e:
            logger.error(f"Error deleting saved search: {e}")
            return JsonResponse({
                'error': 'Failed to delete search'
            }, status=500)


@method_decorator([login_required], name='dispatch')
class SearchHistoryView(View):
    """
    View for managing search history.
    """
    
    def get(self, request):
        """Get user's search history."""
        try:
            from .models import SearchHistory
            
            limit = min(int(request.GET.get('limit', 20)), 100)
            
            history = SearchHistory.objects.filter(user=request.user)[:limit]
            
            history_data = []
            for item in history:
                history_data.append({
                    'id': item.id,
                    'query': item.query,
                    'filters': item.filters,
                    'results_count': item.results_count,
                    'response_time': item.response_time,
                    'timestamp': item.timestamp.isoformat(),
                })
            
            return JsonResponse({
                'history': history_data
            })
            
        except Exception as e:
            logger.error(f"Error getting search history: {e}")
            return JsonResponse({
                'error': 'Failed to load search history'
            }, status=500)
    
    def post(self, request):
        """Add a search to history."""
        try:
            import json
            from .models import SearchHistory, PopularSearch
            
            data = json.loads(request.body)
            
            # Create search history entry
            SearchHistory.objects.create(
                user=request.user,
                query=data.get('query', ''),
                filters=data.get('filters', {}),
                results_count=data.get('results_count', 0),
                response_time=data.get('response_time', 0),
                clicked_results=data.get('clicked_results', []),
                ip_address=self.get_client_ip(request),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
            )
            
            # Update popular searches
            query = data.get('query', '').strip()
            if query:
                popular_search, created = PopularSearch.objects.get_or_create(
                    query=query,
                    defaults={
                        'search_count': 1,
                        'avg_results_count': data.get('results_count', 0),
                        'avg_response_time': data.get('response_time', 0),
                    }
                )
                
                if not created:
                    # Update existing popular search
                    popular_search.search_count += 1
                    
                    # Update averages
                    total_results = (popular_search.avg_results_count * (popular_search.search_count - 1) + 
                                   data.get('results_count', 0))
                    popular_search.avg_results_count = total_results / popular_search.search_count
                    
                    total_time = (popular_search.avg_response_time * (popular_search.search_count - 1) + 
                                data.get('response_time', 0))
                    popular_search.avg_response_time = total_time / popular_search.search_count
                    
                    popular_search.save()
            
            return JsonResponse({
                'message': 'Search added to history'
            })
            
        except json.JSONDecodeError:
            return JsonResponse({
                'error': 'Invalid JSON data'
            }, status=400)
        except Exception as e:
            logger.error(f"Error adding to search history: {e}")
            return JsonResponse({
                'error': 'Failed to add to search history'
            }, status=500)
    
    def get_client_ip(self, request):
        """Get the client IP address."""
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def popular_searches(request):
    """
    Get popular search queries.
    """
    try:
        from .models import PopularSearch
        
        limit = min(int(request.GET.get('limit', 10)), 50)
        
        popular = PopularSearch.objects.all()[:limit]
        
        popular_data = []
        for item in popular:
            popular_data.append({
                'query': item.query,
                'search_count': item.search_count,
                'avg_results_count': item.avg_results_count,
                'avg_response_time': item.avg_response_time,
                'last_searched': item.last_searched.isoformat(),
            })
        
        return Response({
            'popular_searches': popular_data
        })
        
    except Exception as e:
        logger.error(f"Error getting popular searches: {e}")
        return Response({
            'error': 'Failed to load popular searches'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)