"""
Document management views for the Electronic Document Management System.
Consolidated views with both enhanced features and API endpoints.
"""

import json
import logging
from datetime import datetime, timedelta
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponse, Http404
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db import transaction, models
from django.utils.decorators import method_decorator
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, ListView, DetailView
from django.urls import reverse_lazy
from rest_framework import status, generics, filters, viewsets
from rest_framework.decorators import api_view, permission_classes, action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Count, Avg, Sum
from django.http import FileResponse
from django.contrib.auth import get_user_model

from .models import (
    Document, Folder, Category, Tag, AccessLog, Comment, Bookmark, 
    ShareLink, DocumentTemplate, Workflow, WorkflowInstance, 
    Integration, Notification
)
from .serializers import (
    DocumentListSerializer, DocumentDetailSerializer, FolderSerializer,
    CategorySerializer, TagSerializer, CommentSerializer, BookmarkSerializer, 
    WorkflowSerializer, NotificationSerializer
)

User = get_user_model()
logger = logging.getLogger('edms.documents')


# =============================================================================
# API ViewSets
# =============================================================================

class DocumentViewSet(viewsets.ModelViewSet):
    """ViewSet for Document model with full CRUD operations."""
    
    queryset = Document.objects.filter(is_active=True)
    permission_classes = [IsAuthenticated]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['title', 'description', 'original_filename', 'extracted_text']
    ordering_fields = ['created_at', 'modified_at', 'title', 'file_size']
    ordering = ['-created_at']
    
    def get_serializer_class(self):
        if self.action == 'list':
            return DocumentListSerializer
        return DocumentDetailSerializer
    
    def get_queryset(self):
        queryset = super().get_queryset()
        return queryset.select_related(
            'folder', 'category', 'uploaded_by', 'modified_by'
        ).prefetch_related('tags', 'bookmarks')


class CategoryViewSet(viewsets.ModelViewSet):
    """ViewSet for Category model."""
    
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'description']
    ordering = ['name']


class TagViewSet(viewsets.ModelViewSet):
    """ViewSet for Tag model."""
    
    queryset = Tag.objects.all()
    serializer_class = TagSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name']
    ordering = ['name']


# =============================================================================
# Enhanced Web Views (Main Interface)
# =============================================================================

class EnhancedDocumentListView(ListView):
    """Enhanced document list view with advanced filtering and organization."""
    
    model = Document
    template_name = 'documents/enhanced_list.html'
    context_object_name = 'documents'
    paginate_by = 24
    
    @method_decorator(login_required)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)
    
    def get_queryset(self):
        """Enhanced queryset with folder navigation and advanced filtering."""
        queryset = Document.objects.filter(is_active=True).select_related(
            'folder', 'category', 'uploaded_by', 'modified_by'
        ).prefetch_related('tags', 'bookmarks')
        
        # Folder navigation
        folder_id = self.request.GET.get('folder')
        if folder_id:
            try:
                folder = Folder.objects.get(id=folder_id)
                queryset = queryset.filter(folder=folder)
            except Folder.DoesNotExist:
                pass
        elif folder_id != 'all':
            # Default to root folder (no parent)
            queryset = queryset.filter(folder__isnull=True)
        
        # Search functionality
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) |
                Q(description__icontains=search) |
                Q(extracted_text__icontains=search) |
                Q(original_filename__icontains=search)
            )
        
        # Advanced filters
        category_id = self.request.GET.get('category')
        if category_id:
            queryset = queryset.filter(category_id=category_id)
        
        file_type = self.request.GET.get('file_type')
        if file_type:
            queryset = queryset.filter(file_type=file_type)
        
        status_filter = self.request.GET.get('status')
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Date range filters
        date_from = self.request.GET.get('date_from')
        date_to = self.request.GET.get('date_to')
        if date_from:
            try:
                date_from = datetime.strptime(date_from, '%Y-%m-%d').date()
                queryset = queryset.filter(created_at__date__gte=date_from)
            except ValueError:
                pass
        if date_to:
            try:
                date_to = datetime.strptime(date_to, '%Y-%m-%d').date()
                queryset = queryset.filter(created_at__date__lte=date_to)
            except ValueError:
                pass
        
        # Tag filters
        tags = self.request.GET.getlist('tags')
        if tags:
            queryset = queryset.filter(tags__id__in=tags).distinct()
        
        # Sorting
        sort_by = self.request.GET.get('sort', '-created_at')
        if sort_by in ['title', '-title', 'created_at', '-created_at', 'file_size', '-file_size']:
            queryset = queryset.order_by(sort_by)
        
        return queryset
    
    def format_file_size(self, size_bytes):
        """Format file size in human readable format."""
        if size_bytes == 0:
            return "0 Bytes"
        size_names = ["Bytes", "KB", "MB", "GB", "TB"]
        i = 0
        while size_bytes >= 1024 and i < len(size_names) - 1:
            size_bytes /= 1024.0
            i += 1
        return f"{size_bytes:.1f} {size_names[i]}"
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Add filter options to context
        context['categories'] = Category.objects.all().order_by('name')
        context['tags'] = Tag.objects.all().order_by('name')
        context['folders'] = Folder.objects.all().order_by('name')
        
        # Add current filter values
        context['current_filters'] = {
            'search': self.request.GET.get('search', ''),
            'category': self.request.GET.get('category', ''),
            'file_type': self.request.GET.get('file_type', ''),
            'status': self.request.GET.get('status', ''),
            'date_from': self.request.GET.get('date_from', ''),
            'date_to': self.request.GET.get('date_to', ''),
            'tags': self.request.GET.getlist('tags'),
            'sort': self.request.GET.get('sort', '-created_at'),
            'folder': self.request.GET.get('folder', ''),
        }
        
        # Add view mode to context
        context['view_mode'] = self.request.GET.get('view', 'grid')
        
        # Add statistics
        context['total_documents'] = Document.objects.filter(is_active=True).count()
        context['total_size'] = self.format_file_size(Document.objects.filter(is_active=True).aggregate(
            total=Sum('file_size')
        )['total'] or 0)
        
        # Add folder count
        context['folder_count'] = Folder.objects.count()
        
        # Add file type choices for filter
        context['file_types'] = Document.FILE_TYPES
        
        # Add status choices for filter
        context['status_choices'] = Document.STATUS_CHOICES
        
        # Add current folder if applicable
        folder_id = self.request.GET.get('folder')
        if folder_id:
            try:
                context['current_folder'] = Folder.objects.get(id=folder_id)
            except Folder.DoesNotExist:
                context['current_folder'] = None
        
        return context


class EnhancedDocumentDetailView(DetailView):
    """Enhanced document detail view with collaboration features."""
    
    model = Document
    template_name = 'documents/enhanced_detail.html'
    context_object_name = 'document'
    
    @method_decorator(login_required)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)
    
    def get_queryset(self):
        return Document.objects.filter(is_active=True).select_related(
            'folder', 'category', 'uploaded_by', 'modified_by'
        ).prefetch_related('tags', 'comments', 'bookmarks', 'versions')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        document = self.object
        
        # Add comments
        context['comments'] = document.comments.select_related(
            'author'
        ).order_by('-created_at')
        
        # Check if user has bookmarked this document
        context['is_bookmarked'] = document.bookmarks.filter(
            user=self.request.user
        ).exists()
        
        # Add document versions
        context['versions'] = document.versions.all().order_by('-version_number')
        
        # Add related documents (same category or tags)
        related_docs = Document.objects.filter(
            Q(category=document.category) | Q(tags__in=document.tags.all()),
            is_active=True
        ).exclude(id=document.id).distinct()[:5]
        context['related_documents'] = related_docs
        
        return context


# =============================================================================
# Legacy Views (for backward compatibility)
# =============================================================================

class DocumentListView(ListView):
    """Legacy document list view."""
    
    model = Document
    template_name = 'documents/list.html'
    context_object_name = 'documents'
    paginate_by = 20
    
    @method_decorator(login_required)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)
    
    def get_queryset(self):
        return Document.objects.filter(is_active=True).select_related(
            'folder', 'category', 'uploaded_by'
        ).order_by('-created_at')


class DocumentDetailView(DetailView):
    """Legacy document detail view."""
    
    model = Document
    template_name = 'documents/detail.html'
    context_object_name = 'document'
    
    @method_decorator(login_required)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)
    
    def get_queryset(self):
        return Document.objects.filter(is_active=True).select_related(
            'folder', 'category', 'uploaded_by', 'modified_by'
        ).prefetch_related('tags')


class DocumentUploadView(View):
    """Document upload view that handles both GET and POST requests."""
    
    template_name = 'documents/upload.html'
    
    @method_decorator(login_required)
    def dispatch(self, *args, **kwargs):
        return super().dispatch(*args, **kwargs)
    
    def get(self, request):
        """Display the upload form."""
        from .models import Category, Tag, Folder
        context = {
            'categories': Category.objects.all().order_by('name'),
            'tags': Tag.objects.all().order_by('name'),
            'folders': Folder.objects.all().order_by('name'),
        }
        return render(request, self.template_name, context)
    
    def post(self, request):
        """Handle file upload."""
        try:
            # Check if this is an AJAX request
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return self.handle_ajax_upload(request)
            else:
                return self.handle_form_upload(request)
        except Exception as e:
            logger.error(f"Upload error: {str(e)}")
            if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
                return JsonResponse({'error': str(e)}, status=500)
            else:
                messages.error(request, f'Upload failed: {str(e)}')
                return redirect('documents:upload')
    
    def handle_ajax_upload(self, request):
        """Handle AJAX file upload."""
        uploaded_documents = []
        
        # Get form data
        title = request.POST.get('title', '')
        description = request.POST.get('description', '')
        category_id = request.POST.get('category', '')
        folder_id = request.POST.get('folder_id', '')
        tags_str = request.POST.get('tags', '')
        is_public = request.POST.get('is_public') == 'true'
        
        # Handle multiple files
        files = request.FILES.getlist('files')
        if not files:
            return JsonResponse({'error': 'No files provided'}, status=400)
        
        for file in files:
            # Use provided title or file name
            doc_title = title if title else file.name
            
            # Create document
            document = Document.objects.create(
                title=doc_title,
                description=description,
                file=file,
                original_filename=file.name,
                file_size=file.size,
                uploaded_by=request.user,
                folder_id=folder_id if folder_id else None,
                category_id=category_id if category_id else None,
                is_public=is_public
            )
            
            # Add tags if provided
            if tags_str:
                from .models import Tag
                tag_names = [name.strip() for name in tags_str.split(',') if name.strip()]
                for tag_name in tag_names:
                    tag, created = Tag.objects.get_or_create(
                        name=tag_name,
                        defaults={'created_by': request.user}
                    )
                    document.tags.add(tag)
            
            uploaded_documents.append({
                'id': document.id,
                'title': document.title,
                'url': document.get_absolute_url() if hasattr(document, 'get_absolute_url') else f'/documents/{document.id}/'
            })
        
        return JsonResponse({
            'success': True,
            'documents': uploaded_documents,
            'redirect_url': reverse_lazy('documents:list')
        })
    
    def handle_form_upload(self, request):
        """Handle traditional form upload."""
        uploaded_count = 0
        
        # Get form data
        title = request.POST.get('title', '')
        description = request.POST.get('description', '')
        category_id = request.POST.get('category', '')
        folder_id = request.POST.get('folder_id', '')
        tags_str = request.POST.get('tags', '')
        is_public = request.POST.get('is_public') == 'on'
        
        # Handle multiple files
        files = request.FILES.getlist('files')
        if not files:
            messages.error(request, 'No files were selected for upload.')
            return redirect('documents:upload')
        
        for file in files:
            try:
                # Use provided title or file name
                doc_title = title if title else file.name
                
                # Create document
                document = Document.objects.create(
                    title=doc_title,
                    description=description,
                    file=file,
                    original_filename=file.name,
                    file_size=file.size,
                    uploaded_by=request.user,
                    folder_id=folder_id if folder_id else None,
                    category_id=category_id if category_id else None,
                    is_public=is_public
                )
                
                # Add tags if provided
                if tags_str:
                    from .models import Tag
                    tag_names = [name.strip() for name in tags_str.split(',') if name.strip()]
                    for tag_name in tag_names:
                        tag, created = Tag.objects.get_or_create(
                            name=tag_name,
                            defaults={'created_by': request.user}
                        )
                        document.tags.add(tag)
                
                uploaded_count += 1
                
            except Exception as e:
                logger.error(f"Error uploading file {file.name}: {str(e)}")
                messages.error(request, f'Failed to upload {file.name}: {str(e)}')
        
        if uploaded_count > 0:
            messages.success(request, f'Successfully uploaded {uploaded_count} document(s).')
        
        return redirect('documents:list')


# =============================================================================
# API Views
# =============================================================================

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def document_search(request):
    """API endpoint for document search."""
    query = request.GET.get('q', '')
    if not query:
        return Response({'results': []})
    
    documents = Document.objects.filter(
        Q(title__icontains=query) |
        Q(description__icontains=query) |
        Q(original_filename__icontains=query),
        is_active=True
    )[:10]
    
    results = []
    for doc in documents:
        results.append({
            'id': doc.id,
            'title': doc.title,
            'filename': doc.original_filename,
            'url': doc.get_absolute_url()
        })
    
    return Response({'results': results})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def document_stats(request):
    """API endpoint for document statistics."""
    stats = {
        'total_documents': Document.objects.filter(is_active=True).count(),
        'total_size': Document.objects.filter(is_active=True).aggregate(
            total=Sum('file_size')
        )['total'] or 0,
        'recent_uploads': Document.objects.filter(
            created_at__gte=timezone.now() - timedelta(days=7),
            is_active=True
        ).count(),
    }
    
    return Response(stats)


# =============================================================================
# Enhanced API Views (from views_enhanced.py)
# =============================================================================

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def add_comment(request, document_id):
    """Add a comment to a document."""
    try:
        document = get_object_or_404(Document, id=document_id, is_active=True)
        content = request.data.get('content', '').strip()
        
        if not content:
            return Response({'error': 'Comment content is required'}, status=400)
        
        comment = Comment.objects.create(
            document=document,
            user=request.user,
            content=content
        )
        
        serializer = CommentSerializer(comment)
        return Response(serializer.data, status=201)
        
    except Exception as e:
        logger.error(f"Error adding comment: {str(e)}")
        return Response({'error': str(e)}, status=500)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def toggle_bookmark(request, document_id):
    """Toggle bookmark status for a document."""
    try:
        document = get_object_or_404(Document, id=document_id, is_active=True)
        
        bookmark, created = Bookmark.objects.get_or_create(
            document=document,
            user=request.user
        )
        
        if not created:
            bookmark.delete()
            return Response({'bookmarked': False})
        
        return Response({'bookmarked': True})
        
    except Exception as e:
        logger.error(f"Error toggling bookmark: {str(e)}")
        return Response({'error': str(e)}, status=500)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_share_link(request, document_id):
    """Create a share link for a document."""
    try:
        document = get_object_or_404(Document, id=document_id, is_active=True)
        
        # Check if user has permission to share
        # This would integrate with your permission system
        
        expires_at = None
        expires_in_days = request.data.get('expires_in_days')
        if expires_in_days:
            expires_at = timezone.now() + timedelta(days=int(expires_in_days))
        
        share_link = ShareLink.objects.create(
            document=document,
            created_by=request.user,
            expires_at=expires_at,
            password=request.data.get('password', ''),
            max_downloads=request.data.get('max_downloads')
        )
        
        return Response({
            'token': str(share_link.token),
            'url': request.build_absolute_uri(f'/documents/share/{share_link.token}/'),
            'expires_at': share_link.expires_at
        })
        
    except Exception as e:
        logger.error(f"Error creating share link: {str(e)}")
        return Response({'error': str(e)}, status=500)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def document_analytics(request):
    """Get document analytics and statistics."""
    try:
        # Basic stats
        total_docs = Document.objects.filter(is_active=True).count()
        total_size = Document.objects.filter(is_active=True).aggregate(
            total=Sum('file_size')
        )['total'] or 0
        
        # Recent activity
        recent_uploads = Document.objects.filter(
            created_at__gte=timezone.now() - timedelta(days=30),
            is_active=True
        ).count()
        
        # File type distribution
        file_types = Document.objects.filter(is_active=True).values(
            'file_type'
        ).annotate(count=Count('id')).order_by('-count')[:10]
        
        # Category distribution
        categories = Document.objects.filter(is_active=True).values(
            'category__name'
        ).annotate(count=Count('id')).order_by('-count')[:10]
        
        return Response({
            'total_documents': total_docs,
            'total_size': total_size,
            'recent_uploads': recent_uploads,
            'file_types': list(file_types),
            'categories': list(categories)
        })
        
    except Exception as e:
        logger.error(f"Error getting analytics: {str(e)}")
        return Response({'error': str(e)}, status=500)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def user_notifications(request):
    """Get user notifications."""
    try:
        notifications = Notification.objects.filter(
            user=request.user,
            is_read=False
        ).order_by('-created_at')[:20]
        
        serializer = NotificationSerializer(notifications, many=True)
        return Response(serializer.data)
        
    except Exception as e:
        logger.error(f"Error getting notifications: {str(e)}")
        return Response({'error': str(e)}, status=500)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_notification_read(request, notification_id):
    """Mark a notification as read."""
    try:
        notification = get_object_or_404(
            Notification, 
            id=notification_id, 
            user=request.user
        )
        notification.is_read = True
        notification.save()
        
        return Response({'success': True})
        
    except Exception as e:
        logger.error(f"Error marking notification read: {str(e)}")
        return Response({'error': str(e)}, status=500)


def access_shared_document(request, token):
    """Access a shared document via token."""
    try:
        share_link = get_object_or_404(ShareLink, token=token, is_active=True)
        
        # Check if link has expired
        if share_link.expires_at and share_link.expires_at < timezone.now():
            raise Http404("Share link has expired")
        
        # Check download limit
        if share_link.max_downloads and share_link.download_count >= share_link.max_downloads:
            raise Http404("Download limit exceeded")
        
        # Check password if required
        if share_link.password:
            provided_password = request.GET.get('password', '')
            if provided_password != share_link.password:
                return render(request, 'documents/share_password.html', {
                    'token': token
                })
        
        # Increment download count
        share_link.download_count += 1
        share_link.save()
        
        # Log access
        AccessLog.objects.create(
            document=share_link.document,
            user=request.user if request.user.is_authenticated else None,
            action='shared_access',
            ip_address=request.META.get('REMOTE_ADDR'),
            user_agent=request.META.get('HTTP_USER_AGENT', '')
        )
        
        return render(request, 'documents/shared_document.html', {
            'document': share_link.document,
            'share_link': share_link
        })
        
    except Exception as e:
        logger.error(f"Error accessing shared document: {str(e)}")
        raise Http404("Invalid or expired share link")


# =============================================================================
# AJAX Views
# =============================================================================

@login_required
@require_http_methods(["POST"])
def ajax_upload_document(request):
    """AJAX document upload handler."""
    try:
        if 'file' not in request.FILES:
            return JsonResponse({'error': 'No file provided'}, status=400)
        
        file = request.FILES['file']
        title = request.POST.get('title', file.name)
        description = request.POST.get('description', '')
        folder_id = request.POST.get('folder_id')
        
        # Create document
        document = Document.objects.create(
            title=title,
            description=description,
            file=file,
            original_filename=file.name,
            file_size=file.size,
            uploaded_by=request.user,
            folder_id=folder_id if folder_id else None
        )
        
        return JsonResponse({
            'success': True,
            'document_id': document.id,
            'title': document.title,
            'url': document.get_absolute_url()
        })
        
    except Exception as e:
        logger.error(f"Upload error: {str(e)}")
        return JsonResponse({'error': str(e)}, status=500)


@login_required
def ajax_live_search(request):
    """Live search for documents."""
    query = request.GET.get('q', '')
    if len(query) < 2:
        return JsonResponse({'results': []})
    
    documents = Document.objects.filter(
        Q(title__icontains=query) |
        Q(description__icontains=query) |
        Q(original_filename__icontains=query),
        is_active=True
    ).select_related('folder', 'category')[:10]
    
    results = []
    for doc in documents:
        results.append({
            'id': doc.id,
            'title': doc.title,
            'filename': doc.original_filename,
            'category': doc.category.name if doc.category else None,
            'folder': doc.folder.name if doc.folder else None,
            'url': doc.get_absolute_url(),
            'created_at': doc.created_at.strftime('%Y-%m-%d')
        })
    
    return JsonResponse({'results': results})


@login_required
@require_http_methods(["POST"])
def validate_file_upload(request):
    """Validate file before upload."""
    try:
        if 'file' not in request.FILES:
            return JsonResponse({'valid': False, 'error': 'No file provided'})
        
        file = request.FILES['file']
        
        # Basic validation
        max_size = 50 * 1024 * 1024  # 50MB
        if file.size > max_size:
            return JsonResponse({
                'valid': False, 
                'error': f'File too large. Maximum size is {max_size // (1024*1024)}MB'
            })
        
        return JsonResponse({'valid': True})
        
    except Exception as e:
        return JsonResponse({'valid': False, 'error': str(e)})


@login_required
def ajax_upload_progress(request):
    """Get upload progress."""
    # This would typically integrate with a progress tracking system
    return JsonResponse({'progress': 100})


@login_required
@require_http_methods(["POST"])
def ajax_move_document(request):
    """Move document to different folder."""
    try:
        document_id = request.POST.get('document_id')
        folder_id = request.POST.get('folder_id')
        
        document = get_object_or_404(Document, id=document_id, is_active=True)
        
        if folder_id:
            folder = get_object_or_404(Folder, id=folder_id)
            document.folder = folder
        else:
            document.folder = None
        
        document.save()
        
        return JsonResponse({'success': True})
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def ajax_copy_document(request):
    """Copy document."""
    try:
        document_id = request.POST.get('document_id')
        document = get_object_or_404(Document, id=document_id, is_active=True)
        
        # Create copy
        new_document = Document.objects.create(
            title=f"{document.title} (Copy)",
            description=document.description,
            file=document.file,
            original_filename=document.original_filename,
            file_size=document.file_size,
            file_type=document.file_type,
            uploaded_by=request.user,
            folder=document.folder,
            category=document.category
        )
        
        # Copy tags
        new_document.tags.set(document.tags.all())
        
        return JsonResponse({
            'success': True,
            'document_id': new_document.id,
            'title': new_document.title
        })
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(["DELETE"])
def ajax_delete_document(request, document_id):
    """Delete document."""
    try:
        document = get_object_or_404(Document, id=document_id, is_active=True)
        document.is_active = False
        document.save()
        
        return JsonResponse({'success': True})
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@login_required
@require_http_methods(["POST"])
def ajax_update_permissions(request):
    """Update document permissions."""
    try:
        document_id = request.POST.get('document_id')
        permissions = json.loads(request.POST.get('permissions', '{}'))
        
        document = get_object_or_404(Document, id=document_id, is_active=True)
        
        # Update permissions logic would go here
        # This is a placeholder for the permission system
        
        return JsonResponse({'success': True})
        
    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)