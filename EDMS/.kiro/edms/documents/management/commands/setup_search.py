from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from documents.utils.search import ElasticsearchService
from documents.models import Document, SearchSuggestion
import logging

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = 'Set up search functionality including Elasticsearch index and search suggestions'

    def add_arguments(self, parser):
        parser.add_argument(
            '--reindex',
            action='store_true',
            help='Reindex all existing documents',
        )
        parser.add_argument(
            '--create-suggestions',
            action='store_true',
            help='Create default search suggestions',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Force recreation of index (deletes existing)',
        )

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('Setting up search functionality...'))
        
        # Initialize Elasticsearch service
        es_service = ElasticsearchService()
        
        if not es_service.is_available():
            self.stdout.write(
                self.style.WARNING(
                    'Elasticsearch is not available. Search will fall back to database queries.'
                )
            )
        else:
            self.stdout.write(self.style.SUCCESS('Elasticsearch connection established'))
            
            # Create or recreate index
            if options['force']:
                self.stdout.write('Recreating Elasticsearch index...')
                if es_service.es.indices.exists(index=es_service.index_name):
                    es_service.es.indices.delete(index=es_service.index_name)
                    self.stdout.write('Deleted existing index')
            
            # Create index
            if es_service.create_index():
                self.stdout.write(self.style.SUCCESS('Elasticsearch index created successfully'))
            else:
                self.stdout.write(self.style.ERROR('Failed to create Elasticsearch index'))
            
            # Reindex documents if requested
            if options['reindex']:
                self.stdout.write('Reindexing all documents...')
                document_count = Document.objects.filter(is_active=True).count()
                self.stdout.write(f'Found {document_count} documents to index')
                
                if es_service.reindex_all_documents():
                    self.stdout.write(
                        self.style.SUCCESS(f'Successfully reindexed {document_count} documents')
                    )
                else:
                    self.stdout.write(self.style.ERROR('Failed to reindex documents'))
        
        # Create default search suggestions
        if options['create_suggestions']:
            self.stdout.write('Creating default search suggestions...')
            self._create_default_suggestions()
        
        self.stdout.write(self.style.SUCCESS('Search setup completed successfully'))

    def _create_default_suggestions(self):
        """Create default search suggestions for common terms."""
        default_suggestions = [
            # Common document types
            ('PDF', 'query', 10),
            ('Word', 'query', 10),
            ('Excel', 'query', 10),
            ('PowerPoint', 'query', 10),
            ('Document', 'query', 9),
            ('Report', 'query', 9),
            ('Presentation', 'query', 8),
            ('Spreadsheet', 'query', 8),
            ('Contract', 'query', 8),
            ('Invoice', 'query', 8),
            ('Manual', 'query', 7),
            ('Policy', 'query', 7),
            ('Procedure', 'query', 7),
            ('Guidelines', 'query', 6),
            ('Template', 'query', 6),
            ('Form', 'query', 6),
            
            # Common search terms
            ('Meeting notes', 'query', 5),
            ('Project plan', 'query', 5),
            ('Budget', 'query', 5),
            ('Schedule', 'query', 5),
            ('Training', 'query', 4),
            ('Research', 'query', 4),
            ('Analysis', 'query', 4),
            ('Summary', 'query', 4),
            ('Review', 'query', 3),
            ('Draft', 'query', 3),
            ('Final', 'query', 3),
            ('Approved', 'query', 3),
            
            # File type suggestions
            ('pdf', 'custom', 15),
            ('docx', 'custom', 15),
            ('xlsx', 'custom', 15),
            ('pptx', 'custom', 15),
            ('txt', 'custom', 10),
            ('doc', 'custom', 10),
            ('xls', 'custom', 10),
            ('ppt', 'custom', 10),
        ]
        
        created_count = 0
        updated_count = 0
        
        with transaction.atomic():
            for suggestion_text, category, priority in default_suggestions:
                suggestion, created = SearchSuggestion.objects.get_or_create(
                    suggestion=suggestion_text,
                    defaults={
                        'category': category,
                        'priority': priority,
                        'is_active': True
                    }
                )
                
                if created:
                    created_count += 1
                else:
                    # Update priority if different
                    if suggestion.priority != priority:
                        suggestion.priority = priority
                        suggestion.save(update_fields=['priority'])
                        updated_count += 1
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Created {created_count} new suggestions, updated {updated_count} existing'
            )
        )
        
        # Create suggestions from existing document data
        self._create_suggestions_from_data()
    
    def _create_suggestions_from_data(self):
        """Create suggestions based on existing document data."""
        from documents.models import Category, Tag
        from django.contrib.auth import get_user_model
        
        User = get_user_model()
        created_count = 0
        
        # Create category suggestions
        categories = Category.objects.all()
        for category in categories:
            suggestion, created = SearchSuggestion.objects.get_or_create(
                suggestion=category.name,
                defaults={
                    'category': 'category',
                    'priority': 5,
                    'is_active': True
                }
            )
            if created:
                created_count += 1
        
        # Create tag suggestions
        tags = Tag.objects.all()
        for tag in tags:
            suggestion, created = SearchSuggestion.objects.get_or_create(
                suggestion=tag.name,
                defaults={
                    'category': 'tag',
                    'priority': 3,
                    'is_active': True
                }
            )
            if created:
                created_count += 1
        
        # Create author suggestions
        authors = User.objects.filter(documents__isnull=False).distinct()
        for author in authors:
            full_name = author.get_full_name()
            if full_name:
                suggestion, created = SearchSuggestion.objects.get_or_create(
                    suggestion=full_name,
                    defaults={
                        'category': 'author',
                        'priority': 2,
                        'is_active': True
                    }
                )
                if created:
                    created_count += 1
        
        if created_count > 0:
            self.stdout.write(
                self.style.SUCCESS(f'Created {created_count} suggestions from existing data')
            )