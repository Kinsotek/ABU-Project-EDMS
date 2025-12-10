"""
Management command to test search functionality.
"""

from django.core.management.base import BaseCommand
from search.services import search_service


class Command(BaseCommand):
    help = 'Test search functionality'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--query',
            type=str,
            default='test',
            help='Search query to test'
        )
    
    def handle(self, *args, **options):
        query = options['query']
        
        self.stdout.write(f"Testing Django ORM search with query: '{query}'")
        
        # Test basic search
        results = search_service.search_documents(
            query=query,
            page_size=5
        )
        
        self.stdout.write(f"Found {results['total']} documents")
        
        for i, doc in enumerate(results['results'][:3], 1):
            self.stdout.write(f"{i}. {doc['title']} ({doc['file_type']})")
        
        if 'aggregations' in results and results['aggregations']:
            self.stdout.write("\nFacets:")
            for facet_name, facet_data in results['aggregations'].items():
                if facet_data:
                    self.stdout.write(f"  {facet_name}: {len(facet_data)} options")
        
        # Test suggestions
        self.stdout.write(f"\nTesting suggestions for '{query}':")
        suggestions = search_service.suggest_documents(query, 3)
        for i, suggestion in enumerate(suggestions, 1):
            self.stdout.write(f"{i}. {suggestion['text']}")
        
        # Test categories
        self.stdout.write(f"\nTesting category search for '{query}':")
        categories = search_service.search_categories(query, 3)
        for i, category in enumerate(categories, 1):
            self.stdout.write(f"{i}. {category['name']} ({category['document_count']} docs)")
        
        if 'error' in results:
            self.stdout.write(
                self.style.ERROR(f"Error: {results['error']}")
            )
        else:
            self.stdout.write(
                self.style.SUCCESS("Search completed successfully")
            )