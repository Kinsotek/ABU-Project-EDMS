from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    """
    Custom user model extending Django's AbstractUser with additional fields
    for department and role management as required by the EDMS system.
    """
    
    USER_ROLES = [
        ('admin', 'Administrator'),
        ('manager', 'Manager'),
        ('employee', 'Employee'),
        ('viewer', 'Viewer'),
    ]
    # school department
    DEPARTMENT = [
        ('computer_science', 'Computer Science'),
        ('electrical_engineering', 'Electrical Engineering'),
        ('mechanical_engineering', 'Mechanical Engineering'),
        ('civil_engineering', 'Civil Engineering'),
        ('environmental_engineering', 'Environmental Engineering'),
        ('computer_engineering', 'Computer Engineering'),  # Fixed missing comma
        ('architecture', 'Architecture'),
        ('business', 'Business'),
        ('law', 'Law'),
        ('medicine', 'Medicine'),
        ('education', 'Education'),
        ('arts', 'Arts'),
        ('sciences', 'Sciences'),
        ('other', 'Other'),
    ]
    
    department = models.CharField(
        max_length=50,
        choices=DEPARTMENT,
        default='other',
        help_text="User's department"
    )
    
    role = models.CharField(
        max_length=50,
        choices=USER_ROLES,
        default='employee',
        help_text="User's role determining access permissions"
    )
    
    is_document_admin = models.BooleanField(
        default=False,
        help_text="Designates whether the user can manage document permissions"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'auth_user'
        verbose_name = 'User'
        verbose_name_plural = 'Users'
    
    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"
    
    def get_full_name(self):
        """Return the first_name plus the last_name, with a space in between."""
        full_name = f"{self.first_name} {self.last_name}"
        return full_name.strip()
    
    def has_document_admin_permissions(self):
        """Check if user has document administration permissions."""
        return self.is_document_admin or self.is_superuser


class UserProfile(models.Model):
    """
    Extended user profile for additional user preferences and settings.
    """
    
    user = models.OneToOneField(
        CustomUser,
        on_delete=models.CASCADE,
        related_name='profile'
    )
    
    avatar = models.ImageField(
        upload_to='avatars/',
        blank=True,
        null=True,
        help_text="User's profile picture"
    )
    
    preferences = models.JSONField(
        default=dict,
        blank=True,
        help_text="User interface preferences and settings"
    )
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'users_userprofile'
        verbose_name = 'User Profile'
        verbose_name_plural = 'User Profiles'
    
    def __str__(self):
        return f"{self.user.username}'s Profile"