from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'documents'

# REST API Router
router = DefaultRouter()
router.register(r'documents', views.DocumentViewSet, basename='document')
router.register(r'categories', views.CategoryViewSet, basename='category')
router.register(r'tags', views.TagViewSet, basename='tag')

urlpatterns = [
    # Enhanced Web Views (Main Interface)
    path('', views.EnhancedDocumentListView.as_view(), name='list'),
    path('<int:pk>/', views.EnhancedDocumentDetailView.as_view(), name='detail'),
    
    # Legacy Web Views (for backward compatibility)
    path('legacy/', views.DocumentListView.as_view(), name='legacy_list'),
    path('legacy/<int:pk>/', views.DocumentDetailView.as_view(), name='legacy_detail'),
    
    # Enhanced API endpoints
    path('api/v1/comments/<int:document_id>/', views.add_comment, name='add_comment'),
    path('api/v1/bookmark/<int:document_id>/', views.toggle_bookmark, name='toggle_bookmark'),
    path('api/v1/share/<int:document_id>/', views.create_share_link, name='create_share_link'),
    path('api/v1/analytics/', views.document_analytics, name='analytics'),
    path('api/v1/notifications/', views.user_notifications, name='notifications'),
    path('api/v1/notifications/<int:notification_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    
    # Share Links
    path('share/<uuid:token>/', views.access_shared_document, name='access_shared_document'),
    
    # REST API endpoints
    path('api/v1/', include(router.urls)),
    path('api/v1/search/', views.document_search, name='api_search'),
    path('api/v1/stats/', views.document_stats, name='api_stats'),
    
    # Document upload
    path('upload/', views.DocumentUploadView.as_view(), name='upload'),
    path('ajax/upload/', views.ajax_upload_document, name='ajax_upload'),
    path('ajax/validate/', views.validate_file_upload, name='validate_upload'),
    path('ajax/upload-progress/', views.ajax_upload_progress, name='ajax_upload_progress'),
    
    # AJAX document operations
    path('ajax/move/', views.ajax_move_document, name='ajax_move_document'),
    path('ajax/copy/', views.ajax_copy_document, name='ajax_copy_document'),
    path('ajax/delete/<int:document_id>/', views.ajax_delete_document, name='ajax_delete_document'),
    path('ajax/live-search/', views.ajax_live_search, name='ajax_live_search'),
    path('ajax/permissions/', views.ajax_update_permissions, name='ajax_update_permissions'),
]