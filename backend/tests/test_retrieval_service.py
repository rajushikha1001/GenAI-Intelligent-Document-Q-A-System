"""Tests for the retrieval service."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from app.services.retrieval_service import RetrievalService
from app.models.schemas import AnswerResponse


class TestRetrievalService:
    """Test RAG retrieval pipeline."""
    
    @pytest.mark.asyncio
    async def test_answer_question_success(
        self,
        mock_vector_store,
        mock_embedding_service,
        mock_llm_service
    ):
        """Verify successful question answering."""
        service = RetrievalService(
            vector_store=mock_vector_store,
            embedding_service=mock_embedding_service,
            llm_service=mock_llm_service,
            top_k=5
        )
        
        response = await service.answer_question(
            question="What is the main topic?"
        )
        
        assert isinstance(response, AnswerResponse)
        assert response.answer == "This is a test answer based on the context."
        assert response.model == "gpt-4o-test"
        assert response.tokens_used == 150
        assert len(response.sources) == 1
    
    @pytest.mark.asyncio
    async def test_answer_question_with_document_filter(
        self,
        mock_vector_store,
        mock_embedding_service,
        mock_llm_service
    ):
        """Verify document filtering is applied."""
        service = RetrievalService(
            vector_store=mock_vector_store,
            embedding_service=mock_embedding_service,
            llm_service=mock_llm_service
        )
        
        await service.answer_question(
            question="Test question",
            document_ids=["doc1", "doc2"]
        )
        
        # Verify query was called with filter
        call_args = mock_vector_store.query.call_args
        assert call_args.kwargs.get("where") is not None
    
    @pytest.mark.asyncio
    async def test_answer_question_no_results(
        self,
        mock_vector_store,
        mock_embedding_service,
        mock_llm_service
    ):
        """Verify handling when no chunks are found."""
        mock_vector_store.query.return_value = {
            "documents": [[]],
            "metadatas": [[]],
            "distances": [[]]
        }
        
        service = RetrievalService(
            vector_store=mock_vector_store,
            embedding_service=mock_embedding_service,
            llm_service=mock_llm_service
        )
        
        response = await service.answer_question(
            question="Unknown topic question"
        )
        
        assert "couldn't find" in response.answer.lower()
        assert len(response.sources) == 0
        assert response.tokens_used == 0
