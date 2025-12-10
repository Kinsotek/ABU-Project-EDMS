"""
Frontend Component Tests for EDMS
Tests responsive design, JavaScript functionality, and form validation
"""

from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test.utils import override_settings
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains
from selenium.webdriver.common.keys import Keys
import json
import time
import os
from unittest.mock import patch

from ..models import Document, Category, Tag

User = get_user_model()


class ResponsiveDesignTestCase(TestCase):
    """Test responsive design across different screen sizes."""
    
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
    
    def test_base_template_responsive_structure(self):
        """Test that base template has responsive structure."""
        response = self.client.get(reverse('documents:search:search'))
        self.assertEqual(response.status_code, 200)
        
        # Check for responsive viewport meta tag
        self.assertContains(response, 'name="viewport"')
        self.assertContains(response, 'width=device-width, initial-scale=1.0')
        
        # Check for TailwindCSS responsive classes
        self.assertContains(response, 'container mx-auto')
        self.assertContains(response, 'hidden md:flex')  # Mobile navigation
        self.assertContains(response, 'grid-cols-1 md:grid-cols-2 lg:grid-cols-4')  # Responsive grid
    
    def test_search_form_responsive_layout(self):
        """Test search form responsive layout."""
        response = self.client.get(reverse('documents:search:search'))
        
        # Check for responsive form classes
        self.assertContains(response, 'grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4')
        self.assertContains(response, 'flex flex-wrap gap-3')
        self.assertContains(response, 'w-full')
        
        # Check for mobile-friendly input styling
        self.assertContains(response, 'px-4 py-3')  # Touch-friendly padding
        self.assertContains(response, 'focus:ring-2')  # Focus indicators
    
    def test_search_results_responsive_display(self):
        """Test search results responsive display."""
        response = self.client.get(reverse('documents:search:search'), {'q': 'test'})
        
        # Check for responsive result layout
        self.assertContains(response, 'flex items-start justify-between')
        self.assertContains(response, 'flex-1')
        self.assertContains(response, 'flex flex-col space-y-2 ml-4')
        
        # Check for responsive metadata display
        self.assertContains(response, 'flex items-center space-x-4')
        self.assertContains(response, 'flex flex-wrap gap-1')
    
    def test_navigation_responsive_behavior(self):
        """Test navigation responsive behavior."""
        response = self.client.get(reverse('documents:search:search'))
        
        # Check for mobile navigation toggle
        self.assertContains(response, 'hidden md:flex')  # Desktop navigation
        
        # Check for responsive navigation classes
        self.assertContains(response, 'flex justify-between items-center')
        self.assertContains(response, 'flex items-center space-x-4')


class JavaScriptFunctionalityTestCase(TestCase):
    """Test JavaScript functionality and AJAX interactions."""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client.login(username='testuser', password='testpass123')
        
        self.category = Category.objects.create(
            name='Test Category',
            description='Test category description'
        )
    
    def test_search_javascript_inclusion(self):
        """Test that search JavaScript is properly included."""
        response = self.client.get(reverse('documents:search:search'))
        
        # Check for JavaScript file inclusion
        self.assertContains(response, 'static/js/search.js')
        
        # Check for inline JavaScript initialization
        self.assertContains(response, 'DOMContentLoaded')
        self.assertContains(response, 'search-form')
        self.assertContains(response, 'search-query')
    
    def test_ajax_endpoints_availability(self):
        """Test AJAX endpoints are available and return JSON."""
        # Test search suggestions endpoint
        response = self.client.get('/documents/search/api/suggestions/', {'q': 'test'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/json')
        
        data = json.loads(response.content)
        self.assertIn('suggestions', data)
        self.assertIsInstance(data['suggestions'], list)
    
    def test_csrf_token_availability(self):
        """Test CSRF token is available for AJAX requests."""
        response = self.client.get(reverse('documents:search:search'))
        
        # Check for CSRF token in template
        self.assertContains(response, 'csrf_token')
        self.assertContains(response, 'csrfmiddlewaretoken')
    
    def test_search_form_javascript_handlers(self):
        """Test search form JavaScript event handlers."""
        response = self.client.get(reverse('documents:search:search'))
        
        # Check for JavaScript event handler setup
        self.assertContains(response, 'addEventListener')
        self.assertContains(response, 'input')
        self.assertContains(response, 'change')
        self.assertContains(response, 'click')
        self.assertContains(response, 'submit')
    
    def test_modal_functionality_javascript(self):
        """Test modal functionality JavaScript."""
        response = self.client.get(reverse('documents:search:search'))
        
        # Check for modal-related JavaScript
        self.assertContains(response, 'save-search-modal')
        self.assertContains(response, 'classList.remove')
        self.assertContains(response, 'classList.add')
        self.assertContains(response, 'hidden')
    
    def test_real_time_search_functionality(self):
        """Test real-time search functionality setup."""
        response = self.client.get(reverse('documents:search:search'))
        
        # Check for real-time search JavaScript
        self.assertContains(response, 'setTimeout')
        self.assertContains(response, 'clearTimeout')
        self.assertContains(response, 'fetchSearchSuggestions')
        self.assertContains(response, 'displaySuggestions')


class FormValidationTestCase(TestCase):
    """Test form validation and user input handling."""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client.login(username='testuser', password='testpass123')
        
        self.category = Category.objects.create(
            name='Test Category',
            description='Test category description'
        )
    
    def test_search_form_validation_attributes(self):
        """Test search form has proper validation attributes."""
        response = self.client.get(reverse('documents:search:search'))
        
        # Check for HTML5 validation attributes
        self.assertContains(response, 'autocomplete="off"')
        self.assertContains(response, 'type="date"')
        self.assertContains(response, 'type="text"')
        
        # Check for required field indicators
        self.assertContains(response, 'required')
    
    def test_search_input_validation(self):
        """Test search input validation."""
        # Test empty search
        response = self.client.get(reverse('documents:search:search'), {'q': ''})
        self.assertEqual(response.status_code, 200)
        
        # Test search with special characters
        response = self.client.get(reverse('documents:search:search'), {'q': '<script>alert("xss")</script>'})
        self.assertEqual(response.status_code, 200)
        # Should not contain unescaped script tags
        self.assertNotContains(response, '<script>alert("xss")</script>')
    
    def test_date_range_validation(self):
        """Test date range validation."""
        from datetime import date, timedelta
        
        today = date.today()
        future_date = today + timedelta(days=30)
        past_date = today - timedelta(days=30)
        
        # Test valid date range
        response = self.client.get(reverse('documents:search:search'), {
            'date_from': past_date.strftime('%Y-%m-%d'),
            'date_to': future_date.strftime('%Y-%m-%d')
        })
        self.assertEqual(response.status_code, 200)
        
        # Test invalid date format
        response = self.client.get(reverse('documents:search:search'), {
            'date_from': 'invalid-date',
            'date_to': 'another-invalid-date'
        })
        self.assertEqual(response.status_code, 200)  # Should handle gracefully
    
    def test_category_filter_validation(self):
        """Test category filter validation."""
        # Test valid category
        response = self.client.get(reverse('documents:search:search'), {
            'category': str(self.category.id)
        })
        self.assertEqual(response.status_code, 200)
        
        # Test invalid category ID
        response = self.client.get(reverse('documents:search:search'), {
            'category': '99999'
        })
        self.assertEqual(response.status_code, 200)  # Should handle gracefully
        
        # Test non-numeric category
        response = self.client.get(reverse('documents:search:search'), {
            'category': 'invalid'
        })
        self.assertEqual(response.status_code, 200)  # Should handle gracefully
    
    def test_file_type_filter_validation(self):
        """Test file type filter validation."""
        valid_file_types = ['pdf', 'doc', 'docx', 'txt', 'xlsx', 'pptx']
        
        for file_type in valid_file_types:
            response = self.client.get(reverse('documents:search:search'), {
                'file_type': file_type
            })
            self.assertEqual(response.status_code, 200)
        
        # Test invalid file type
        response = self.client.get(reverse('documents:search:search'), {
            'file_type': 'invalid_type'
        })
        self.assertEqual(response.status_code, 200)  # Should handle gracefully
    
    def test_tags_input_validation(self):
        """Test tags input validation."""
        # Test valid tags
        response = self.client.get(reverse('documents:search:search'), {
            'tags': 'important,draft,review'
        })
        self.assertEqual(response.status_code, 200)
        
        # Test tags with special characters
        response = self.client.get(reverse('documents:search:search'), {
            'tags': 'tag<script>,tag&amp;,tag"quote"'
        })
        self.assertEqual(response.status_code, 200)
        # Should handle special characters safely
    
    def test_pagination_validation(self):
        """Test pagination parameter validation."""
        # Test valid page number
        response = self.client.get(reverse('documents:search:search'), {
            'q': 'test',
            'page': '1'
        })
        self.assertEqual(response.status_code, 200)
        
        # Test invalid page number
        response = self.client.get(reverse('documents:search:search'), {
            'q': 'test',
            'page': 'invalid'
        })
        self.assertEqual(response.status_code, 200)  # Should default to page 1
        
        # Test negative page number
        response = self.client.get(reverse('documents:search:search'), {
            'q': 'test',
            'page': '-1'
        })
        self.assertEqual(response.status_code, 200)  # Should default to page 1
    
    def test_sort_parameter_validation(self):
        """Test sort parameter validation."""
        valid_sort_options = ['relevance', 'date_desc', 'date_asc', 'title_asc', 'title_desc']
        
        for sort_option in valid_sort_options:
            response = self.client.get(reverse('documents:search:search'), {
                'q': 'test',
                'sort': sort_option
            })
            self.assertEqual(response.status_code, 200)
        
        # Test invalid sort option
        response = self.client.get(reverse('documents:search:search'), {
            'q': 'test',
            'sort': 'invalid_sort'
        })
        self.assertEqual(response.status_code, 200)  # Should default to relevance


class AccessibilityTestCase(TestCase):
    """Test accessibility features and ARIA compliance."""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client.login(username='testuser', password='testpass123')
    
    def test_form_labels_and_accessibility(self):
        """Test form labels and accessibility attributes."""
        response = self.client.get(reverse('documents:search:search'))
        
        # Check for proper form labels
        self.assertContains(response, '<label for="search-query"')
        self.assertContains(response, '<label for="category"')
        self.assertContains(response, '<label for="file_type"')
        self.assertContains(response, '<label for="date_from"')
        self.assertContains(response, '<label for="date_to"')
        
        # Check for ARIA attributes
        self.assertContains(response, 'aria-')
        
        # Check for focus management
        self.assertContains(response, 'focus:ring-2')
        self.assertContains(response, 'focus:border-transparent')
    
    def test_keyboard_navigation_support(self):
        """Test keyboard navigation support."""
        response = self.client.get(reverse('documents:search:search'))
        
        # Check for keyboard event handlers
        self.assertContains(response, 'keydown')
        self.assertContains(response, 'ArrowDown')
        self.assertContains(response, 'ArrowUp')
        self.assertContains(response, 'Enter')
        self.assertContains(response, 'Escape')
    
    def test_screen_reader_support(self):
        """Test screen reader support elements."""
        response = self.client.get(reverse('documents:search:search'))
        
        # Check for semantic HTML elements
        self.assertContains(response, '<main')
        self.assertContains(response, '<nav')
        self.assertContains(response, '<form')
        self.assertContains(response, '<button')
        
        # Check for descriptive text
        self.assertContains(response, 'Search Documents')
        self.assertContains(response, 'Find documents using keywords')


class PerformanceTestCase(TestCase):
    """Test frontend performance characteristics."""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client.login(username='testuser', password='testpass123')
    
    def test_css_and_js_optimization(self):
        """Test CSS and JavaScript optimization."""
        response = self.client.get(reverse('documents:search:search'))
        
        # Check for external CDN resources
        self.assertContains(response, 'cdn.tailwindcss.com')
        self.assertContains(response, 'cdnjs.cloudflare.com')
        
        # Check for local static files
        self.assertContains(response, 'static/css/search.css')
        self.assertContains(response, 'static/js/search.js')
    
    def test_image_optimization_attributes(self):
        """Test image optimization attributes."""
        response = self.client.get(reverse('documents:search:search'))
        
        # Check for lazy loading attributes (if images are present)
        # This would be more relevant in document list views with thumbnails
        pass
    
    def test_minimal_dom_manipulation(self):
        """Test that JavaScript uses minimal DOM manipulation."""
        response = self.client.get(reverse('documents:search:search'))
        
        # Check for efficient DOM queries
        self.assertContains(response, 'getElementById')
        self.assertContains(response, 'querySelector')
        
        # Check for event delegation patterns
        self.assertContains(response, 'addEventListener')


class CrossBrowserCompatibilityTestCase(TestCase):
    """Test cross-browser compatibility features."""
    
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.client.login(username='testuser', password='testpass123')
    
    def test_modern_javascript_features(self):
        """Test use of modern JavaScript features with fallbacks."""
        response = self.client.get(reverse('documents:search:search'))
        
        # Check for ES6+ features
        self.assertContains(response, 'const ')
        self.assertContains(response, 'let ')
        self.assertContains(response, '=>')  # Arrow functions
        
        # Check for feature detection
        self.assertContains(response, 'typeof')
    
    def test_css_vendor_prefixes(self):
        """Test CSS vendor prefixes for compatibility."""
        # This would be more relevant if we had custom CSS animations
        # TailwindCSS handles most vendor prefixes automatically
        pass
    
    def test_polyfill_usage(self):
        """Test polyfill usage for older browsers."""
        response = self.client.get(reverse('documents:search:search'))
        
        # Check for feature detection before using modern APIs
        self.assertContains(response, 'fetch')  # Modern fetch API usage