from django.urls import path
from . import views

app_name = 'search'

urlpatterns = [
    # Search page
    path('', views.search_page, name='search_page'),
    
    # Document search endpoints
    path('documents/', views.DocumentSearchView.as_view(), name='document_search'),
    path('documents/suggest/', views.DocumentSuggestView.as_view(), name='document_suggest'),
    
    # Advanced search endpoints
    path('faceted/', views.FacetedSearchView.as_view(), name='faceted_search'),
    path('suggest/', views.AdvancedSuggestView.as_view(), name='advanced_suggest'),
    path('ranked/', views.RankedSearchView.as_view(), name='ranked_search'),
    
    # Category search endpoints
    path('categories/', views.CategorySearchView.as_view(), name='category_search'),
    
    # Saved searches endpoints
    path('saved/', views.SavedSearchView.as_view(), name='saved_searches'),
    path('saved/<int:search_id>/', views.SavedSearchDetailView.as_view(), name='saved_search_detail'),
    
    # Search history endpoints
    path('history/', views.SearchHistoryView.as_view(), name='search_history'),
    path('popular/', views.popular_searches, name='popular_searches'),
    
    # Analytics and management endpoints
    path('analytics/', views.search_analytics, name='search_analytics'),
    path('statistics/', views.search_statistics, name='search_statistics'),
    path('reindex/<int:document_id>/', views.reindex_document, name='reindex_document'),
]