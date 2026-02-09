from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from .models import File
from .serializers import FileSerializer
from .logic import FileUploadHandler
from .filters import FileFilter
import logging

logger = logging.getLogger(__name__)


class FileViewSet(viewsets.ModelViewSet):
    """
    ViewSet for File model with deduplication, filtering, and search support.
    
    Features:
    - File uploads with automatic deduplication
    - Filtering by file_type, date range, and size range
    - Text search on original_filename
    - Multiple filters can be applied simultaneously
    
    Filtering Examples:
    - /api/files/?file_type=image/png
    - /api/files/?start_date=2024-01-01T00:00:00&end_date=2024-12-31T23:59:59
    - /api/files/?min_size=1024&max_size=1048576
    - /api/files/?search=document
    - /api/files/?file_type=application/pdf&min_size=1000&search=report
    """
    serializer_class = FileSerializer
    filterset_class = FileFilter
    search_fields = ['original_filename']
    ordering_fields = ['uploaded_at', 'original_filename', 'file_type']
    ordering = ['-uploaded_at']  # Default ordering

    def get_queryset(self):
        """
        Optimize queryset with select_related for content to avoid N+1 queries.
        Filtering and search are automatically applied by django-filter and SearchFilter.
        """
        return File.objects.select_related('content').all()

    def get_serializer_context(self):
        """Add request to serializer context for building absolute URLs"""
        context = super().get_serializer_context()
        context['request'] = self.request
        return context

    def create(self, request, *args, **kwargs):
        """
        Handle file upload with deduplication.
        
        Process:
        1. Extract file from request
        2. Use FileUploadHandler to process upload (calculates hash, checks duplicates)
        3. Returns created File record
        """
        file_obj = request.FILES.get('file')
        if not file_obj:
            return Response(
                {'error': 'No file provided'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            # Extract metadata
            original_filename = file_obj.name
            file_type = file_obj.content_type or 'application/octet-stream'
            
            # Use FileUploadHandler to process upload with deduplication
            file_record, is_duplicate = FileUploadHandler.handle_file_upload(
                file_obj=file_obj,
                original_filename=original_filename,
                file_type=file_type
            )
            
            # Serialize and return the created file record with is_duplicate flag
            serializer = self.get_serializer(file_record)
            response_data = serializer.data
            response_data['is_duplicate'] = is_duplicate
            headers = self.get_success_headers(response_data)
            
            return Response(
                response_data, 
                status=status.HTTP_201_CREATED, 
                headers=headers
            )
            
        except Exception as e:
            logger.error(f"Error in file upload: {str(e)}", exc_info=True)
            return Response(
                {'error': f'Failed to upload file: {str(e)}'}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['get'], url_path='stats')
    def storage_stats(self, request):
        """
        Custom action to get storage statistics and deduplication savings.
        
        Endpoint: GET /api/files/stats/
        
        Returns:
        {
            "total_physical_size": bytes,
            "total_logical_size": bytes,
            "savings_bytes": bytes,
            "savings_percentage": float,
            "unique_files": int,
            "total_references": int
        }
        """
        try:
            stats = FileUploadHandler.get_storage_statistics()
            return Response(stats, status=status.HTTP_200_OK)
        except Exception as e:
            logger.error(f"Error calculating storage stats: {str(e)}", exc_info=True)
            return Response(
                {'error': f'Failed to calculate storage statistics: {str(e)}'}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
