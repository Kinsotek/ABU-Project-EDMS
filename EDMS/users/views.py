from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.generic import CreateView, UpdateView
from django.urls import reverse_lazy
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django import forms
from django.forms import Form
from django.db import models

from .models import CustomUser, UserProfile
from .permissions import PermissionChecker, DocumentAdminRequiredMixin, UserGroupManager

User = get_user_model()


class UserRegistrationForm(forms.ModelForm):
    """
    Form for user registration with custom validation.
    """
    password1 = forms.CharField(
        label='Password',
        widget=forms.PasswordInput(attrs={
            'class': 'block w-full pl-10 pr-3 py-3 border border-gray-300 rounded-lg bg-white shadow-sm placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 dark:bg-gray-700 dark:border-gray-600 dark:placeholder-gray-400 dark:text-white dark:focus:ring-blue-500 dark:focus:border-blue-500',
            'placeholder': 'Enter password'
        })
    )
    password2 = forms.CharField(
        label='Confirm Password',
        widget=forms.PasswordInput(attrs={
            'class': 'block w-full pl-10 pr-3 py-3 border border-gray-300 rounded-lg bg-white shadow-sm placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 dark:bg-gray-700 dark:border-gray-600 dark:placeholder-gray-400 dark:text-white dark:focus:ring-blue-500 dark:focus:border-blue-500',
            'placeholder': 'Confirm password'
        })
    )
    
    class Meta:
        model = CustomUser
        fields = ('username', 'email', 'first_name', 'last_name', 'department', 'role')
        widgets = {
            'username': forms.TextInput(attrs={
                'class': 'block w-full pl-10 pr-3 py-3 border border-gray-300 rounded-lg bg-white shadow-sm placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 dark:bg-gray-700 dark:border-gray-600 dark:placeholder-gray-400 dark:text-white dark:focus:ring-blue-500 dark:focus:border-blue-500',
                'placeholder': 'Enter username'
            }),
            'email': forms.EmailInput(attrs={
                'class': 'block w-full pl-10 pr-3 py-3 border border-gray-300 rounded-lg bg-white shadow-sm placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 dark:bg-gray-700 dark:border-gray-600 dark:placeholder-gray-400 dark:text-white dark:focus:ring-blue-500 dark:focus:border-blue-500',
                'placeholder': 'Enter email address'
            }),
            'first_name': forms.TextInput(attrs={
                'class': 'block w-full pl-10 pr-3 py-3 border border-gray-300 rounded-lg bg-white shadow-sm placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 dark:bg-gray-700 dark:border-gray-600 dark:placeholder-gray-400 dark:text-white dark:focus:ring-blue-500 dark:focus:border-blue-500',
                'placeholder': 'Enter first name'
            }),
            'last_name': forms.TextInput(attrs={
                'class': 'block w-full pl-10 pr-3 py-3 border border-gray-300 rounded-lg bg-white shadow-sm placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 dark:bg-gray-700 dark:border-gray-600 dark:placeholder-gray-400 dark:text-white dark:focus:ring-blue-500 dark:focus:border-blue-500',
                'placeholder': 'Enter last name'
            }),
            'department': forms.Select(attrs={
                'class': 'block w-full pl-10 pr-3 py-3 border border-gray-300 rounded-lg bg-white shadow-sm placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 dark:bg-gray-700 dark:border-gray-600 dark:placeholder-gray-400 dark:text-white dark:focus:ring-blue-500 dark:focus:border-blue-500'
            }),
            'role': forms.Select(attrs={
                'class': 'block w-full pl-10 pr-3 py-3 border border-gray-300 rounded-lg bg-white shadow-sm placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500 dark:bg-gray-700 dark:border-gray-600 dark:placeholder-gray-400 dark:text-white dark:focus:ring-blue-500 dark:focus:border-blue-500'
            }),
        }
    
    def clean_password2(self):
        password1 = self.cleaned_data.get('password1')
        password2 = self.cleaned_data.get('password2')
        
        if password1 and password2 and password1 != password2:
            raise ValidationError("Passwords don't match")
        return password2
    
    def clean_email(self):
        email = self.cleaned_data.get('email')
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("A user with this email already exists")
        return email
    
    def clean_username(self):
        username = self.cleaned_data.get('username')
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError("A user with this username already exists")
        return username
    
    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data['password1'])
        if commit:
            user.save()
            # UserProfile will be created by the signal, so we don't need to create it here
        return user


class UserProfileForm(forms.ModelForm):
    """
    Form for updating user profile information.
    """
    class Meta:
        model = UserProfile
        fields = ('avatar',)
        widgets = {
            'avatar': forms.FileInput(attrs={
                'class': 'block w-full text-sm text-gray-900 border border-gray-300 rounded-lg cursor-pointer bg-gray-50 dark:text-gray-400 focus:outline-none dark:bg-gray-700 dark:border-gray-600 dark:placeholder-gray-400',
                'accept': 'image/*'
            }),
        }
    
    def clean_avatar(self):
        avatar = self.cleaned_data.get('avatar')
        if avatar:
            # Check file size (max 5MB)
            if avatar.size > 5 * 1024 * 1024:
                raise forms.ValidationError("Image file too large (max 5MB)")
            
            # Check file type
            if not avatar.content_type.startswith('image/'):
                raise forms.ValidationError("File must be an image")
                
        return avatar


@login_required
def user_profile(request):
    """
    User profile view for viewing and editing profile information.
    """
    user_profile, created = UserProfile.objects.get_or_create(user=request.user)
    
    if request.method == 'POST':
        profile_form = UserProfileForm(request.POST, request.FILES, instance=user_profile)
        
        if profile_form.is_valid():
            profile_form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('users:profile')
        else:
            messages.error(request, 'Please correct the errors below.')
    else:
        profile_form = UserProfileForm(instance=user_profile)
    
    context = {
        'user': request.user,
        'profile': user_profile,
        'profile_form': profile_form,
    }
    
    return render(request, 'users/profile.html', context)


@login_required
def dashboard(request):
    """
    Main dashboard view for authenticated users.
    """
    # Import models here to avoid circular imports
    from documents.models import Document, Category, Tag, AccessLog
    
    # Get user-specific data
    user = request.user
    user_documents = Document.objects.filter(uploaded_by=user, is_active=True)
    
    # Calculate statistics
    total_documents = user_documents.count()
    
    # Documents uploaded this month
    from django.utils import timezone
    from django.db.models import Count
    now = timezone.now()
    documents_this_month = user_documents.filter(
        created_at__year=now.year,
        created_at__month=now.month
    ).count()
    
    # Total categories and tags
    total_categories = Category.objects.filter(documents__uploaded_by=user, documents__is_active=True).distinct().count()
    total_tags = Tag.objects.filter(documents__uploaded_by=user, documents__is_active=True).distinct().count()
    
    # Recent documents (last 5)
    recent_documents = user_documents.order_by('-created_at')[:5]
    
    # Top categories by document count
    top_categories = Category.objects.filter(
        documents__uploaded_by=user, 
        documents__is_active=True
    ).annotate(
        document_count=Count('documents')
    ).order_by('-document_count')[:5]
    
    # Storage usage calculation
    total_storage = user_documents.aggregate(
        total_size=models.Sum('file_size')
    )['total_size'] or 0
    
    # Storage limits (example values - you might want to make these configurable)
    max_storage = 100 * 1024 * 1024 * 1024  # 100 GB in bytes
    storage_percentage = min(100, round((total_storage / max_storage) * 100)) if max_storage > 0 else 0
    
    # Document types breakdown
    document_types = {
        'pdf': user_documents.filter(file_type='pdf').count(),
        'images': user_documents.filter(file_type__in=['jpg', 'png', 'gif']).count(),
        'documents': user_documents.filter(file_type__in=['doc', 'docx', 'txt']).count(),
    }
    
    context = {
        'user': user,
        'total_documents': total_documents,
        'documents_this_month': documents_this_month,
        'total_categories': total_categories,
        'total_tags': total_tags,
        'recent_documents': recent_documents,
        'top_categories': top_categories,
        'total_storage': total_storage,
        'max_storage': max_storage,
        'storage_percentage': storage_percentage,
        'document_types': document_types,
        'user_permissions': {
            'is_admin': PermissionChecker.has_system_permission(user, 'admin'),
            'is_manager': PermissionChecker.has_system_permission(user, 'manager'),
            'can_manage_permissions': PermissionChecker.can_manage_permissions(user),
        }
    }
    
    return render(request, 'users/dashboard_modern.html', context)


class UserManagementView(DocumentAdminRequiredMixin, UpdateView):
    """
    View for managing user accounts (admin only).
    """
    model = CustomUser
    fields = ['first_name', 'last_name', 'email', 'department', 'role', 'is_document_admin', 'is_active']
    template_name = 'users/user_management.html'
    success_url = reverse_lazy('user_list')
    
    def form_valid(self, form):
        messages.success(self.request, f'User {form.instance.username} updated successfully!')
        return super().form_valid(form)


@require_http_methods(["POST"])
@login_required
def assign_user_to_group(request):
    """
    AJAX endpoint for assigning users to groups.
    """
    if not PermissionChecker.can_manage_permissions(request.user):
        return JsonResponse({'error': 'Insufficient permissions'}, status=403)
    
    user_id = request.POST.get('user_id')
    group_name = request.POST.get('group_name')
    
    try:
        user = User.objects.get(pk=user_id)
        success = UserGroupManager.assign_user_to_group(user, group_name)
        
        if success:
            # Log permission change
            from documents.models import AccessLog
            AccessLog.objects.create(
                user=request.user,
                action='PERMISSION_CHANGE',
                ip_address=request.META.get('REMOTE_ADDR', ''),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                success=True,
                details={
                    'target_user': user.username,
                    'group_assigned': group_name,
                    'action_type': 'group_assignment'
                }
            )
            
            return JsonResponse({'success': True, 'message': f'User assigned to {group_name}'})
        else:
            return JsonResponse({'error': 'Group not found'}, status=404)
    
    except User.DoesNotExist:
        return JsonResponse({'error': 'User not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@require_http_methods(["POST"])
@login_required
def remove_user_from_group(request):
    """
    AJAX endpoint for removing users from groups.
    """
    if not PermissionChecker.can_manage_permissions(request.user):
        return JsonResponse({'error': 'Insufficient permissions'}, status=403)
    
    user_id = request.POST.get('user_id')
    group_name = request.POST.get('group_name')
    
    try:
        user = User.objects.get(pk=user_id)
        success = UserGroupManager.remove_user_from_group(user, group_name)
        
        if success:
            # Log permission change
            from documents.models import AccessLog
            AccessLog.objects.create(
                user=request.user,
                action='PERMISSION_CHANGE',
                ip_address=request.META.get('REMOTE_ADDR', ''),
                user_agent=request.META.get('HTTP_USER_AGENT', ''),
                success=True,
                details={
                    'target_user': user.username,
                    'group_removed': group_name,
                    'action_type': 'group_removal'
                }
            )
            
            return JsonResponse({'success': True, 'message': f'User removed from {group_name}'})
        else:
            return JsonResponse({'error': 'Group not found'}, status=404)
    
    except User.DoesNotExist:
        return JsonResponse({'error': 'User not found'}, status=404)
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


def homepage(request):
    """
    Homepage view for the EDMS application.
    Shows different content for authenticated and non-authenticated users.
    """
    if request.user.is_authenticated:
        # For authenticated users, redirect to dashboard
        return redirect('users:dashboard')
    else:
        # For non-authenticated users, show homepage
        return render(request, 'homepage.html')


