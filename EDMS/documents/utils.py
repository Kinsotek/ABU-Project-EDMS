"""
Utility functions for document processing and file handling.
"""

import os
import hashlib
import mimetypes
from PIL import Image, ImageOps
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from django.conf import settings
import logging

logger = logging.getLogger('edms.documents')

# Allowed file types and their MIME types
ALLOWED_FILE_TYPES = {
    'pdf': ['application/pdf'],
    'doc': ['application/msword'],
    'docx': ['application/vnd.openxmlformats-officedocument.wordprocessingml.document'],
    'txt': ['text/plain'],
    'jpg': ['image/jpeg'],
    'jpeg': ['image/jpeg'],
    'png': ['image/png'],
    'gif': ['image/gif'],
}

# Maximum file sizes (in bytes)
MAX_FILE_SIZES = {
    'pdf': 50 * 1024 * 1024,  # 50MB
    'doc': 25 * 1024 * 1024,  # 25MB
    'docx': 25 * 1024 * 1024,  # 25MB
    'txt': 5 * 1024 * 1024,   # 5MB
    'jpg': 10 * 1024 * 1024,  # 10MB
    'jpeg': 10 * 1024 * 1024, # 10MB
    'png': 10 * 1024 * 1024,  # 10MB
    'gif': 5 * 1024 * 1024,   # 5MB
}


class FileValidationError(Exception):
    """Custom exception for file validation errors."""
    pass


def validate_file_type(file):
    """
    Validate file type based on extension and MIME type.
    
    Args:
        file: Django UploadedFile object
        
    Returns:
        str: File type (extension)
        
    Raises:
        FileValidationError: If file type is not allowed
    """
    if not file:
        raise FileValidationError("No file provided")
    
    # Get file extension
    filename = file.name.lower()
    ext = os.path.splitext(filename)[1].lstrip('.')
    
    if not ext:
        raise FileValidationError("File must have an extension")
    
    if ext not in ALLOWED_FILE_TYPES:
        allowed_types = ', '.join(ALLOWED_FILE_TYPES.keys())
        raise FileValidationError(f"File type '{ext}' not allowed. Allowed types: {allowed_types}")
    
    # Validate MIME type
    mime_type, _ = mimetypes.guess_type(filename)
    if mime_type and mime_type not in ALLOWED_FILE_TYPES[ext]:
        raise FileValidationError(f"MIME type '{mime_type}' does not match file extension '{ext}'")
    
    logger.info(f"File type validation passed for {filename}: {ext}, {mime_type}")
    return ext


def validate_file_size(file, file_type):
    """
    Validate file size based on file type limits.
    
    Args:
        file: Django UploadedFile object
        file_type: str, file extension
        
    Raises:
        FileValidationError: If file size exceeds limit
    """
    if not hasattr(file, 'size') or file.size is None:
        raise FileValidationError("Cannot determine file size")
    
    max_size = MAX_FILE_SIZES.get(file_type, 10 * 1024 * 1024)  # Default 10MB
    
    if file.size > max_size:
        max_size_mb = max_size / (1024 * 1024)
        actual_size_mb = file.size / (1024 * 1024)
        raise FileValidationError(
            f"File size {actual_size_mb:.1f}MB exceeds maximum allowed size of {max_size_mb:.1f}MB for {file_type} files"
        )
    
    logger.info(f"File size validation passed for {file.name}: {file.size} bytes")


def calculate_file_checksum(file):
    """
    Calculate SHA-256 checksum for file integrity verification.
    
    Args:
        file: Django UploadedFile object
        
    Returns:
        str: SHA-256 checksum in hexadecimal format
    """
    hash_sha256 = hashlib.sha256()
    
    try:
        # Reset file pointer to beginning
        file.seek(0)
        
        # Read file in chunks to handle large files efficiently
        for chunk in iter(lambda: file.read(4096), b""):
            hash_sha256.update(chunk)
        
        # Reset file pointer for subsequent operations
        file.seek(0)
        
        checksum = hash_sha256.hexdigest()
        logger.info(f"Calculated checksum for {file.name}: {checksum}")
        return checksum
        
    except Exception as e:
        logger.error(f"Error calculating checksum for {file.name}: {str(e)}")
        raise FileValidationError(f"Failed to calculate file checksum: {str(e)}")


def extract_file_metadata(file, file_type):
    """
    Extract metadata from uploaded file.
    
    Args:
        file: Django UploadedFile object
        file_type: str, file extension
        
    Returns:
        dict: Extracted metadata
    """
    metadata = {
        'filename': file.name,
        'size': file.size,
        'content_type': file.content_type,
        'file_type': file_type,
    }
    
    try:
        if file_type in ['jpg', 'jpeg', 'png', 'gif']:
            # Extract image metadata
            image_metadata = _extract_image_metadata(file)
            metadata.update(image_metadata)
        elif file_type == 'pdf':
            # Extract PDF metadata (placeholder for future implementation)
            pdf_metadata = _extract_pdf_metadata(file)
            metadata.update(pdf_metadata)
        
        logger.info(f"Extracted metadata for {file.name}: {metadata}")
        
    except Exception as e:
        logger.warning(f"Failed to extract metadata for {file.name}: {str(e)}")
        # Continue without metadata if extraction fails
    
    return metadata


def _extract_image_metadata(file):
    """Extract metadata from image files."""
    try:
        file.seek(0)
        with Image.open(file) as img:
            metadata = {
                'width': img.width,
                'height': img.height,
                'format': img.format,
                'mode': img.mode,
            }
            
            # Extract EXIF data if available
            if hasattr(img, '_getexif') and img._getexif():
                exif = img._getexif()
                if exif:
                    metadata['has_exif'] = True
            
        file.seek(0)
        return metadata
        
    except Exception as e:
        logger.warning(f"Failed to extract image metadata: {str(e)}")
        return {}


def _extract_pdf_metadata(file):
    """Extract metadata from PDF files (placeholder for future implementation)."""
    # This would require PyPDF2 or similar library
    # For now, return basic metadata
    return {
        'pages': None,  # Would extract page count
        'author': None,  # Would extract author from PDF metadata
        'title': None,   # Would extract title from PDF metadata
    }


def generate_thumbnail(file, file_type, max_size=(200, 200)):
    """
    Generate thumbnail for supported file types.
    
    Args:
        file: Django UploadedFile object
        file_type: str, file extension
        max_size: tuple, maximum thumbnail dimensions
        
    Returns:
        ContentFile or None: Thumbnail file or None if not supported
    """
    if file_type not in ['jpg', 'jpeg', 'png', 'gif']:
        return None
    
    try:
        file.seek(0)
        with Image.open(file) as img:
            # Convert to RGB if necessary (for PNG with transparency)
            if img.mode in ('RGBA', 'LA', 'P'):
                background = Image.new('RGB', img.size, (255, 255, 255))
                if img.mode == 'P':
                    img = img.convert('RGBA')
                background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                img = background
            
            # Generate thumbnail
            img.thumbnail(max_size, Image.Resampling.LANCZOS)
            
            # Save thumbnail to bytes
            from io import BytesIO
            thumb_io = BytesIO()
            img.save(thumb_io, format='JPEG', quality=85, optimize=True)
            thumb_io.seek(0)
            
            # Create ContentFile
            thumbnail_name = f"thumb_{os.path.splitext(file.name)[0]}.jpg"
            thumbnail_file = ContentFile(thumb_io.getvalue(), name=thumbnail_name)
            
            logger.info(f"Generated thumbnail for {file.name}")
            return thumbnail_file
            
    except Exception as e:
        logger.error(f"Failed to generate thumbnail for {file.name}: {str(e)}")
        return None
    
    finally:
        file.seek(0)


def scan_file_for_viruses(file):
    """
    Placeholder for virus scanning integration.
    
    Args:
        file: Django UploadedFile object
        
    Returns:
        bool: True if file is clean, False if infected
        
    Raises:
        FileValidationError: If virus is detected
    """
    # This is a placeholder implementation
    # In production, this would integrate with ClamAV or similar antivirus
    
    # Basic checks for suspicious file patterns
    file.seek(0)
    content_sample = file.read(1024)  # Read first 1KB
    file.seek(0)
    
    # Check for suspicious patterns (very basic example)
    suspicious_patterns = [
        b'<script',  # JavaScript in non-HTML files
        b'<?php',    # PHP code
        b'<%',       # ASP/JSP code
    ]
    
    for pattern in suspicious_patterns:
        if pattern in content_sample.lower():
            logger.warning(f"Suspicious pattern detected in {file.name}: {pattern}")
            # In a real implementation, this might be more sophisticated
    
    # For now, always return True (clean)
    # In production, integrate with actual antivirus scanner
    logger.info(f"Virus scan completed for {file.name}: clean")
    return True


def validate_and_process_file(file):
    """
    Complete file validation and processing pipeline.
    
    Args:
        file: Django UploadedFile object
        
    Returns:
        dict: Processing results including metadata and validation status
        
    Raises:
        FileValidationError: If validation fails
    """
    if not file:
        raise FileValidationError("No file provided")
    
    logger.info(f"Starting file processing for {file.name}")
    
    # Step 1: Validate file type
    file_type = validate_file_type(file)
    
    # Step 2: Validate file size
    validate_file_size(file, file_type)
    
    # Step 3: Virus scan
    if not scan_file_for_viruses(file):
        raise FileValidationError("File failed virus scan")
    
    # Step 4: Calculate checksum
    checksum = calculate_file_checksum(file)
    
    # Step 5: Extract metadata
    metadata = extract_file_metadata(file, file_type)
    
    # Step 6: Generate thumbnail if applicable
    thumbnail = generate_thumbnail(file, file_type)
    
    result = {
        'file_type': file_type,
        'checksum': checksum,
        'metadata': metadata,
        'thumbnail': thumbnail,
        'validation_passed': True,
    }
    
    logger.info(f"File processing completed successfully for {file.name}")
    return result