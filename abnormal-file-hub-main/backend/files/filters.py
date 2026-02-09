"""
Filter definitions for File model.

Provides filtering capabilities for:
- file_type (exact match)
- uploaded_at (date range)
- size (min/max range)
- original_filename (text search via SearchFilter)
"""
import django_filters
from .models import File


class FileFilter(django_filters.FilterSet):
    """
    FilterSet for File model with support for:
    - file_type: Exact match filtering
    - uploaded_at: Date range filtering (start_date, end_date)
    - size: Size range filtering (min_size, max_size) via content relationship
    - original_filename: Text search (handled by SearchFilter in view)
    """
    
    # Exact match for file_type
    file_type = django_filters.CharFilter(
        field_name='file_type',
        lookup_expr='iexact',
        help_text="Filter by exact file type (case-insensitive)"
    )
    
    # Date range filtering for uploaded_at
    start_date = django_filters.DateTimeFilter(
        field_name='uploaded_at',
        lookup_expr='gte',
        help_text="Filter files uploaded on or after this date (ISO format: YYYY-MM-DDTHH:MM:SS)"
    )
    
    end_date = django_filters.DateTimeFilter(
        field_name='uploaded_at',
        lookup_expr='lte',
        help_text="Filter files uploaded on or before this date (ISO format: YYYY-MM-DDTHH:MM:SS)"
    )
    
    # Size range filtering (through FileContent relationship)
    min_size = django_filters.NumberFilter(
        field_name='content__size',
        lookup_expr='gte',
        help_text="Filter files with size greater than or equal to this value (in bytes)"
    )
    
    max_size = django_filters.NumberFilter(
        field_name='content__size',
        lookup_expr='lte',
        help_text="Filter files with size less than or equal to this value (in bytes)"
    )
    
    class Meta:
        model = File
        fields = ['file_type', 'start_date', 'end_date', 'min_size', 'max_size']
        # Note: original_filename search is handled by SearchFilter in the view

