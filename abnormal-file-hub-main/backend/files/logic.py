"""
Business logic for file upload and deduplication.

This module handles the core deduplication logic:
1. Calculate file hash
2. Check if FileContent exists
3. Create or link to existing FileContent
4. Create File record with metadata
"""
from django.core.exceptions import ValidationError
from django.db import transaction
from .models import File, FileContent, calculate_file_hash
import logging

logger = logging.getLogger(__name__)


class FileUploadHandler:
    """
    Handles file upload with deduplication logic.
    """
    
    @staticmethod
    @transaction.atomic
    def handle_file_upload(file_obj, original_filename, file_type):
        """
        Process file upload with deduplication.
        
        Args:
            file_obj: Django UploadedFile object
            original_filename: Original filename from user
            file_type: MIME type or file extension
        
        Returns:
            tuple: (File record, is_duplicate boolean)
        
        Raises:
            ValidationError: If file processing fails
        """
        try:
            # Step 1: Calculate SHA-256 hash
            logger.info(f"Calculating hash for file: {original_filename}")
            file_hash = calculate_file_hash(file_obj)
            file_size = file_obj.size
            
            # Step 2: Check if FileContent with this hash already exists
            try:
                existing_content = FileContent.objects.get(hash=file_hash)
                logger.info(f"Duplicate found! Hash: {file_hash[:16]}...")
                
                # Step 3a: Duplicate found - create File record linking to existing content
                file_record = File.objects.create(
                    content=existing_content,
                    original_filename=original_filename,
                    file_type=file_type
                )
                
                # Increment reference count
                existing_content.increment_reference_count()
                
                logger.info(
                    f"Created File record {file_record.id} referencing existing content. "
                    f"Reference count: {existing_content.reference_count}"
                )
                
                return file_record, True  # Return file record and is_duplicate=True
                
            except FileContent.DoesNotExist:
                # Step 3b: New unique content - create FileContent and File
                logger.info(f"New unique content. Hash: {file_hash[:16]}...")
                
                # Create FileContent instance and set hash before saving
                # This allows upload_to function to use the hash if needed
                content = FileContent(
                    hash=file_hash,
                    size=file_size,
                    reference_count=1  # This is the first reference
                )
                # Set the file - Django will call upload_to during save
                content.file = file_obj
                content.save()  # Django saves file to disk here
                
                # Create File record with metadata
                file_record = File.objects.create(
                    content=content,
                    original_filename=original_filename,
                    file_type=file_type
                )
                
                logger.info(
                    f"Created new FileContent and File record. "
                    f"File ID: {file_record.id}, Content Hash: {file_hash[:16]}..."
                )
                
                return file_record, False  # Return file record and is_duplicate=False
                
        except Exception as e:
            logger.error(f"Error processing file upload: {str(e)}", exc_info=True)
            raise ValidationError(f"Failed to process file upload: {str(e)}")
    
    @staticmethod
    def get_storage_statistics():
        """
        Get storage statistics including deduplication savings.
        
        Returns:
            dict: Storage statistics
        """
        return FileContent.calculate_storage_savings()
    
    @staticmethod
    @transaction.atomic
    def delete_file(file_id):
        """
        Delete a File record and handle reference counting.
        
        Args:
            file_id: UUID of the File record to delete
        
        Returns:
            bool: True if file was deleted, False if not found
        """
        try:
            file_record = File.objects.get(id=file_id)
            file_record.delete()  # This will handle reference counting via model's delete method
            return True
        except File.DoesNotExist:
            logger.warning(f"File with ID {file_id} not found")
            return False

