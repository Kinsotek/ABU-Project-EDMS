from django.contrib import admin
from .models import DocumentPermission, AccessLog


@admin.register(DocumentPermission)
class DocumentPermissionAdmin(admin.ModelAdmin):
    """
    Admin interface for DocumentPermission model.
    """
    list_display = ('get_target', 'permission_type', 'granted_by', 'granted_at')
    list_filter = ('permission_type', 'granted_at')
    search_fields = ('user__username', 'group__name', 'granted_by__username')
    readonly_fields = ('granted_at',)
    
    fieldsets = (
        (None, {
            'fields': ('user', 'group', 'permission_type')
        }),
        ('Grant Information', {
            'fields': ('granted_by', 'granted_at'),
            'classes': ('collapse',)
        }),
    )
    
    def get_target(self, obj):
        """Display the target (user or group) for the permission."""
        return obj.user.username if obj.user else obj.group.name
    get_target.short_description = 'Target'
    get_target.admin_order_field = 'user__username'


@admin.register(AccessLog)
class AccessLogAdmin(admin.ModelAdmin):
    """
    Admin interface for AccessLog model.
    """
    list_display = ('user', 'action', 'timestamp', 'ip_address', 'success')
    list_filter = ('action', 'success', 'timestamp')
    search_fields = ('user__username', 'user__first_name', 'user__last_name', 'ip_address')
    readonly_fields = ('timestamp',)
    ordering = ('-timestamp',)
    
    fieldsets = (
        (None, {
            'fields': ('user', 'action', 'success')
        }),
        ('Request Information', {
            'fields': ('ip_address', 'user_agent', 'timestamp')
        }),
        ('Additional Details', {
            'fields': ('details',),
            'classes': ('collapse',)
        }),
    )
    
    def has_add_permission(self, request):
        """Prevent manual creation of access logs."""
        return False
    
    def has_change_permission(self, request, obj=None):
        """Prevent modification of access logs."""
        return False