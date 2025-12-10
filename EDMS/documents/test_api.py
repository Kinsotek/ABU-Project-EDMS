from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APITestCase
from rest_framework import status
import json

from .models import Document, Category, Tag

User = get_user_model()


class DocumentAPITestCase(APITestCase):
    """Test cases for Document REST API endpoints."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.category = Category.objects.create(
            name='Test Category',
            description='A test category',
            created_by=self.user
        )
        
        self.tag = Tag.objects.create(
            name='Test Tag',
            color='#FF0000',
            created_by=self.user
        )
        
        # Login user
        self.client.force_authenticate(user=self.user)
    
    def test_document_list_endpoint(self):
        """Test GET /api/v1/documents/ endpoint."""
        url = '/api/v1/documents/'
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
        self.assertEqual(response.data['count'], 0)  # No documents yet
    
    def test_document_create_endpoint(self):
        """Test POST /api/v1/documents/ endpoint."""
        url = '/api/v1/documents/'
        
        # Create a test file
        test_file = SimpleUploadedFile(
            "test.txt",
            b"Test file content",
            content_type="text/plain"
        )
        
        data = {
            'title': 'Test Document',
            'description': 'A test document',
            'file': test_file,
            'category_id': self.category.id,
            'tag_ids': [self.tag.id]
        }
        
        response = self.client.post(url, data, format='multipart')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['title'], 'Test Document')
        self.assertEqual(response.data['category']['id'], self.category.id)
        
        # Verify document was created in database
        self.assertEqual(Document.objects.count(), 1)
        document = Document.objects.first()
        self.assertEqual(document.title, 'Test Document')
        self.assertEqual(document.category, self.category)
        self.assertTrue(document.tags.filter(id=self.tag.id).exists())
    
    def test_document_retrieve_endpoint(self):
        """Test GET /api/v1/documents/{id}/ endpoint."""
        # Create a document first
        test_file = SimpleUploadedFile(
            "test.txt",
            b"Test file content",
            content_type="text/plain"
        )
        
        document = Document.objects.create(
            title='Test Document',
            description='A test document',
            file=test_file,
            category=self.category,
            uploaded_by=self.user
        )
        document.tags.add(self.tag)
        
        url = f'/api/v1/documents/{document.id}/'
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['id'], document.id)
        self.assertEqual(response.data['title'], 'Test Document')
        self.assertEqual(response.data['category']['id'], self.category.id)
    
    def test_document_update_endpoint(self):
        """Test PUT /api/v1/documents/{id}/ endpoint."""
        # Create a document first
        test_file = SimpleUploadedFile(
            "test.txt",
            b"Test file content",
            content_type="text/plain"
        )
        
        document = Document.objects.create(
            title='Test Document',
            description='A test document',
            file=test_file,
            category=self.category,
            uploaded_by=self.user
        )
        
        url = f'/api/v1/documents/{document.id}/'
        data = {
            'title': 'Updated Document',
            'description': 'Updated description'
        }
        
        response = self.client.put(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['title'], 'Updated Document')
        
        # Verify document was updated in database
        document.refresh_from_db()
        self.assertEqual(document.title, 'Updated Document')
        self.assertEqual(document.description, 'Updated description')
    
    def test_document_delete_endpoint(self):
        """Test DELETE /api/v1/documents/{id}/ endpoint."""
        # Create a document first
        test_file = SimpleUploadedFile(
            "test.txt",
            b"Test file content",
            content_type="text/plain"
        )
        
        document = Document.objects.create(
            title='Test Document',
            description='A test document',
            file=test_file,
            category=self.category,
            uploaded_by=self.user
        )
        
        url = f'/api/v1/documents/{document.id}/'
        response = self.client.delete(url)
        
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        
        # Verify document was soft deleted
        document.refresh_from_db()
        self.assertFalse(document.is_active)
    
    def test_document_download_endpoint(self):
        """Test GET /api/v1/documents/{id}/download/ endpoint."""
        # Create a document first
        test_file = SimpleUploadedFile(
            "test.txt",
            b"Test file content",
            content_type="text/plain"
        )
        
        document = Document.objects.create(
            title='Test Document',
            description='A test document',
            file=test_file,
            category=self.category,
            uploaded_by=self.user
        )
        
        url = f'/api/v1/documents/{document.id}/download/'
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response['Content-Type'], 'text/plain')
    
    def test_document_search_endpoint(self):
        """Test GET /api/v1/search/ endpoint."""
        # Create some documents first
        test_file1 = SimpleUploadedFile(
            "test1.txt",
            b"Test file content",
            content_type="text/plain"
        )
        
        test_file2 = SimpleUploadedFile(
            "test2.txt",
            b"Another file content",
            content_type="text/plain"
        )
        
        Document.objects.create(
            title='First Document',
            description='A test document',
            file=test_file1,
            category=self.category,
            uploaded_by=self.user
        )
        
        Document.objects.create(
            title='Second Document',
            description='Another document',
            file=test_file2,
            category=self.category,
            uploaded_by=self.user
        )
        
        url = '/api/v1/search/'
        
        # Test basic search
        response = self.client.get(url, {'q': 'First'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 1)
        
        # Test category filter
        response = self.client.get(url, {'category': self.category.id})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['count'], 2)
    
    def test_document_stats_endpoint(self):
        """Test GET /api/v1/stats/ endpoint."""
        url = '/api/v1/stats/'
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('total_documents', response.data)
        self.assertIn('file_types', response.data)
        self.assertIn('categories', response.data)
        self.assertIn('tags', response.data)
        self.assertIn('recent_uploads', response.data)
    
    def test_bulk_operations_endpoint(self):
        """Test POST /api/v1/documents/bulk_operations/ endpoint."""
        # Create some documents first
        test_file1 = SimpleUploadedFile(
            "test1.txt",
            b"Test file content",
            content_type="text/plain"
        )
        
        test_file2 = SimpleUploadedFile(
            "test2.txt",
            b"Another file content",
            content_type="text/plain"
        )
        
        doc1 = Document.objects.create(
            title='First Document',
            description='A test document',
            file=test_file1,
            category=self.category,
            uploaded_by=self.user
        )
        
        doc2 = Document.objects.create(
            title='Second Document',
            description='Another document',
            file=test_file2,
            category=self.category,
            uploaded_by=self.user
        )
        
        url = '/api/v1/documents/bulk_operations/'
        data = {
            'document_ids': [doc1.id, doc2.id],
            'operation': 'delete'
        }
        
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('success', response.data['results'])
        
        # Verify documents were soft deleted
        doc1.refresh_from_db()
        doc2.refresh_from_db()
        self.assertFalse(doc1.is_active)
        self.assertFalse(doc2.is_active)


class CategoryAPITestCase(APITestCase):
    """Test cases for Category REST API endpoints."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # Login user
        self.client.force_authenticate(user=self.user)
    
    def test_category_list_endpoint(self):
        """Test GET /api/v1/categories/ endpoint."""
        url = '/api/v1/categories/'
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
        self.assertIsInstance(response.data['results'], list)
    
    def test_category_create_endpoint(self):
        """Test POST /api/v1/categories/ endpoint."""
        url = '/api/v1/categories/'
        data = {
            'name': 'New Category',
            'description': 'A new category'
        }
        
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['name'], 'New Category')
        
        # Verify category was created in database
        self.assertEqual(Category.objects.count(), 1)
        category = Category.objects.first()
        self.assertEqual(category.name, 'New Category')
        self.assertEqual(category.created_by, self.user)


class TagAPITestCase(APITestCase):
    """Test cases for Tag REST API endpoints."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # Login user
        self.client.force_authenticate(user=self.user)
    
    def test_tag_list_endpoint(self):
        """Test GET /api/v1/tags/ endpoint."""
        url = '/api/v1/tags/'
        response = self.client.get(url)
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('results', response.data)
        self.assertIsInstance(response.data['results'], list)
    
    def test_tag_create_endpoint(self):
        """Test POST /api/v1/tags/ endpoint."""
        url = '/api/v1/tags/'
        data = {
            'name': 'New Tag',
            'color': '#00FF00'
        }
        
        response = self.client.post(url, data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['name'], 'New Tag')
        
        # Verify tag was created in database
        self.assertEqual(Tag.objects.count(), 1)
        tag = Tag.objects.first()
        self.assertEqual(tag.name, 'New Tag')
        self.assertEqual(tag.created_by, self.user)