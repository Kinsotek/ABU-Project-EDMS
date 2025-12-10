#!/usr/bin/env python
"""
Simple test to create a document with a real file.
"""
import os
import sys
import django
from django.core.files.uploadedfile import SimpleUploadedFile

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'edms.settings')
django.setup()

from django.contrib.auth import get_user_model
from documents.models import Document

User = get_user_model()

def test_simple_upload():
    """Test creating a document with a real file."""
    
    # Get the first user
    user = User.objects.first()
    if not user:
        print("No users found in the system")
        return False
    
    print(f"Using user: {user.username}")
    
    # Create a simple test file
    test_content = b"This is a simple test document."
    test_file = SimpleUploadedFile(
        "simple_test.txt",
        test_content,
        content_type="text/plain"
    )
    
    try:
        print("Creating document...")
        
        # Create document with minimal fields
        document = Document(
            title='Simple Upload Test',
            description='Testing simple upload functionality',
            file=test_file,
            original_filename='simple_test.txt',
            file_size=len(test_content),
            uploaded_by=user
        )
        
        print("Saving document...")
        document.save()
        
        print(f"SUCCESS! Document created with ID: {document.id}")
        print(f"Title: {document.title}")
        print(f"File: {document.file.name}")
        print(f"Active: {document.is_active}")
        
        return True
        
    except Exception as e:
        print(f"ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    print("Testing simple document upload...")
    success = test_simple_upload()
    
    if success:
        print("\n=== Checking database ===")
        total = Document.objects.count()
        active = Document.objects.filter(is_active=True).count()
        print(f"Total documents: {total}")
        print(f"Active documents: {active}")
        
        if active > 0:
            latest = Document.objects.filter(is_active=True).order_by('-created_at').first()
            print(f"Latest document: {latest.title} (ID: {latest.id})")
    
    print(f"\nTest {'PASSED' if success else 'FAILED'}")