"""Tests for the document processing service."""

import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from app.services.document_service import DocumentService
from app.utils.text_processing import chunk_text, clean_text


class TestTextProcessing:
    """Test text processing utilities."""
    
    def test_clean_text_removes_extra_whitespace(self):
        """Verify clean_text collapses multiple spaces."""
        text = "Hello    world   with   spaces"
        result = clean_text(text)
        assert result == "Hello world with spaces"
    
    def test_clean_text_normalizes_newlines(self):
        """Verify clean_text handles mixed newlines."""
        text = "Line1\n\n\nLine2\r\nLine3"
        result = clean_text(text)
        assert "  " not in result  # No double spaces
    
    def test_chunk_text_respects_size_limit(self):
        """Verify chunks don't exceed the specified size."""
        text = "This is a test. " * 100
        chunks = chunk_text(text, chunk_size=100, chunk_overlap=10)
        
        for chunk in chunks:
            assert len(chunk) <= 150  # Allow some margin for sentence boundaries
    
    def test_chunk_text_creates_overlap(self):
        """Verify chunks have overlapping content."""
        text = "Sentence one. Sentence two. Sentence three. Sentence four. Sentence five."
        chunks = chunk_text(text, chunk_size=50, chunk_overlap=20)
        
        # With overlap, consecutive chunks should share some content
        if len(chunks) > 1:
            # At least some words should appear in multiple chunks
            all_words = set()
            overlap_found = False
            for i in range(len(chunks) - 1):
                words_current = set(chunks[i].split())
                words_next = set(chunks[i + 1].split())
                if words_current & words_next:
                    overlap_found = True
                    break
            assert overlap_found or len(chunks) == 1
    
    def test_chunk_text_handles_empty_input(self):
        """Verify empty text returns empty list."""
        assert chunk_text("") == []
        assert chunk_text("   ") == []
    
    def test_chunk_text_handles_short_text(self):
        """Verify short text returns single chunk."""
        text = "Short text."
        chunks = chunk_text(text, chunk_size=500)
        assert len(chunks) == 1
        assert chunks[0] == "Short text."


class TestDocumentService:
    """Test document service operations."""
    
    @pytest.mark.asyncio
    async def test_process_document_success(
        self,
        mock_vector_store,
        mock_embedding_service,
        sample_pdf_path
    ):
        """Verify successful document processing."""
        service = DocumentService(
            vector_store=mock_vector_store,
            embedding_service=mock_embedding_service,
            chunk_size=500,
            chunk_overlap=50
        )
        
        with patch('app.services.document_service.parse_file') as mock_parse:
            mock_parse.return_value = "This is the document content. " * 20
            
            chunk_count = await service.process_document(
                doc_id="test-123",
                file_path=sample_pdf_path,
                filename="test.pdf",
                file_type="pdf"
            )
        
        assert chunk_count > 0
        assert mock_vector_store.add.called
        assert mock_embedding_service.embed_texts.called
    
    @pytest.mark.asyncio
    async def test_list_documents_returns_unique(
        self,
        mock_vector_store,
        mock_embedding_service
    ):
        """Verify list_documents deduplicates by document ID."""
        # Setup mock to return duplicate document IDs
        mock_vector_store.get.return_value = {
            "metadatas": [
                {"document_id": "doc1", "document_name": "file1.pdf",
                 "total_chunks": 3, "file_type": "pdf",
                 "uploaded_at": "2024-01-01T00:00:00"},
                {"document_id": "doc1", "document_name": "file1.pdf",
                 "total_chunks": 3, "file_type": "pdf",
                 "uploaded_at": "2024-01-01T00:00:00"},
                {"document_id": "doc2", "document_name": "file2.txt",
                 "total_chunks": 2, "file_type": "txt",
                 "uploaded_at": "2024-01-02T00:00:00"},
            ]
        }
        
        service = DocumentService(
            vector_store=mock_vector_store,
            embedding_service=mock_embedding_service
        )
        
        documents = await service.list_documents()
        
        assert len(documents) == 2
        doc_ids = [d.id for d in documents]
        assert "doc1" in doc_ids
        assert "doc2" in doc_ids
