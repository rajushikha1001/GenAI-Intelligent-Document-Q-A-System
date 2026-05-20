"""Tests for API endpoints."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from fastapi.testclient import TestClient
from datetime import datetime

from app.main import app
from app.api.dependencies import get_document_service, get_retrieval_service
from app.models.schemas import DocumentInfo, AnswerResponse, SourceChunk


class TestHealthEndpoint:
    """Test health check endpoint."""
    
    def test_health_check_returns_healthy(self, test_client):
        """Verify health endpoint returns 200."""
        response = test_client.get("/health")
        assert response.status_code == 200
        assert response.json()["status"] == "healthy"


class TestDocumentEndpoints:
    """Test document management endpoints."""
    
    def test_upload_document_invalid_type(self, test_client):
        """Verify rejection of unsupported file types."""
        response = test_client.post(
            "/api/v1/documents/upload",
            files={"file": ("test.exe", b"fake content", "application/octet-stream")}
        )
        assert response.status_code == 400
        assert "not supported" in response.json()["detail"]
    
    def test_list_documents_success(self, test_client):
        """Verify document listing works."""
        mock_service = MagicMock()
        mock_service.list_documents = AsyncMock(return_value=[
            DocumentInfo(
                id="doc1",
                filename="test.pdf",
                file_type="pdf",
                chunk_count=5,
                uploaded_at=datetime.utcnow(),
                file_size_bytes=1024
            )
        ])
        
        app.dependency_overrides[get_document_service] = lambda: mock_service
        
        try:
            response = test_client.get("/api/v1/documents")
            assert response.status_code == 200
            data = response.json()
            assert len(data) == 1
            assert data[0]["filename"] == "test.pdf"
        finally:
            app.dependency_overrides.clear()


class TestQuestionEndpoint:
    """Test Q&A endpoint."""
    
    def test_ask_question_success(self, test_client):
        """Verify successful question answering."""
        mock_service = MagicMock()
        mock_service.answer_question = AsyncMock(return_value=AnswerResponse(
            answer="The answer is 42.",
            sources=[
                SourceChunk(
                    text="Sample source text...",
                    document_id="doc1",
                    document_name="test.pdf",
                    relevance_score=0.95
                )
            ],
            model="gpt-4o",
            tokens_used=100
        ))
        
        app.dependency_overrides[get_retrieval_service] = lambda: mock_service
        
        try:
            response = test_client.post(
                "/api/v1/ask",
                json={"question": "What is the answer?"}
            )
            assert response.status_code == 200
            data = response.json()
            assert data["answer"] == "The answer is 42."
            assert len(data["sources"]) == 1
        finally:
            app.dependency_overrides.clear()
    
    def test_ask_question_empty_rejected(self, test_client):
        """Verify empty questions are rejected."""
        response = test_client.post(
            "/api/v1/ask",
            json={"question": ""}
        )
        assert response.status_code == 422  # Validation error
