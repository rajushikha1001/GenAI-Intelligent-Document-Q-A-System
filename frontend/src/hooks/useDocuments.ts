/**
 * Custom hook for document management.
 * 
 * Provides state and operations for document list, upload, and deletion
 * with loading and error states.
 */

import { useState, useEffect, useCallback } from 'react';
import type { DocumentInfo } from '../types';
import * as api from '../services/api';

interface UseDocumentsReturn {
  documents: DocumentInfo[];
  isLoading: boolean;
  error: string | null;
  uploadDocument: (file: File) => Promise<void>;
  deleteDocument: (id: string) => Promise<void>;
  refreshDocuments: () => Promise<void>;
  uploadProgress: number | null;
}

/**
 * Hook for managing document state and operations.
 * 
 * Handles:
 * - Loading document list on mount
 * - Document upload with progress tracking
 * - Document deletion with optimistic updates
 * - Error state management
 */
export function useDocuments(): UseDocumentsReturn {
  const [documents, setDocuments] = useState<DocumentInfo[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);

  // Fetch documents on mount
  const refreshDocuments = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    
    try {
      const docs = await api.listDocuments();
      setDocuments(docs);
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Failed to load documents';
      setError(message);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshDocuments();
  }, [refreshDocuments]);

  // Upload a new document
  const uploadDocument = useCallback(async (file: File) => {
    setUploadProgress(0);
    setError(null);
    
    try {
      // Simulate progress (real progress would require XHR or fetch with streams)
      const progressInterval = setInterval(() => {
        setUploadProgress(prev => {
          if (prev === null || prev >= 90) return prev;
          return prev + 10;
        });
      }, 200);
      
      const response = await api.uploadDocument(file);
      
      clearInterval(progressInterval);
      setUploadProgress(100);
      
      // Add new document to list
      setDocuments(prev => [response.document, ...prev]);
      
      // Clear progress after a short delay
      setTimeout(() => setUploadProgress(null), 500);
    } catch (err) {
      setUploadProgress(null);
      const message = err instanceof Error ? err.message : 'Upload failed';
      setError(message);
      throw err;
    }
  }, []);

  // Delete a document
  const deleteDocument = useCallback(async (id: string) => {
    setError(null);
    
    // Optimistic update
    const previousDocs = documents;
    setDocuments(prev => prev.filter(doc => doc.id !== id));
    
    try {
      await api.deleteDocument(id);
    } catch (err) {
      // Rollback on error
      setDocuments(previousDocs);
      const message = err instanceof Error ? err.message : 'Delete failed';
      setError(message);
      throw err;
    }
  }, [documents]);

  return {
    documents,
    isLoading,
    error,
    uploadDocument,
    deleteDocument,
    refreshDocuments,
    uploadProgress,
  };
}
