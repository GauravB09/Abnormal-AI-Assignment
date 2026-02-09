/**
 * File interface matching the backend FileSerializer response.
 * Represents a logical file record with metadata and reference to physical content.
 */
export interface File {
  id: string;
  original_filename: string;
  file_type: string;
  size: number;
  uploaded_at: string;
  file: string; // URL to the physical file
  content_hash: string; // SHA-256 hash of the file content (for deduplication)
  is_duplicate?: boolean; // Only present in upload response, indicates if file was a duplicate
}

/**
 * Query parameters for filtering and searching files.
 * All parameters are optional and can be combined.
 */
export interface FileQueryParams {
  // Text search on filename
  search?: string;
  
  // Filter by file type (exact match, case-insensitive)
  file_type?: string;
  
  // Date range filtering (ISO format: YYYY-MM-DDTHH:MM:SS)
  start_date?: string;
  end_date?: string;
  
  // Size range filtering (in bytes)
  min_size?: number;
  max_size?: number;
  
  // Ordering (field name, prefix with '-' for descending)
  ordering?: string;
}

/**
 * Storage statistics response from /api/files/stats/ endpoint.
 */
export interface StorageStats {
  total_physical_size: number; // Sum of unique file sizes (bytes)
  total_logical_size: number; // Sum of all file record sizes (bytes)
  savings_bytes: number; // Storage saved through deduplication (bytes)
  savings_percentage: number; // Percentage of storage saved
  unique_files: number; // Number of unique FileContent records
  total_references: number; // Total number of File records
} 