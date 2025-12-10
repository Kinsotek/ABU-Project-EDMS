#!/usr/bin/env python
"""
Test script to manually create a document and verify the model works.
"""
import os
import sys
import django
from django.core.files.base import ContentFile

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'edms.settings')
django.setup()

from django.contrib.auth import get_user_model
from documents.models import Document

User = get_user_model()

def test_manual_document_creation():
    """Test creating a document manually."""
    
    # Get the first user
    user = User.objects.first()
    if not user:
        print("No users found in the system")
        return False
    
    print(f"Using user: {user.username}")
    
    # Create a test file content
    test_content = b"This is a test document content for manual creation."
    test_file = ContentFile(test_content, name="manual_test.txt")
    
    try:
        # Create document manually
        document = Document.objects.create(
            title='Manual Test Document',
            description='This is a manually created test document',
            file=test_file,
            original_filename='manual_test.txt',
            file_size=len(test_content),
            uploaded_by=user,
            is_public=False
        )
        
        print(f"Document created successfully!")
        print(f"ID: {document.id}")
        print(f"Title: {document.title}")
        print(f"File path: {document.file.name}")
        print(f"File size: {document.file_size}")
        print(f"Is active: {document.is_active}")
        print(f"Uploaded by: {document.uploaded_by}")
        print(f"Created at: {document.created_at}")
        
        # Check if file exists on disk
        if document.file:
            file_path = document.file.path
            print(f"Full file path: {file_path}")
            print(f"File exists on disk: {os.path.exists(file_path)}")
        
        return True
        
    except Exception as e:
        print(f"Error creating document: {str(e)}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = test_manual_document_creation()
    print(f"Manual creation test {'PASSED' if success else 'FAILED'}")
    
    # Check total documents
    total_docs = Document.objects.count()
    active_docs = Document.objects.filter(is_active=True).count()
    print(f"Total documents in DB: {total_docs}")
    print(f"Active documents in DB: {active_docs}")