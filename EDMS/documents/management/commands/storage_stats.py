"""
Management command to display document storage statistics.
"""

from django.core.management.base import BaseCommand
from documents.storage import get_document_storage_stats


class Command(BaseCommand):
    help = 'Display document storage statistics'
    
    def handle(self, *args, **options):
        stats = get_document_storage_stats()
        
        self.stdout.write(self.style.SUCCESS('Document Storage Statistics'))
        self.stdout.write('=' * 50)
        
        # Basic statistics
        self.stdout.write(f'Total Documents: {stats["total_documents"]:,}')
        self.stdout.write(f'Active Documents: {stats["active_documents"]:,}')
        self.stdout.write(f'Total Versions: {stats["total_versions"]:,}')
        self.stdout.write(f'Total Storage Used: {self._format_size(stats["total_storage_used"])}')
        
        # Storage by file type
        if stats['storage_by_type']:
            self.stdout.write('\nStorage by File Type:')
            self.stdout.write('-' * 30)
            
            for file_type, type_stats in sorted(stats['storage_by_type'].items()):
                count = type_stats['count']
                size = type_stats['size']
                avg_size = size / count if count > 0 else 0
                
                self.stdout.write(
                    f'{file_type.upper():>6}: {count:>6,} files, '
                    f'{self._format_size(size):>10} '
                    f'(avg: {self._format_size(avg_size)})'
                )
        
        # Largest documents
        if stats['largest_documents']:
            self.stdout.write('\nLargest Documents:')
            self.stdout.write('-' * 30)
            
            for i, doc in enumerate(stats['largest_documents'], 1):
                self.stdout.write(
                    f'{i:>2}. {doc["title"][:40]:40} '
                    f'{self._format_size(doc["file_size"]):>10} '
                    f'({doc["file_type"]})'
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