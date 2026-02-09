from django.db import models
from django.core.exceptions import ValidationError
import uuid
import os
import hashlib


def file_upload_path(instance, filename):
    """
    Generate file path for new file upload.
    
    Uses hash-based path if hash is available (set before save),
    otherwise falls back to UUID-based naming.
    """
    # If hash is available (set before save), use hash-based organization
    if hasattr(instance, 'hash') and instance.hash:
        # Organize by hash: uploads/{first_2_chars}/{next_2_chars}/{full_hash}
        # This creates a balanced directory structure
        hash_prefix = instance.hash[:4]
        return os.path.join(
            'uploads',
            hash_prefix[:2],
            hash_prefix[2:4],
            instance.hash
        )
    
    # Fallback: Use UUID if hash not available yet
    ext = filename.split('.')[-1] if '.' in filename else 'bin'
    return os.path.join('uploads', f"{uuid.uuid4()}.{ext}")


class FileContent(models.Model):
    """
    Represents the physical file content stored on disk.
    Multiple File records can reference the same FileContent (deduplication).
    """
    hash = models.CharField(
        max_length=64,
        unique=True,
        db_index=True,
        help_text="SHA-256 hash of the file content"
    )
    file = models.FileField(
        upload_to=file_upload_path,
        help_text="Physical file stored on disk"
    )
    size = models.BigIntegerField(
        db_index=True,
        help_text="File size in bytes"
    )
    reference_count = models.IntegerField(
        default=0,
        help_text="Number of File records referencing this content"
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        help_text="When this content was first stored"
    )
    
    class Meta:
        ordering = ['-created_at']
        verbose_name = "File Content"
        verbose_name_plural = "File Contents"
        indexes = [
            models.Index(fields=['hash']),
        ]
    
    def __str__(self):
        return f"FileContent({self.hash[:16]}...)"
    
    def increment_reference_count(self):
        """Increment the reference count atomically"""
        FileContent.objects.filter(pk=self.pk).update(
            reference_count=models.F('reference_count') + 1
        )
        self.refresh_from_db()
    
    def decrement_reference_count(self):
        """Decrement the reference count atomically"""
        FileContent.objects.filter(pk=self.pk).update(
            reference_count=models.F('reference_count') - 1
        )
        self.refresh_from_db()
        return self.reference_count
    
    @classmethod
    def calculate_storage_savings(cls):
        """
        Calculate total storage saved through deduplication.
        Returns: dict with savings metrics
        """
        total_physical_size = sum(fc.size for fc in cls.objects.all())
        total_logical_size = sum(
            fc.size * fc.reference_count 
            for fc in cls.objects.all()
        )
        savings = total_logical_size - total_physical_size
        savings_percentage = (
            (savings / total_logical_size * 100) 
            if total_logical_size > 0 else 0
        )
        
        return {
            'total_physical_size': total_physical_size,
            'total_logical_size': total_logical_size,
            'savings_bytes': savings,
            'savings_percentage': round(savings_percentage, 2),
            'unique_files': cls.objects.count(),
            'total_references': sum(fc.reference_count for fc in cls.objects.all())
        }


class File(models.Model):
    """
    Represents a logical file record with metadata.
    Multiple File records can reference the same FileContent (deduplication).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    content = models.ForeignKey(
        FileContent,
        on_delete=models.CASCADE,
        related_name='file_records',
        help_text="Reference to the physical file content"
    )
    original_filename = models.CharField(
        max_length=255,
        db_index=True,
        help_text="Original filename as uploaded by user"
    )
    file_type = models.CharField(
        max_length=100,
        db_index=True,
        help_text="MIME type or file extension"
    )
    uploaded_at = models.DateTimeField(
        auto_now_add=True,
        db_index=True,
        help_text="When this file record was created"
    )
    
    class Meta:
        ordering = ['-uploaded_at']
        indexes = [
            models.Index(fields=['-uploaded_at']),
            models.Index(fields=['file_type']),
            models.Index(fields=['original_filename']),
        ]
    
    def __str__(self):
        return self.original_filename
    
    @property
    def size(self):
        """Get file size from associated FileContent"""
        return self.content.size
    
    @property
    def file(self):
        """Get file field from associated FileContent for backward compatibility"""
        return self.content.file
    
    def delete(self, *args, **kwargs):
        """Override delete to handle reference counting"""
        content = self.content
        super().delete(*args, **kwargs)
        # Decrement reference count and delete FileContent if no references remain
        remaining_refs = content.decrement_reference_count()
        if remaining_refs <= 0:
            # Delete the physical file
            if content.file:
                content.file.delete(save=False)
            content.delete()


def calculate_file_hash(file_obj, chunk_size=8192):
    """
    Calculate SHA-256 hash of a file chunk-by-chunk for memory efficiency.
    
    Args:
        file_obj: Django UploadedFile or file-like object
        chunk_size: Size of chunks to read (default 8KB)
    
    Returns:
        str: Hexadecimal SHA-256 hash (64 characters)
    
    Example:
        hash_value = calculate_file_hash(request.FILES['file'])
    """
    sha256_hash = hashlib.sha256()
    
    # Reset file pointer to beginning
    file_obj.seek(0)
    
    # Read file in chunks to handle large files efficiently
    while True:
        chunk = file_obj.read(chunk_size)
        if not chunk:
            break
        sha256_hash.update(chunk)
    
    # Reset file pointer again for potential reuse
    file_obj.seek(0)
    
    return sha256_hash.hexdigest()
