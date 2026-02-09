from rest_framework import serializers
from .models import File, FileContent


class FileContentSerializer(serializers.ModelSerializer):
    """Serializer for FileContent (read-only for API responses)"""
    class Meta:
        model = FileContent
        fields = ['hash', 'size', 'created_at', 'reference_count']
        read_only_fields = ['hash', 'size', 'created_at', 'reference_count']


class FileSerializer(serializers.ModelSerializer):
    """
    Serializer for File model with deduplication support.
    
    Note: File uploads are handled directly in the view using FileUploadHandler.
    This serializer is used for reading File records and their associated content.
    """
    # Expose file URL and size as properties from FileContent
    file = serializers.SerializerMethodField()
    size = serializers.SerializerMethodField()
    # Include content hash for reference (useful for debugging/deduplication info)
    content_hash = serializers.CharField(source='content.hash', read_only=True)
    
    class Meta:
        model = File
        fields = [
            'id', 
            'file', 
            'original_filename', 
            'file_type', 
            'size', 
            'uploaded_at',
            'content_hash'
        ]
        read_only_fields = ['id', 'file', 'size', 'uploaded_at', 'content_hash']
    
    def get_file(self, obj):
        """Get file URL from associated FileContent"""
        if obj.content and obj.content.file:
            request = self.context.get('request')
            if request:
                return request.build_absolute_uri(obj.content.file.url)
            return obj.content.file.url
        return None
    
    def get_size(self, obj):
        """Get file size from associated FileContent"""
        return obj.content.size if obj.content else None 