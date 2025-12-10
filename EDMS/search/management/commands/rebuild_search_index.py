"""
Management command to rebuild Elasticsearch search indices.
"""

from django.core.management.base import BaseCommand, CommandError
from django.conf import settings
from django_elasticsearch_dsl.management.commands.search_index import Command as BaseSearchIndexCommand
from django_elasticsearch_dsl.registries import registry


class Command(BaseCommand):
    """
    Management command to rebuild search indices.
    """
    
    help = 'Rebuild Elasticsearch search indices for EDMS'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--delete',
            action='store_true',
            help='Delete existing indices before rebuilding',
        )
        parser.add_argument(
            '--parallel',
            action='store_true',
            help='Run indexing in parallel',
        )
        parser.add_argument(
            '--batch-size',
            type=int,
            default=1000,
            help='Batch size for indexing (default: 1000)',
        )
        parser.add_argument(
            '--models',
            nargs='+',
            help='Specific models to index (e.g., Document Category)',
        )
    
    def handle(self, *args, **options):
        """Handle the command execution."""
        
        self.stdout.write(
            self.style.SUCCESS('Starting Elasticsearch index rebuild...')
        )
        
        try:
            # Get all registered documents
            documents = registry.get_documents()
            
            if options['models']:
                # Filter documents by specified models
                model_names = [name.lower() for name in options['models']]
                documents = [
                    doc for doc in documents
                    if doc.Django.model.__name__.lower() in model_names
                ]
            
            if not documents:
                self.stdout.write(
                    self.style.WARNING('No documents found to index.')
                )
                return
            
            # Delete indices if requested
            if options['delete']:
                self.stdout.write('Deleting existing indices...')
                for document in documents:
                    try:
                        document._index.delete(ignore=[400, 404])
                        self.stdout.write(
                            f'  Deleted index: {document._index._name}'
                        )
                    except Exception as e:
                        self.stdout.write(
                            self.style.WARNING(
                                f'  Could not delete index {document._index._name}: {e}'
                            )
                        )
            
            # Create indices
            self.stdout.write('Creating indices...')
            for document in documents:
                try:
                    document._index.create()
                    self.stdout.write(
                        f'  Created index: {document._index._name}'
                    )
                except Exception as e:
                    self.stdout.write(
                        self.style.WARNING(
                            f'  Index {document._index._name} already exists or error: {e}'
                        )
                    )
            
            # Populate indices
            self.stdout.write('Populating indices...')
            for document in documents:
                model_name = document.Django.model.__name__
                self.stdout.write(f'  Indexing {model_name}...')
                
                try:
                    # Get queryset
                    queryset = document().get_queryset()
                    total_count = queryset.count()
                    
                    if total_count == 0:
                        self.stdout.write(
                            f'    No {model_name} objects to index.'
                        )
                        continue
                    
                    # Index in batches
                    batch_size = options['batch_size']
                    indexed_count = 0
                    
                    for start in range(0, total_count, batch_size):
                        end = min(start + batch_size, total_count)
                        batch = queryset[start:end]
                        
                        # Index batch
                        for obj in batch:
                            try:
                                document().update(obj)
                                indexed_count += 1
                            except Exception as e:
                                self.stdout.write(
                                    self.style.WARNING(
                                        f'    Error indexing {model_name} {obj.id}: {e}'
                                    )
                                )
                        
                        # Progress update
                        self.stdout.write(
                            f'    Indexed {indexed_count}/{total_count} {model_name} objects'
                        )
                    
                    self.stdout.write(
                        self.style.SUCCESS(
                            f'  Completed indexing {indexed_count} {model_name} objects'
                        )
                    )
                    
                except Exception as e:
                    self.stdout.write(
                        self.style.ERROR(
                            f'  Error indexing {model_name}: {e}'
                        )
                    )
            
            self.stdout.write(
                self.style.SUCCESS('Index rebuild completed successfully!')
            )
            
        except Exception as e:
            raise CommandError(f'Index rebuild failed: {e}')