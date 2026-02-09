import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { fileService } from '../services/fileService';
import { ChartBarIcon } from '@heroicons/react/24/outline';

/**
 * Formats bytes to human-readable format
 */
function formatBytes(bytes: number): string {
  if (bytes === 0) return '0 Bytes';
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB', 'TB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
}

export const StorageEfficiencyCard: React.FC = () => {
  const { data: stats, isLoading, error } = useQuery({
    queryKey: ['storageStats'],
    queryFn: fileService.getStorageStats,
    refetchInterval: 30000, // Refetch every 30 seconds
  });

  if (isLoading) {
    return (
      <div className="bg-white rounded-lg shadow p-6">
        <div className="animate-pulse">
          <div className="h-4 bg-gray-200 rounded w-1/4 mb-4"></div>
          <div className="h-8 bg-gray-200 rounded w-1/2"></div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="bg-white rounded-lg shadow p-6">
        <div className="text-sm text-red-600">Failed to load storage statistics</div>
      </div>
    );
  }

  if (!stats) {
    return null;
  }

  return (
    <div className="bg-gradient-to-r from-primary-500 to-primary-600 rounded-lg shadow-lg p-6 text-white">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center">
          <ChartBarIcon className="h-6 w-6 mr-2" />
          <h2 className="text-xl font-semibold">Storage Efficiency</h2>
        </div>
        {stats.savings_percentage > 0 && (
          <span className="bg-white bg-opacity-20 px-3 py-1 rounded-full text-sm font-medium">
            {stats.savings_percentage.toFixed(1)}% Saved
          </span>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div>
          <p className="text-primary-100 text-sm mb-1">Storage Saved</p>
          <p className="text-2xl font-bold">{formatBytes(stats.savings_bytes)}</p>
        </div>
        <div>
          <p className="text-primary-100 text-sm mb-1">Unique Files</p>
          <p className="text-2xl font-bold">{stats.unique_files}</p>
        </div>
        <div>
          <p className="text-primary-100 text-sm mb-1">Total References</p>
          <p className="text-2xl font-bold">{stats.total_references}</p>
        </div>
      </div>

      <div className="mt-4 pt-4 border-t border-primary-400 border-opacity-30">
        <div className="flex justify-between text-sm">
          <span className="text-primary-100">Physical Storage:</span>
          <span className="font-medium">{formatBytes(stats.total_physical_size)}</span>
        </div>
        <div className="flex justify-between text-sm mt-1">
          <span className="text-primary-100">Logical Storage:</span>
          <span className="font-medium">{formatBytes(stats.total_logical_size)}</span>
        </div>
      </div>
    </div>
  );
};

