from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import CustomUser, UserProfile


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    """
    Admin interface for CustomUser model with additional fields.
    """
    
    list_display = ('username', 'email', 'first_name', 'last_name', 'department', 'role', 'is_document_admin', 'is_active')
    list_filter = ('role', 'department', 'is_document_admin', 'is_active', 'date_joined')
    search_fields = ('username', 'first_name', 'last_name', 'email', 'department')
    ordering = ('username',)
    
    fieldsets = UserAdmin.fieldsets + (
        ('EDMS Information', {
            'fields': ('department', 'role', 'is_document_admin')
        }),
    )
    
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('EDMS Information', {
            'fields': ('department', 'role', 'is_document_admin')
        }),
    )


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    """
    Admin interface for UserProfile model.
    """
    
    list_display = ('user', 'created_at', 'updated_at')
    search_fields = ('user__username', 'user__first_name', 'user__last_name')
    readonly_fields = ('created_at', 'updated_at')
    
    fieldsets = (
        (None, {
            'fields': ('user', 'avatar')
        }),
        ('Preferences', {
            'fields': ('preferences',)
        }),
        ('Timestamps', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )