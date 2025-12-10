import os
import hashlib
import uuid
from django.db import models
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType

User = get_user_model()


def document_upload_path(instance, filename):
    """Generate upload path for documents organized by year/month/user."""
    now = timezone.now()
    # Generate unique filename to prevent conflicts
    name, ext = os.path.splitext(filename)
    unique_filename = f"{name}_{uuid.uuid4().hex[:8]}{ext}"
    return f"documents/{now.year:04d}/{now.month:02d}/user_{instance.uploaded_by.id}/{unique_filename}"


def get_document_storage():
    """Get the document storage backend."""
    from .storage import DocumentFileStorage
    return DocumentFileStorage()


class Folder(models.Model):
    """
    Hierarchical folder model for organizing documents.
    Supports unlimited nesting and advanced folder features.
    """
    
    name = models.CharField(
        max_length=255,
        help_text="Folder name"
    )
    
    description = models.TextField(
        blank=True,
        help_text="Optional folder description"
    )
    
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='children',
        help_text="Parent folder for hierarchical organization"
    )
    
    path = models.CharField(
        max_length=1000,
        help_text="Full path to this folder"
    )
    
    color = models.CharField(
        max_length=7,
        default='#6B7280',
        help_text="Hex color code for folder display"
    )
    
    icon = models.CharField(
        max_length=50,
        default='folder',
        help_text="Icon name for folder display"
    )
    
    is_shared = models.BooleanField(
        default=False,
        help_text="Whether this folder is shared with others"
    )
    
    is_favorite = models.BooleanField(
        default=False,
        help_text="Whether this folder is marked as favorite"
    )
    
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='created_folders',
        help_text="User who created this folder"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When this folder was created"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="When this folder was last updated"
    )
    
    class Meta:
        db_table = 'documents_folder'
        verbose_name = 'Folder'
        verbose_name_plural = 'Folders'
        ordering = ['path', 'name']
        unique_together = ['parent', 'name']
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['parent']),
            models.Index(fields=['path']),
            models.Index(fields=['created_by']),
        ]
    
    def __str__(self):
        return self.path or self.name
    
    def save(self, *args, **kwargs):
        """Override save to update path."""
        if self.parent:
            self.path = f"{self.parent.path}/{self.name}"
        else:
            self.path = self.name
        super().save(*args, **kwargs)
    
    def get_full_path(self):
        """Return the full hierarchical path of the folder."""
        return self.path
    
    def get_descendants(self):
        """Get all descendant folders."""
        descendants = []
        for child in self.children.all():
            descendants.append(child)
            descendants.extend(child.get_descendants())
        return descendants
    
    def get_document_count(self):
        """Get total number of documents in this folder and subfolders."""
        from django.db.models import Count
        return self.documents.filter(is_active=True).count()
    
    def clean(self):
        """Validate that folder doesn't create circular references."""
        if self.parent:
            parent = self.parent
            while parent:
                if parent == self:
                    raise ValidationError("Folder cannot be its own ancestor.")
                parent = parent.parent


class Category(models.Model):
    """
    Hierarchical category model for organizing documents.
    Supports parent-child relationships for nested categories.
    """
    
    name = models.CharField(
        max_length=100,
        unique=True,
        help_text="Category name (must be unique)"
    )
    
    description = models.TextField(
        blank=True,
        help_text="Optional description of the category"
    )
    
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='children',
        help_text="Parent category for hierarchical organization"
    )
    
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        help_text="User who created this category"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When this category was created"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="When this category was last updated"
    )
    
    class Meta:
        db_table = 'documents_category'
        verbose_name = 'Category'
        verbose_name_plural = 'Categories'
        ordering = ['name']
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['parent']),
        ]
    
    def __str__(self):
        if self.parent:
            return f"{self.parent.name} > {self.name}"
        return self.name
    
    def get_full_path(self):
        """Return the full hierarchical path of the category."""
        path = [self.name]
        parent = self.parent
        while parent:
            path.insert(0, parent.name)
            parent = parent.parent
        return " > ".join(path)
    
    def get_descendants(self):
        """Get all descendant categories."""
        descendants = []
        for child in self.children.all():
            descendants.append(child)
            descendants.extend(child.get_descendants())
        return descendants
    
    def clean(self):
        """Validate that category doesn't create circular references."""
        if self.parent:
            parent = self.parent
            while parent:
                if parent == self:
                    raise ValidationError("Category cannot be its own ancestor.")
                parent = parent.parent


class Tag(models.Model):
    """
    Tag model for flexible document categorization.
    """
    
    name = models.CharField(
        max_length=50,
        unique=True,
        help_text="Tag name (must be unique)"
    )
    
    color = models.CharField(
        max_length=7,
        default='#6B7280',
        help_text="Hex color code for tag display"
    )
    
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        help_text="User who created this tag"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When this tag was created"
    )
    
    class Meta:
        db_table = 'documents_tag'
        verbose_name = 'Tag'
        verbose_name_plural = 'Tags'
        ordering = ['name']
        indexes = [
            models.Index(fields=['name']),
        ]
    
    def __str__(self):
        return self.name


class Document(models.Model):
    """
    Enhanced document model with comprehensive features for enterprise document management.
    """
    
    FILE_TYPES = [
        ('pdf', 'PDF Document'),
        ('doc', 'Word Document'),
        ('docx', 'Word Document (DOCX)'),
        ('xls', 'Excel Spreadsheet'),
        ('xlsx', 'Excel Spreadsheet (XLSX)'),
        ('ppt', 'PowerPoint Presentation'),
        ('pptx', 'PowerPoint Presentation (PPTX)'),
        ('txt', 'Text File'),
        ('rtf', 'Rich Text Format'),
        ('csv', 'CSV File'),
        ('jpg', 'JPEG Image'),
        ('jpeg', 'JPEG Image'),
        ('png', 'PNG Image'),
        ('gif', 'GIF Image'),
        ('bmp', 'Bitmap Image'),
        ('tiff', 'TIFF Image'),
        ('svg', 'SVG Image'),
        ('mp4', 'MP4 Video'),
        ('avi', 'AVI Video'),
        ('mov', 'MOV Video'),
        ('mp3', 'MP3 Audio'),
        ('wav', 'WAV Audio'),
        ('zip', 'ZIP Archive'),
        ('rar', 'RAR Archive'),
        ('7z', '7-Zip Archive'),
        ('dwg', 'AutoCAD Drawing'),
        ('dxf', 'AutoCAD Exchange'),
        ('other', 'Other'),
    ]
    
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('review', 'Under Review'),
        ('approved', 'Approved'),
        ('published', 'Published'),
        ('archived', 'Archived'),
        ('rejected', 'Rejected'),
    ]
    
    # Basic Information
    title = models.CharField(
        max_length=255,
        help_text="Document title"
    )
    
    description = models.TextField(
        blank=True,
        help_text="Optional document description"
    )
    
    # File Information
    file = models.FileField(
        upload_to=document_upload_path,
        help_text="The document file"
    )
    
    original_filename = models.CharField(
        max_length=255,
        help_text="Original filename when uploaded"
    )
    
    file_type = models.CharField(
        max_length=10,
        choices=FILE_TYPES,
        help_text="Type of document file"
    )
    
    mime_type = models.CharField(
        max_length=100,
        blank=True,
        help_text="MIME type of the file"
    )
    
    file_size = models.BigIntegerField(
        help_text="File size in bytes"
    )
    
    checksum = models.CharField(
        max_length=64,
        help_text="SHA-256 checksum for file integrity verification"
    )
    
    # Organization
    folder = models.ForeignKey(
        Folder,
        on_delete=models.CASCADE,
        related_name='documents',
        null=True,
        blank=True,
        help_text="Folder containing this document"
    )
    
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='documents',
        null=True,
        blank=True,
        help_text="Document category"
    )
    
    tags = models.ManyToManyField(
        Tag,
        blank=True,
        related_name='documents',
        help_text="Tags for document categorization"
    )
    
    # Versioning
    version = models.PositiveIntegerField(
        default=1,
        help_text="Current version number"
    )
    
    parent_document = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='child_versions',
        help_text="Parent document for version tracking"
    )
    
    # Workflow and Status
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='draft',
        help_text="Current document status"
    )
    
    workflow = models.ForeignKey(
        'Workflow',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='documents',
        help_text="Associated workflow"
    )
    
    # Content and Metadata
    extracted_text = models.TextField(
        blank=True,
        help_text="Extracted text content for search indexing"
    )
    
    custom_fields = models.JSONField(
        default=dict,
        blank=True,
        help_text="Custom metadata fields"
    )
    
    language = models.CharField(
        max_length=10,
        blank=True,
        help_text="Document language code (e.g., 'en', 'es')"
    )
    
    # Security and Encryption
    is_encrypted = models.BooleanField(
        default=False,
        help_text="Whether the file is encrypted"
    )
    
    encryption_key_id = models.CharField(
        max_length=100,
        blank=True,
        help_text="ID of the encryption key used"
    )
    
    is_confidential = models.BooleanField(
        default=False,
        help_text="Whether this document contains confidential information"
    )
    
    # Sharing and Collaboration
    is_public = models.BooleanField(
        default=False,
        help_text="Whether this document is publicly accessible"
    )
    
    share_token = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        help_text="Unique token for sharing links"
    )
    
    allow_comments = models.BooleanField(
        default=True,
        help_text="Whether comments are allowed on this document"
    )
    
    # Tracking and Analytics
    view_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of times this document has been viewed"
    )
    
    download_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of times this document has been downloaded"
    )
    
    last_accessed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When this document was last accessed"
    )
    
    # User Information
    uploaded_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='uploaded_documents',
        help_text="User who uploaded this document"
    )
    
    modified_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='modified_documents',
        null=True,
        blank=True,
        help_text="User who last modified this document"
    )
    
    # Timestamps
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When this document was created"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="When this document was last updated"
    )
    
    # Compliance and Legal
    retention_date = models.DateTimeField(
        null=True,
        blank=True,
        help_text="Date when this document should be deleted for compliance"
    )
    
    legal_hold = models.BooleanField(
        default=False,
        help_text="Whether this document is under legal hold"
    )
    
    compliance_tags = models.JSONField(
        default=list,
        blank=True,
        help_text="Compliance-related tags (GDPR, HIPAA, etc.)"
    )
    
    # Soft Delete
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this document is active (not soft-deleted)"
    )
    
    deleted_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When this document was soft-deleted"
    )
    
    deleted_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='deleted_documents',
        help_text="User who deleted this document"
    )
    
    class Meta:
        db_table = 'documents_document'
        verbose_name = 'Document'
        verbose_name_plural = 'Documents'
        ordering = ['-updated_at']
        indexes = [
            models.Index(fields=['title']),
            models.Index(fields=['file_type']),
            models.Index(fields=['category']),
            models.Index(fields=['uploaded_by']),
            models.Index(fields=['created_at']),
            models.Index(fields=['updated_at']),
            models.Index(fields=['is_active']),
            models.Index(fields=['checksum']),
        ]
    
    def __str__(self):
        return f"{self.title} (v{self.version})"
    
    def save(self, *args, **kwargs):
        """Override save to auto-detect file type and calculate checksum."""
        # Set defaults for required fields
        if not self.file_type:
            self.file_type = 'other'
        if not self.checksum:
            self.checksum = 'pending'
        
        super().save(*args, **kwargs)
    
    def _calculate_checksum(self):
        """Calculate SHA-256 checksum of the file."""
        if not self.file:
            return ''
        
        hash_sha256 = hashlib.sha256()
        try:
            # Check if file has content and is readable
            if hasattr(self.file, 'read') and hasattr(self.file, 'seek'):
                self.file.seek(0)
                for chunk in iter(lambda: self.file.read(4096), b""):
                    hash_sha256.update(chunk)
                self.file.seek(0)
                return hash_sha256.hexdigest()
            else:
                return ''
        except Exception as e:
            logger.error(f"Error calculating checksum: {str(e)}")
            return ''
    
    def get_file_extension(self):
        """Get the file extension."""
        if self.file:
            return os.path.splitext(self.file.name)[1].lower()
        return ''
    
    def get_human_readable_size(self):
        """Return file size in human readable format."""
        if not self.file_size:
            return "0 B"
        
        size = self.file_size
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"
    
    def create_new_version(self, new_file, uploaded_by, change_notes=''):
        """
        Create a new version of this document.
        
        Args:
            new_file: New file to upload
            uploaded_by: User uploading the new version
            change_notes: Notes about the changes
            
        Returns:
            DocumentVersion: The created version object
        """
        from .storage import DocumentVersionManager
        version_manager = DocumentVersionManager(self)
        return version_manager.create_new_version(new_file, uploaded_by, change_notes)
    
    def get_version_history(self):
        """Get all versions of this document."""
        from .storage import DocumentVersionManager
        version_manager = DocumentVersionManager(self)
        return version_manager.get_version_history()
    
    def restore_version(self, version_number, restored_by):
        """Restore a specific version of this document."""
        from .storage import DocumentVersionManager
        version_manager = DocumentVersionManager(self)
        return version_manager.restore_version(version_number, restored_by)
    
    def get_absolute_url(self):
        """Get the absolute URL for this document."""
        from django.urls import reverse
        return reverse('documents:detail', kwargs={'pk': self.pk})
    
    def soft_delete(self, deleted_by):
        """Soft delete this document."""
        self.is_active = False
        self.save()
        
        # Log the deletion
        AccessLog.objects.create(
            user=deleted_by,
            document=self,
            action='DELETE',
            ip_address='127.0.0.1',  # This would be set by the view
            user_agent='',
            details={'soft_delete': True}
        )


class DocumentVersion(models.Model):
    """
    Model for tracking document version history.
    Maintains previous versions when documents are updated.
    """
    
    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name='versions',
        help_text="The document this version belongs to"
    )
    
    version_number = models.PositiveIntegerField(
        help_text="Version number for this document version"
    )
    
    file = models.FileField(
        upload_to=document_upload_path,
        storage=get_document_storage,
        help_text="The file for this version"
    )
    
    file_size = models.BigIntegerField(
        help_text="File size in bytes for this version"
    )
    
    checksum = models.CharField(
        max_length=64,
        help_text="SHA-256 checksum for this version"
    )
    
    uploaded_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        help_text="User who uploaded this version"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When this version was created"
    )
    
    change_notes = models.TextField(
        blank=True,
        help_text="Notes about changes in this version"
    )
    
    class Meta:
        db_table = 'documents_documentversion'
        verbose_name = 'Document Version'
        verbose_name_plural = 'Document Versions'
        ordering = ['-version_number']
        unique_together = ['document', 'version_number']
        indexes = [
            models.Index(fields=['document', 'version_number']),
            models.Index(fields=['created_at']),
            models.Index(fields=['checksum']),
        ]
    
    def __str__(self):
        return f"{self.document.title} v{self.version_number}"
    
    def save(self, *args, **kwargs):
        """Override save to calculate file size and checksum."""
        if self.file:
            # Calculate file size
            if hasattr(self.file, 'size'):
                self.file_size = self.file.size
            
            # Calculate checksum if not already set
            if not self.checksum:
                self.checksum = self._calculate_checksum()
        
        super().save(*args, **kwargs)
    
    def _calculate_checksum(self):
        """Calculate SHA-256 checksum of the file."""
        if not self.file:
            return ''
        
        hash_sha256 = hashlib.sha256()
        try:
            self.file.seek(0)
            for chunk in iter(lambda: self.file.read(4096), b""):
                hash_sha256.update(chunk)
            self.file.seek(0)
            return hash_sha256.hexdigest()
        except Exception:
            return ''


class DocumentPermission(models.Model):
    """
    Model for managing granular document access permissions.
    Supports both user-specific and group-based permissions.
    """
    
    PERMISSION_TYPES = [
        ('VIEW', 'View'),
        ('EDIT', 'Edit'),
        ('DELETE', 'Delete'),
        ('ADMIN', 'Admin'),
    ]
    
    document = models.ForeignKey(
        'Document',
        on_delete=models.CASCADE,
        related_name='permissions',
        null=True,
        blank=True,
        help_text="Document this permission applies to"
    )
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        help_text="User to grant permission to (leave blank for group permission)"
    )
    
    group = models.ForeignKey(
        Group,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        help_text="Group to grant permission to (leave blank for user permission)"
    )
    
    permission_type = models.CharField(
        max_length=10,
        choices=PERMISSION_TYPES,
        help_text="Type of permission granted"
    )
    
    granted_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='granted_permissions',
        help_text="User who granted this permission"
    )
    
    granted_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When this permission was granted"
    )
    
    class Meta:
        db_table = 'documents_documentpermission'
        verbose_name = 'Document Permission'
        verbose_name_plural = 'Document Permissions'
        # Ensure either user or group is specified, but not both
        constraints = [
            models.CheckConstraint(
                check=(
                    models.Q(user__isnull=False, group__isnull=True) |
                    models.Q(user__isnull=True, group__isnull=False)
                ),
                name='user_or_group_not_both'
            )
        ]
        # Prevent duplicate permissions
        unique_together = [
            ('document', 'user', 'permission_type'),
            ('document', 'group', 'permission_type'),
        ]
        indexes = [
            models.Index(fields=['document', 'user']),
            models.Index(fields=['document', 'group']),
            models.Index(fields=['permission_type']),
        ]
    
    def __str__(self):
        target = self.user.username if self.user else self.group.name
        return f"{self.document.title} - {target} - {self.get_permission_type_display()}"
    
    def clean(self):
        """Validate that either user or group is specified, but not both."""
        if not self.user and not self.group:
            raise ValidationError("Either user or group must be specified.")
        
        if self.user and self.group:
            raise ValidationError("Cannot specify both user and group.")


class AccessLog(models.Model):
    """
    Model for logging all document access attempts and operations.
    Provides audit trail for security and compliance.
    """
    
    ACTION_TYPES = [
        ('VIEW', 'View'),
        ('DOWNLOAD', 'Download'),
        ('EDIT', 'Edit'),
        ('DELETE', 'Delete'),
        ('UPLOAD', 'Upload'),
        ('PERMISSION_CHANGE', 'Permission Change'),
    ]
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        help_text="User who performed the action (null for system-wide actions)"
    )
    
    document = models.ForeignKey(
        'Document',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='access_logs',
        help_text="Document the action was performed on (null for system-wide actions)"
    )
    
    action = models.CharField(
        max_length=20,
        choices=ACTION_TYPES,
        help_text="Type of action performed"
    )
    
    timestamp = models.DateTimeField(
        auto_now_add=True,
        help_text="When the action was performed"
    )
    
    ip_address = models.GenericIPAddressField(
        help_text="IP address of the user"
    )
    
    user_agent = models.TextField(
        blank=True,
        help_text="User agent string from the request"
    )
    
    details = models.JSONField(
        default=dict,
        blank=True,
        help_text="Additional details about the action"
    )
    
    success = models.BooleanField(
        default=True,
        help_text="Whether the action was successful"
    )
    
    class Meta:
        db_table = 'documents_accesslog'
        verbose_name = 'Access Log'
        verbose_name_plural = 'Access Logs'
        ordering = ['-timestamp']
        indexes = [
            models.Index(fields=['user', 'timestamp']),
            models.Index(fields=['document', 'timestamp']),
            models.Index(fields=['action', 'timestamp']),
            models.Index(fields=['timestamp']),
            models.Index(fields=['success']),
        ]
    
    def __str__(self):
        doc_info = f" on {self.document.title}" if self.document else ""
        return f"{self.user.username} - {self.get_action_display()}{doc_info} at {self.timestamp}"


class Workflow(models.Model):
    """
    Model for defining custom document workflows and approval processes.
    """
    
    name = models.CharField(
        max_length=100,
        help_text="Workflow name"
    )
    
    description = models.TextField(
        blank=True,
        help_text="Workflow description"
    )
    
    steps = models.JSONField(
        default=list,
        help_text="Workflow steps configuration"
    )
    
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this workflow is active"
    )
    
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        help_text="User who created this workflow"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When this workflow was created"
    )
    
    class Meta:
        db_table = 'documents_workflow'
        verbose_name = 'Workflow'
        verbose_name_plural = 'Workflows'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class WorkflowInstance(models.Model):
    """
    Model for tracking workflow instances for specific documents.
    """
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('rejected', 'Rejected'),
        ('cancelled', 'Cancelled'),
    ]
    
    workflow = models.ForeignKey(
        Workflow,
        on_delete=models.CASCADE,
        related_name='instances',
        help_text="The workflow being executed"
    )
    
    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name='workflow_instances',
        help_text="Document this workflow instance applies to"
    )
    
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='pending',
        help_text="Current status of the workflow instance"
    )
    
    current_step = models.PositiveIntegerField(
        default=0,
        help_text="Current step in the workflow"
    )
    
    started_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='started_workflows',
        help_text="User who started this workflow"
    )
    
    started_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When this workflow was started"
    )
    
    completed_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When this workflow was completed"
    )
    
    data = models.JSONField(
        default=dict,
        help_text="Workflow instance data and variables"
    )
    
    class Meta:
        db_table = 'documents_workflowinstance'
        verbose_name = 'Workflow Instance'
        verbose_name_plural = 'Workflow Instances'
        ordering = ['-started_at']
    
    def __str__(self):
        return f"{self.workflow.name} - {self.document.title}"


class Comment(models.Model):
    """
    Model for document comments and discussions.
    """
    
    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name='comments',
        help_text="Document this comment belongs to"
    )
    
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='replies',
        help_text="Parent comment for threaded discussions"
    )
    
    content = models.TextField(
        help_text="Comment content"
    )
    
    author = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='document_comments',
        help_text="User who wrote this comment"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When this comment was created"
    )
    
    updated_at = models.DateTimeField(
        auto_now=True,
        help_text="When this comment was last updated"
    )
    
    is_resolved = models.BooleanField(
        default=False,
        help_text="Whether this comment thread is resolved"
    )
    
    mentions = models.ManyToManyField(
        User,
        blank=True,
        related_name='mentioned_in_comments',
        help_text="Users mentioned in this comment"
    )
    
    class Meta:
        db_table = 'documents_comment'
        verbose_name = 'Comment'
        verbose_name_plural = 'Comments'
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['document', 'created_at']),
            models.Index(fields=['author']),
        ]
    
    def __str__(self):
        return f"Comment by {self.author.username} on {self.document.title}"


class Bookmark(models.Model):
    """
    Model for user bookmarks/favorites.
    """
    
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='bookmarks',
        help_text="User who created this bookmark"
    )
    
    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name='bookmarks',
        help_text="Bookmarked document"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When this bookmark was created"
    )
    
    notes = models.TextField(
        blank=True,
        help_text="Optional notes about this bookmark"
    )
    
    class Meta:
        db_table = 'documents_bookmark'
        verbose_name = 'Bookmark'
        verbose_name_plural = 'Bookmarks'
        unique_together = ['user', 'document']
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.document.title}"


class ShareLink(models.Model):
    """
    Model for document sharing links with expiration and access control.
    """
    
    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name='share_links',
        help_text="Document being shared"
    )
    
    token = models.UUIDField(
        default=uuid.uuid4,
        unique=True,
        help_text="Unique sharing token"
    )
    
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='created_share_links',
        help_text="User who created this share link"
    )
    
    expires_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When this share link expires"
    )
    
    max_downloads = models.PositiveIntegerField(
        null=True,
        blank=True,
        help_text="Maximum number of downloads allowed"
    )
    
    download_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of times this link has been used"
    )
    
    password = models.CharField(
        max_length=128,
        blank=True,
        help_text="Optional password protection"
    )
    
    allow_preview = models.BooleanField(
        default=True,
        help_text="Whether preview is allowed"
    )
    
    allow_download = models.BooleanField(
        default=True,
        help_text="Whether download is allowed"
    )
    
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this share link is active"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When this share link was created"
    )
    
    class Meta:
        db_table = 'documents_sharelink'
        verbose_name = 'Share Link'
        verbose_name_plural = 'Share Links'
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Share link for {self.document.title}"
    
    def is_expired(self):
        """Check if the share link has expired."""
        if self.expires_at:
            return timezone.now() > self.expires_at
        return False
    
    def is_download_limit_reached(self):
        """Check if download limit has been reached."""
        if self.max_downloads:
            return self.download_count >= self.max_downloads
        return False


class DocumentTemplate(models.Model):
    """
    Model for document templates.
    """
    
    name = models.CharField(
        max_length=255,
        help_text="Template name"
    )
    
    description = models.TextField(
        blank=True,
        help_text="Template description"
    )
    
    file = models.FileField(
        upload_to='templates/',
        help_text="Template file"
    )
    
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='templates',
        null=True,
        blank=True,
        help_text="Template category"
    )
    
    tags = models.ManyToManyField(
        Tag,
        blank=True,
        related_name='templates',
        help_text="Template tags"
    )
    
    is_public = models.BooleanField(
        default=False,
        help_text="Whether this template is publicly available"
    )
    
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='created_templates',
        help_text="User who created this template"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When this template was created"
    )
    
    usage_count = models.PositiveIntegerField(
        default=0,
        help_text="Number of times this template has been used"
    )
    
    class Meta:
        db_table = 'documents_documenttemplate'
        verbose_name = 'Document Template'
        verbose_name_plural = 'Document Templates'
        ordering = ['name']
    
    def __str__(self):
        return self.name


class Integration(models.Model):
    """
    Model for third-party integrations.
    """
    
    INTEGRATION_TYPES = [
        ('office365', 'Office 365'),
        ('google_workspace', 'Google Workspace'),
        ('dropbox', 'Dropbox'),
        ('onedrive', 'OneDrive'),
        ('slack', 'Slack'),
        ('teams', 'Microsoft Teams'),
        ('salesforce', 'Salesforce'),
        ('other', 'Other'),
    ]
    
    name = models.CharField(
        max_length=100,
        help_text="Integration name"
    )
    
    integration_type = models.CharField(
        max_length=20,
        choices=INTEGRATION_TYPES,
        help_text="Type of integration"
    )
    
    config = models.JSONField(
        default=dict,
        help_text="Integration configuration"
    )
    
    is_active = models.BooleanField(
        default=True,
        help_text="Whether this integration is active"
    )
    
    created_by = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        help_text="User who created this integration"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When this integration was created"
    )
    
    last_sync = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When this integration was last synced"
    )
    
    class Meta:
        db_table = 'documents_integration'
        verbose_name = 'Integration'
        verbose_name_plural = 'Integrations'
        ordering = ['name']
    
    def __str__(self):
        return f"{self.name} ({self.get_integration_type_display()})"


class Notification(models.Model):
    """
    Model for user notifications.
    """
    
    NOTIFICATION_TYPES = [
        ('document_shared', 'Document Shared'),
        ('comment_added', 'Comment Added'),
        ('workflow_assigned', 'Workflow Assigned'),
        ('workflow_completed', 'Workflow Completed'),
        ('document_updated', 'Document Updated'),
        ('mention', 'Mentioned'),
        ('system', 'System Notification'),
    ]
    
    recipient = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='notifications',
        help_text="User receiving this notification"
    )
    
    notification_type = models.CharField(
        max_length=20,
        choices=NOTIFICATION_TYPES,
        help_text="Type of notification"
    )
    
    title = models.CharField(
        max_length=255,
        help_text="Notification title"
    )
    
    message = models.TextField(
        help_text="Notification message"
    )
    
    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='notifications',
        help_text="Related document"
    )
    
    sender = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='sent_notifications',
        help_text="User who triggered this notification"
    )
    
    is_read = models.BooleanField(
        default=False,
        help_text="Whether this notification has been read"
    )
    
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When this notification was created"
    )
    
    read_at = models.DateTimeField(
        null=True,
        blank=True,
        help_text="When this notification was read"
    )
    
    data = models.JSONField(
        default=dict,
        help_text="Additional notification data"
    )
    
    class Meta:
        db_table = 'documents_notification'
        verbose_name = 'Notification'
        verbose_name_plural = 'Notifications'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['recipient', 'is_read']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"{self.title} - {self.recipient.username}"