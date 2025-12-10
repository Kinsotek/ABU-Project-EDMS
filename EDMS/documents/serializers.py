from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import (
    Document, Category, Tag, DocumentVersion, DocumentPermission, AccessLog,
    Folder, Comment, Bookmark, ShareLink, DocumentTemplate, Workflow,
    WorkflowInstance, Integration, Notification
)

User = get_user_model()


class CategorySerializer(serializers.ModelSerializer):
    """Serializer for Category model."""
    
    full_path = serializers.CharField(source='get_full_path', read_only=True)
    children_count = serializers.SerializerMethodField()
    documents_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Category
        fields = [
            'id', 'name', 'description', 'parent', 'full_path',
            'children_count', 'documents_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['created_at', 'updated_at']
    
    def get_children_count(self, obj):
        """Get count of child categories."""
        return obj.children.count()
    
    def get_documents_count(self, obj):
        """Get count of documents in this category."""
        return obj.documents.filter(is_active=True).count()


class TagSerializer(serializers.ModelSerializer):
    """Serializer for Tag model."""
    
    documents_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Tag
        fields = ['id', 'name', 'color', 'documents_count', 'created_at']
        read_only_fields = ['created_at']
    
    def get_documents_count(self, obj):
        """Get count of documents with this tag."""
        return obj.documents.filter(is_active=True).count()


class UserBasicSerializer(serializers.ModelSerializer):
    """Basic user serializer for nested relationships."""
    
    class Meta:
        model = User
        fields = ['id', 'username', 'first_name', 'last_name', 'email']


class DocumentVersionSerializer(serializers.ModelSerializer):
    """Serializer for DocumentVersion model."""
    
    uploaded_by = UserBasicSerializer(read_only=True)
    file_size_human = serializers.SerializerMethodField()
    
    class Meta:
        model = DocumentVersion
        fields = [
            'id', 'version_number', 'file', 'file_size', 'file_size_human',
            'checksum', 'uploaded_by', 'created_at', 'change_notes'
        ]
        read_only_fields = ['file_size', 'checksum', 'created_at']
    
    def get_file_size_human(self, obj):
        """Get human readable file size."""
        if not obj.file_size:
            return "0 B"
        
        size = obj.file_size
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024.0:
                return f"{size:.1f} {unit}"
            size /= 1024.0
        return f"{size:.1f} TB"


class DocumentListSerializer(serializers.ModelSerializer):
    """Serializer for Document model in list views."""
    
    category = CategorySerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    uploaded_by = UserBasicSerializer(read_only=True)
    file_size_human = serializers.CharField(source='get_human_readable_size', read_only=True)
    file_extension = serializers.CharField(source='get_file_extension', read_only=True)
    
    class Meta:
        model = Document
        fields = [
            'id', 'title', 'description', 'file_type', 'file_size', 'file_size_human',
            'file_extension', 'category', 'tags', 'uploaded_by', 'version',
            'created_at', 'updated_at'
        ]


class DocumentDetailSerializer(serializers.ModelSerializer):
    """Serializer for Document model in detail views."""
    
    category = CategorySerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    uploaded_by = UserBasicSerializer(read_only=True)
    file_size_human = serializers.CharField(source='get_human_readable_size', read_only=True)
    file_extension = serializers.CharField(source='get_file_extension', read_only=True)
    versions = DocumentVersionSerializer(many=True, read_only=True)
    
    class Meta:
        model = Document
        fields = [
            'id', 'title', 'description', 'file', 'file_type', 'file_size',
            'file_size_human', 'file_extension', 'checksum', 'category', 'tags',
            'uploaded_by', 'version', 'created_at', 'updated_at', 'versions'
        ]


class DocumentCreateSerializer(serializers.ModelSerializer):
    """Serializer for creating new documents."""
    
    category_id = serializers.IntegerField(write_only=True)
    tag_ids = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False,
        allow_empty=True
    )
    
    class Meta:
        model = Document
        fields = [
            'title', 'description', 'file', 'category_id', 'tag_ids'
        ]
    
    def validate_category_id(self, value):
        """Validate that category exists."""
        try:
            Category.objects.get(id=value)
            return value
        except Category.DoesNotExist:
            raise serializers.ValidationError("Invalid category ID.")
    
    def validate_tag_ids(self, value):
        """Validate that all tag IDs exist."""
        if value:
            existing_tags = Tag.objects.filter(id__in=value).count()
            if existing_tags != len(value):
                raise serializers.ValidationError("One or more tag IDs are invalid.")
        return value
    
    def create(self, validated_data):
        """Create document with category and tags."""
        category_id = validated_data.pop('category_id')
        tag_ids = validated_data.pop('tag_ids', [])
        
        # Get category
        category = Category.objects.get(id=category_id)
        
        # Create document
        document = Document.objects.create(
            category=category,
            uploaded_by=self.context['request'].user,
            **validated_data
        )
        
        # Add tags if provided
        if tag_ids:
            tags = Tag.objects.filter(id__in=tag_ids)
            document.tags.set(tags)
        
        return document


class DocumentUpdateSerializer(serializers.ModelSerializer):
    """Serializer for updating document metadata."""
    
    category_id = serializers.IntegerField(write_only=True, required=False)
    tag_ids = serializers.ListField(
        child=serializers.IntegerField(),
        write_only=True,
        required=False,
        allow_empty=True
    )
    
    class Meta:
        model = Document
        fields = ['title', 'description', 'category_id', 'tag_ids']
    
    def validate_category_id(self, value):
        """Validate that category exists."""
        try:
            Category.objects.get(id=value)
            return value
        except Category.DoesNotExist:
            raise serializers.ValidationError("Invalid category ID.")
    
    def validate_tag_ids(self, value):
        """Validate that all tag IDs exist."""
        if value is not None:
            existing_tags = Tag.objects.filter(id__in=value).count()
            if existing_tags != len(value):
                raise serializers.ValidationError("One or more tag IDs are invalid.")
        return value
    
    def update(self, instance, validated_data):
        """Update document with new category and tags."""
        category_id = validated_data.pop('category_id', None)
        tag_ids = validated_data.pop('tag_ids', None)
        
        # Update category if provided
        if category_id is not None:
            category = Category.objects.get(id=category_id)
            instance.category = category
        
        # Update other fields
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        instance.save()
        
        # Update tags if provided
        if tag_ids is not None:
            tags = Tag.objects.filter(id__in=tag_ids)
            instance.tags.set(tags)
        
        return instance


class BulkDocumentOperationSerializer(serializers.Serializer):
    """Serializer for bulk document operations."""
    
    document_ids = serializers.ListField(
        child=serializers.IntegerField(),
        min_length=1,
        help_text="List of document IDs to operate on"
    )
    operation = serializers.ChoiceField(
        choices=['delete', 'move_category', 'add_tags', 'remove_tags'],
        help_text="Operation to perform on documents"
    )
    
    # Optional fields for specific operations
    category_id = serializers.IntegerField(required=False, help_text="Target category ID for move operation")
    tag_ids = serializers.ListField(
        child=serializers.IntegerField(),
        required=False,
        allow_empty=True,
        help_text="Tag IDs for tag operations"
    )
    
    def validate(self, data):
        """Validate operation-specific requirements."""
        operation = data.get('operation')
        
        if operation == 'move_category':
            if not data.get('category_id'):
                raise serializers.ValidationError("category_id is required for move_category operation.")
            
            # Validate category exists
            try:
                Category.objects.get(id=data['category_id'])
            except Category.DoesNotExist:
                raise serializers.ValidationError("Invalid category ID.")
        
        elif operation in ['add_tags', 'remove_tags']:
            if not data.get('tag_ids'):
                raise serializers.ValidationError(f"tag_ids is required for {operation} operation.")
            
            # Validate tags exist
            existing_tags = Tag.objects.filter(id__in=data['tag_ids']).count()
            if existing_tags != len(data['tag_ids']):
                raise serializers.ValidationError("One or more tag IDs are invalid.")
        
        return data


class DocumentPermissionSerializer(serializers.ModelSerializer):
    """Serializer for DocumentPermission model."""
    
    user = UserBasicSerializer(read_only=True)
    granted_by = UserBasicSerializer(read_only=True)
    document_title = serializers.CharField(source='document.title', read_only=True)
    
    class Meta:
        model = DocumentPermission
        fields = [
            'id', 'document', 'document_title', 'user', 'group',
            'permission_type', 'granted_by', 'granted_at'
        ]
        read_only_fields = ['granted_at']


class AccessLogSerializer(serializers.ModelSerializer):
    """Serializer for AccessLog model."""
    
    user = UserBasicSerializer(read_only=True)
    document_title = serializers.CharField(source='document.title', read_only=True)
    
    class Meta:
        model = AccessLog
        fields = [
            'id', 'user', 'document', 'document_title', 'action',
            'timestamp', 'ip_address', 'success', 'details'
        ]


class FolderSerializer(serializers.ModelSerializer):
    """Serializer for Folder model."""
    
    full_path = serializers.CharField(source='get_full_path', read_only=True)
    children_count = serializers.SerializerMethodField()
    documents_count = serializers.SerializerMethodField()
    created_by = UserBasicSerializer(read_only=True)
    
    class Meta:
        model = Folder
        fields = [
            'id', 'name', 'description', 'parent', 'full_path', 'color', 'icon',
            'is_shared', 'is_favorite', 'children_count', 'documents_count',
            'created_by', 'created_at', 'updated_at'
        ]
        read_only_fields = ['path', 'created_at', 'updated_at']
    
    def get_children_count(self, obj):
        """Get count of child folders."""
        return obj.children.count()
    
    def get_documents_count(self, obj):
        """Get count of documents in this folder."""
        return obj.get_document_count()


class CommentSerializer(serializers.ModelSerializer):
    """Serializer for Comment model."""
    
    author = UserBasicSerializer(read_only=True)
    mentions = UserBasicSerializer(many=True, read_only=True)
    replies = serializers.SerializerMethodField()
    
    class Meta:
        model = Comment
        fields = [
            'id', 'document', 'parent', 'content', 'author', 'mentions',
            'created_at', 'updated_at', 'is_resolved', 'replies'
        ]
        read_only_fields = ['created_at', 'updated_at']
    
    def get_replies(self, obj):
        """Get replies to this comment."""
        if obj.replies.exists():
            return CommentSerializer(obj.replies.all(), many=True, context=self.context).data
        return []


class BookmarkSerializer(serializers.ModelSerializer):
    """Serializer for Bookmark model."""
    
    user = UserBasicSerializer(read_only=True)
    document = DocumentListSerializer(read_only=True)
    
    class Meta:
        model = Bookmark
        fields = ['id', 'user', 'document', 'created_at', 'notes']
        read_only_fields = ['created_at']


class ShareLinkSerializer(serializers.ModelSerializer):
    """Serializer for ShareLink model."""
    
    document = DocumentListSerializer(read_only=True)
    created_by = UserBasicSerializer(read_only=True)
    is_expired = serializers.BooleanField(read_only=True)
    is_download_limit_reached = serializers.BooleanField(read_only=True)
    
    class Meta:
        model = ShareLink
        fields = [
            'id', 'document', 'token', 'created_by', 'expires_at', 'max_downloads',
            'download_count', 'password', 'allow_preview', 'allow_download',
            'is_active', 'created_at', 'is_expired', 'is_download_limit_reached'
        ]
        read_only_fields = ['token', 'download_count', 'created_at']


class DocumentTemplateSerializer(serializers.ModelSerializer):
    """Serializer for DocumentTemplate model."""
    
    category = CategorySerializer(read_only=True)
    tags = TagSerializer(many=True, read_only=True)
    created_by = UserBasicSerializer(read_only=True)
    
    class Meta:
        model = DocumentTemplate
        fields = [
            'id', 'name', 'description', 'file', 'category', 'tags',
            'is_public', 'created_by', 'created_at', 'usage_count'
        ]
        read_only_fields = ['created_at', 'usage_count']


class WorkflowSerializer(serializers.ModelSerializer):
    """Serializer for Workflow model."""
    
    created_by = UserBasicSerializer(read_only=True)
    
    class Meta:
        model = Workflow
        fields = [
            'id', 'name', 'description', 'steps', 'is_active',
            'created_by', 'created_at'
        ]
        read_only_fields = ['created_at']


class WorkflowInstanceSerializer(serializers.ModelSerializer):
    """Serializer for WorkflowInstance model."""
    
    workflow = WorkflowSerializer(read_only=True)
    document = DocumentListSerializer(read_only=True)
    started_by = UserBasicSerializer(read_only=True)
    
    class Meta:
        model = WorkflowInstance
        fields = [
            'id', 'workflow', 'document', 'status', 'current_step',
            'started_by', 'started_at', 'completed_at', 'data'
        ]
        read_only_fields = ['started_at']


class IntegrationSerializer(serializers.ModelSerializer):
    """Serializer for Integration model."""
    
    created_by = UserBasicSerializer(read_only=True)
    
    class Meta:
        model = Integration
        fields = [
            'id', 'name', 'integration_type', 'config', 'is_active',
            'created_by', 'created_at', 'last_sync'
        ]
        read_only_fields = ['created_at']


class NotificationSerializer(serializers.ModelSerializer):
    """Serializer for Notification model."""
    
    recipient = UserBasicSerializer(read_only=True)
    sender = UserBasicSerializer(read_only=True)
    document = DocumentListSerializer(read_only=True)
    
    class Meta:
        model = Notification
        fields = [
            'id', 'recipient', 'notification_type', 'title', 'message',
            'document', 'sender', 'is_read', 'created_at', 'read_at', 'data'
        ]
        read_only_fields = ['created_at']


# Enhanced Document Serializers with new fields
class EnhancedDocumentListSerializer(DocumentListSerializer):
    """Enhanced serializer for Document model in list views with new fields."""
    
    folder = FolderSerializer(read_only=True)
    modified_by = UserBasicSerializer(read_only=True)
    
    class Meta(DocumentListSerializer.Meta):
        fields = DocumentListSerializer.Meta.fields + [
            'folder', 'status', 'view_count', 'download_count', 'is_confidential',
            'is_encrypted', 'is_public', 'modified_by', 'last_accessed_at',
            'original_filename', 'mime_type', 'language'
        ]


class EnhancedDocumentDetailSerializer(DocumentDetailSerializer):
    """Enhanced serializer for Document model in detail views with new fields."""
    
    folder = FolderSerializer(read_only=True)
    modified_by = UserBasicSerializer(read_only=True)
    workflow = WorkflowSerializer(read_only=True)
    comments = CommentSerializer(many=True, read_only=True)
    bookmarks = BookmarkSerializer(many=True, read_only=True)
    share_links = ShareLinkSerializer(many=True, read_only=True)
    
    class Meta(DocumentDetailSerializer.Meta):
        fields = DocumentDetailSerializer.Meta.fields + [
            'folder', 'status', 'view_count', 'download_count', 'is_confidential',
            'is_encrypted', 'is_public', 'modified_by', 'last_accessed_at',
            'original_filename', 'mime_type', 'language', 'workflow', 'comments',
            'bookmarks', 'share_links', 'custom_fields', 'extracted_text',
            'compliance_tags', 'retention_date', 'legal_hold'
        ]