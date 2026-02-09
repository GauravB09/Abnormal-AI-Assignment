"""
Comprehensive test suite for File Deduplication and Search/Filtering functionality.

Tests cover:
1. File deduplication logic
2. Search and filtering capabilities
3. Data integrity (reference counting, physical file deletion)
"""
from django.test import TestCase
from rest_framework.test import APITestCase
from rest_framework import status
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.files.storage import default_storage
from .models import File, FileContent
from .logic import FileUploadHandler


class FileDeduplicationTestCase(APITestCase):
    """
    Test cases for file deduplication functionality.
    
    Verifies that:
    - Same file content uploaded with different names creates only one FileContent
    - Storage savings are calculated correctly
    - Reference counting works properly
    """
    
    def setUp(self):
        """Set up test data"""
        self.api_url = '/api/files/'
        self.stats_url = '/api/files/stats/'
    
    def test_upload_same_content_twice_creates_one_filecontent(self):
        """
        Test that uploading the same file content twice with different names
        creates 2 File records but only 1 FileContent record.
        """
        # Create test file content
        file_content = b'hello world'
        file1 = SimpleUploadedFile(
            "test1.txt",
            file_content,
            content_type="text/plain"
        )
        file2 = SimpleUploadedFile(
            "test2.txt",
            file_content,
            content_type="text/plain"
        )
        
        # Upload first file
        response1 = self.client.post(self.api_url, {'file': file1}, format='multipart')
        self.assertEqual(response1.status_code, status.HTTP_201_CREATED)
        self.assertFalse(response1.data.get('is_duplicate', False))
        
        # Upload same content with different name
        response2 = self.client.post(self.api_url, {'file': file2}, format='multipart')
        self.assertEqual(response2.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response2.data.get('is_duplicate', False))
        
        # Verify counts
        self.assertEqual(File.objects.count(), 2, "Should have 2 File records")
        self.assertEqual(FileContent.objects.count(), 1, "Should have only 1 FileContent record (deduplication)")
        
        # Verify both File records reference the same FileContent
        file1_obj = File.objects.get(original_filename='test1.txt')
        file2_obj = File.objects.get(original_filename='test2.txt')
        self.assertEqual(
            file1_obj.content,
            file2_obj.content,
            "Both File records should reference the same FileContent"
        )
        
        # Verify reference count
        file_content_obj = FileContent.objects.first()
        self.assertEqual(
            file_content_obj.reference_count,
            2,
            "FileContent should have reference_count of 2"
        )
    
    def test_storage_savings_calculation(self):
        """
        Test that storage savings endpoint returns correct values.
        
        Upload same content twice and verify:
        - total_physical_size = size of one file
        - total_logical_size = size * 2 (two references)
        - savings_bytes = size (one file saved)
        """
        file_content = b'hello world'
        file_size = len(file_content)
        
        file1 = SimpleUploadedFile("test1.txt", file_content, content_type="text/plain")
        file2 = SimpleUploadedFile("test2.txt", file_content, content_type="text/plain")
        
        # Upload both files
        self.client.post(self.api_url, {'file': file1}, format='multipart')
        self.client.post(self.api_url, {'file': file2}, format='multipart')
        
        # Get storage stats
        response = self.client.get(self.stats_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        stats = response.data
        self.assertEqual(
            stats['total_physical_size'],
            file_size,
            "Physical size should equal one file size"
        )
        self.assertEqual(
            stats['total_logical_size'],
            file_size * 2,
            "Logical size should equal two file sizes"
        )
        self.assertEqual(
            stats['savings_bytes'],
            file_size,
            "Savings should equal one file size (one duplicate saved)"
        )
        self.assertEqual(
            stats['unique_files'],
            1,
            "Should have 1 unique file"
        )
        self.assertEqual(
            stats['total_references'],
            2,
            "Should have 2 total references"
        )
        self.assertGreater(
            stats['savings_percentage'],
            0,
            "Savings percentage should be greater than 0"
        )
    
    def test_upload_different_content_creates_separate_filecontent(self):
        """
        Test that uploading different file contents creates separate FileContent records.
        """
        file1 = SimpleUploadedFile("test1.txt", b'content1', content_type="text/plain")
        file2 = SimpleUploadedFile("test2.txt", b'content2', content_type="text/plain")
        
        # Upload both files
        self.client.post(self.api_url, {'file': file1}, format='multipart')
        self.client.post(self.api_url, {'file': file2}, format='multipart')
        
        # Verify counts
        self.assertEqual(File.objects.count(), 2)
        self.assertEqual(FileContent.objects.count(), 2, "Different content should create separate FileContent")
        
        # Verify they reference different FileContent
        file1_obj = File.objects.get(original_filename='test1.txt')
        file2_obj = File.objects.get(original_filename='test2.txt')
        self.assertNotEqual(
            file1_obj.content,
            file2_obj.content,
            "Different content should reference different FileContent"
        )


class SearchAndFilterTestCase(APITestCase):
    """
    Test cases for search and filtering functionality.
    
    Verifies:
    - Text search on original_filename
    - Size range filtering (min_size, max_size)
    - File type filtering
    - Multiple filters can be applied simultaneously
    """
    
    def setUp(self):
        """Create test files with different properties"""
        self.api_url = '/api/files/'
        
        # Create files with different names and sizes
        self.small_file = SimpleUploadedFile(
            "small_document.txt",
            b'x' * 100,  # 100 bytes
            content_type="text/plain"
        )
        self.medium_file = SimpleUploadedFile(
            "medium_image.png",
            b'x' * 5000,  # 5000 bytes
            content_type="image/png"
        )
        self.large_file = SimpleUploadedFile(
            "large_video.mp4",
            b'x' * 50000,  # 50000 bytes
            content_type="video/mp4"
        )
        
        # Upload all files
        self.client.post(self.api_url, {'file': self.small_file}, format='multipart')
        self.client.post(self.api_url, {'file': self.medium_file}, format='multipart')
        self.client.post(self.api_url, {'file': self.large_file}, format='multipart')
    
    def test_search_by_filename(self):
        """Test that search parameter filters files by original_filename"""
        # Search for 'document'
        response = self.client.get(self.api_url, {'search': 'document'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data
        self.assertEqual(len(results), 1)
        self.assertIn('document', results[0]['original_filename'].lower())
        
        # Search for 'image'
        response = self.client.get(self.api_url, {'search': 'image'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data
        self.assertEqual(len(results), 1)
        self.assertIn('image', results[0]['original_filename'].lower())
        
        # Search for 'large'
        response = self.client.get(self.api_url, {'search': 'large'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data
        self.assertEqual(len(results), 1)
        self.assertIn('large', results[0]['original_filename'].lower())
    
    def test_filter_by_min_size(self):
        """Test that min_size parameter filters files correctly"""
        # Filter files >= 1000 bytes
        response = self.client.get(self.api_url, {'min_size': 1000})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data
        self.assertEqual(len(results), 2)  # medium and large files
        for file_data in results:
            self.assertGreaterEqual(file_data['size'], 1000)
        
        # Filter files >= 10000 bytes
        response = self.client.get(self.api_url, {'min_size': 10000})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data
        self.assertEqual(len(results), 1)  # only large file
        self.assertGreaterEqual(results[0]['size'], 10000)
    
    def test_filter_by_max_size(self):
        """Test that max_size parameter filters files correctly"""
        # Filter files <= 1000 bytes
        response = self.client.get(self.api_url, {'max_size': 1000})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data
        self.assertEqual(len(results), 1)  # only small file
        self.assertLessEqual(results[0]['size'], 1000)
        
        # Filter files <= 10000 bytes
        response = self.client.get(self.api_url, {'max_size': 10000})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data
        self.assertEqual(len(results), 2)  # small and medium files
        for file_data in results:
            self.assertLessEqual(file_data['size'], 10000)
    
    def test_filter_by_size_range(self):
        """Test that min_size and max_size can be combined"""
        # Filter files between 1000 and 10000 bytes
        response = self.client.get(self.api_url, {'min_size': 1000, 'max_size': 10000})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data
        self.assertEqual(len(results), 1)  # only medium file
        self.assertGreaterEqual(results[0]['size'], 1000)
        self.assertLessEqual(results[0]['size'], 10000)
    
    def test_filter_by_file_type(self):
        """Test that file_type parameter filters files correctly"""
        # Filter by text/plain
        response = self.client.get(self.api_url, {'file_type': 'text/plain'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['file_type'], 'text/plain')
        
        # Filter by image/png
        response = self.client.get(self.api_url, {'file_type': 'image/png'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['file_type'], 'image/png')
    
    def test_multiple_filters_combined(self):
        """Test that multiple filters can be applied simultaneously"""
        # Search for 'image' AND filter by size >= 1000
        response = self.client.get(self.api_url, {
            'search': 'image',
            'min_size': 1000
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data
        self.assertEqual(len(results), 1)
        self.assertIn('image', results[0]['original_filename'].lower())
        self.assertGreaterEqual(results[0]['size'], 1000)
        
        # Filter by file_type AND size range
        response = self.client.get(self.api_url, {
            'file_type': 'text/plain',
            'max_size': 500
        })
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        results = response.data
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]['file_type'], 'text/plain')
        self.assertLessEqual(results[0]['size'], 500)


class DataIntegrityTestCase(APITestCase):
    """
    Test cases for data integrity and reference counting.
    
    Verifies:
    - Deleting a File record decrements reference_count
    - Physical file is only deleted when last reference is removed
    - Reference counting works correctly with multiple references
    """
    
    def setUp(self):
        """Set up test data"""
        self.api_url = '/api/files/'
    
    def test_delete_file_decrements_reference_count(self):
        """
        Test that deleting a File record decrements the reference_count
        on the associated FileContent.
        """
        # Upload same content twice
        file_content = b'test content'
        file1 = SimpleUploadedFile("test1.txt", file_content, content_type="text/plain")
        file2 = SimpleUploadedFile("test2.txt", file_content, content_type="text/plain")
        
        response1 = self.client.post(self.api_url, {'file': file1}, format='multipart')
        response2 = self.client.post(self.api_url, {'file': file2}, format='multipart')
        
        file1_id = response1.data['id']
        file_content_obj = FileContent.objects.first()
        
        # Verify initial reference count
        self.assertEqual(file_content_obj.reference_count, 2)
        
        # Delete first file
        delete_response = self.client.delete(f"{self.api_url}{file1_id}/")
        self.assertEqual(delete_response.status_code, status.HTTP_204_NO_CONTENT)
        
        # Verify reference count decremented
        file_content_obj.refresh_from_db()
        self.assertEqual(
            file_content_obj.reference_count,
            1,
            "Reference count should be decremented to 1"
        )
        
        # Verify FileContent still exists
        self.assertEqual(FileContent.objects.count(), 1)
        self.assertEqual(File.objects.count(), 1)
    
    def test_physical_file_deleted_when_last_reference_removed(self):
        """
        Test that the physical file is only deleted when the last
        File reference is removed.
        """
        # Upload same content twice
        file_content = b'test content for deletion'
        file1 = SimpleUploadedFile("test1.txt", file_content, content_type="text/plain")
        file2 = SimpleUploadedFile("test2.txt", file_content, content_type="text/plain")
        
        response1 = self.client.post(self.api_url, {'file': file1}, format='multipart')
        response2 = self.client.post(self.api_url, {'file': file2}, format='multipart')
        
        file1_id = response1.data['id']
        file2_id = response2.data['id']
        file_content_obj = FileContent.objects.first()
        physical_file_name = file_content_obj.file.name
        
        # Verify physical file exists using storage API
        self.assertTrue(
            default_storage.exists(physical_file_name),
            "Physical file should exist"
        )
        
        # Delete first file - physical file should still exist
        self.client.delete(f"{self.api_url}{file1_id}/")
        file_content_obj.refresh_from_db()
        self.assertEqual(file_content_obj.reference_count, 1)
        self.assertTrue(
            default_storage.exists(physical_file_name),
            "Physical file should still exist after deleting one reference"
        )
        
        # Delete second file - physical file should be deleted
        self.client.delete(f"{self.api_url}{file2_id}/")
        
        # Verify FileContent is deleted
        self.assertEqual(FileContent.objects.count(), 0)
        self.assertEqual(File.objects.count(), 0)
        
        # Verify physical file is deleted
        self.assertFalse(
            default_storage.exists(physical_file_name),
            "Physical file should be deleted when last reference is removed"
        )
    
    def test_delete_unique_file_deletes_physical_file_immediately(self):
        """
        Test that deleting a File with unique content (reference_count=1)
        deletes the physical file immediately.
        """
        # Upload unique file
        file_content = b'unique content'
        file1 = SimpleUploadedFile("unique.txt", file_content, content_type="text/plain")
        
        response = self.client.post(self.api_url, {'file': file1}, format='multipart')
        file_id = response.data['id']
        
        file_content_obj = FileContent.objects.first()
        physical_file_name = file_content_obj.file.name
        
        # Verify physical file exists using storage API
        self.assertTrue(default_storage.exists(physical_file_name))
        
        # Delete file
        self.client.delete(f"{self.api_url}{file_id}/")
        
        # Verify FileContent is deleted
        self.assertEqual(FileContent.objects.count(), 0)
        self.assertEqual(File.objects.count(), 0)
        
        # Verify physical file is deleted
        self.assertFalse(
            default_storage.exists(physical_file_name),
            "Physical file should be deleted immediately for unique file"
        )
    
    def test_reference_count_with_multiple_uploads(self):
        """
        Test reference counting with multiple uploads of the same content.
        """
        file_content = b'same content'
        
        # Upload same content 3 times
        for i in range(3):
            file = SimpleUploadedFile(f"test{i}.txt", file_content, content_type="text/plain")
            self.client.post(self.api_url, {'file': file}, format='multipart')
        
        # Verify counts
        self.assertEqual(File.objects.count(), 3)
        self.assertEqual(FileContent.objects.count(), 1)
        
        file_content_obj = FileContent.objects.first()
        self.assertEqual(file_content_obj.reference_count, 3)
        
        # Delete one file
        file_obj = File.objects.first()
        self.client.delete(f"{self.api_url}{file_obj.id}/")
        
        # Verify reference count updated
        file_content_obj.refresh_from_db()
        self.assertEqual(file_content_obj.reference_count, 2)
        self.assertEqual(File.objects.count(), 2)
        self.assertEqual(FileContent.objects.count(), 1)


class FileUploadHandlerTestCase(TestCase):
    """
    Unit tests for FileUploadHandler logic.
    
    Tests the core deduplication logic directly.
    """
    
    def test_handle_file_upload_creates_filecontent_for_new_content(self):
        """Test that new content creates FileContent"""
        file_obj = SimpleUploadedFile("test.txt", b'new content', content_type="text/plain")
        
        file_record, is_duplicate = FileUploadHandler.handle_file_upload(
            file_obj=file_obj,
            original_filename="test.txt",
            file_type="text/plain"
        )
        
        self.assertFalse(is_duplicate)
        self.assertEqual(File.objects.count(), 1)
        self.assertEqual(FileContent.objects.count(), 1)
        self.assertEqual(file_record.original_filename, "test.txt")
    
    def test_handle_file_upload_links_to_existing_filecontent(self):
        """Test that duplicate content links to existing FileContent"""
        file_content = b'duplicate content'
        file1 = SimpleUploadedFile("test1.txt", file_content, content_type="text/plain")
        file2 = SimpleUploadedFile("test2.txt", file_content, content_type="text/plain")
        
        # Upload first file
        file_record1, is_duplicate1 = FileUploadHandler.handle_file_upload(
            file_obj=file1,
            original_filename="test1.txt",
            file_type="text/plain"
        )
        self.assertFalse(is_duplicate1)
        
        # Upload duplicate
        file_record2, is_duplicate2 = FileUploadHandler.handle_file_upload(
            file_obj=file2,
            original_filename="test2.txt",
            file_type="text/plain"
        )
        self.assertTrue(is_duplicate2)
        
        # Verify they share the same FileContent
        self.assertEqual(file_record1.content, file_record2.content)
        self.assertEqual(FileContent.objects.count(), 1)
        self.assertEqual(FileContent.objects.first().reference_count, 2)

