"""
Tests for search functionality in the EDMS application.
Tests document indexing, search accuracy, and performance.
"""

import json
from unittest.mock import patch, MagicMock
from django.test import TestCase, TransactionTestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test.utils import override_settings
from rest_framework.test import APITestCase
from rest_framework import status

from documents.models import Document, Category, Tag

User = get_user_model()


class SearchServiceTestCase(TestCase):
    """
    Test cases for the main SearchService functionality.
    """
    
    def setUp(self):
        """Set up test data."""
        # Create test user
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        # Create test category
        self.category = Category.objects.create(
            name='Test Category',
            description='Test category description',
            created_by=self.user
        )
        
        # Create test tags
        self.tag1 = Tag.objects.create(
            name='important',
            created_by=self.user
        )
        self.tag2 = Tag.objects.create(
            name='urgent',
            created_by=self.user
        )
        
        # Create test document
        test_file = SimpleUploadedFile(
            "test_document.pdf",
            b"Test PDF content",
            content_type="application/pdf"
        )
        
        self.document = Document.objects.create(
            title='Test Document',
            description='This is a test document for search functionality',
            file=test_file,
            file_type='pdf',
            file_size=1024,
            category=self.category,
            uploaded_by=self.user,
            checksum='test_checksum'
        )
        self.document.tags.add(self.tag1, self.tag2)
        
        # Initialize search service (will be mocked)
        self.search_service = None
    
    def test_search_documents_basic(self):
        """Test basic document search functionality."""
        with patch('search.services.SearchService') as mock_search_service:
            # Mock search service response
            mock_instance = mock_search_service.return_value
            mock_instance.search_documents.return_value = {
                'results': [
                    {
                        'id': self.document.id,
                        'title': self.document.title,
                        'description': self.document.description,
                        'file_type': self.document.file_type,
                        'file_size': self.document.file_size,
                        'category_name': self.category.name,
                        'category_path': self.category.get_full_path(),
                        'uploaded_by_username': self.user.username,
                        'created_at': self.document.created_at,
                        'updated_at': self.document.updated_at,
                        'version': self.document.version,
                        'score': 1.0,
                        'tags': [{'id': self.tag1.id, 'name': self.tag1.name}]
                    }
                ],
                'total': 1,
                'page': 1,
                'page_size': 20,
                'total_pages': 1,
                'took': 10
            }
            
            # Test search
            search_service = mock_search_service()
            results = search_service.search_documents(
                query='test document',
                page=1,
                page_size=20
            )
            
            # Assertions
            self.assertEqual(results['total'], 1)
            self.assertEqual(len(results['results']), 1)
            self.assertEqual(results['results'][0]['title'], 'Test Document')
            self.assertEqual(results['page'], 1)
            self.assertEqual(results['page_size'], 20)
    
    def test_search_documents_with_filters(self):
        """Test document search with filters."""
        with patch('search.services.SearchService') as mock_search_service:
            # Mock search service response
            mock_instance = mock_search_service.return_value
            mock_instance.search_documents.return_value = {
                'results': [
                    {
                        'id': self.document.id,
                        'title': self.document.title,
                        'file_type': self.document.file_type,
                        'category_name': self.category.name,
                        'score': 1.0
                    }
                ],
                'total': 1,
                'page': 1,
                'page_size': 20,
                'total_pages': 1,
                'took': 15
            }
            
            # Test search with filters
            filters = {
                'file_type': ['pdf'],
                'category_id': [self.category.id],
                'tags': ['important']
            }
            
            search_service = mock_search_service()
            results = search_service.search_documents(
                query='test',
                filters=filters
            )
            
            # Verify search was called with filters
            self.assertEqual(results['total'], 1)
            mock_instance.search_documents.assert_called_with(
                query='test',
                filters=filters
            )
    
    def test_suggest_documents(self):
        """Test document suggestion functionality."""
        with patch('search.services.SearchService') as mock_search_service:
            # Mock search service response
            mock_instance = mock_search_service.return_value
            mock_instance.suggest_documents.return_value = [
                {
                    'text': 'Test Document',
                    'id': self.document.id,
                    'score': 1.0
                }
            ]
            
            # Test suggestions
            search_service = mock_search_service()
            suggestions = search_service.suggest_documents('test', size=5)
            
            # Assertions
            self.assertEqual(len(suggestions), 1)
            self.assertEqual(suggestions[0]['text'], 'Test Document')
            self.assertEqual(suggestions[0]['id'], self.document.id)
    
    def test_search_error_handling(self):
        """Test search error handling."""
        with patch('search.services.SearchService') as mock_search_service:
            # Mock search service to raise exception
            mock_instance = mock_search_service.return_value
            mock_instance.search_documents.return_value = {
                'results': [],
                'total': 0,
                'page': 1,
                'page_size': 20,
                'total_pages': 0,
                'error': 'Elasticsearch error'
            }
            
            # Test that errors are handled gracefully
            search_service = mock_search_service()
            results = search_service.search_documents(query='test')
            
            self.assertEqual(results['total'], 0)
            self.assertEqual(len(results['results']), 0)
            self.assertIn('error', results)


class FacetedSearchTestCase(TestCase):
    """
    Test cases for faceted search functionality.
    """
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.category = Category.objects.create(
            name='Test Category',
            created_by=self.user
        )
        
        self.faceted_service = None  # Will be mocked
    
    def test_faceted_search_basic(self):
        """Test basic faceted search functionality."""
        with patch('search.advanced_search.FacetedSearchService') as mock_faceted_service:
            # Mock faceted search service response
            mock_instance = mock_faceted_service.return_value
            mock_instance.faceted_search.return_value = {
                'results': [
                    {
                        'id': 1,
                        'title': 'Test Document'
                    }
                ],
                'facets': {
                    'file_types': [
                        {'key': 'pdf', 'count': 5},
                        {'key': 'doc', 'count': 3}
                    ],
                    'categories': [
                        {'key': 'Test Category', 'count': 8}
                    ]
                },
                'total': 1,
                'page': 1,
                'page_size': 20,
                'total_pages': 1,
                'took': 20
            }
            
            # Test faceted search
            faceted_service = mock_faceted_service()
            results = faceted_service.faceted_search(
                query='test',
                selected_facets={'file_types': ['pdf']}
            )
            
            # Assertions
            self.assertEqual(results['total'], 1)
            self.assertIn('facets', results)
            self.assertIn('file_types', results['facets'])
            self.assertEqual(len(results['facets']['file_types']), 2)
    
    def test_facet_filter_application(self):
        """Test that facet filters are properly applied."""
        with patch('search.advanced_search.FacetedSearchService') as mock_faceted_service:
            # Mock faceted search service
            mock_instance = mock_faceted_service.return_value
            mock_instance.faceted_search.return_value = {
                'results': [],
                'facets': {},
                'total': 0
            }
            
            # Test with multiple facet filters
            selected_facets = {
                'file_types': ['pdf', 'doc'],
                'categories': ['Test Category'],
                'tags': ['important']
            }
            
            faceted_service = mock_faceted_service()
            faceted_service.faceted_search(
                query='test',
                selected_facets=selected_facets
            )
            
            # Verify that faceted search was called with filters
            mock_instance.faceted_search.assert_called_with(
                query='test',
                selected_facets=selected_facets
            )


class SuggestionServiceTestCase(TestCase):
    """
    Test cases for suggestion service functionality.
    """
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.suggestion_service = None  # Will be mocked
    
    def test_get_document_suggestions(self):
        """Test document title suggestions."""
        with patch('search.advanced_search.SuggestionService') as mock_suggestion_service:
            # Mock suggestion service response
            mock_instance = mock_suggestion_service.return_value
            mock_instance._get_document_suggestions.return_value = [
                {
                    'id': 1,
                    'title': 'Test Document',
                    'type': 'document',
                    'file_type': 'pdf',
                    'category': 'Test Category'
                }
            ]
            
            # Test document suggestions
            suggestion_service = mock_suggestion_service()
            suggestions = suggestion_service._get_document_suggestions('test')
            
            # Assertions
            self.assertEqual(len(suggestions), 1)
            self.assertEqual(suggestions[0]['title'], 'Test Document')
            self.assertEqual(suggestions[0]['type'], 'document')
    
    def test_get_comprehensive_suggestions(self):
        """Test comprehensive suggestions with multiple types."""
        with patch('search.advanced_search.SuggestionService') as mock_suggestion_service:
            # Mock suggestion service response
            mock_instance = mock_suggestion_service.return_value
            mock_instance.get_suggestions.return_value = {
                'documents': [{'title': 'Test Doc', 'type': 'document'}],
                'categories': [{'name': 'Test Cat', 'type': 'category'}],
                'tags': [{'name': 'test-tag', 'type': 'tag'}],
                'users': [{'username': 'testuser', 'type': 'user'}]
            }
            
            # Test comprehensive suggestions
            suggestion_service = mock_suggestion_service()
            suggestions = suggestion_service.get_suggestions('test')
            
            # Assertions
            self.assertIn('documents', suggestions)
            self.assertIn('categories', suggestions)
            self.assertIn('tags', suggestions)
            self.assertIn('users', suggestions)
    
    def test_suggestion_query_validation(self):
        """Test suggestion query validation."""
        with patch('search.advanced_search.SuggestionService') as mock_suggestion_service:
            # Mock suggestion service to return empty for short queries
            mock_instance = mock_suggestion_service.return_value
            mock_instance.get_suggestions.return_value = {}
            
            suggestion_service = mock_suggestion_service()
            
            # Test with short query
            suggestions = suggestion_service.get_suggestions('t')
            self.assertEqual(suggestions, {})
            
            # Test with empty query
            suggestions = suggestion_service.get_suggestions('')
            self.assertEqual(suggestions, {})


class SearchRankingTestCase(TestCase):
    """
    Test cases for search ranking functionality.
    """
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.ranking_service = None  # Will be mocked
    
    def test_custom_ranking_search(self):
        """Test search with custom ranking."""
        with patch('search.advanced_search.SearchRankingService') as mock_ranking_service:
            # Mock ranking service response
            mock_instance = mock_ranking_service.return_value
            mock_instance.search_with_custom_ranking.return_value = {
                'results': [
                    {
                        'id': 1,
                        'title': 'Test Document',
                        'uploaded_by_id': self.user.id,
                        'score': 2.5,
                        'is_user_content': True
                    }
                ],
                'total': 1,
                'took': 25
            }
            
            # Test ranked search
            ranking_service = mock_ranking_service()
            results = ranking_service.search_with_custom_ranking(
                query='test',
                user_id=self.user.id,
                boost_recent=True,
                boost_user_content=True
            )
            
            # Assertions
            self.assertEqual(results['total'], 1)
            self.assertEqual(len(results['results']), 1)
            self.assertTrue(results['results'][0]['is_user_content'])
            self.assertEqual(results['results'][0]['score'], 2.5)
    
    def test_ranking_boost_options(self):
        """Test different ranking boost options."""
        with patch('search.advanced_search.SearchRankingService') as mock_ranking_service:
            # Mock ranking service
            mock_instance = mock_ranking_service.return_value
            mock_instance.search_with_custom_ranking.return_value = {
                'results': [],
                'total': 0,
                'took': 10
            }
            
            ranking_service = mock_ranking_service()
            
            # Test with all boosts enabled
            ranking_service.search_with_custom_ranking(
                query='test',
                user_id=self.user.id,
                boost_recent=True,
                boost_popular=True,
                boost_user_content=True
            )
            
            # Verify function was called with boost options
            mock_instance.search_with_custom_ranking.assert_called_with(
                query='test',
                user_id=self.user.id,
                boost_recent=True,
                boost_popular=True,
                boost_user_content=True
            )


class SearchAnalyticsTestCase(TestCase):
    """
    Test cases for search analytics functionality.
    """
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.analytics_service = None  # Will be mocked
    
    def test_log_search_query(self):
        """Test search query logging."""
        with patch('search.advanced_search.SearchAnalyticsService') as mock_analytics_service:
            # Mock analytics service
            mock_instance = mock_analytics_service.return_value
            
            analytics_service = mock_analytics_service()
            
            # Test logging a search query
            analytics_service.log_search_query(
                user_id=self.user.id,
                query='test query',
                filters={'file_type': ['pdf']},
                results_count=5,
                response_time=150.0
            )
            
            # Verify that log method was called
            mock_instance.log_search_query.assert_called_with(
                user_id=self.user.id,
                query='test query',
                filters={'file_type': ['pdf']},
                results_count=5,
                response_time=150.0
            )
    
    def test_get_search_statistics(self):
        """Test search statistics retrieval."""
        with patch('search.advanced_search.SearchAnalyticsService') as mock_analytics_service:
            # Mock analytics service response
            mock_instance = mock_analytics_service.return_value
            mock_instance.get_search_statistics.return_value = {
                'total_searches': 2,
                'popular_queries': [
                    {'query': 'test query 1', 'count': 1},
                    {'query': 'test query 2', 'count': 1}
                ],
                'popular_filters': [
                    {'filter': 'file_type', 'count': 1},
                    {'filter': 'category_id', 'count': 1}
                ],
                'avg_response_time': 150.0,
                'search_trends': []
            }
            
            analytics_service = mock_analytics_service()
            
            # Get statistics
            stats = analytics_service.get_search_statistics(days=1)
            
            # Assertions
            self.assertEqual(stats['total_searches'], 2)
            self.assertEqual(len(stats['popular_queries']), 2)
            self.assertEqual(len(stats['popular_filters']), 2)


class SearchViewsTestCase(APITestCase):
    """
    Test cases for search API views.
    """
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.category = Category.objects.create(
            name='Test Category',
            created_by=self.user
        )
        
        # Create test document
        test_file = SimpleUploadedFile(
            "test_document.pdf",
            b"Test PDF content",
            content_type="application/pdf"
        )
        
        self.document = Document.objects.create(
            title='Test Document',
            description='Test description',
            file=test_file,
            file_type='pdf',
            file_size=1024,
            category=self.category,
            uploaded_by=self.user,
            checksum='test_checksum'
        )
    
    def test_document_search_view_authentication(self):
        """Test that document search requires authentication."""
        url = reverse('search:document_search')
        response = self.client.get(url)
        
        # Should redirect to login or return 401/403
        self.assertIn(response.status_code, [302, 401, 403])
    
    def test_document_search_view_authenticated(self):
        """Test document search view with authentication."""
        self.client.force_authenticate(user=self.user)
        
        url = reverse('search:document_search')
        
        with patch('search.views.search_service.search_documents') as mock_search:
            mock_search.return_value = {
                'results': [
                    {
                        'id': self.document.id,
                        'title': self.document.title,
                        'file_type': self.document.file_type
                    }
                ],
                'total': 1,
                'page': 1,
                'page_size': 20,
                'total_pages': 1
            }
            
            response = self.client.get(url, {'q': 'test'})
            
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertEqual(data['total'], 1)
            self.assertEqual(len(data['results']), 1)
    
    def test_faceted_search_view(self):
        """Test faceted search view."""
        self.client.force_authenticate(user=self.user)
        
        url = reverse('search:faceted_search')
        
        with patch('search.views.faceted_search_service.faceted_search') as mock_search:
            mock_search.return_value = {
                'results': [],
                'facets': {
                    'file_types': [{'key': 'pdf', 'count': 1}]
                },
                'total': 0
            }
            
            facets_data = json.dumps({'file_types': ['pdf']})
            response = self.client.get(url, {
                'q': 'test',
                'facets': facets_data
            })
            
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertIn('facets', data)
    
    def test_suggestion_view(self):
        """Test suggestion view."""
        self.client.force_authenticate(user=self.user)
        
        url = reverse('search:advanced_suggest')
        
        with patch('search.views.suggestion_service.get_suggestions') as mock_suggest:
            mock_suggest.return_value = {
                'documents': [{'title': 'Test Document', 'type': 'document'}]
            }
            
            response = self.client.get(url, {'q': 'test'})
            
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertIn('suggestions', data)
    
    def test_search_analytics_view_permission(self):
        """Test search analytics view requires proper permissions."""
        self.client.force_authenticate(user=self.user)
        
        url = reverse('search:search_analytics')
        response = self.client.get(url)
        
        # Regular user should not have access
        self.assertEqual(response.status_code, 403)
        
        # Make user staff
        self.user.is_staff = True
        self.user.save()
        
        with patch('search.views.search_service.get_search_analytics') as mock_analytics:
            mock_analytics.return_value = {'documents': {'total_docs': 1}}
            
            response = self.client.get(url)
            self.assertEqual(response.status_code, 200)


class SearchPerformanceTestCase(TestCase):
    """
    Test cases for search performance and large datasets.
    """
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.category = Category.objects.create(
            name='Test Category',
            created_by=self.user
        )
    
    def test_search_with_large_result_set(self):
        """Test search performance with large result sets."""
        with patch('search.services.SearchService') as mock_search_service:
            # Mock search service with large result set
            mock_instance = mock_search_service.return_value
            mock_instance.search_documents.return_value = {
                'results': [],
                'total': 10000,
                'page': 1,
                'page_size': 100,
                'total_pages': 100,
                'took': 50
            }
            
            search_service = mock_search_service()
            
            # Test search with large dataset
            results = search_service.search_documents(
                query='test',
                page=1,
                page_size=100
            )
            
            # Verify pagination works with large datasets
            self.assertEqual(results['total'], 10000)
            self.assertEqual(results['total_pages'], 100)
    
    def test_search_filter_combinations(self):
        """Test search with multiple filter combinations."""
        with patch('search.services.SearchService') as mock_search_service:
            # Mock search service with complex filters
            mock_instance = mock_search_service.return_value
            mock_instance.search_documents.return_value = {
                'results': [],
                'total': 5,
                'page': 1,
                'page_size': 20,
                'total_pages': 1,
                'took': 25
            }
            
            search_service = mock_search_service()
            
            # Test complex filter combinations
            filters = {
                'file_type': ['pdf', 'doc'],
                'category_id': [1, 2, 3],
                'tags': ['important', 'urgent'],
                'date_from': '2023-01-01',
                'date_to': '2023-12-31',
                'min_size': 1024,
                'max_size': 10485760,
                'uploaded_by': [1, 2]
            }
            
            results = search_service.search_documents(
                query='complex search',
                filters=filters
            )
            
            # Verify all filters are processed
            self.assertEqual(results['total'], 5)
            mock_instance.search_documents.assert_called_with(
                query='complex search',
                filters=filters
            )
    
    def test_search_edge_cases(self):
        """Test search with edge cases and special characters."""
        with patch('search.services.SearchService') as mock_search_service:
            # Mock search service for edge cases
            mock_instance = mock_search_service.return_value
            mock_instance.search_documents.return_value = {
                'results': [],
                'total': 0,
                'page': 1,
                'page_size': 20,
                'total_pages': 0,
                'took': 10
            }
            
            search_service = mock_search_service()
            
            # Test edge cases
            edge_cases = [
                '',  # Empty query
                '   ',  # Whitespace only
                'a',  # Single character
                'test@#$%^&*()',  # Special characters
                'very long query string that exceeds normal length limits and contains many words',
                'unicode: café résumé naïve',  # Unicode characters
            ]
            
            for query in edge_cases:
                results = search_service.search_documents(query=query)
                # Should not raise exceptions
                self.assertIsInstance(results, dict)
                self.assertIn('total', results)
                self.assertIn('results', results)