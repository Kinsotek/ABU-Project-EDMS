"""
Management command to set up search functionality.
"""

from django.core.management.base import BaseCommand
from django.core.management import call_command


class Command(BaseCommand):
    help = 'Set up search functionality (create cache table, etc.)'
    
    def handle(self, *args, **options):
        self.stdout.write("Setting up search functionality...")
        
        # Create cache table for Django cache
        try:
            call_command('createcachetable')
            self.stdout.write(
                self.style.SUCCESS("✓ Created database cache table")
            )
        except Exception as e:
            self.stdout.write(
                self.style.WARNING(f"Cache table might already exist: {e}")
            )
        
        # Test search functionality
        try:
            from search.services import search_service
            
            # Test basic search
            results = search_service.search_documents(query="", page_size=1)
            self.stdout.write(
                self.style.SUCCESS(f"✓ Search service working - found {results['total']} documents")
            )
            
            # Test suggestions
            suggestions = search_service.suggest_documents("test", 1)
            self.stdout.write(
                self.style.SUCCESS(f"✓ Suggestion service working - found {len(suggestions)} suggestions")
            )
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"✗ Search service error: {e}")
            )
        
        self.stdout.write(
            self.style.SUCCESS("Search setup completed!")
        )