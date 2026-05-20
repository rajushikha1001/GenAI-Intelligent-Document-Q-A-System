/**
 * Tests for the main App component.
 */

import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import App from '../src/App';

// Mock the API module
vi.mock('../src/services/api', () => ({
  listDocuments: vi.fn().mockResolvedValue([]),
  uploadDocument: vi.fn().mockResolvedValue({
    success: true,
    document: {
      id: 'test-id',
      filename: 'test.pdf',
      file_type: 'pdf',
      chunk_count: 5,
      uploaded_at: new Date().toISOString(),
      file_size_bytes: 1024,
    },
    message: 'Success',
  }),
  askQuestion: vi.fn().mockResolvedValue({
    answer: 'Test answer',
    sources: [],
    model: 'gpt-4o',
    tokens_used: 100,
  }),
}));

describe('App', () => {
  it('renders the header', () => {
    render(<App />);
    expect(screen.getByText('📄 Document Q&A')).toBeInTheDocument();
  });

  it('shows upload instructions when no documents', async () => {
    render(<App />);
    expect(await screen.findByText(/no documents uploaded/i)).toBeInTheDocument();
  });

  it('shows empty chat state', () => {
    render(<App />);
    expect(screen.getByText(/ask a question about your documents/i)).toBeInTheDocument();
  });
});
