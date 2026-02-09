import axios from 'axios';
import { File as FileType, FileQueryParams, StorageStats } from '../types/file';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';

/**
 * Builds query string from FileQueryParams object.
 * Filters out undefined/null values and formats dates if needed.
 */
function buildQueryString(params: FileQueryParams): string {
  const searchParams = new URLSearchParams();
  
  if (params.search) {
    searchParams.append('search', params.search);
  }
  
  if (params.file_type) {
    searchParams.append('file_type', params.file_type);
  }
  
  if (params.start_date) {
    searchParams.append('start_date', params.start_date);
  }
  
  if (params.end_date) {
    searchParams.append('end_date', params.end_date);
  }
  
  if (params.min_size !== undefined) {
    searchParams.append('min_size', params.min_size.toString());
  }
  
  if (params.max_size !== undefined) {
    searchParams.append('max_size', params.max_size.toString());
  }
  
  if (params.ordering) {
    searchParams.append('ordering', params.ordering);
  }
  
  const queryString = searchParams.toString();
  return queryString ? `?${queryString}` : '';
}

export const fileService = {
  /**
   * Upload a file with automatic deduplication.
   * The backend will calculate the hash and either create new content
   * or link to existing content if duplicate is found.
   * 
   * @param file - File object to upload
   * @returns Promise resolving to the created File record
   */
  async uploadFile(file: File): Promise<FileType> {
    const formData = new FormData();
    formData.append('file', file);

    const response = await axios.post(`${API_URL}/files/`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response.data;
  },

  /**
   * Fetch files with optional filtering and search.
   * 
   * @param params - Optional query parameters for filtering/searching
   * @returns Promise resolving to array of File records
   * 
   * @example
   * // Get all files
   * const files = await fileService.getFiles();
   * 
   * // Search by filename
   * const files = await fileService.getFiles({ search: 'document' });
   * 
   * // Filter by type and size
   * const files = await fileService.getFiles({
   *   file_type: 'image/png',
   *   min_size: 1024,
   *   max_size: 1048576
   * });
   * 
   * // Combine multiple filters
   * const files = await fileService.getFiles({
   *   file_type: 'application/pdf',
   *   start_date: '2024-01-01T00:00:00',
   *   end_date: '2024-12-31T23:59:59',
   *   search: 'report',
   *   ordering: '-uploaded_at'
   * });
   */
  async getFiles(params?: FileQueryParams): Promise<FileType[]> {
    const queryString = params ? buildQueryString(params) : '';
    const response = await axios.get(`${API_URL}/files${queryString}`);
    return response.data;
  },

  /**
   * Delete a file by ID.
   * The backend handles reference counting and will delete physical file
   * only when no more File records reference it.
   * 
   * @param id - UUID of the file to delete
   */
  async deleteFile(id: string): Promise<void> {
    await axios.delete(`${API_URL}/files/${id}/`);
  },

  /**
   * Download a file by its URL.
   * 
   * @param fileUrl - Full URL to the file
   * @param filename - Filename to use for the download
   */
  async downloadFile(fileUrl: string, filename: string): Promise<void> {
    try {
      const response = await axios.get(fileUrl, {
        responseType: 'blob',
      });
      
      // Create a blob URL and trigger download
      const blob = new Blob([response.data]);
      const url = window.URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = filename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url);
    } catch (error) {
      console.error('Download error:', error);
      throw new Error('Failed to download file');
    }
  },

  /**
   * Get storage statistics and deduplication savings.
   * 
   * @returns Promise resolving to StorageStats object with:
   *   - total_physical_size: Sum of unique file sizes
   *   - total_logical_size: Sum of all file record sizes
   *   - savings_bytes: Storage saved through deduplication
   *   - savings_percentage: Percentage of storage saved
   *   - unique_files: Number of unique FileContent records
   *   - total_references: Total number of File records
   * 
   * @example
   * const stats = await fileService.getStorageStats();
   * console.log(`Saved ${stats.savings_bytes} bytes (${stats.savings_percentage}%)`);
   */
  async getStorageStats(): Promise<StorageStats> {
    const response = await axios.get(`${API_URL}/files/stats/`);
    return response.data;
  },
}; 