from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.contrib.auth.tokens import default_token_generator
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes

class DebugTest(TestCase):
    def test_debug(self):
        # Create a user
        User = get_user_model()
        user = User.objects.create_user(
            username='testuser2',
            email='test2@example.com',
            password='testpass123'
        )
        
        # Generate token
        uid = urlsafe_base64_encode(force_bytes(user.pk))
        token = default_token_generator.make_token(user)
        
        # Try to access the password reset confirm page
        response = self.client.get(reverse('users:password_reset_confirm', kwargs={'uidb64': uid, 'token': token}))
        print('Status:', response.status_code)
        print('Redirect:', response.get('Location', 'No redirect'))
        if hasattr(response, 'content'):
            print('Content:', response.content[:200])

if __name__ == '__main__':
    import os
    import sys
    import django
    from django.conf import settings
    
    # Set up Django
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'edms.settings')
    django.setup()
    
    # Run the test
    import unittest
    suite = unittest.TestLoader().loadTestsFromTestCase(DebugTest)
    unittest.TextTestRunner(verbosity=2).run(suite)