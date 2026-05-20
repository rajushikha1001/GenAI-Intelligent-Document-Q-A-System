/**
 * TypeScript type definitions for the application.
 * 
 * These types mirror the backend Pydantic schemas to ensure
 * type safety across the API boundary.
 */

/** Metadata about an uploaded document */
export interface DocumentInfo {
  id: string;
  filename: string;
  file_type: string;
  chunk_count: number;
  uploaded_at: string;
  file_size_bytes: number;
}

/** Response from document upload endpoint */
export interface DocumentUploadResponse {
  success: boolean;
  document: DocumentInfo;
  message: string;
}

/** A source chunk used in an answer */
export interface SourceChunk {
  text: string;
  document_id: string;
  document_name: string;
  relevance_score: number;
}

/** Response from the Q&A endpoint */
export interface AnswerResponse {
  answer: string;
  sources: SourceChunk[];
  model: string;
  tokens_used: number;
}

/** A message in the chat interface */
export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  sources?: SourceChunk[];
  timestamp: Date;
}

/** Request body for asking a question */
export interface QuestionRequest {
  question: string;
  document_ids?: string[];
  top_k?: number;
}

/** Generic API error response */
export interface ApiError {
  error: string;
  message: string;
  details?: Record<string, unknown>;
}
