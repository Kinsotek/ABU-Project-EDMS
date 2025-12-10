from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse

User = get_user_model()


class DashboardViewTest(TestCase):
    def setUp(self):
        # Create a test user
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.client = Client()
    
    def test_dashboard_requires_login(self):
        """Test that the dashboard requires user authentication"""
        response = self.client.get(reverse('users:dashboard'))
        # Should redirect to login page
        self.assertEqual(response.status_code, 302)
    
    def test_dashboard_loads_for_authenticated_user(self):
        """Test that the dashboard loads correctly for authenticated users"""
        # Login with the test user
        self.client.login(username='testuser', password='testpass123')
        
        response = self.client.get(reverse('users:dashboard'))
        # Should return success
        self.assertEqual(response.status_code, 200)
        
        # Should use the modern dashboard template
        self.assertTemplateUsed(response, 'users/dashboard_modern.html')
        
        # Should contain the user in the context
        self.assertEqual(response.context['user'], self.user)
