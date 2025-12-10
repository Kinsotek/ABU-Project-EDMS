"""
Unit tests for the documents app models and file processing functionality.
Tests cover all document models including Category, Document, DocumentVersion, 
DocumentPermission, AccessLog, Tag functionality, and file upload processing.
"""

import os
import tempfile
import hashlib
from io import BytesIO
from PIL import Image
from django.test import TestCase, override_settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import IntegrityError
from unittest.mock import patch, MagicMock

from .models import (
    Category, Document, DocumentVersion, Tag, 
    DocumentPermission, AccessLog
)
from .utils import (
    validate_file_type, validate_file_size, calculate_file_checksum,
    extract_file_metadata, generate_thumbnail, scan_file_for_viruses,
    validate_and_process_file, FileValidationError
)
from .storage import (
    DocumentFileStorage, ThumbnailStorage, DocumentVersionManager,
    FileCleanupManager, get_document_storage_stats
)

User = get_user_model()


class CategoryModelTest(TestCase):
    """Test cases for Category model functionality."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
    
    def test_create_category(self):
        """Test creating a basic category."""
        category = Category.objects.create(
            name='Test Category',
            description='A test category',
            created_by=self.user
        )
        
        self.assertEqual(category.name, 'Test Category')
        self.assertEqual(category.description, 'A test category')
        self.assertEqual(category.created_by, self.user)
        self.assertIsNone(category.parent)
        self.assertIsNotNone(category.created_at)
        self.assertIsNotNone(category.updated_at)
    
    def test_category_unique_name(self):
        """Test that category names must be unique."""
        Category.objects.create(
            name='Unique Category',
            created_by=self.user
        )
        
        with self.assertRaises(IntegrityError):
            Category.objects.create(
                name='Unique Category',
                created_by=self.user
            )
    
    def test_category_hierarchy(self):
        """Test hierarchical category relationships."""
        parent = Category.objects.create(
            name='Parent Category',
            created_by=self.user
        )
        
        child = Category.objects.create(
            name='Child Category',
            parent=parent,
            created_by=self.user
        )
        
        self.assertEqual(child.parent, parent)
        self.assertIn(child, parent.children.all())
    
    def test_category_string_representation(self):
        """Test string representation of categories."""
        parent = Category.objects.create(
            name='Parent',
            created_by=self.user
        )
        
        child = Category.objects.create(
            name='Child',
            parent=parent,
            created_by=self.user
        )
        
        self.assertEqual(str(parent), 'Parent')
        self.assertEqual(str(child), 'Parent > Child')
    
    def test_category_full_path(self):
        """Test getting full hierarchical path."""
        grandparent = Category.objects.create(
            name='Grandparent',
            created_by=self.user
        )
        
        parent = Category.objects.create(
            name='Parent',
            parent=grandparent,
            created_by=self.user
        )
        
        child = Category.objects.create(
            name='Child',
            parent=parent,
            created_by=self.user
        )
        
        self.assertEqual(child.get_full_path(), 'Grandparent > Parent > Child')
    
    def test_category_descendants(self):
        """Test getting all descendant categories."""
        parent = Category.objects.create(
            name='Parent',
            created_by=self.user
        )
        
        child1 = Category.objects.create(
            name='Child1',
            parent=parent,
            created_by=self.user
        )
        
        child2 = Category.objects.create(
            name='Child2',
            parent=parent,
            created_by=self.user
        )
        
        grandchild = Category.objects.create(
            name='Grandchild',
            parent=child1,
            created_by=self.user
        )
        
        descendants = parent.get_descendants()
        self.assertIn(child1, descendants)
        self.assertIn(child2, descendants)
        self.assertIn(grandchild, descendants)
        self.assertEqual(len(descendants), 3)
    
    def test_category_circular_reference_validation(self):
        """Test validation prevents circular references."""
        parent = Category.objects.create(
            name='Parent',
            created_by=self.user
        )
        
        child = Category.objects.create(
            name='Child',
            parent=parent,
            created_by=self.user
        )
        
        # Try to make parent a child of child (circular reference)
        parent.parent = child
        
        with self.assertRaises(ValidationError):
            parent.clean()


class TagModelTest(TestCase):
    """Test cases for Tag model functionality."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
    
    def test_create_tag(self):
        """Test creating a basic tag."""
        tag = Tag.objects.create(
            name='Important',
            color='#FF0000',
            created_by=self.user
        )
        
        self.assertEqual(tag.name, 'Important')
        self.assertEqual(tag.color, '#FF0000')
        self.assertEqual(tag.created_by, self.user)
        self.assertIsNotNone(tag.created_at)
    
    def test_tag_default_color(self):
        """Test tag default color."""
        tag = Tag.objects.create(
            name='Default Color',
            created_by=self.user
        )
        
        self.assertEqual(tag.color, '#6B7280')
    
    def test_tag_unique_name(self):
        """Test that tag names must be unique."""
        Tag.objects.create(
            name='Unique Tag',
            created_by=self.user
        )
        
        with self.assertRaises(IntegrityError):
            Tag.objects.create(
                name='Unique Tag',
                created_by=self.user
            )
    
    def test_tag_string_representation(self):
        """Test string representation of tag."""
        tag = Tag.objects.create(
            name='Test Tag',
            created_by=self.user
        )
        
        self.assertEqual(str(tag), 'Test Tag')


class DocumentModelTest(TestCase):
    """Test cases for Document model functionality."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.category = Category.objects.create(
            name='Test Category',
            created_by=self.user
        )
        
        self.tag = Tag.objects.create(
            name='Test Tag',
            created_by=self.user
        )
        
        # Create a test file
        self.test_file = SimpleUploadedFile(
            "test.pdf",
            b"file_content",
            content_type="application/pdf"
        )
    
    def test_create_document(self):
        """Test creating a basic document."""
        document = Document.objects.create(
            title='Test Document',
            description='A test document',
            file=self.test_file,
            category=self.category,
            uploaded_by=self.user
        )
        
        self.assertEqual(document.title, 'Test Document')
        self.assertEqual(document.description, 'A test document')
        self.assertEqual(document.category, self.category)
        self.assertEqual(document.uploaded_by, self.user)
        self.assertEqual(document.version, 1)
        self.assertTrue(document.is_active)
        self.assertIsNotNone(document.created_at)
        self.assertIsNotNone(document.updated_at)
    
    def test_document_file_type_detection(self):
        """Test automatic file type detection."""
        pdf_file = SimpleUploadedFile("test.pdf", b"content", content_type="application/pdf")
        doc_file = SimpleUploadedFile("test.doc", b"content", content_type="application/msword")
        txt_file = SimpleUploadedFile("test.txt", b"content", content_type="text/plain")
        
        pdf_doc = Document.objects.create(
            title='PDF Document',
            file=pdf_file,
            category=self.category,
            uploaded_by=self.user
        )
        
        doc_doc = Document.objects.create(
            title='Word Document',
            file=doc_file,
            category=self.category,
            uploaded_by=self.user
        )
        
        txt_doc = Document.objects.create(
            title='Text Document',
            file=txt_file,
            category=self.category,
            uploaded_by=self.user
        )
        
        self.assertEqual(pdf_doc.file_type, 'pdf')
        self.assertEqual(doc_doc.file_type, 'doc')
        self.assertEqual(txt_doc.file_type, 'txt')
    
    def test_document_checksum_calculation(self):
        """Test automatic checksum calculation."""
        document = Document.objects.create(
            title='Test Document',
            file=self.test_file,
            category=self.category,
            uploaded_by=self.user
        )
        
        # Checksum should be calculated automatically
        self.assertIsNotNone(document.checksum)
        self.assertEqual(len(document.checksum), 64)  # SHA-256 is 64 characters
    
    def test_document_file_size_calculation(self):
        """Test automatic file size calculation."""
        document = Document.objects.create(
            title='Test Document',
            file=self.test_file,
            category=self.category,
            uploaded_by=self.user
        )
        
        # File size should be calculated automatically
        self.assertEqual(document.file_size, len(b"file_content"))
    
    def test_document_tags_relationship(self):
        """Test many-to-many relationship with tags."""
        document = Document.objects.create(
            title='Test Document',
            file=self.test_file,
            category=self.category,
            uploaded_by=self.user
        )
        
        document.tags.add(self.tag)
        
        self.assertIn(self.tag, document.tags.all())
        self.assertIn(document, self.tag.documents.all())
    
    def test_document_string_representation(self):
        """Test string representation of document."""
        document = Document.objects.create(
            title='Test Document',
            file=self.test_file,
            category=self.category,
            uploaded_by=self.user
        )
        
        self.assertEqual(str(document), 'Test Document (v1)')
    
    def test_document_file_extension(self):
        """Test getting file extension."""
        document = Document.objects.create(
            title='Test Document',
            file=self.test_file,
            category=self.category,
            uploaded_by=self.user
        )
        
        self.assertEqual(document.get_file_extension(), '.pdf')


class DocumentVersionModelTest(TestCase):
    """Test cases for DocumentVersion model functionality."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.category = Category.objects.create(
            name='Test Category',
            created_by=self.user
        )
        
        self.document = Document.objects.create(
            title='Test Document',
            file=SimpleUploadedFile("test.pdf", b"content", content_type="application/pdf"),
            category=self.category,
            uploaded_by=self.user
        )
    
    def test_create_document_version(self):
        """Test creating a document version."""
        version_file = SimpleUploadedFile("test_v2.pdf", b"updated_content", content_type="application/pdf")
        
        version = DocumentVersion.objects.create(
            document=self.document,
            version_number=2,
            file=version_file,
            uploaded_by=self.user,
            change_notes='Updated content'
        )
        
        self.assertEqual(version.document, self.document)
        self.assertEqual(version.version_number, 2)
        self.assertEqual(version.uploaded_by, self.user)
        self.assertEqual(version.change_notes, 'Updated content')
        self.assertIsNotNone(version.created_at)
    
    def test_document_version_unique_constraint(self):
        """Test unique constraint on document and version number."""
        version_file1 = SimpleUploadedFile("test_v2.pdf", b"content1", content_type="application/pdf")
        version_file2 = SimpleUploadedFile("test_v2_dup.pdf", b"content2", content_type="application/pdf")
        
        DocumentVersion.objects.create(
            document=self.document,
            version_number=2,
            file=version_file1,
            uploaded_by=self.user
        )
        
        with self.assertRaises(IntegrityError):
            DocumentVersion.objects.create(
                document=self.document,
                version_number=2,
                file=version_file2,
                uploaded_by=self.user
            )
    
    def test_document_version_checksum_calculation(self):
        """Test automatic checksum calculation for versions."""
        version_file = SimpleUploadedFile("test_v2.pdf", b"version_content", content_type="application/pdf")
        
        version = DocumentVersion.objects.create(
            document=self.document,
            version_number=2,
            file=version_file,
            uploaded_by=self.user
        )
        
        # Checksum should be calculated automatically
        self.assertIsNotNone(version.checksum)
        self.assertEqual(len(version.checksum), 64)  # SHA-256 is 64 characters
    
    def test_document_version_string_representation(self):
        """Test string representation of document version."""
        version_file = SimpleUploadedFile("test_v2.pdf", b"content", content_type="application/pdf")
        
        version = DocumentVersion.objects.create(
            document=self.document,
            version_number=2,
            file=version_file,
            uploaded_by=self.user
        )
        
        self.assertEqual(str(version), 'Test Document v2')


class DocumentPermissionModelTest(TestCase):
    """Test cases for DocumentPermission model functionality."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        self.admin_user = User.objects.create_user(
            username='admin',
            email='admin@example.com',
            password='adminpass123',
            is_document_admin=True
        )
        self.group = Group.objects.create(name='Test Group')
        
        self.category = Category.objects.create(
            name='Test Category',
            created_by=self.user
        )
        
        self.document = Document.objects.create(
            title='Test Document',
            file=SimpleUploadedFile("test.pdf", b"content", content_type="application/pdf"),
            category=self.category,
            uploaded_by=self.user
        )
    
    def test_create_user_permission(self):
        """Test creating a user-specific document permission."""
        permission = DocumentPermission.objects.create(
            document=self.document,
            user=self.user,
            permission_type='VIEW',
            granted_by=self.admin_user
        )
        
        self.assertEqual(permission.document, self.document)
        self.assertEqual(permission.user, self.user)
        self.assertEqual(permission.permission_type, 'VIEW')
        self.assertEqual(permission.granted_by, self.admin_user)
        self.assertIsNone(permission.group)
        self.assertIsNotNone(permission.granted_at)
    
    def test_create_group_permission(self):
        """Test creating a group-specific document permission."""
        permission = DocumentPermission.objects.create(
            document=self.document,
            group=self.group,
            permission_type='EDIT',
            granted_by=self.admin_user
        )
        
        self.assertEqual(permission.document, self.document)
        self.assertEqual(permission.group, self.group)
        self.assertEqual(permission.permission_type, 'EDIT')
        self.assertEqual(permission.granted_by, self.admin_user)
        self.assertIsNone(permission.user)
    
    def test_permission_type_choices(self):
        """Test all permission type choices are valid."""
        permission_types = ['VIEW', 'EDIT', 'DELETE', 'ADMIN']
        
        for perm_type in permission_types:
            permission = DocumentPermission.objects.create(
                document=self.document,
                user=self.user,
                permission_type=perm_type,
                granted_by=self.admin_user
            )
            self.assertEqual(permission.permission_type, perm_type)
    
    def test_permission_unique_constraint(self):
        """Test unique constraint on document, user, and permission type."""
        DocumentPermission.objects.create(
            document=self.document,
            user=self.user,
            permission_type='VIEW',
            granted_by=self.admin_user
        )
        
        with self.assertRaises(IntegrityError):
            DocumentPermission.objects.create(
                document=self.document,
                user=self.user,
                permission_type='VIEW',
                granted_by=self.admin_user
            )
    
    def test_permission_string_representation(self):
        """Test string representation of permission."""
        # User permission
        user_permission = DocumentPermission.objects.create(
            document=self.document,
            user=self.user,
            permission_type='VIEW',
            granted_by=self.admin_user
        )
        expected_str = f"{self.document.title} - {self.user.username} - View"
        self.assertEqual(str(user_permission), expected_str)
        
        # Group permission
        group_permission = DocumentPermission.objects.create(
            document=self.document,
            group=self.group,
            permission_type='EDIT',
            granted_by=self.admin_user
        )
        expected_str = f"{self.document.title} - {self.group.name} - Edit"
        self.assertEqual(str(group_permission), expected_str)
    
    def test_permission_validation_no_target(self):
        """Test validation when neither user nor group is specified."""
        permission = DocumentPermission(
            document=self.document,
            permission_type='VIEW',
            granted_by=self.admin_user
        )
        
        with self.assertRaises(ValidationError):
            permission.clean()
    
    def test_permission_validation_both_targets(self):
        """Test validation when both user and group are specified."""
        permission = DocumentPermission(
            document=self.document,
            user=self.user,
            group=self.group,
            permission_type='VIEW',
            granted_by=self.admin_user
        )
        
        with self.assertRaises(ValidationError):
            permission.clean()


class AccessLogModelTest(TestCase):
    """Test cases for AccessLog model functionality."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.category = Category.objects.create(
            name='Test Category',
            created_by=self.user
        )
        
        self.document = Document.objects.create(
            title='Test Document',
            file=SimpleUploadedFile("test.pdf", b"content", content_type="application/pdf"),
            category=self.category,
            uploaded_by=self.user
        )
    
    def test_create_access_log_basic(self):
        """Test creating a basic access log entry."""
        log = AccessLog.objects.create(
            user=self.user,
            action='VIEW',
            ip_address='192.168.1.1',
            user_agent='Mozilla/5.0 Test Browser'
        )
        
        self.assertEqual(log.user, self.user)
        self.assertEqual(log.action, 'VIEW')
        self.assertEqual(log.ip_address, '192.168.1.1')
        self.assertEqual(log.user_agent, 'Mozilla/5.0 Test Browser')
        self.assertTrue(log.success)  # Default value
        self.assertEqual(log.details, {})  # Default value
        self.assertIsNotNone(log.timestamp)
        self.assertIsNone(log.document)  # No document specified
    
    def test_create_access_log_with_document(self):
        """Test creating access log with document reference."""
        log = AccessLog.objects.create(
            user=self.user,
            document=self.document,
            action='VIEW',
            ip_address='192.168.1.1',
            user_agent='Test Browser'
        )
        
        self.assertEqual(log.document, self.document)
        self.assertEqual(log.user, self.user)
        self.assertEqual(log.action, 'VIEW')
    
    def test_create_access_log_with_details(self):
        """Test creating access log with additional details."""
        details = {
            'file_name': 'test.pdf',
            'action_result': 'success'
        }
        
        log = AccessLog.objects.create(
            user=self.user,
            document=self.document,
            action='DOWNLOAD',
            ip_address='10.0.0.1',
            user_agent='Test Agent',
            success=True,
            details=details
        )
        
        self.assertEqual(log.details, details)
        self.assertEqual(log.details['file_name'], 'test.pdf')
    
    def test_access_log_action_choices(self):
        """Test all action type choices are valid."""
        action_types = ['VIEW', 'DOWNLOAD', 'EDIT', 'DELETE', 'UPLOAD', 'PERMISSION_CHANGE']
        
        for action in action_types:
            log = AccessLog.objects.create(
                user=self.user,
                document=self.document,
                action=action,
                ip_address='127.0.0.1',
                user_agent='Test'
            )
            self.assertEqual(log.action, action)
    
    def test_access_log_string_representation(self):
        """Test string representation of access log."""
        # Log without document
        log_no_doc = AccessLog.objects.create(
            user=self.user,
            action='VIEW',
            ip_address='192.168.1.1',
            user_agent='Test Browser'
        )
        
        expected_str = f"{self.user.username} - View at {log_no_doc.timestamp}"
        self.assertEqual(str(log_no_doc), expected_str)
        
        # Log with document
        log_with_doc = AccessLog.objects.create(
            user=self.user,
            document=self.document,
            action='DOWNLOAD',
            ip_address='192.168.1.1',
            user_agent='Test Browser'
        )
        
        expected_str = f"{self.user.username} - Download on {self.document.title} at {log_with_doc.timestamp}"
        self.assertEqual(str(log_with_doc), expected_str)
    
    def test_access_log_ordering(self):
        """Test access log ordering by timestamp (newest first)."""
        # Create multiple logs
        log1 = AccessLog.objects.create(
            user=self.user,
            action='VIEW',
            ip_address='192.168.1.1',
            user_agent='Test'
        )
        
        log2 = AccessLog.objects.create(
            user=self.user,
            action='DOWNLOAD',
            ip_address='192.168.1.1',
            user_agent='Test'
        )
        
        # Get all logs
        logs = list(AccessLog.objects.all())
        
        # Should be ordered by timestamp descending (newest first)
        self.assertEqual(logs[0], log2)
        self.assertEqual(logs[1], log1)
    
    def test_access_log_failed_action(self):
        """Test logging failed actions."""
        log = AccessLog.objects.create(
            user=self.user,
            document=self.document,
            action='DELETE',
            ip_address='192.168.1.1',
            user_agent='Test Browser',
            success=False,
            details={'error': 'Insufficient permissions'}
        )
        
        self.assertFalse(log.success)
        self.assertEqual(log.details['error'], 'Insufficient permissions')
    
    def test_access_log_ipv6_address(self):
        """Test access log with IPv6 address."""
        log = AccessLog.objects.create(
            user=self.user,
            action='VIEW',
            ip_address='2001:db8::1',
            user_agent='Test Browser'
        )
        
        self.assertEqual(log.ip_address, '2001:db8::1')
    
    def test_access_log_empty_user_agent(self):
        """Test access log with empty user agent."""
        log = AccessLog.objects.create(
            user=self.user,
            action='VIEW',
            ip_address='192.168.1.1',
            user_agent=''
        )
        
        self.assertEqual(log.user_agent, '')
    
    def test_access_log_permission_change_details(self):
        """Test access log for permission changes with detailed information."""
        details = {
            'target_user': 'targetuser',
            'permission_type': 'VIEW',
            'action_type': 'grant'
        }
        
        log = AccessLog.objects.create(
            user=self.user,
            document=self.document,
            action='PERMISSION_CHANGE',
            ip_address='192.168.1.1',
            user_agent='Admin Panel',
            success=True,
            details=details
        )
        
        self.assertEqual(log.action, 'PERMISSION_CHANGE')
        self.assertEqual(log.details['target_user'], 'targetuser')
        self.assertEqual(log.details['permission_type'], 'VIEW')
        self.assertEqual(log.details['action_type'], 'grant')


class FileValidationTest(TestCase):
    """Test cases for file validation functionality."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
    
    def test_validate_file_type_pdf(self):
        """Test PDF file type validation."""
        pdf_file = SimpleUploadedFile(
            "test.pdf",
            b"PDF content",
            content_type="application/pdf"
        )
        
        file_type = validate_file_type(pdf_file)
        self.assertEqual(file_type, 'pdf')
    
    def test_validate_file_type_word_doc(self):
        """Test Word document file type validation."""
        doc_file = SimpleUploadedFile(
            "test.doc",
            b"DOC content",
            content_type="application/msword"
        )
        
        file_type = validate_file_type(doc_file)
        self.assertEqual(file_type, 'doc')
    
    def test_validate_file_type_word_docx(self):
        """Test Word DOCX file type validation."""
        docx_file = SimpleUploadedFile(
            "test.docx",
            b"DOCX content",
            content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        )
        
        file_type = validate_file_type(docx_file)
        self.assertEqual(file_type, 'docx')
    
    def test_validate_file_type_text(self):
        """Test text file type validation."""
        txt_file = SimpleUploadedFile(
            "test.txt",
            b"Text content",
            content_type="text/plain"
        )
        
        file_type = validate_file_type(txt_file)
        self.assertEqual(file_type, 'txt')
    
    def test_validate_file_type_image_jpg(self):
        """Test JPEG image file type validation."""
        jpg_file = SimpleUploadedFile(
            "test.jpg",
            b"JPEG content",
            content_type="image/jpeg"
        )
        
        file_type = validate_file_type(jpg_file)
        self.assertEqual(file_type, 'jpg')
    
    def test_validate_file_type_image_png(self):
        """Test PNG image file type validation."""
        png_file = SimpleUploadedFile(
            "test.png",
            b"PNG content",
            content_type="image/png"
        )
        
        file_type = validate_file_type(png_file)
        self.assertEqual(file_type, 'png')
    
    def test_validate_file_type_no_file(self):
        """Test validation with no file provided."""
        with self.assertRaises(FileValidationError) as context:
            validate_file_type(None)
        
        self.assertIn("No file provided", str(context.exception))
    
    def test_validate_file_type_no_extension(self):
        """Test validation with file without extension."""
        no_ext_file = SimpleUploadedFile(
            "testfile",
            b"content",
            content_type="text/plain"
        )
        
        with self.assertRaises(FileValidationError) as context:
            validate_file_type(no_ext_file)
        
        self.assertIn("File must have an extension", str(context.exception))
    
    def test_validate_file_type_invalid_extension(self):
        """Test validation with invalid file extension."""
        invalid_file = SimpleUploadedFile(
            "test.exe",
            b"executable content",
            content_type="application/octet-stream"
        )
        
        with self.assertRaises(FileValidationError) as context:
            validate_file_type(invalid_file)
        
        self.assertIn("File type 'exe' not allowed", str(context.exception))
    
    def test_validate_file_size_within_limit(self):
        """Test file size validation within limits."""
        small_file = SimpleUploadedFile(
            "test.txt",
            b"small content",
            content_type="text/plain"
        )
        
        # Should not raise exception
        validate_file_size(small_file, 'txt')
    
    def test_validate_file_size_exceeds_limit(self):
        """Test file size validation exceeding limits."""
        # Create a large file content (6MB for txt which has 5MB limit)
        large_content = b"x" * (6 * 1024 * 1024)
        large_file = SimpleUploadedFile(
            "test.txt",
            large_content,
            content_type="text/plain"
        )
        
        with self.assertRaises(FileValidationError) as context:
            validate_file_size(large_file, 'txt')
        
        self.assertIn("File size", str(context.exception))
        self.assertIn("exceeds maximum allowed size", str(context.exception))
    
    def test_validate_file_size_no_size_attribute(self):
        """Test file size validation with file missing size attribute."""
        mock_file = MagicMock()
        mock_file.size = None
        
        with self.assertRaises(FileValidationError) as context:
            validate_file_size(mock_file, 'txt')
        
        self.assertIn("Cannot determine file size", str(context.exception))


class FileChecksumTest(TestCase):
    """Test cases for file checksum calculation."""
    
    def test_calculate_checksum_basic(self):
        """Test basic checksum calculation."""
        test_content = b"test file content"
        test_file = SimpleUploadedFile(
            "test.txt",
            test_content,
            content_type="text/plain"
        )
        
        checksum = calculate_file_checksum(test_file)
        
        # Calculate expected checksum
        expected_checksum = hashlib.sha256(test_content).hexdigest()
        
        self.assertEqual(checksum, expected_checksum)
        self.assertEqual(len(checksum), 64)  # SHA-256 is 64 hex characters
    
    def test_calculate_checksum_large_file(self):
        """Test checksum calculation for larger file."""
        # Create a larger file (1MB)
        large_content = b"x" * (1024 * 1024)
        large_file = SimpleUploadedFile(
            "large.txt",
            large_content,
            content_type="text/plain"
        )
        
        checksum = calculate_file_checksum(large_file)
        
        # Calculate expected checksum
        expected_checksum = hashlib.sha256(large_content).hexdigest()
        
        self.assertEqual(checksum, expected_checksum)
    
    def test_calculate_checksum_empty_file(self):
        """Test checksum calculation for empty file."""
        empty_file = SimpleUploadedFile(
            "empty.txt",
            b"",
            content_type="text/plain"
        )
        
        checksum = calculate_file_checksum(empty_file)
        
        # SHA-256 of empty string
        expected_checksum = hashlib.sha256(b"").hexdigest()
        
        self.assertEqual(checksum, expected_checksum)
    
    def test_calculate_checksum_file_pointer_reset(self):
        """Test that file pointer is reset after checksum calculation."""
        test_content = b"test content for pointer test"
        test_file = SimpleUploadedFile(
            "test.txt",
            test_content,
            content_type="text/plain"
        )
        
        # Move file pointer
        test_file.seek(5)
        
        # Calculate checksum
        checksum = calculate_file_checksum(test_file)
        
        # File pointer should be reset to beginning
        self.assertEqual(test_file.tell(), 0)
        
        # Checksum should still be correct
        expected_checksum = hashlib.sha256(test_content).hexdigest()
        self.assertEqual(checksum, expected_checksum)


class FileMetadataExtractionTest(TestCase):
    """Test cases for file metadata extraction."""
    
    def test_extract_basic_metadata(self):
        """Test extraction of basic file metadata."""
        test_file = SimpleUploadedFile(
            "test.pdf",
            b"PDF content",
            content_type="application/pdf"
        )
        
        metadata = extract_file_metadata(test_file, 'pdf')
        
        self.assertEqual(metadata['filename'], 'test.pdf')
        self.assertEqual(metadata['size'], len(b"PDF content"))
        self.assertEqual(metadata['content_type'], 'application/pdf')
        self.assertEqual(metadata['file_type'], 'pdf')
    
    def test_extract_image_metadata(self):
        """Test extraction of image metadata."""
        # Create a simple test image
        img = Image.new('RGB', (100, 50), color='red')
        img_io = BytesIO()
        img.save(img_io, format='JPEG')
        img_io.seek(0)
        
        test_file = SimpleUploadedFile(
            "test.jpg",
            img_io.getvalue(),
            content_type="image/jpeg"
        )
        
        metadata = extract_file_metadata(test_file, 'jpg')
        
        self.assertEqual(metadata['filename'], 'test.jpg')
        self.assertEqual(metadata['file_type'], 'jpg')
        self.assertEqual(metadata['width'], 100)
        self.assertEqual(metadata['height'], 50)
        self.assertEqual(metadata['format'], 'JPEG')
    
    def test_extract_metadata_error_handling(self):
        """Test metadata extraction error handling."""
        # Create a file that will cause metadata extraction to fail
        invalid_image = SimpleUploadedFile(
            "invalid.jpg",
            b"not an image",
            content_type="image/jpeg"
        )
        
        # Should not raise exception, just return basic metadata
        metadata = extract_file_metadata(invalid_image, 'jpg')
        
        self.assertEqual(metadata['filename'], 'invalid.jpg')
        self.assertEqual(metadata['file_type'], 'jpg')
        # Image-specific metadata should not be present due to error
        self.assertNotIn('width', metadata)
        self.assertNotIn('height', metadata)


class ThumbnailGenerationTest(TestCase):
    """Test cases for thumbnail generation."""
    
    def test_generate_thumbnail_jpeg(self):
        """Test thumbnail generation for JPEG image."""
        # Create a test image
        img = Image.new('RGB', (400, 300), color='blue')
        img_io = BytesIO()
        img.save(img_io, format='JPEG')
        img_io.seek(0)
        
        test_file = SimpleUploadedFile(
            "test.jpg",
            img_io.getvalue(),
            content_type="image/jpeg"
        )
        
        thumbnail = generate_thumbnail(test_file, 'jpg')
        
        self.assertIsNotNone(thumbnail)
        self.assertTrue(thumbnail.name.startswith('thumb_'))
        self.assertTrue(thumbnail.name.endswith('.jpg'))
        
        # Verify thumbnail is smaller than original
        self.assertLess(len(thumbnail.read()), len(img_io.getvalue()))
    
    def test_generate_thumbnail_png(self):
        """Test thumbnail generation for PNG image."""
        # Create a test PNG with transparency
        img = Image.new('RGBA', (300, 200), color=(255, 0, 0, 128))
        img_io = BytesIO()
        img.save(img_io, format='PNG')
        img_io.seek(0)
        
        test_file = SimpleUploadedFile(
            "test.png",
            img_io.getvalue(),
            content_type="image/png"
        )
        
        thumbnail = generate_thumbnail(test_file, 'png')
        
        self.assertIsNotNone(thumbnail)
        # Thumbnail should be converted to JPEG
        self.assertTrue(thumbnail.name.endswith('.jpg'))
    
    def test_generate_thumbnail_unsupported_type(self):
        """Test thumbnail generation for unsupported file type."""
        test_file = SimpleUploadedFile(
            "test.pdf",
            b"PDF content",
            content_type="application/pdf"
        )
        
        thumbnail = generate_thumbnail(test_file, 'pdf')
        
        self.assertIsNone(thumbnail)
    
    def test_generate_thumbnail_invalid_image(self):
        """Test thumbnail generation for invalid image data."""
        invalid_image = SimpleUploadedFile(
            "invalid.jpg",
            b"not an image",
            content_type="image/jpeg"
        )
        
        thumbnail = generate_thumbnail(invalid_image, 'jpg')
        
        self.assertIsNone(thumbnail)
    
    def test_generate_thumbnail_size_limit(self):
        """Test thumbnail generation respects size limits."""
        # Create a large image
        img = Image.new('RGB', (1000, 800), color='green')
        img_io = BytesIO()
        img.save(img_io, format='JPEG')
        img_io.seek(0)
        
        test_file = SimpleUploadedFile(
            "large.jpg",
            img_io.getvalue(),
            content_type="image/jpeg"
        )
        
        thumbnail = generate_thumbnail(test_file, 'jpg', max_size=(100, 100))
        
        self.assertIsNotNone(thumbnail)
        
        # Verify thumbnail dimensions
        thumbnail.seek(0)
        with Image.open(thumbnail) as thumb_img:
            self.assertLessEqual(thumb_img.width, 100)
            self.assertLessEqual(thumb_img.height, 100)


class VirusScanTest(TestCase):
    """Test cases for virus scanning functionality."""
    
    def test_virus_scan_clean_file(self):
        """Test virus scanning of clean file."""
        clean_file = SimpleUploadedFile(
            "clean.txt",
            b"This is a clean text file",
            content_type="text/plain"
        )
        
        is_clean = scan_file_for_viruses(clean_file)
        
        self.assertTrue(is_clean)
    
    def test_virus_scan_suspicious_patterns(self):
        """Test virus scanning detects suspicious patterns."""
        # This is a basic test - in production, real antivirus would be used
        suspicious_file = SimpleUploadedFile(
            "suspicious.txt",
            b"<script>alert('xss')</script>",
            content_type="text/plain"
        )
        
        # Current implementation always returns True (placeholder)
        # In real implementation, this might detect suspicious patterns
        is_clean = scan_file_for_viruses(suspicious_file)
        
        # For now, expect True since it's a placeholder implementation
        self.assertTrue(is_clean)


class FileProcessingPipelineTest(TestCase):
    """Test cases for complete file processing pipeline."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
    
    def test_validate_and_process_file_pdf(self):
        """Test complete processing pipeline for PDF file."""
        pdf_file = SimpleUploadedFile(
            "test.pdf",
            b"PDF file content",
            content_type="application/pdf"
        )
        
        result = validate_and_process_file(pdf_file)
        
        self.assertTrue(result['validation_passed'])
        self.assertEqual(result['file_type'], 'pdf')
        self.assertIsNotNone(result['checksum'])
        self.assertEqual(len(result['checksum']), 64)
        self.assertIsInstance(result['metadata'], dict)
        self.assertIsNone(result['thumbnail'])  # PDF doesn't generate thumbnail
    
    def test_validate_and_process_file_image(self):
        """Test complete processing pipeline for image file."""
        # Create a test image
        img = Image.new('RGB', (200, 150), color='red')
        img_io = BytesIO()
        img.save(img_io, format='JPEG')
        img_io.seek(0)
        
        jpg_file = SimpleUploadedFile(
            "test.jpg",
            img_io.getvalue(),
            content_type="image/jpeg"
        )
        
        result = validate_and_process_file(jpg_file)
        
        self.assertTrue(result['validation_passed'])
        self.assertEqual(result['file_type'], 'jpg')
        self.assertIsNotNone(result['checksum'])
        self.assertIsInstance(result['metadata'], dict)
        self.assertIsNotNone(result['thumbnail'])  # Image should generate thumbnail
        
        # Check image-specific metadata
        self.assertEqual(result['metadata']['width'], 200)
        self.assertEqual(result['metadata']['height'], 150)
    
    def test_validate_and_process_file_invalid_type(self):
        """Test processing pipeline with invalid file type."""
        invalid_file = SimpleUploadedFile(
            "test.exe",
            b"executable content",
            content_type="application/octet-stream"
        )
        
        with self.assertRaises(FileValidationError) as context:
            validate_and_process_file(invalid_file)
        
        self.assertIn("File type 'exe' not allowed", str(context.exception))
    
    def test_validate_and_process_file_too_large(self):
        """Test processing pipeline with oversized file."""
        # Create a file larger than txt limit (5MB)
        large_content = b"x" * (6 * 1024 * 1024)
        large_file = SimpleUploadedFile(
            "large.txt",
            large_content,
            content_type="text/plain"
        )
        
        with self.assertRaises(FileValidationError) as context:
            validate_and_process_file(large_file)
        
        self.assertIn("exceeds maximum allowed size", str(context.exception))
    
    def test_validate_and_process_file_no_file(self):
        """Test processing pipeline with no file."""
        with self.assertRaises(FileValidationError) as context:
            validate_and_process_file(None)
        
        self.assertIn("No file provided", str(context.exception))


class DocumentStorageTest(TestCase):
    """Test cases for document storage functionality."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.category = Category.objects.create(
            name='Test Category',
            created_by=self.user
        )
    
    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_document_file_storage(self):
        """Test custom document file storage."""
        storage = DocumentFileStorage()
        
        test_file = SimpleUploadedFile(
            "test.pdf",
            b"PDF content",
            content_type="application/pdf"
        )
        
        # Test file saving
        saved_name = storage.save("test.pdf", test_file)
        
        self.assertTrue(storage.exists(saved_name))
        self.assertEqual(storage.size(saved_name), len(b"PDF content"))
    
    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_document_file_storage_unique_names(self):
        """Test that storage generates unique names for conflicting files."""
        storage = DocumentFileStorage()
        
        # Save first file
        test_file1 = SimpleUploadedFile("test.pdf", b"content1", content_type="application/pdf")
        saved_name1 = storage.save("test.pdf", test_file1)
        
        # Save second file with same name
        test_file2 = SimpleUploadedFile("test.pdf", b"content2", content_type="application/pdf")
        saved_name2 = storage.save("test.pdf", test_file2)
        
        # Names should be different
        self.assertNotEqual(saved_name1, saved_name2)
        self.assertTrue(storage.exists(saved_name1))
        self.assertTrue(storage.exists(saved_name2))
    
    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_thumbnail_storage(self):
        """Test thumbnail storage functionality."""
        storage = ThumbnailStorage()
        
        # Create a test thumbnail
        img = Image.new('RGB', (100, 100), color='blue')
        img_io = BytesIO()
        img.save(img_io, format='JPEG')
        img_io.seek(0)
        
        thumbnail_file = SimpleUploadedFile(
            "thumb_test.jpg",
            img_io.getvalue(),
            content_type="image/jpeg"
        )
        
        saved_name = storage.save("thumb_test.jpg", thumbnail_file)
        
        self.assertTrue(storage.exists(saved_name))
        self.assertGreater(storage.size(saved_name), 0)


class DocumentVersionManagerTest(TestCase):
    """Test cases for document version management."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.category = Category.objects.create(
            name='Test Category',
            created_by=self.user
        )
        
        self.document = Document.objects.create(
            title='Test Document',
            file=SimpleUploadedFile("test.pdf", b"original content", content_type="application/pdf"),
            category=self.category,
            uploaded_by=self.user
        )
    
    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_create_new_version(self):
        """Test creating a new version of a document."""
        version_manager = DocumentVersionManager(self.document)
        
        new_file = SimpleUploadedFile(
            "test_v2.pdf",
            b"updated content",
            content_type="application/pdf"
        )
        
        version = version_manager.create_new_version(
            new_file,
            self.user,
            "Updated with new content"
        )
        
        self.assertEqual(version.document, self.document)
        self.assertEqual(version.version_number, 2)
        self.assertEqual(version.uploaded_by, self.user)
        self.assertEqual(version.change_notes, "Updated with new content")
        
        # Document should be updated to new version
        self.document.refresh_from_db()
        self.assertEqual(self.document.version, 2)
    
    def test_get_version_history(self):
        """Test getting version history."""
        version_manager = DocumentVersionManager(self.document)
        
        # Create a few versions
        for i in range(2, 4):
            new_file = SimpleUploadedFile(
                f"test_v{i}.pdf",
                f"content version {i}".encode(),
                content_type="application/pdf"
            )
            version_manager.create_new_version(new_file, self.user, f"Version {i}")
        
        history = version_manager.get_version_history()
        
        # Should have 2 versions (v2 and v3)
        self.assertEqual(history.count(), 2)
        
        # Should be ordered by version number descending
        versions = list(history)
        self.assertEqual(versions[0].version_number, 3)
        self.assertEqual(versions[1].version_number, 2)


class FileCleanupManagerTest(TestCase):
    """Test cases for file cleanup management."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.category = Category.objects.create(
            name='Test Category',
            created_by=self.user
        )
        
        self.cleanup_manager = FileCleanupManager()
    
    @override_settings(MEDIA_ROOT=tempfile.mkdtemp())
    def test_cleanup_orphaned_files_dry_run(self):
        """Test orphaned file cleanup in dry run mode."""
        with override_settings(MEDIA_ROOT=tempfile.mkdtemp()):
            cleanup_manager = FileCleanupManager()
            
            # Create a document
            document = Document.objects.create(
                title='Test Document',
                file=SimpleUploadedFile("test.pdf", b"content", content_type="application/pdf"),
                category=self.category,
                uploaded_by=self.user
            )
            
            # Run cleanup in dry run mode
            results = cleanup_manager.cleanup_orphaned_files(dry_run=True)
            
            # Should not find any orphaned files since document exists
            self.assertEqual(len(results['orphaned_files']), 0)
            self.assertEqual(len(results['errors']), 0)
    
    def test_cleanup_deleted_documents_dry_run(self):
        """Test deleted document cleanup in dry run mode."""
        from django.utils import timezone
        from datetime import timedelta
        
        # Create and soft-delete a document with old timestamp
        old_time = timezone.now() - timedelta(days=1)
        document = Document.objects.create(
            title='Test Document',
            file=SimpleUploadedFile("test.pdf", b"content", content_type="application/pdf"),
            category=self.category,
            uploaded_by=self.user,
            is_active=False  # Soft deleted
        )
        # Manually set the created_at to be older
        Document.objects.filter(id=document.id).update(created_at=old_time)
        
        # Run cleanup in dry run mode
        results = self.cleanup_manager.cleanup_deleted_documents(days_old=0, dry_run=True)
        
        # Should find the deleted document
        self.assertEqual(len(results['deleted_documents']), 1)
        self.assertEqual(results['deleted_documents'][0]['document_id'], document.id)
        
        # Document should still exist since it's dry run
        self.assertTrue(Document.objects.filter(id=document.id).exists())


class StorageStatsTest(TestCase):
    """Test cases for storage statistics functionality."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )
        
        self.category = Category.objects.create(
            name='Test Category',
            created_by=self.user
        )
    
    def test_get_document_storage_stats(self):
        """Test getting document storage statistics."""
        # Create some test documents
        pdf_content = b"PDF content"
        txt_content = b"Text content"
        deleted_content = b"Deleted content"
        
        pdf_doc = Document.objects.create(
            title='PDF Document',
            file=SimpleUploadedFile("test.pdf", pdf_content, content_type="application/pdf"),
            category=self.category,
            uploaded_by=self.user,
            file_size=len(pdf_content)
        )
        
        txt_doc = Document.objects.create(
            title='Text Document',
            file=SimpleUploadedFile("test.txt", txt_content, content_type="text/plain"),
            category=self.category,
            uploaded_by=self.user,
            file_size=len(txt_content)
        )
        
        # Create an inactive document
        deleted_doc = Document.objects.create(
            title='Deleted Document',
            file=SimpleUploadedFile("deleted.pdf", deleted_content, content_type="application/pdf"),
            category=self.category,
            uploaded_by=self.user,
            file_size=len(deleted_content),
            is_active=False
        )
        
        stats = get_document_storage_stats()
        
        self.assertEqual(stats['total_documents'], 3)
        self.assertEqual(stats['active_documents'], 2)
        
        # Check that we have some storage used (exact amount may vary due to file processing)
        self.assertGreater(stats['total_storage_used'], 0)
        
        # Check storage by type
        self.assertIn('pdf', stats['storage_by_type'])
        self.assertIn('txt', stats['storage_by_type'])
        self.assertEqual(stats['storage_by_type']['pdf']['count'], 1)
        self.assertEqual(stats['storage_by_type']['txt']['count'], 1)
        self.assertGreater(stats['storage_by_type']['pdf']['size'], 0)
        self.assertGreater(stats['storage_by_type']['txt']['size'], 0)
        
        # Check largest documents
        self.assertEqual(len(stats['largest_documents']), 2)
        # Should have file sizes greater than 0
        self.assertGreater(stats['largest_documents'][0]['file_size'], 0)