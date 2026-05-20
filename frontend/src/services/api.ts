/**
 * API client for backend communication.
 * 
 * Provides type-safe methods for all backend endpoints with
 * error handling and response transformation.
 */

import type {
  DocumentInfo,
  DocumentUploadResponse,
  AnswerResponse,
  QuestionRequest,
  ApiError,
} from '../types';

/** Base URL for API requests */
const API_BASE = '/api/v1';

/**
 * Custom error class for API errors.
 * Captures both the error message and any additional details
 * returned by the backend.
 */
export class ApiRequestError extends Error {
  constructor(
    message: string,
    public status: number,
    public details?: Record<string, unknown>
  ) {
    super(message);
    this.name = 'ApiRequestError';
  }
}

/**
 * Generic fetch wrapper with error handling.
 * 
 * Automatically parses JSON responses and transforms error
 * responses into ApiRequestError instances.
 */
async function fetchApi<T>(
  endpoint: string,
  options: RequestInit = {}
): Promise<T> {
  const url = `${API_BASE}${endpoint}`;
  
  const response = await fetch(url, {
    ...options,
    headers: {
      'Accept': 'application/json',
      ...options.headers,
    },
  });
  
  if (!response.ok) {
    let errorMessage = `Request failed: ${response.status}`;
    let details: Record<string, unknown> | undefined;
    
    try {
      const errorData: ApiError = await response.json();
      errorMessage = errorData.message || errorData.error || errorMessage;
      details = errorData.details;
    } catch {
      // Response wasn't JSON, use status text
      errorMessage = response.statusText || errorMessage;
    }
    
    throw new ApiRequestError(errorMessage, response.status, details);
  }
  
  // Handle 204 No Content responses
  if (response.status === 204) {
    return undefined as T;
  }
  
  return response.json();
}

/**
 * Upload a document for processing.
 * 
 * Sends the file as multipart/form-data and returns
 * metadata about the processed document.
 */
export async function uploadDocument(file: File): Promise<DocumentUploadResponse> {
  const formData = new FormData();
  formData.append('file', file);
  
  return fetchApi<DocumentUploadResponse>('/documents/upload', {
    method: 'POST',
    body: formData,
  });
}

/**
 * Get list of all uploaded documents.
 */
export async function listDocuments(): Promise<DocumentInfo[]> {
  return fetchApi<DocumentInfo[]>('/documents');
}

/**
 * Delete a document by ID.
 */
export async function deleteDocument(documentId: string): Promise<void> {
  await fetchApi<void>(`/documents/${documentId}`, {
    method: 'DELETE',
  });
}

/**
 * Ask a question and get an AI-generated answer.
 */
export async function askQuestion(request: QuestionRequest): Promise<AnswerResponse> {
  return fetchApi<AnswerResponse>('/ask', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(request),
  });
}
