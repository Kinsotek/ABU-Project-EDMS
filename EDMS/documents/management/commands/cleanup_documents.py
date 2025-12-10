"""
Management command to clean up documents without files.
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from documents.models import Document


class Command(BaseCommand):
    help = 'Clean up documents without associated files'

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be deleted without actually deleting',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Actually delete documents without confirmation',
        )

    def handle(self, *args, **options):
        # Find documents without files
        docs_without_files = Document.objects.filter(
            is_active=True,
            file__in=['', None]
        )
        
        count = docs_without_files.count()
        
        if count == 0:
            self.stdout.write(
                self.style.SUCCESS('No documents without files found.')
            )
            return
        
        self.stdout.write(f'Found {count} documents without files:')
        
        for doc in docs_without_files:
            self.stdout.write(f'  - ID {doc.id}: {doc.title} (created: {doc.created_at})')
        
        if options['dry_run']:
            self.stdout.write(
                self.style.WARNING('DRY RUN: No documents were deleted.')
            )
            return
        
        if not options['force']:
            confirm = input('\nDo you want to soft-delete these documents? (y/N): ')
            if confirm.lower() != 'y':
                self.stdout.write('Operation cancelled.')
                return
        
        # Soft delete documents without files
        with transaction.atomic():
            updated = docs_without_files.update(
                is_active=False,
                deleted_at=timezone.now()
            )
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully soft-deleted {updated} documents without files.')
        )