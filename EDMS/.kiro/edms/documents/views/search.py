from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.core.paginator import Paginator
from django.db.models import Q
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.views import View
import json
from datetime import datetime, timedelta

from ..models import Document, Category, Tag, SavedSearch, SearchHistory
from ..utils.search import ElasticsearchService
from django.contrib.auth import get_user_model

User = get_user_model()


@login_required
def search_documents(request):
    """
    Main search view that handles document search with filters and pagination.
    Supports both Elasticsearch and database fallback search.
    """
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')
    file_type = request.GET.get('file_type', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    tags = request.GET.get('tags', '')
    author_id = request.GET.get('author', '')
    sort_by = request.GET.get('sort', 'relevance')
    page = request.GET.get('page', 1)

    # Initialize search service
    es_service = ElasticsearchService()
    
    # Get filter options for the form
    categories = Category.objects.filter(
        Q(permissions__user=request.user) | Q(permissions__isnull=True)
    ).distinct().order_by('name')
    
    authors = User.objects.filter(
        documents__isnull=False
    ).distinct().order_by('first_name', 'last_name', 'username')

    # Get saved searches and search history for the user
    saved_searches = SavedSearch.objects.filter(user=request.user).order_by('-created_at')[:10]
    search_history = SearchHistory.objects.filter(user=request.user).order_by('-created_at')[:10]

    documents = None
    
    # Only perform search if there are search parameters
    if any([query, category_id, file_type, date_from, date_to, tags, author_id]):
        # Save search to history if there's a query
        if query:
            SearchHistory.objects.create(
                user=request.user,
                query=query,
                filters={
                    'category': category_id,
                    'file_type': file_type,
                    'date_from': date_from,
                    'date_to': date_to,
                    'tags': tags,
                    'author': author_id
                }
            )

        # Try Elasticsearch first, fallback to database search
        try:
            if es_service.is_available():
                search_results = es_service.search_documents(
                    query=query,
                    category_id=category_id,
                    file_type=file_type,
                    date_from=date_from,
                    date_to=date_to,
                    tags=tags.split(',') if tags else [],
                    author_id=author_id,
                    sort_by=sort_by,
                    user=request.user
                )
                documents = search_results['documents']
            else:
                # Fallback to database search
                documents = _database_search(
                    query=query,
                    category_id=category_id,
                    file_type=file_type,
                    date_from=date_from,
                    date_to=date_to,
                    tags=tags,
                    author_id=author_id,
                    sort_by=sort_by,
                    user=request.user
                )
        except Exception as e:
            # Fallback to database search on any error
            documents = _database_search(
                query=query,
                category_id=category_id,
                file_type=file_type,
                date_from=date_from,
                date_to=date_to,
                tags=tags,
                author_id=author_id,
                sort_by=sort_by,
                user=request.user
            )

        # Paginate results
        paginator = Paginator(documents, 20)  # 20 results per page
        documents = paginator.get_page(page)

    context = {
        'documents': documents,
        'categories': categories,
        'authors': authors,
        'saved_searches': saved_searches,
        'search_history': search_history,
        'current_query': query,
    }

    return render(request, 'documents/search.html', context)


def _database_search(query, category_id, file_type, date_from, date_to, tags, author_id, sort_by, user):
    """
    Fallback database search when Elasticsearch is not available.
    """
    # Start with documents the user has permission to view
    documents = Document.objects.filter(
        Q(permissions__user=user) | Q(permissions__isnull=True),
        is_active=True
    ).distinct()

    # Apply text search filter
    if query:
        documents = documents.filter(
            Q(title__icontains=query) |
            Q(description__icontains=query) |
            Q(file__icontains=query)
        )

    # Apply category filter
    if category_id:
        documents = documents.filter(category_id=category_id)

    # Apply file type filter
    if file_type:
        documents = documents.filter(file_type=file_type)

    # Apply date range filters
    if date_from:
        try:
            date_from_obj = datetime.strptime(date_from, '%Y-%m-%d').date()
            documents = documents.filter(created_at__date__gte=date_from_obj)
        except ValueError:
            pass

    if date_to:
        try:
            date_to_obj = datetime.strptime(date_to, '%Y-%m-%d').date()
            documents = documents.filter(created_at__date__lte=date_to_obj)
        except ValueError:
            pass

    # Apply tags filter
    if tags:
        tag_list = [tag.strip() for tag in tags.split(',') if tag.strip()]
        if tag_list:
            documents = documents.filter(tags__name__in=tag_list)

    # Apply author filter
    if author_id:
        documents = documents.filter(uploaded_by_id=author_id)

    # Apply sorting
    if sort_by == 'date_desc':
        documents = documents.order_by('-created_at')
    elif sort_by == 'date_asc':
        documents = documents.order_by('created_at')
    elif sort_by == 'title_asc':
        documents = documents.order_by('title')
    elif sort_by == 'title_desc':
        documents = documents.order_by('-title')
    else:  # relevance or default
        documents = documents.order_by('-created_at')  # Default to newest first

    return documents.select_related('category', 'uploaded_by').prefetch_related('tags')


@login_required
@require_http_methods(["GET"])
def search_suggestions(request):
    """
    API endpoint for search auto-complete suggestions.
    """
    query = request.GET.get('q', '').strip()
    
    if len(query) < 2:
        return JsonResponse({'suggestions': []})

    suggestions = []
    
    try:
        # Get suggestions from Elasticsearch if available
        es_service = ElasticsearchService()
        if es_service.is_available():
            suggestions = es_service.get_suggestions(query, request.user)
        else:
            # Fallback to database suggestions
            suggestions = _get_database_suggestions(query, request.user)
    except Exception:
        # Fallback to database suggestions on any error
        suggestions = _get_database_suggestions(query, request.user)

    return JsonResponse({'suggestions': suggestions[:10]})  # Limit to 10 suggestions


def _get_database_suggestions(query, user):
    """
    Get search suggestions from database when Elasticsearch is not available.
    """
    suggestions = []
    
    # Get document titles that match
    documents = Document.objects.filter(
        Q(permissions__user=user) | Q(permissions__isnull=True),
        title__icontains=query,
        is_active=True
    ).distinct().values_list('title', flat=True)[:5]
    
    suggestions.extend(documents)
    
    # Get tag names that match
    tags = Tag.objects.filter(
        name__icontains=query,
        documents__permissions__user=user
    ).distinct().values_list('name', flat=True)[:5]
    
    suggestions.extend(tags)
    
    # Get category names that match
    categories = Category.objects.filter(
        name__icontains=query,
        permissions__user=user
    ).distinct().values_list('name', flat=True)[:3]
    
    suggestions.extend(categories)
    
    return list(set(suggestions))  # Remove duplicates


@login_required
@require_http_methods(["POST"])
def save_search(request):
    """
    API endpoint to save a search for later use.
    """
    try:
        data = json.loads(request.body)
        name = data.get('name', '').strip()
        search_params = data.get('search_params', {})
        
        if not name:
            return JsonResponse({'success': False, 'error': 'Search name is required'})
        
        # Check if user already has a saved search with this name
        if SavedSearch.objects.filter(user=request.user, name=name).exists():
            return JsonResponse({'success': False, 'error': 'A search with this name already exists'})
        
        # Create the saved search
        saved_search = SavedSearch.objects.create(
            user=request.user,
            name=name,
            search_params=search_params
        )
        
        return JsonResponse({
            'success': True,
            'saved_search': {
                'id': saved_search.id,
                'name': saved_search.name,
                'created_at': saved_search.created_at.isoformat()
            }
        })
        
    except json.JSONDecodeError:
        return JsonResponse({'success': False, 'error': 'Invalid JSON data'})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["DELETE"])
def delete_saved_search(request, search_id):
    """
    API endpoint to delete a saved search.
    """
    try:
        saved_search = get_object_or_404(SavedSearch, id=search_id, user=request.user)
        saved_search.delete()
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["DELETE"])
def delete_search_history(request, history_id):
    """
    API endpoint to delete a search history entry.
    """
    try:
        search_history = get_object_or_404(SearchHistory, id=history_id, user=request.user)
        search_history.delete()
        return JsonResponse({'success': True})
    except Exception as e:
        return JsonResponse({'success': False, 'error': str(e)})


@login_required
@require_http_methods(["GET"])
def search_api(request):
    """
    API endpoint for AJAX search requests (for real-time search functionality).
    Returns JSON response with search results.
    """
    query = request.GET.get('q', '').strip()
    category_id = request.GET.get('category', '')
    file_type = request.GET.get('file_type', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    tags = request.GET.get('tags', '')
    author_id = request.GET.get('author', '')
    sort_by = request.GET.get('sort', 'relevance')
    page = request.GET.get('page', 1)

    if not any([query, category_id, file_type, date_from, date_to, tags, author_id]):
        return JsonResponse({'results': [], 'total': 0})

    try:
        # Initialize search service
        es_service = ElasticsearchService()
        
        # Try Elasticsearch first, fallback to database search
        if es_service.is_available():
            search_results = es_service.search_documents(
                query=query,
                category_id=category_id,
                file_type=file_type,
                date_from=date_from,
                date_to=date_to,
                tags=tags.split(',') if tags else [],
                author_id=author_id,
                sort_by=sort_by,
                user=request.user
            )
            documents = search_results['documents']
        else:
            # Fallback to database search
            documents = _database_search(
                query=query,
                category_id=category_id,
                file_type=file_type,
                date_from=date_from,
                date_to=date_to,
                tags=tags,
                author_id=author_id,
                sort_by=sort_by,
                user=request.user
            )

        # Paginate results
        paginator = Paginator(documents, 20)
        documents_page = paginator.get_page(page)

        # Serialize results
        results = []
        for doc in documents_page:
            results.append({
                'id': doc.id,
                'title': doc.title or doc.file.name,
                'description': doc.description,
                'file_type': doc.file_type,
                'created_at': doc.created_at.isoformat(),
                'uploaded_by': doc.uploaded_by.get_full_name() or doc.uploaded_by.username,
                'category': doc.category.name if doc.category else None,
                'tags': [tag.name for tag in doc.tags.all()],
                'url': f'/documents/{doc.id}/',
                'download_url': f'/documents/{doc.id}/download/' if doc.can_download else None,
            })

        return JsonResponse({
            'results': results,
            'total': paginator.count,
            'page': documents_page.number,
            'total_pages': paginator.num_pages,
            'has_next': documents_page.has_next(),
            'has_previous': documents_page.has_previous(),
        })

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


class SearchHistoryCleanupView(View):
    """
    Utility view to clean up old search history entries.
    Can be called periodically to maintain database performance.
    """
    
    @method_decorator(login_required)
    def post(self, request):
        try:
            # Delete search history older than 30 days
            cutoff_date = datetime.now() - timedelta(days=30)
            deleted_count = SearchHistory.objects.filter(
                user=request.user,
                created_at__lt=cutoff_date
            ).delete()[0]
            
            return JsonResponse({
                'success': True,
                'deleted_count': deleted_count
            })
        except Exception as e:
            return JsonResponse({'success': False, 'error': str(e)})