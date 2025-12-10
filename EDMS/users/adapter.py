from allauth.account.adapter import DefaultAccountAdapter
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.urls import reverse

User = get_user_model()


class CustomAccountAdapter(DefaultAccountAdapter):
    """
    Custom adapter for allauth to work with our CustomUser model.
    """
    
    def save_user(self, request, user, form, commit=True):
        """
        Save the user with our custom fields.
        """
        user = super().save_user(request, user, form, commit=False)
        
        # Extract custom fields from form data
        if hasattr(form, 'cleaned_data'):
            user.first_name = form.cleaned_data.get('first_name', '')
            user.last_name = form.cleaned_data.get('last_name', '')
            user.department = form.cleaned_data.get('department', 'other')
            user.role = form.cleaned_data.get('role', 'employee')
            user.is_document_admin = False  # Default value
        
        if commit:
            user.save()
        return user
    
    def get_login_redirect_url(self, request):
        """
        Redirect to dashboard after login.
        """
        return reverse('users:dashboard')
    
    def get_logout_redirect_url(self, request):
        """
        Redirect to login page after logout.
        """
        return reverse('account_login')
    
    def clean_username(self, username, shallow=False):
        """
        Validate username.
        """
        # Check if username already exists (case-insensitive)
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError("A user with this username already exists.")
        return super().clean_username(username, shallow)
    
    def clean_email(self, email):
        """
        Validate email.
        """
        # Check if email already exists (case-insensitive)
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("A user with this email already exists.")
        return super().clean_email(email)


class CustomSocialAccountAdapter(DefaultSocialAccountAdapter):
    """
    Custom adapter for social account authentication.
    """
    
    def pre_social_login(self, request, sociallogin):
        """
        Invoked just after a user successfully authenticates via a
        social provider, but before the login is actually processed.
        """
        pass
    
    def save_user(self, request, sociallogin, form=None):
        """
        Save the user from social login.
        """
        user = super().save_user(request, sociallogin, form)
        # Set default values for custom fields
        user.department = 'other'
        user.role = 'employee'
        user.is_document_admin = False
        user.save()
        return user