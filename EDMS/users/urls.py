from django.urls import path
from . import views

app_name = 'users'

urlpatterns = [
    # Homepage
    path('', views.homepage, name='homepage'),
    
    # User profile and dashboard
    path('profile/', views.user_profile, name='profile'),
    path('dashboard/', views.dashboard, name='dashboard'),
    
    # User management (admin only)
    path('manage/<int:pk>/', views.UserManagementView.as_view(), name='user_manage'),
    
    # AJAX endpoints for group management
    path('ajax/assign-group/', views.assign_user_to_group, name='assign_group'),
    path('ajax/remove-group/', views.remove_user_from_group, name='remove_group'),
]