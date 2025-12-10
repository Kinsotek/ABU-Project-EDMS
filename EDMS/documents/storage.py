"""
Custom file storage backend with organized directory structure and versioning.
"""

import os
import shutil
import logging
from datetime import datetime
from django.core.files.storage import FileSystemStorage
from django.core.files.base import ContentFile
from django.conf import settings
from django.utils import timezone
from django.utils.deconstruct import deconstructible

logger = logging.getLogger('edms.documents')


@deconstructible
class DocumentFileStorage(FileSystemStorage):
    """
    Custom file storage for documents with organized directory structure.
    Organizes files by year/month/user and handles versioning.
    """
    
    def __init__(self, location=None, base_url=None):
        if location is None:
            location = os.path.join(settings.MEDIA_ROOT, 'documents')
        if base_url is None:
            base_url = settings.MEDIA_URL + 'documents/'
        super().__init__(location, base_url)
    
    def get_available_name(self, name, max_length=None):
        """
        Generate unique filename to avoid conflicts.
        """
        # Get the directory and filename
        dir_name, file_name = os.path.split(name)
        file_root, file_ext = os.path.splitext(file_name)
        
        # If file doesn't exist, return as is
        if not self.exists(name):
            return name
        
        # Generate unique name with timestamp
        timestamp = timezone.now().strftime('%Y%m%d_%H%M%S')
        new_name = f"{file_root}_{timestamp}{file_ext}"
        
        if dir_name:
            new_name = os.path.join(dir_name, new_name)
        
        # Ensure the new name doesn't exist
        counter = 1
        while self.exists(new_name):
            if dir_name:
                new_name = os.path.join(dir_name, f"{file_root}_{timestamp}_{counter}{file_ext}")
            else:
                new_name = f"{file_root}_{timestamp}_{counter}{file_ext}"
            counter += 1
        
        return new_name
    
    def save(self, name, content, max_length=None):
        """
        Save file with proper directory structure creation.
        """
        # Ensure directory exists
        full_path = self.path(name)
        directory = os.path.dirname(full_path)
        
        if not os.path.exists(directory):
            os.makedirs(directory, mode=0o755, exist_ok=True)
            logger.info(f"Created directory: {directory}")
        
        return super().save(name, content, max_length)


@deconstructible
class ThumbnailStorage(FileSystemStorage):
    """
    Storage for document thumbnails.
    """
    
    def __init__(self, location=None, base_url=None):
        if location is None:
            location = os.path.join(settings.MEDIA_ROOT, 'thumbnails')
        if base_url is None:
            base_url = settings.MEDIA_URL + 'thumbnails/'
        super().__init__(location, base_url)


class DocumentVersionManager:
    """
    Manages document versioning and file organization.
    """
    
    def __init__(self, document):
        self.document = document
        self.storage = DocumentFileStorage()
    
    def create_new_version(self, new_file, uploaded_by, change_notes=''):
        """
        Create a new version of the document.
        
        Args:
            new_file: New file to upload
            uploaded_by: User uploading the new version
            change_notes: Notes about the changes
            
        Returns:
            DocumentVersion: The created version object
        """
        from .models import DocumentVersion
        from .utils import calculate_file_checksum
        
        # Calculate new version number
        latest_version = self.document.versions.order_by('-version_number').first()
        new_version_number = (latest_version.version_number + 1) if latest_version else 2
        
        # Calculate checksum for new file
        checksum = calculate_file_checksum(new_file)
        
        # Create backup of current version if this is an update
        if self.document.version >= 1:
            self._backup_current_version()
        
        # Create new version record
        version = DocumentVersion.objects.create(
            document=self.document,
            version_number=new_version_number,
            file=new_file,
            file_size=new_file.size,
            checksum=checksum,
            uploaded_by=uploaded_by,
            change_notes=change_notes,
        )
        
        # Update document with new version
        self.document.version = new_version_number
        self.document.file = new_file
        self.document.file_size = new_file.size
        self.document.checksum = checksum
        self.document.save()
        
        logger.info(f"Created version {new_version_number} for document {self.document.id}")
        return version
    
    def _backup_current_version(self):
        """
        Backup current document version before updating.
        """
        if not self.document.file:
            return
        
        try:
            # Create version record for current file if it doesn't exist
            existing_version = self.document.versions.filter(
                version_number=self.document.version
            ).first()
            
            if not existing_version:
                # Copy current file to version storage
                current_file_path = self.document.file.path
                if os.path.exists(current_file_path):
                    version_file_name = f"v{self.document.version}_{os.path.basename(current_file_path)}"
                    version_file_path = os.path.join(
                        os.path.dirname(current_file_path),
                        'versions',
                        version_file_name
                    )
                    
                    # Ensure version directory exists
                    os.makedirs(os.path.dirname(version_file_path), exist_ok=True)
                    
                    # Copy file
                    shutil.copy2(current_file_path, version_file_path)
                    
                    # Create version record
                    from .models import DocumentVersion
                    DocumentVersion.objects.create(
                        document=self.document,
                        version_number=self.document.version,
                        file=os.path.relpath(version_file_path, settings.MEDIA_ROOT),
                        file_size=self.document.file_size,
                        checksum=self.document.checksum,
                        uploaded_by=self.document.uploaded_by,
                        change_notes='Automatic backup of previous version',
                    )
                    
                    logger.info(f"Backed up version {self.document.version} for document {self.document.id}")
        
        except Exception as e:
            logger.error(f"Failed to backup current version for document {self.document.id}: {str(e)}")
    
    def get_version_history(self):
        """
        Get all versions of the document ordered by version number.
        """
        return self.document.versions.order_by('-version_number')
    
    def restore_version(self, version_number, restored_by):
        """
        Restore a specific version of the document.
        
        Args:
            version_number: Version number to restore
            restored_by: User performing the restore
            
        Returns:
            bool: True if successful, False otherwise
        """
        try:
            version_to_restore = self.document.versions.get(version_number=version_number)
            
            # Backup current version first
            self._backup_current_version()
            
            # Update document with restored version
            self.document.file = version_to_restore.file
            self.document.file_size = version_to_restore.file_size
            self.document.checksum = version_to_restore.checksum
            self.document.version += 1  # Increment version for the restore
            self.document.save()
            
            # Create new version record for the restore
            from .models import DocumentVersion
            DocumentVersion.objects.create(
                document=self.document,
                version_number=self.document.version,
                file=version_to_restore.file,
                file_size=version_to_restore.file_size,
                checksum=version_to_restore.checksum,
                uploaded_by=restored_by,
                change_notes=f'Restored from version {version_number}',
            )
            
            logger.info(f"Restored document {self.document.id} to version {version_number}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to restore version {version_number} for document {self.document.id}: {str(e)}")
            return False


class FileCleanupManager:
    """
    Manages cleanup of orphaned and deleted document files.
    """
    
    def __init__(self):
        self.storage = DocumentFileStorage()
        self.thumbnail_storage = ThumbnailStorage()
    
    def cleanup_orphaned_files(self, dry_run=True):
        """
        Find and remove files that are not referenced by any document.
        
        Args:
            dry_run: If True, only report what would be deleted without actually deleting
            
        Returns:
            dict: Summary of cleanup results
        """
        from .models import Document, DocumentVersion
        
        results = {
            'orphaned_files': [],
            'orphaned_thumbnails': [],
            'total_size_freed': 0,
            'errors': [],
        }
        
        try:
            # Get all file paths from database
            document_files = set()
            
            # Active document files
            for doc in Document.objects.filter(is_active=True):
                if doc.file:
                    document_files.add(doc.file.name)
            
            # Version files
            for version in DocumentVersion.objects.all():
                if version.file:
                    document_files.add(version.file.name)
            
            # Scan storage directory for actual files
            storage_path = self.storage.location
            if os.path.exists(storage_path):
                for root, dirs, files in os.walk(storage_path):
                    for file in files:
                        file_path = os.path.join(root, file)
                        relative_path = os.path.relpath(file_path, settings.MEDIA_ROOT)
                        
                        # Check if file is referenced in database
                        if relative_path not in document_files:
                            file_size = os.path.getsize(file_path)
                            results['orphaned_files'].append({
                                'path': file_path,
                                'relative_path': relative_path,
                                'size': file_size,
                            })
                            results['total_size_freed'] += file_size
                            
                            if not dry_run:
                                try:
                                    os.remove(file_path)
                                    logger.info(f"Removed orphaned file: {file_path}")
                                except Exception as e:
                                    results['errors'].append(f"Failed to remove {file_path}: {str(e)}")
            
            # Cleanup orphaned thumbnails
            self._cleanup_orphaned_thumbnails(results, dry_run)
            
            logger.info(f"File cleanup completed. Found {len(results['orphaned_files'])} orphaned files, "
                       f"{len(results['orphaned_thumbnails'])} orphaned thumbnails")
            
        except Exception as e:
            logger.error(f"Error during file cleanup: {str(e)}")
            results['errors'].append(str(e))
        
        return results
    
    def _cleanup_orphaned_thumbnails(self, results, dry_run):
        """Clean up orphaned thumbnail files."""
        thumbnail_path = self.thumbnail_storage.location
        if not os.path.exists(thumbnail_path):
            return
        
        # Get all document IDs that should have thumbnails
        from .models import Document
        valid_doc_ids = set(Document.objects.filter(
            is_active=True,
            file_type__in=['jpg', 'jpeg', 'png', 'gif']
        ).values_list('id', flat=True))
        
        # Scan thumbnail directory
        for root, dirs, files in os.walk(thumbnail_path):
            for file in files:
                file_path = os.path.join(root, file)
                
                # Extract document ID from thumbnail filename (assuming naming convention)
                # This would depend on your thumbnail naming strategy
                try:
                    # Example: thumb_doc_123.jpg -> doc_id = 123
                    if file.startswith('thumb_doc_'):
                        doc_id_str = file.split('_')[2].split('.')[0]
                        doc_id = int(doc_id_str)
                        
                        if doc_id not in valid_doc_ids:
                            file_size = os.path.getsize(file_path)
                            results['orphaned_thumbnails'].append({
                                'path': file_path,
                                'size': file_size,
                            })
                            results['total_size_freed'] += file_size
                            
                            if not dry_run:
                                try:
                                    os.remove(file_path)
                                    logger.info(f"Removed orphaned thumbnail: {file_path}")
                                except Exception as e:
                                    results['errors'].append(f"Failed to remove thumbnail {file_path}: {str(e)}")
                
                except (ValueError, IndexError):
                    # Skip files that don't match expected naming pattern
                    continue
    
    def cleanup_deleted_documents(self, days_old=30, dry_run=True):
        """
        Clean up files for documents that have been soft-deleted for a specified period.
        
        Args:
            days_old: Number of days a document must be deleted before cleanup
            dry_run: If True, only report what would be deleted
            
        Returns:
            dict: Summary of cleanup results
        """
        from .models import Document
        from django.utils import timezone
        from datetime import timedelta
        
        results = {
            'deleted_documents': [],
            'total_size_freed': 0,
            'errors': [],
        }
        
        try:
            cutoff_date = timezone.now() - timedelta(days=days_old)
            
            # Find soft-deleted documents older than cutoff
            deleted_docs = Document.objects.filter(
                is_active=False,
                created_at__lt=cutoff_date
            )
            
            for doc in deleted_docs:
                try:
                    file_size = 0
                    files_removed = []
                    
                    # Remove main document file
                    if doc.file and self.storage.exists(doc.file.name):
                        file_size += doc.file.size or 0
                        files_removed.append(doc.file.path)
                        
                        if not dry_run:
                            self.storage.delete(doc.file.name)
                    
                    # Remove version files
                    for version in doc.versions.all():
                        if version.file and self.storage.exists(version.file.name):
                            version_size = version.file_size or 0
                            file_size += version_size
                            files_removed.append(version.file.path)
                            
                            if not dry_run:
                                self.storage.delete(version.file.name)
                    
                    results['deleted_documents'].append({
                        'document_id': doc.id,
                        'title': doc.title,
                        'files_removed': files_removed,
                        'size_freed': file_size,
                    })
                    results['total_size_freed'] += file_size
                    
                    # Hard delete the document record if not dry run
                    if not dry_run:
                        doc.delete()
                        logger.info(f"Permanently deleted document {doc.id}: {doc.title}")
                
                except Exception as e:
                    error_msg = f"Failed to cleanup document {doc.id}: {str(e)}"
                    results['errors'].append(error_msg)
                    logger.error(error_msg)
            
            logger.info(f"Deleted document cleanup completed. Processed {len(results['deleted_documents'])} documents")
            
        except Exception as e:
            logger.error(f"Error during deleted document cleanup: {str(e)}")
            results['errors'].append(str(e))
        
        return results


def get_document_storage_stats():
    """
    Get storage statistics for documents.
    
    Returns:
        dict: Storage statistics
    """
    from .models import Document, DocumentVersion
    
    stats = {
        'total_documents': 0,
        'active_documents': 0,
        'total_versions': 0,
        'total_storage_used': 0,
        'storage_by_type': {},
        'largest_documents': [],
    }
    
    try:
        # Basic counts
        stats['total_documents'] = Document.objects.count()
        stats['active_documents'] = Document.objects.filter(is_active=True).count()
        stats['total_versions'] = DocumentVersion.objects.count()
        
        # Storage usage
        for doc in Document.objects.filter(is_active=True):
            file_size = doc.file_size or 0
            stats['total_storage_used'] += file_size
            
            # Storage by file type
            file_type = doc.file_type or 'unknown'
            if file_type not in stats['storage_by_type']:
                stats['storage_by_type'][file_type] = {'count': 0, 'size': 0}
            
            stats['storage_by_type'][file_type]['count'] += 1
            stats['storage_by_type'][file_type]['size'] += file_size
        
        # Version storage
        for version in DocumentVersion.objects.all():
            version_size = version.file_size or 0
            stats['total_storage_used'] += version_size
        
        # Largest documents
        stats['largest_documents'] = list(
            Document.objects.filter(is_active=True)
            .order_by('-file_size')[:10]
            .values('id', 'title', 'file_size', 'file_type')
        )
        
    except Exception as e:
        logger.error(f"Error calculating storage stats: {str(e)}")
    
    return stats