"""
Permission checking utilities for the EDMS system.
Provides decorators, mixins, and utility functions for role-based access control.
"""

from functools import wraps
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group

User = get_user_model()


class PermissionChecker:
    """
    Utility class for checking user permissions on documents and system operations.
    """
    
    @staticmethod
    def has_document_permission(user, document, permission_type):
        """
        Check if a user has a specific permission on a document.
        
        Args:
            user: User instance
            document: Document instance
            permission_type: String ('VIEW', 'EDIT', 'DELETE', 'ADMIN')
            
        Returns:
            bool: True if user has permission, False otherwise
        """
        if not user.is_authenticated:
            return False
        
        # Superusers and document admins have all permissions
        if user.is_superuser or user.is_document_admin:
            return True
        
        # Document owner has all permissions
        if hasattr(document, 'uploaded_by') and document.uploaded_by == user:
            return True
        
        # Check direct user permissions
        from documents.models import DocumentPermission
        
        user_permission = DocumentPermission.objects.filter(
            document=document,
            user=user,
            permission_type=permission_type
        ).exists()
        
        if user_permission:
            return True
        
        # Check group permissions
        user_groups = user.groups.all()
        group_permission = DocumentPermission.objects.filter(
            document=document,
            group__in=user_groups,
            permission_type=permission_type
        ).exists()
        
        return group_permission
    
    @staticmethod
    def has_system_permission(user, permission_type):
        """
        Check if a user has system-level permissions.
        
        Args:
            user: User instance
            permission_type: String ('admin', 'manager', 'employee', 'viewer')
            
        Returns:
            bool: True if user has permission, False otherwise
        """
        if not user.is_authenticated:
            return False
        
        # Superusers have all permissions
        if user.is_superuser:
            return True
        
        # Document admins have elevated permissions
        if user.is_document_admin and permission_type in ['admin', 'manager']:
            return True
        
        # Role hierarchy check
        role_hierarchy = {
            'admin': ['admin'],
            'manager': ['admin', 'manager'],
            'employee': ['admin', 'manager', 'employee'],
            'viewer': ['admin', 'manager', 'employee', 'viewer']
        }
        
        return user.role in role_hierarchy.get(permission_type, [])
    
    @staticmethod
    def can_manage_permissions(user, target_user=None):
        """
        Check if a user can manage permissions for another user or system.
        
        Args:
            user: User instance performing the action
            target_user: User instance being managed (optional)
            
        Returns:
            bool: True if user can manage permissions, False otherwise
        """
        if not user.is_authenticated:
            return False
        
        # Superusers can manage all permissions
        if user.is_superuser:
            return True
        
        # Document admins can manage permissions
        if user.is_document_admin:
            return True
        
        # Managers can manage permissions for employees and viewers
        if user.role == 'manager' and target_user:
            return target_user.role in ['employee', 'viewer']
        
        return False


def require_permission(permission_type, system_level=False):
    """
    Decorator to require specific permissions for view functions.
    
    Args:
        permission_type: String permission type to check
        system_level: Boolean, if True checks system permissions instead of document permissions
        
    Usage:
        @require_permission('VIEW')
        def document_view(request, document_id):
            # View implementation
            
        @require_permission('admin', system_level=True)
        def admin_view(request):
            # Admin view implementation
    """
    def decorator(view_func):
        @wraps(view_func)
        @login_required
        def _wrapped_view(request, *args, **kwargs):
            if system_level:
                if not PermissionChecker.has_system_permission(request.user, permission_type):
                    raise PermissionDenied(f"Insufficient permissions. Required: {permission_type}")
            else:
                # For document permissions, we'll need to get the document from kwargs
                # This will be implemented when Document model is available
                document_id = kwargs.get('document_id') or kwargs.get('pk')
                if document_id:
                    # document = get_object_or_404(Document, pk=document_id)
                    # if not PermissionChecker.has_document_permission(request.user, document, permission_type):
                    #     raise PermissionDenied(f"Insufficient permissions for document. Required: {permission_type}")
                    pass  # Placeholder until Document model is available
                else:
                    raise PermissionDenied("Document not found or permission check failed")
            
            return view_func(request, *args, **kwargs)
        return _wrapped_view
    return decorator


def require_document_admin(view_func):
    """
    Decorator to require document admin permissions.
    
    Usage:
        @require_document_admin
        def manage_permissions_view(request):
            # Implementation
    """
    @wraps(view_func)
    @login_required
    def _wrapped_view(request, *args, **kwargs):
        if not (request.user.is_superuser or request.user.is_document_admin):
            raise PermissionDenied("Document admin permissions required")
        return view_func(request, *args, **kwargs)
    return _wrapped_view


class PermissionRequiredMixin(LoginRequiredMixin):
    """
    Mixin for class-based views that require specific permissions.
    
    Usage:
        class DocumentDetailView(PermissionRequiredMixin, DetailView):
            permission_required = 'VIEW'
            system_level = False
    """
    permission_required = None
    system_level = False
    
    def dispatch(self, request, *args, **kwargs):
        if not self.permission_required:
            raise ValueError("permission_required must be specified")
        
        if self.system_level:
            if not PermissionChecker.has_system_permission(request.user, self.permission_required):
                return HttpResponseForbidden(f"Insufficient permissions. Required: {self.permission_required}")
        else:
            # Document permission check will be implemented when Document model is available
            pass
        
        return super().dispatch(request, *args, **kwargs)


class DocumentAdminRequiredMixin(LoginRequiredMixin):
    """
    Mixin for class-based views that require document admin permissions.
    
    Usage:
        class PermissionManagementView(DocumentAdminRequiredMixin, View):
            # Implementation
    """
    
    def dispatch(self, request, *args, **kwargs):
        if not (request.user.is_superuser or request.user.is_document_admin):
            return HttpResponseForbidden("Document admin permissions required")
        return super().dispatch(request, *args, **kwargs)


class UserGroupManager:
    """
    Utility class for managing user groups and bulk permission assignment.
    """
    
    @staticmethod
    def create_default_groups():
        """
        Create default user groups for the EDMS system.
        
        Returns:
            dict: Dictionary of created groups
        """
        default_groups = {
            'Document Administrators': 'Full access to all documents and system administration',
            'Department Managers': 'Manage documents within their department',
            'Document Editors': 'Create and edit documents',
            'Document Viewers': 'View documents only'
        }
        
        created_groups = {}
        for name, description in default_groups.items():
            group, created = Group.objects.get_or_create(name=name)
            created_groups[name] = group
        
        return created_groups
    
    @staticmethod
    def assign_user_to_group(user, group_name):
        """
        Assign a user to a specific group.
        
        Args:
            user: User instance
            group_name: String name of the group
            
        Returns:
            bool: True if assignment successful, False otherwise
        """
        try:
            group = Group.objects.get(name=group_name)
            user.groups.add(group)
            return True
        except Group.DoesNotExist:
            return False
    
    @staticmethod
    def remove_user_from_group(user, group_name):
        """
        Remove a user from a specific group.
        
        Args:
            user: User instance
            group_name: String name of the group
            
        Returns:
            bool: True if removal successful, False otherwise
        """
        try:
            group = Group.objects.get(name=group_name)
            user.groups.remove(group)
            return True
        except Group.DoesNotExist:
            return False
    
    @staticmethod
    def bulk_assign_permissions(users, group_name):
        """
        Assign multiple users to a group for bulk permission management.
        
        Args:
            users: QuerySet or list of User instances
            group_name: String name of the group
            
        Returns:
            tuple: (success_count, error_count)
        """
        success_count = 0
        error_count = 0
        
        try:
            group = Group.objects.get(name=group_name)
            for user in users:
                try:
                    user.groups.add(group)
                    success_count += 1
                except Exception:
                    error_count += 1
        except Group.DoesNotExist:
            error_count = len(users)
        
        return success_count, error_count
    
    @staticmethod
    def get_users_in_group(group_name):
        """
        Get all users in a specific group.
        
        Args:
            group_name: String name of the group
            
        Returns:
            QuerySet: Users in the group
        """
        try:
            group = Group.objects.get(name=group_name)
            return group.user_set.all()
        except Group.DoesNotExist:
            return User.objects.none()


def check_document_permission(user, document, permission_type):
    """
    Convenience function to check document permissions.
    
    Args:
        user: User instance
        document: Document instance
        permission_type: String ('VIEW', 'EDIT', 'DELETE', 'ADMIN')
        
    Returns:
        bool: True if user has permission, False otherwise
    """
    return PermissionChecker.has_document_permission(user, document, permission_type)