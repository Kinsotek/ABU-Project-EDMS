"""
Management command to clean up orphaned and deleted document files.
"""

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone
from documents.storage import FileCleanupManager


class Command(BaseCommand):
    help = 'Clean up orphaned and deleted document files'
    
    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Show what would be deleted without actually deleting files',
        )
        parser.add_argument(
            '--orphaned-only',
            action='store_true',
            help='Only clean up orphaned files, not deleted documents',
        )
        parser.add_argument(
            '--deleted-only',
            action='store_true',
            help='Only clean up deleted documents, not orphaned files',
        )
        parser.add_argument(
            '--days-old',
            type=int,
            default=30,
            help='Number of days a document must be deleted before cleanup (default: 30)',
        )
    
    def handle(self, *args, **options):
        cleanup_manager = FileCleanupManager()
        
        dry_run = options['dry_run']
        orphaned_only = options['orphaned_only']
        deleted_only = options['deleted_only']
        days_old = options['days_old']
        
        if dry_run:
            self.stdout.write(
                self.style.WARNING('DRY RUN MODE: No files will actually be deleted')
            )
        
        total_size_freed = 0
        total_files_removed = 0
        
        # Clean up orphaned files
        if not deleted_only:
            self.stdout.write('Scanning for orphaned files...')
            orphaned_results = cleanup_manager.cleanup_orphaned_files(dry_run=dry_run)
            
            orphaned_count = len(orphaned_results['orphaned_files'])
            orphaned_thumbnails = len(orphaned_results['orphaned_thumbnails'])
            orphaned_size = orphaned_results['total_size_freed']
            
            if orphaned_count > 0 or orphaned_thumbnails > 0:
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Found {orphaned_count} orphaned files and {orphaned_thumbnails} orphaned thumbnails '
                        f'({self._format_size(orphaned_size)})'
                    )
                )
                
                if not dry_run:
                    self.stdout.write(
                        self.style.SUCCESS(f'Removed {orphaned_count + orphaned_thumbnails} orphaned files')
                    )
                
                total_size_freed += orphaned_size
                total_files_removed += orphaned_count + orphaned_thumbnails
            else:
                self.stdout.write('No orphaned files found')
            
            # Report errors
            if orphaned_results['errors']:
                self.stdout.write(
                    self.style.ERROR(f'Errors during orphaned file cleanup:')
                )
                for error in orphaned_results['errors']:
                    self.stdout.write(self.style.ERROR(f'  - {error}'))
        
        # Clean up deleted documents
        if not orphaned_only:
            self.stdout.write(f'Scanning for deleted documents older than {days_old} days...')
            deleted_results = cleanup_manager.cleanup_deleted_documents(
                days_old=days_old,
                dry_run=dry_run
            )
            
            deleted_count = len(deleted_results['deleted_documents'])
            deleted_size = deleted_results['total_size_freed']
            
            if deleted_count > 0:
                self.stdout.write(
                    self.style.SUCCESS(
                        f'Found {deleted_count} deleted documents ({self._format_size(deleted_size)})'
                    )
                )
                
                if not dry_run:
                    self.stdout.write(
                        self.style.SUCCESS(f'Permanently removed {deleted_count} deleted documents')
                    )
                
                # Show details of deleted documents
                for doc_info in deleted_results['deleted_documents'][:10]:  # Show first 10
                    self.stdout.write(
                        f'  - Document {doc_info["document_id"]}: {doc_info["title"]} '
                        f'({self._format_size(doc_info["size_freed"])})'
                    )
                
                if deleted_count > 10:
                    self.stdout.write(f'  ... and {deleted_count - 10} more documents')
                
                total_size_freed += deleted_size
                total_files_removed += deleted_count
            else:
                self.stdout.write('No deleted documents found for cleanup')
            
            # Report errors
            if deleted_results['errors']:
                self.stdout.write(
                    self.style.ERROR(f'Errors during deleted document cleanup:')
                )
                for error in deleted_results['errors']:
                    self.stdout.write(self.style.ERROR(f'  - {error}'))
        
        # Summary
        if total_files_removed > 0:
            action = 'Would free' if dry_run else 'Freed'
            self.stdout.write(
                self.style.SUCCESS(
                    f'\nSummary: {action} {self._format_size(total_size_freed)} '
                    f'by removing {total_files_removed} files/documents'
                )
            )
        else:
            self.stdout.write(self.style.SUCCESS('\nNo cleanup needed'))
        
        if dry_run and total_files_removed > 0:
            self.stdout.write(
                self.style.WARNING(
                    'Run without --dry-run to actually perform the cleanup'
                )
            )
    
    def _format_size(self, size_bytes):
        """Format file size in human readable format."""
        if size_bytes == 0:
            return "0 B"
        
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.1f} {unit}"
            size_bytes /= 1024.0
        
        return f"{size_bytes:.1f} PB"