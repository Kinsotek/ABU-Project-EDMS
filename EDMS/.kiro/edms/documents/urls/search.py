from django.urls import path
from ..views.search import (
    search_documents,
    search_suggestions,
    save_search,
    delete_saved_search,
    delete_search_history,
    search_api,
    SearchHistoryCleanupView
)

app_name = 'search'

urlpatterns = [
    # Main search page
    path('', search_documents, name='search'),
    
    # API endpoints
    path('api/suggestions/', search_suggestions, name='suggestions'),
    path('api/search/', search_api, name='api'),
    path('api/save/', save_search, name='save'),
    path('api/saved/<int:search_id>/', delete_saved_search, name='delete_saved'),
    path('api/history/<int:history_id>/', delete_search_history, name='delete_history'),
    path('api/cleanup/', SearchHistoryCleanupView.as_view(), name='cleanup'),
]