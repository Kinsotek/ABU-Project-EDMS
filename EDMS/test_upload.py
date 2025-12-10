#!/usr/bin/env python
"""
Test script to verify document upload functionality.
"""
import os
import sys
import django
from django.test import Client
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'edms.settings')
django.setup()

User = get_user_model()

def test_upload():
    """Test document upload functionality."""
    
    # Create a test user if it doesn't exist
    try:
        user = User.objects.get(username='testuser')
    except User.DoesNotExist:
        user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
    
    # Create a test client and login
    client = Client()
    client.login(username='testuser', password='testpass123')
    
    # Create a test file
    test_content = b"This is a test document content."
    test_file = SimpleUploadedFile(
        "test_document.txt",
        test_content,
        content_type="text/plain"
    )
    
    # Test the upload
    response = client.post('/documents/upload/', {
        'title': 'Test Document',
        'description': 'This is a test document',
        'files': test_file,
        'is_public': False
    })
    
    print(f"Response status: {response.status_code}")
    print(f"Response content: {response.content.decode()[:500]}")
    
    # Check if document was created
    from documents.models import Document
    documents = Document.objects.filter(title='Test Document')
    print(f"Documents found: {documents.count()}")
    
    if documents.exists():
        doc = documents.first()
        print(f"Document created: {doc.title}")
        print(f"File path: {doc.file.name}")
        print(f"Is active: {doc.is_active}")
        print(f"Uploaded by: {doc.uploaded_by}")
    
    return documents.exists()

if __name__ == '__main__':
    success = test_upload()
    print(f"Upload test {'PASSED' if success else 'FAILED'}")