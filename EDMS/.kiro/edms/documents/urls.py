from django.urls import path, include

app_name = 'documents'

urlpatterns = [
    # Search functionality
    path('search/', include('documents.urls.search')),
    
    # Other document URLs would go here
    # path('', views.document_list, name='list'),
    # path('<int:pk>/', views.document_detail, name='detail'),
    # path('<int:pk>/download/', views.document_download, name='download'),
    # etc.
]