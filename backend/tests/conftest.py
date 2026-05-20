"""
Pytest fixtures and configuration.

Provides reusable test fixtures for the test suite, including
mock services, test data, and HTTP client setup.
"""

import pytest
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock
from fastapi.testclient import TestClient

# Override settings before importing app
import os
os.environ["OPENAI_API_KEY"] = "test-key-not-real"
os.environ["CHROMA_PERSIST_DIR"] = "/tmp/test_chroma"
os.environ["ENVIRONMENT"] = "test"

from app.main import app
from app.api.dependencies import (
    get_document_service,
    get_retrieval_service,
    get_vector_store
)


@pytest.fixture
def test_client():
    """Create a test client for the FastAPI app."""
    return TestClient(app)


@pytest.fixture
def mock_vector_store():
    """Create a mock ChromaDB collection."""
    mock = MagicMock()
    mock.add = MagicMock()
    mock.query = MagicMock(return_value={
        "documents": [["Test chunk content"]],
        "metadatas": [[{
            "document_id": "test-doc-id",
            "document_name": "test.pdf",
            "chunk_index": 0
        }]],
        "distances": [[0.1]]
    })
    mock.get = MagicMock(return_value={
        "ids": ["test-doc-id_chunk_0"],
        "metadatas": [{
            "document_id": "test-doc-id",
            "document_name": "test.pdf",
            "total_chunks": 1,
            "file_type": "pdf",
            "uploaded_at": "2024-01-01T00:00:00"
        }]
    })
    mock.delete = MagicMock()
    mock._client = MagicMock()
    mock._client.persist = MagicMock()
    return mock


@pytest.fixture
def mock_embedding_service():
    """Create a mock embedding service."""
    mock = MagicMock()
    mock.embed_text = AsyncMock(return_value=[0.1] * 1536)
    mock.embed_texts = AsyncMock(return_value=[[0.1] * 1536])
    return mock


@pytest.fixture
def mock_llm_service():
    """Create a mock LLM service."""
    mock = MagicMock()
    mock.model = "gpt-4o-test"
    mock.generate_answer = AsyncMock(return_value=(
        "This is a test answer based on the context.",
        150
    ))
    return mock


@pytest.fixture
def sample_text():
    """Sample text for testing chunking."""
    return """
    This is a sample document for testing purposes. It contains multiple sentences
    that should be chunked appropriately. The chunking algorithm should preserve
    sentence boundaries where possible.
    
    This is a second paragraph with more content. It helps test that paragraph
    boundaries are also respected during the chunking process.
    
    Finally, this third paragraph ensures we have enough content to generate
    multiple chunks when using small chunk sizes for testing.
    """


@pytest.fixture
def sample_pdf_path(tmp_path):
    """Create a sample text file for testing (simulating PDF content)."""
    file_path = tmp_path / "test.txt"
    file_path.write_text("This is test content from a document.")
    return file_path
