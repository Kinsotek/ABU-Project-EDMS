"""
Unit tests for the users app authentication system.
Tests cover user registration, login, logout, password reset, and password change functionality.
"""

from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core import mail
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.contrib.auth.forms import PasswordResetForm

from .models import CustomUser, UserProfile
from .views import UserRegistrationForm

User = get_user_model()


class AuthenticationViewTest(TestCase):
    """Test cases for authentication views."""
    
    def setUp(self):
        """Set up test data."""
        self.client = Client()
        self.user = CustomUser.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123',
            first_name='Test',
            last_name='User'
        )
    
    def test_user_registration_success(self):
        """Test successful user registration."""
        response = self.client.post(reverse('account_signup'), {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password1': 'newpass123',
            'password2': 'newpass123',
            'first_name': 'New',
            'last_name': 'User',
            'department': 'computer_science',  # Use a valid department choice
            'role': 'employee'
        })
        
        # Should redirect after successful registration
        self.assertEqual(response.status_code, 302)
        
        # Check that user was created
        self.assertTrue(CustomUser.objects.filter(username='newuser').exists())
        
        # Check that user profile was created
        new_user = CustomUser.objects.get(username='newuser')
        self.assertTrue(UserProfile.objects.filter(user=new_user).exists())
    
    def test_user_registration_password_mismatch(self):
        """Test user registration with password mismatch."""
        response = self.client.post(reverse('account_signup'), {
            'username': 'newuser',
            'email': 'newuser@example.com',
            'password1': 'newpass123',
            'password2': 'differentpass',
            'first_name': 'New',
            'last_name': 'User',
            'department': 'computer_science',  # Use a valid department choice
            'role': 'employee'
        })
        
        # Should show form with errors
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Passwords don&#x27;t match")
    
    def test_user_login_success(self):
        """Test successful user login."""
        response = self.client.post(reverse('account_login'), {
            'login': 'testuser',
            'password': 'testpass123'
        })
        
        # Should redirect after successful login
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('users:dashboard'))
    
    def test_user_login_invalid_credentials(self):
        """Test user login with invalid credentials."""
        response = self.client.post(reverse('account_login'), {
            'login': 'testuser',
            'password': 'wrongpassword'
        })
        
        # Should show login form with error message
        self.assertEqual(response.status_code, 200)
        # Check that the form has the expected error
        self.assertContains(response, "Please enter a correct username and password. Note that both fields may be case-sensitive.")
    
    def test_user_logout(self):
        """Test user logout."""
        # Login first
        self.client.login(username='testuser', password='testpass123')
        
        # Test logout
        response = self.client.get(reverse('account_logout'))
        
        # Should redirect to login page
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('account_login'))
    
    def test_password_reset_request_success(self):
        """Test successful password reset request."""
        response = self.client.post(reverse('account_reset_password'), {
            'email': 'test@example.com'
        })
        
        # Should redirect to done page
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('account_reset_password_done'))
        
        # Should send email
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Password Reset', mail.outbox[0].subject)
    
    def test_password_reset_request_invalid_email(self):
        """Test password reset request with invalid email."""
        response = self.client.post(reverse('account_reset_password'), {
            'email': 'nonexistent@example.com'
        })
        
        # Should still redirect to done page (to prevent email enumeration)
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('account_reset_password_done'))
    
    def test_password_reset_confirm_valid_token(self):
        """Test password reset confirmation with valid token."""
        # Generate valid token
        uid = urlsafe_base64_encode(force_bytes(self.user.pk))
        token = default_token_generator.make_token(self.user)
        
        # Test password reset confirm page
        url = reverse('account_reset_password_from_key', kwargs={
            'uidb36': uid,
            'key': token
        })
        print(f"Testing URL: {url}")
        response = self.client.get(url, follow=True)  # Follow redirects
        print(f"Response status: {response.status_code}")
        print(f"Redirect chain: {response.redirect_chain}")
        
        # Should show password reset form after following redirects
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Set a new password')
    
    def test_password_change_success(self):
        """Test successful password change."""
        # Login first
        self.client.login(username='testuser', password='testpass123')
        
        # Test password change
        response = self.client.post(reverse('account_change_password'), {
            'oldpassword': 'testpass123',
            'password1': 'newpass456',
            'password2': 'newpass456'
        })
        
        # Should redirect to profile page
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse('users:profile'))
        
        # Check that password was actually changed
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password('newpass456'))
    
    def test_password_change_invalid_old_password(self):
        """Test password change with invalid old password."""
        # Login first
        self.client.login(username='testuser', password='testpass123')
        
        # Test password change with wrong old password
        response = self.client.post(reverse('account_change_password'), {
            'oldpassword': 'wrongpassword',
            'password1': 'newpass456',
            'password2': 'newpass456'
        })
        
        # Should show form with errors
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Please correct the errors below.')
    
    def test_inactive_user_cannot_login(self):
        """Test that inactive users cannot login."""
        # Deactivate user
        self.user.is_active = False
        self.user.save()
        
        # Try to login
        response = self.client.post(reverse('account_login'), {
            'login': 'testuser',
            'password': 'testpass123'
        })
        
        # Should show error message
        self.assertEqual(response.status_code, 200)
        # Check for the message in the messages framework
        messages = list(response.context['messages'])
        print(f"Inactive user messages count: {len(messages)}")
        for i, message in enumerate(messages):
            print(f"Inactive user message {i}: {str(message)}")
        self.assertEqual(len(messages), 1)
        self.assertEqual(str(messages[0]), 'This account has been deactivated. Please contact an administrator.')


class AuthenticationFormTest(TestCase):
    """Test cases for authentication forms."""
    
    def setUp(self):
        """Set up test data."""
        self.user = CustomUser.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
    
    def test_password_reset_form_valid_email(self):
        """Test password reset form with valid email."""
        form = PasswordResetForm(data={'email': 'test@example.com'})
        self.assertTrue(form.is_valid())
    
    def test_password_reset_form_invalid_email(self):
        """Test password reset form with invalid email."""
        form = PasswordResetForm(data={'email': 'invalid@example.com'})
        self.assertTrue(form.is_valid())  # Still valid to prevent email enumeration
    
    def test_user_registration_form_duplicate_email(self):
        """Test user registration form with duplicate email."""
        form = UserRegistrationForm(data={
            'username': 'newuser',
            'email': 'test@example.com',  # Duplicate email
            'password1': 'newpass123',
            'password2': 'newpass123',
            'first_name': 'New',
            'last_name': 'User',
            'department': 'computer_science',  # Use a valid department choice
            'role': 'employee'
        })
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)
    
    def test_user_registration_form_duplicate_username(self):
        """Test user registration form with duplicate username."""
        form = UserRegistrationForm(data={
            'username': 'testuser',  # Duplicate username
            'email': 'newuser@example.com',
            'password1': 'newpass123',
            'password2': 'newpass123',
            'first_name': 'New',
            'last_name': 'User',
            'department': 'computer_science',  # Use a valid department choice
            'role': 'employee'
        })
        self.assertFalse(form.is_valid())
        self.assertIn('username', form.errors)