# Electronic Document Management System - Design Document

## Overview

The Electronic Document Management System (EDMS) is a Django-based web application that provides secure document storage, management, and retrieval capabilities. The system follows a Model-View-Controller (MVC) architecture pattern with Django's MVT (Model-View-Template) implementation, utilizing PostgreSQL for data persistence, Redis for caching, and Elasticsearch for advanced search functionality.

The frontend leverages TailwindCSS for responsive design and AJAX for dynamic user interactions, ensuring a modern and efficient user experience across all devices.

## Architecture

### System Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        WB[Web Browser]
        MB[Mobile Browser]
    end
    
    subgraph "Application Layer"
        LB[Load Balancer/Nginx]
        DJ[Django Application Server]
        subgraph "Django Components"
            AUTH[Authentication Module]
            DOC[Document Management]
            SEARCH[Search Module]
            API[REST API]
        end
    end
    
    subgraph "Data Layer"
        PG[(PostgreSQL Database)]
        ES[(Elasticsearch)]
        FS[File Storage System]
        RD[(Redis Cache)]
    end
    
    WB --> LB
    MB --> LB
    LB --> DJ
    DJ --> AUTH
    DJ --> DOC
    DJ --> SEARCH
    DJ --> API
    
    AUTH --> PG
    DOC --> PG
    DOC --> FS
    SEARCH --> ES
    DJ --> RD
```

### Technology Stack

- **Backend Framework**: Django 4.2+ with Django REST Framework
- **Database**: PostgreSQL 14+ for relational data
- **Search Engine**: Elasticsearch 8.x for full-text search and indexing
- **Cache**: Redis 7.x for session management and query caching
- **File Storage**: Local filesystem with configurable cloud storage support
- **Frontend**: HTML5, TailwindCSS 3.x, JavaScript ES6+, AJAX
- **Web Server**: Nginx for production deployment
- **Authentication**: Django's built-in authentication with custom permissions

## Components and Interfaces

### Core Models

#### User Management
```python
# User model extends Django's AbstractUser
class CustomUser(AbstractUser):
    department = models.CharField(max_length=100)
    role = models.CharField(max_length=50, choices=USER_ROLES)
    is_document_admin = models.BooleanField(default=False)

class UserProfile:
    - user: OneToOneField to CustomUser
    - avatar: ImageField
    - preferences: JSONField for UI preferences
```

#### Document Management
```python
class Category:
    - name: CharField (unique)
    - description: TextField
    - parent: ForeignKey (self, for hierarchy)
    - created_by: ForeignKey to User
    - permissions: ManyToManyField to Permission

class Document:
    - title: CharField
    - description: TextField
    - file: FileField with custom upload path
    - file_type: CharField (auto-detected)
    - file_size: BigIntegerField
    - checksum: CharField (for integrity verification)
    - category: ForeignKey to Category
    - tags: ManyToManyField to Tag
    - uploaded_by: ForeignKey to User
    - created_at: DateTimeField
    - updated_at: DateTimeField
    - version: PositiveIntegerField
    - is_active: BooleanField

class DocumentVersion:
    - document: ForeignKey to Document
    - version_number: PositiveIntegerField
    - file: FileField
    - uploaded_by: ForeignKey to User
    - created_at: DateTimeField
    - change_notes: TextField
```

#### Access Control
```python
class DocumentPermission:
    - document: ForeignKey to Document
    - user: ForeignKey to User (nullable)
    - group: ForeignKey to Group (nullable)
    - permission_type: CharField (VIEW, EDIT, DELETE, ADMIN)
    - granted_by: ForeignKey to User
    - granted_at: DateTimeField

class AccessLog:
    - user: ForeignKey to User
    - document: ForeignKey to Document
    - action: CharField (VIEW, DOWNLOAD, EDIT, DELETE)
    - timestamp: DateTimeField
    - ip_address: GenericIPAddressField
    - user_agent: TextField
```

### API Interfaces

#### Document Management API
```python
# RESTful API endpoints
/api/v1/documents/
    GET: List documents with pagination and filtering
    POST: Upload new document

/api/v1/documents/{id}/
    GET: Retrieve document details
    PUT: Update document metadata
    DELETE: Soft delete document

/api/v1/documents/{id}/download/
    GET: Download document file (with permission check)

/api/v1/documents/{id}/permissions/
    GET: List document permissions
    POST: Grant new permission
    DELETE: Revoke permission
```

#### Search API
```python
/api/v1/search/
    GET: Search documents with query parameters
    - q: search query
    - category: filter by category
    - file_type: filter by file type
    - date_from/date_to: date range filter
    - tags: filter by tags
    - page: pagination
```

### Frontend Components

#### Upload Interface
- Drag-and-drop file upload zone
- Progress bars for upload status
- File type validation and preview
- Metadata input forms (category, tags, description)
- Bulk upload capability

#### Document Browser
- Tree view for category hierarchy
- Grid/list view toggle for documents
- Sorting and filtering controls
- Pagination for large document sets
- Quick preview modal

#### Search Interface
- Advanced search form with filters
- Auto-complete for tags and categories
- Search result highlighting
- Faceted search with result counts
- Search history and saved searches

## Data Models

### Database Schema Design

#### Core Tables
1. **auth_user** (Django's built-in User model extended)
2. **documents_category** - Hierarchical category structure
3. **documents_document** - Main document metadata
4. **documents_documentversion** - Version history
5. **documents_documentpermission** - Access control matrix
6. **documents_accesslog** - Audit trail
7. **documents_tag** - Document tagging system

#### Relationships
- Users can have multiple documents (1:N)
- Documents belong to one category (N:1)
- Documents can have multiple tags (N:M)
- Documents can have multiple versions (1:N)
- Users can have multiple permissions per document (N:M through DocumentPermission)

### File Storage Strategy

#### File Organization
```
media/
├── documents/
│   ├── 2024/
│   │   ├── 01/
│   │   │   ├── user_123/
│   │   │   │   ├── original_filename_uuid.pdf
│   │   │   │   └── thumbnails/
│   │   │   │       └── original_filename_uuid_thumb.jpg
```

#### File Processing Pipeline
1. **Upload Validation**: File type, size, virus scanning
2. **Metadata Extraction**: Title, author, creation date from file properties
3. **Thumbnail Generation**: For PDFs and images
4. **Content Indexing**: Extract text content for Elasticsearch
5. **Checksum Calculation**: For integrity verification
6. **Storage**: Save to configured storage backend

## Error Handling

### Exception Handling Strategy

#### File Upload Errors
- **FileTypeNotAllowed**: Return 400 with supported file types
- **FileSizeExceeded**: Return 413 with size limits
- **StorageError**: Return 500 with retry instructions
- **VirusDetected**: Return 422 with security message

#### Permission Errors
- **InsufficientPermissions**: Return 403 with required permission level
- **DocumentNotFound**: Return 404 with search suggestions
- **AccessDenied**: Log attempt and return 403

#### Search Errors
- **SearchServiceUnavailable**: Fallback to database search with limited functionality
- **InvalidSearchQuery**: Return 400 with query syntax help
- **SearchTimeout**: Return 408 with simplified search suggestion

### Logging and Monitoring

#### Application Logging
```python
# Structured logging configuration
LOGGING = {
    'version': 1,
    'handlers': {
        'file': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': 'logs/edms.log',
            'maxBytes': 10485760,  # 10MB
            'backupCount': 5,
        },
        'security': {
            'class': 'logging.handlers.RotatingFileHandler',
            'filename': 'logs/security.log',
        }
    },
    'loggers': {
        'edms.security': {'handlers': ['security'], 'level': 'INFO'},
        'edms.documents': {'handlers': ['file'], 'level': 'DEBUG'},
    }
}
```

#### Monitoring Metrics
- Document upload success/failure rates
- Search query performance and results quality
- User authentication and authorization events
- System resource utilization (storage, memory, CPU)
- API response times and error rates

## Testing Strategy

### Unit Testing
- **Model Tests**: Validate data integrity, relationships, and business logic
- **View Tests**: Test HTTP responses, permissions, and data serialization
- **Utility Tests**: File processing, search indexing, and validation functions
- **API Tests**: RESTful endpoint functionality and error handling

### Integration Testing
- **File Upload Flow**: End-to-end document upload and processing
- **Search Integration**: Elasticsearch indexing and query functionality
- **Permission System**: Access control across different user roles
- **Database Transactions**: Data consistency during concurrent operations

### Performance Testing
- **Load Testing**: Simulate concurrent users and document operations
- **Storage Testing**: Large file uploads and bulk operations
- **Search Performance**: Query response times with large document collections
- **Caching Effectiveness**: Redis cache hit rates and performance impact

### Security Testing
- **Authentication Testing**: Login, logout, and session management
- **Authorization Testing**: Permission enforcement across all endpoints
- **File Security**: Upload validation, virus scanning, and access controls
- **Input Validation**: SQL injection, XSS, and file upload vulnerabilities

### Frontend Testing
- **UI Component Tests**: TailwindCSS responsive behavior
- **AJAX Functionality**: Asynchronous operations and error handling
- **Cross-browser Testing**: Compatibility across supported browsers
- **Accessibility Testing**: WCAG 2.1 compliance for inclusive design

### Test Data Management
- **Fixtures**: Predefined test documents and user accounts
- **Factory Classes**: Dynamic test data generation
- **Database Seeding**: Consistent test environment setup
- **Cleanup Procedures**: Test isolation and data cleanup between tests