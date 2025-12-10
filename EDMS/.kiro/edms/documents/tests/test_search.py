from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
import json
from unittest.mock import patch, MagicMock

from ..models import Document, Category, Tag, SavedSearch, SearchHistory
from ..utils.search import ElasticsearchService

User = get_user_model()


class SearchViewsTestCase(TestCase):
    """Test cases for search functionality views."""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client.login(username='testuser', password='testpass123')
        
        # Create test data
        self.category = Category.objects.create(
            name='Test Category',
            description='Test category description'
        )
        
        self.tag1 = Tag.objects.create(name='important')
        self.tag2 = Tag.objects.create(name='draft')
        
        # Create test document
        test_file = SimpleUploadedFile(
            "test_document.pdf",
            b"Test file content",
            content_type="application/pdf"
        )
        
        self.document = Document.objects.create(
            title='Test Document',
            description='This is a test document for searching',
            file=test_file,
            file_type='pdf',
            category=self.category,
            uploaded_by=self.user,
            file_size=1024
        )
        self.document.tags.add(self.tag1, self.tag2)
    
    def test_search_page_loads(self):
        """Test that the search page loads correctly."""
        response = self.client.get(reverse('documents:search:search'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Search Documents')
        self.assertContains(response, 'search-form')
    
    def test_search_with_query(self):
        """Test search with a text query."""
        response = self.client.get(reverse('documents:search:search'), {
            'q': 'test document'
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Document')
    
    def test_search_with_category_filter(self):
        """Test search with category filter."""
        response = self.client.get(reverse('documents:search:search'), {
            'category': self.category.id
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Document')
    
    def test_search_with_file_type_filter(self):
        """Test search with file type filter."""
        response = self.client.get(reverse('documents:search:search'), {
            'file_type': 'pdf'
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Document')
    
    def test_search_with_tags_filter(self):
        """Test search with tags filter."""
        response = self.client.get(reverse('documents:search:search'), {
            'tags': 'important,draft'
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Document')
    
    def test_search_with_date_range(self):
        """Test search with date range filters."""
        from datetime import date, timedelta
        
        today = date.today()
        yesterday = today - timedelta(days=1)
        tomorrow = today + timedelta(days=1)
        
        response = self.client.get(reverse('documents:search:search'), {
            'date_from': yesterday.strftime('%Y-%m-%d'),
            'date_to': tomorrow.strftime('%Y-%m-%d')
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Test Document')
    
    def test_search_suggestions_api(self):
        """Test the search suggestions API endpoint."""
        response = self.client.get(reverse('documents:search:suggestions'), {
            'q': 'test'
        })
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertIn('suggestions', data)
        self.assertIsInstance(data['suggestions'], list)
    
    def test_save_search_api(self):
        """Test saving a search via API."""
        search_data = {
            'name': 'My Test Search',
            'search_params': {
                'q': 'test document',
                'category': str(self.category.id)
            }
        }
        
        response = self.client.post(
            reverse('documents:search:save'),
            data=json.dumps(search_data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(data['success'])
        
        # Verify saved search was created
        saved_search = SavedSearch.objects.get(user=self.user, name='My Test Search')
        self.assertEqual(saved_search.search_params['q'], 'test document')
    
    def test_search_history_creation(self):
        """Test that search history is created when searching."""
        # Perform a search
        self.client.get(reverse('documents:search:search'), {
            'q': 'test query'
        })
        
        # Check that search history was created
        history = SearchHistory.objects.filter(user=self.user, query='test query')
        self.assertTrue(history.exists())
    
    def test_delete_search_history(self):
        """Test deleting search history via API."""
        # Create search history
        history = SearchHistory.objects.create(
            user=self.user,
            query='test query to delete'
        )
        
        response = self.client.delete(
            reverse('documents:search:delete_history', args=[history.id])
        )
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertTrue(data['success'])
        
        # Verify history was deleted
        self.assertFalse(SearchHistory.objects.filter(id=history.id).exists())
    
    def test_search_api_endpoint(self):
        """Test the AJAX search API endpoint."""
        response = self.client.get(reverse('documents:search:api'), {
            'q': 'test document'
        })
        
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.content)
        self.assertIn('results', data)
        self.assertIn('total', data)
        self.assertGreater(data['total'], 0)
    
    def test_search_sorting(self):
        """Test search result sorting."""
        # Create another document for sorting test
        test_file2 = SimpleUploadedFile(
            "another_document.pdf",
            b"Another test file content",
            content_type="application/pdf"
        )
        
        Document.objects.create(
            title='Another Document',
            description='Another test document',
            file=test_file2,
            file_type='pdf',
            uploaded_by=self.user,
            file_size=2048
        )
        
        # Test sorting by date
        response = self.client.get(reverse('documents:search:search'), {
            'q': 'document',
            'sort': 'date_desc'
        })
        self.assertEqual(response.status_code, 200)
        
        # Test sorting by title
        response = self.client.get(reverse('documents:search:search'), {
            'q': 'document',
            'sort': 'title_asc'
        })
        self.assertEqual(response.status_code, 200)
    
    def test_search_pagination(self):
        """Test search result pagination."""
        # Create multiple documents for pagination test
        for i in range(25):  # More than one page (20 per page)
            test_file = SimpleUploadedFile(
                f"document_{i}.pdf",
                b"Test file content",
                content_type="application/pdf"
            )
            
            Document.objects.create(
                title=f'Document {i}',
                description=f'Test document {i}',
                file=test_file,
                file_type='pdf',
                uploaded_by=self.user,
                file_size=1024
            )
        
        # Test first page
        response = self.client.get(reverse('documents:search:search'), {
            'q': 'document'
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'page=2')  # Should have next page link
        
        # Test second page
        response = self.client.get(reverse('documents:search:search'), {
            'q': 'document',
            'page': 2
        })
        self.assertEqual(response.status_code, 200)


class ElasticsearchServiceTestCase(TestCase):
    """Test cases for Elasticsearch service functionality."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.category = Category.objects.create(
            name='Test Category',
            description='Test category description'
        )
        
        test_file = SimpleUploadedFile(
            "test_document.pdf",
            b"Test file content",
            content_type="application/pdf"
        )
        
        self.document = Document.objects.create(
            title='Test Document',
            description='This is a test document',
            file=test_file,
            file_type='pdf',
            category=self.category,
            uploaded_by=self.user,
            file_size=1024
        )
    
    @patch('documents.utils.search.Elasticsearch')
    def test_elasticsearch_service_initialization(self, mock_es):
        """Test Elasticsearch service initialization."""
        mock_es_instance = MagicMock()
        mock_es.return_value = mock_es_instance
        mock_es_instance.ping.return_value = True
        
        service = ElasticsearchService()
        self.assertIsNotNone(service.es)
        mock_es_instance.ping.assert_called_once()
    
    @patch('documents.utils.search.Elasticsearch')
    def test_elasticsearch_unavailable(self, mock_es):
        """Test behavior when Elasticsearch is unavailable."""
        mock_es.side_effect = Exception("Connection failed")
        
        service = ElasticsearchService()
        self.assertFalse(service.is_available())
    
    @patch('documents.utils.search.Elasticsearch')
    def test_document_indexing(self, mock_es):
        """Test document indexing functionality."""
        mock_es_instance = MagicMock()
        mock_es.return_value = mock_es_instance
        mock_es_instance.ping.return_value = True
        mock_es_instance.index.return_value = {'result': 'created'}
        
        service = ElasticsearchService()
        result = service.index_document(self.document)
        
        self.assertTrue(result)
        mock_es_instance.index.assert_called_once()
    
    @patch('documents.utils.search.Elasticsearch')
    def test_document_search(self, mock_es):
        """Test document search functionality."""
        mock_es_instance = MagicMock()
        mock_es.return_value = mock_es_instance
        mock_es_instance.ping.return_value = True
        
        # Mock search response
        mock_response = {
            'hits': {
                'total': {'value': 1},
                'hits': [{
                    '_id': str(self.document.id),
                    '_source': {
                        'title': 'Test Document',
                        'description': 'This is a test document',
                        'file_type': 'pdf'
                    },
                    '_score': 1.0
                }]
            },
            'took': 5
        }
        mock_es_instance.search.return_value = mock_response
        
        service = ElasticsearchService()
        results = service.search_documents(
            query='test',
            user=self.user
        )
        
        self.assertEqual(results['total'], 1)
        self.assertEqual(len(results['documents']), 1)
        mock_es_instance.search.assert_called_once()


class SearchModelsTestCase(TestCase):
    """Test cases for search-related models."""
    
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
    
    def test_saved_search_creation(self):
        """Test creating a saved search."""
        saved_search = SavedSearch.objects.create(
            user=self.user,
            name='My Test Search',
            search_params={
                'q': 'test query',
                'category': '1',
                'file_type': 'pdf'
            }
        )
        
        self.assertEqual(saved_search.user, self.user)
        self.assertEqual(saved_search.name, 'My Test Search')
        self.assertEqual(saved_search.search_params['q'], 'test query')
    
    def test_saved_search_url_generation(self):
        """Test saved search URL generation."""
        saved_search = SavedSearch.objects.create(
            user=self.user,
            name='Test Search',
            search_params={
                'q': 'test',
                'category': '1'
            }
        )
        
        url = saved_search.search_url
        self.assertIn('q=test', url)
        self.assertIn('category=1', url)
    
    def test_search_history_creation(self):
        """Test creating search history."""
        history = SearchHistory.objects.create(
            user=self.user,
            query='test query',
            filters={'category': '1'},
            results_count=5
        )
        
        self.assertEqual(history.user, self.user)
        self.assertEqual(history.query, 'test query')
        self.assertEqual(history.results_count, 5)
    
    def test_search_history_limit(self):
        """Test that search history is limited to 100 entries per user."""
        # Create 105 search history entries
        for i in range(105):
            SearchHistory.objects.create(
                user=self.user,
                query=f'test query {i}'
            )
        
        # Should only have 100 entries
        count = SearchHistory.objects.filter(user=self.user).count()
        self.assertEqual(count, 100)
    
    def test_search_analytics_recording(self):
        """Test search analytics recording."""
        from ..models import SearchAnalytics
        
        # Record the same search multiple times
        SearchAnalytics.record_search('test query', 5)
        SearchAnalytics.record_search('test query', 3)
        SearchAnalytics.record_search('test query', 7)
        
        analytics = SearchAnalytics.objects.get(query='test query')
        self.assertEqual(analytics.search_count, 3)
        self.assertEqual(analytics.avg_results_count, 5.0)  # (5+3+7)/3 = 5
    
    def test_search_suggestions_filtering(self):
        """Test search suggestions filtering."""
        from ..models import SearchSuggestion
        
        # Create test suggestions
        SearchSuggestion.objects.create(
            suggestion='test document',
            category='query',
            priority=10,
            is_active=True
        )
        SearchSuggestion.objects.create(
            suggestion='test file',
            category='query',
            priority=5,
            is_active=True
        )
        SearchSuggestion.objects.create(
            suggestion='inactive suggestion',
            category='query',
            priority=1,
            is_active=False
        )
        
        # Test filtering
        suggestions = SearchSuggestion.get_suggestions('test')
        self.assertEqual(suggestions.count(), 2)  # Only active suggestions
        
        # Test ordering by priority
        first_suggestion = suggestions.first()
        self.assertEqual(first_suggestion.suggestion, 'test document')  # Higher priority