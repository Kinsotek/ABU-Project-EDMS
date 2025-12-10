import os
import django
from django.conf import settings

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'edms.settings')
django.setup()

from django.test import Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from django.utils.http import urlsafe_base64_encode
from django.utils.encoding import force_bytes
from django.contrib.auth.tokens import default_token_generator

User = get_user_model()

# Create a test client
client = Client()

# Get a user
user = User.objects.first()
print(f"User: {user}")

# Generate token
uid = urlsafe_base64_encode(force_bytes(user.pk))
token = default_token_generator.make_token(user)
print(f"UID: {uid}")
print(f"Token: {token}")

# Try to access the password reset confirm page
url = reverse('users:password_reset_confirm', kwargs={'uidb64': uid, 'token': token})
print(f"URL: {url}")

response = client.get(url)
print(f"Response status: {response.status_code}")
print(f"Response content: {response.content[:500]}")