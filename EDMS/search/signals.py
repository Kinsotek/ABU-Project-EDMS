"""
Django signals for search-related functionality.
Handles search analytics and content processing when models are created, updated, or deleted.
"""

import logging
from django.db.models.signals import post_save, post_delete, m2m_changed
from django.dispatch import receiver
from django.core.cache import cache

from documents.models import Document, Category, Tag

logger = logging.getLogger('edms.search')


@receiver(post_save, sender=Document)
def handle_document_save(sender, instance, created, **kwargs):
    """
    Handle document save events for search analytics and caching.
    
    Args:
        sender: The model class (Document)
        instance: The actual instance being saved
        created: Boolean indicating if this is a new instance
        **kwargs: Additional keyword arguments
    """
    try:
        # Clear search-related cache entries
        cache.delete_many([
            'search_facets_file_types',
            'search_facets_categories',
            'search_facets_uploaders',
        ])
        
        action = "created" if created else "updated"
        logger.info(f"Document {instance.id} {action} - search cache cleared")
        
    except Exception as e:
        logger.error(f"Error handling document {instance.id} save: {e}")


@receiver(post_delete, sender=Document)
def handle_document_delete(sender, instance, **kwargs):
    """
    Handle document deletion for search analytics and caching.
    
    Args:
        sender: The model class (Document)
        instance: The actual instance being deleted
        **kwargs: Additional keyword arguments
    """
    try:
        # Clear search-related cache entries
        cache.delete_many([
            'search_facets_file_types',
            'search_facets_categories',
            'search_facets_uploaders',
        ])
        
        logger.info(f"Document {instance.id} deleted - search cache cleared")
        
    except Exception as e:
        logger.warning(f"Error handling document {instance.id} deletion: {e}")


@receiver(m2m_changed, sender=Document.tags.through)
def handle_document_tags_change(sender, instance, action, pk_set, **kwargs):
    """
    Handle document tag changes for search caching.
    
    Args:
        sender: The through model for the many-to-many relationship
        instance: The Document instance
        action: The action being performed (post_add, post_remove, post_clear)
        pk_set: Set of primary keys of the related objects
        **kwargs: Additional keyword arguments
    """
    if action in ['post_add', 'post_remove', 'post_clear']:
        try:
            # Clear tag-related cache entries
            cache.delete('search_facets_tags')
            logger.info(f"Document {instance.id} tags updated - tag cache cleared")
            
        except Exception as e:
            logger.error(f"Error handling document {instance.id} tag changes: {e}")


@receiver(post_save, sender=Category)
def handle_category_save(sender, instance, created, **kwargs):
    """
    Handle category save events for search caching.
    
    Args:
        sender: The model class (Category)
        instance: The actual instance being saved
        created: Boolean indicating if this is a new instance
        **kwargs: Additional keyword arguments
    """
    try:
        # Clear category-related cache entries
        cache.delete('search_facets_categories')
        
        action = "created" if created else "updated"
        logger.info(f"Category {instance.id} {action} - category cache cleared")
        
    except Exception as e:
        logger.error(f"Error handling category {instance.id} save: {e}")


@receiver(post_delete, sender=Category)
def handle_category_delete(sender, instance, **kwargs):
    """
    Handle category deletion for search caching.
    
    Args:
        sender: The model class (Category)
        instance: The actual instance being deleted
        **kwargs: Additional keyword arguments
    """
    try:
        # Clear category-related cache entries
        cache.delete('search_facets_categories')
        logger.info(f"Category {instance.id} deleted - category cache cleared")
        
    except Exception as e:
        logger.warning(f"Error handling category {instance.id} deletion: {e}")


@receiver(post_save, sender=Tag)
def handle_tag_save(sender, instance, created, **kwargs):
    """
    Handle tag save events for search caching.
    
    Args:
        sender: The model class (Tag)
        instance: The actual instance being saved
        created: Boolean indicating if this is a new instance
        **kwargs: Additional keyword arguments
    """
    try:
        # Clear tag-related cache entries
        cache.delete('search_facets_tags')
        
        action = "created" if created else "updated"
        logger.info(f"Tag {instance.id} {action} - tag cache cleared")
        
    except Exception as e:
        logger.error(f"Error handling tag {instance.id} save: {e}")


@receiver(post_delete, sender=Tag)
def handle_tag_delete(sender, instance, **kwargs):
    """
    Handle tag deletion for search caching.
    
    Args:
        sender: The model class (Tag)
        instance: The actual instance being deleted
        **kwargs: Additional keyword arguments
    """
    try:
        # Clear tag-related cache entries
        cache.delete('search_facets_tags')
        logger.info(f"Tag {instance.id} deleted - tag cache cleared")
        
    except Exception as e:
        logger.error(f"Error handling tag {instance.id} deletion: {e}")


# Content extraction signal handlers
@receiver(post_save, sender=Document)
def extract_document_content(sender, instance, created, **kwargs):
    """
    Extract text content from document files for search indexing.
    This is a placeholder for content extraction functionality.
    
    Args:
        sender: The model class (Document)
        instance: The actual instance being saved
        created: Boolean indicating if this is a new instance
        **kwargs: Additional keyword arguments
    """
    if created and instance.file:
        try:
            # TODO: Implement content extraction based on file type
            # This would extract text from PDFs, Word docs, etc.
            # For now, we'll just log that content extraction is needed
            logger.info(f"Content extraction needed for document {instance.id} ({instance.file_type})")
            
            # Placeholder for content extraction
            extracted_content = ""
            
            # Update the document's search index with extracted content
            # This would be done after actual content extraction is implemented
            
        except Exception as e:
            logger.error(f"Error extracting content from document {instance.id}: {e}")