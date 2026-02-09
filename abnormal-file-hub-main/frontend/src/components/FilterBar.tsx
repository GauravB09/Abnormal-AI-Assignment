import React, { useCallback, useMemo } from 'react';
import { MagnifyingGlassIcon, FunnelIcon } from '@heroicons/react/24/outline';
import { FileQueryParams } from '../types/file';

interface FilterBarProps {
  filters: FileQueryParams;
  onFiltersChange: (filters: FileQueryParams | ((prev: FileQueryParams) => FileQueryParams)) => void;
}

/**
 * Individual filter input field component.
 * Extracted to prevent re-creation on every render.
 */
interface FilterInputProps {
  id: string;
  label: string;
  type?: 'text' | 'number';
  value: string | number | undefined;
  onChange: (value: string | number | undefined) => void;
  placeholder?: string;
  min?: string;
  icon?: React.ReactNode;
}

const FilterInput: React.FC<FilterInputProps> = React.memo(({
  id,
  label,
  type = 'text',
  value,
  onChange,
  placeholder,
  min,
  icon,
}) => {
  const handleChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const inputValue = e.target.value;
    if (type === 'number') {
      onChange(inputValue ? parseInt(inputValue, 10) : undefined);
    } else {
      onChange(inputValue || undefined);
    }
  }, [type, onChange]);

  const displayValue = value ?? '';

  return (
    <div>
      <label htmlFor={id} className="block text-sm font-medium text-gray-700 mb-1">
        {label}
      </label>
      {icon ? (
        <div className="relative">
          <div className="absolute inset-y-0 left-0 pl-3 flex items-center pointer-events-none">
            {icon}
          </div>
          <input
            type={type}
            id={id}
            value={displayValue}
            onChange={handleChange}
            placeholder={placeholder}
            min={min}
            className="block w-full pl-10 pr-3 py-2 border border-gray-300 rounded-md leading-5 bg-white placeholder-gray-500 focus:outline-none focus:placeholder-gray-400 focus:ring-1 focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
          />
        </div>
      ) : (
        <input
          type={type}
          id={id}
          value={displayValue}
          onChange={handleChange}
          placeholder={placeholder}
          min={min}
          className="block w-full px-3 py-2 border border-gray-300 rounded-md leading-5 bg-white placeholder-gray-500 focus:outline-none focus:placeholder-gray-400 focus:ring-1 focus:ring-primary-500 focus:border-primary-500 sm:text-sm"
        />
      )}
    </div>
  );
});

FilterInput.displayName = 'FilterInput';

export const FilterBar: React.FC<FilterBarProps> = React.memo(({ filters, onFiltersChange }) => {
  // Use functional updates to avoid depending on current filters value
  const handleSearchChange = useCallback((value: string | number | undefined) => {
    onFiltersChange((prev) => ({
      ...prev,
      search: value as string | undefined,
    }));
  }, [onFiltersChange]);

  const handleFileTypeChange = useCallback((value: string | number | undefined) => {
    onFiltersChange((prev) => ({
      ...prev,
      file_type: value as string | undefined,
    }));
  }, [onFiltersChange]);

  const handleMinSizeChange = useCallback((value: string | number | undefined) => {
    onFiltersChange((prev) => ({
      ...prev,
      min_size: value as number | undefined,
    }));
  }, [onFiltersChange]);

  const handleMaxSizeChange = useCallback((value: string | number | undefined) => {
    onFiltersChange((prev) => ({
      ...prev,
      max_size: value as number | undefined,
    }));
  }, [onFiltersChange]);

  const clearFilters = useCallback(() => {
    onFiltersChange({});
  }, [onFiltersChange]);

  const hasActiveFilters = useMemo(() => Boolean(
    filters.search || filters.file_type || filters.min_size || filters.max_size
  ), [filters.search, filters.file_type, filters.min_size, filters.max_size]);

  return (
    <div className="bg-white p-4 rounded-lg shadow-sm border border-gray-200">
      <div className="flex items-center mb-4">
        <FunnelIcon className="h-5 w-5 text-gray-500 mr-2" />
        <h3 className="text-lg font-medium text-gray-900">Filters</h3>
        {hasActiveFilters && (
          <button
            onClick={clearFilters}
            className="ml-auto text-sm text-primary-600 hover:text-primary-700"
          >
            Clear all
          </button>
        )}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Search */}
        <FilterInput
          id="search"
          label="Search Filename"
          type="text"
          value={filters.search}
          onChange={handleSearchChange}
          placeholder="Search files..."
          icon={<MagnifyingGlassIcon className="h-5 w-5 text-gray-400" />}
        />

        {/* File Type */}
        <FilterInput
          id="file_type"
          label="File Type"
          type="text"
          value={filters.file_type}
          onChange={handleFileTypeChange}
          placeholder="e.g., image/png, application/pdf"
        />

        {/* Min Size */}
        <FilterInput
          id="min_size"
          label="Min Size (bytes)"
          type="number"
          value={filters.min_size}
          onChange={handleMinSizeChange}
          placeholder="Minimum size"
          min="0"
        />

        {/* Max Size */}
        <FilterInput
          id="max_size"
          label="Max Size (bytes)"
          type="number"
          value={filters.max_size}
          onChange={handleMaxSizeChange}
          placeholder="Maximum size"
          min="0"
        />
      </div>
    </div>
  );
});

FilterBar.displayName = 'FilterBar';

