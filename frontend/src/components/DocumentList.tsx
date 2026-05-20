/**
 * Component displaying list of uploaded documents.
 */

import type { DocumentInfo } from '../types';

interface DocumentListProps {
  documents: DocumentInfo[];
  isLoading: boolean;
  onDelete: (id: string) => Promise<void>;
}

function formatFileSize(bytes: number): string {
  if (bytes === 0) return 'Unknown size';
  const units = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(1024));
  return `${(bytes / Math.pow(1024, i)).toFixed(1)} ${units[i]}`;
}

export function DocumentList({ documents, isLoading, onDelete }: DocumentListProps) {
  if (isLoading) {
    return (
      <div className="no-documents">
        <span className="loading-spinner" /> Loading documents...
      </div>
    );
  }

  if (documents.length === 0) {
    return (
      <div className="no-documents">
        No documents uploaded yet.<br />
        Upload a PDF, TXT, DOCX, or MD file to get started.
      </div>
    );
  }

  return (
    <ul className="document-list">
      {documents.map((doc) => (
        <li key={doc.id} className="document-item">
          <div className="document-info">
            <div className="document-name" title={doc.filename}>
              {doc.filename}
            </div>
            <div className="document-meta">
              {doc.chunk_count} chunks • {doc.file_type.toUpperCase()}
            </div>
          </div>
          <button
            className="delete-btn"
            onClick={() => onDelete(doc.id)}
            title="Delete document"
            aria-label={`Delete ${doc.filename}`}
          >
            🗑️
          </button>
        </li>
      ))}
    </ul>
  );
}
