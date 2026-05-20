"""
FastAPI dependency injection configuration.

Dependencies are functions that provide shared resources to route handlers.
Using dependencies ensures proper resource management and makes testing easier
by allowing dependency override.
"""

from functools import lru_cache

import chromadb
from chromadb.config import Settings as ChromaSettings
import structlog

from app.config import get_settings
from app.services.document_service import DocumentService
from app.services.embedding_service import EmbeddingService
from app.services.retrieval_service import RetrievalService
from app.services.llm_service import LLMService


logger = structlog.get_logger()


@lru_cache
def get_chroma_client() -> chromadb.Client:
    """
    Get a cached ChromaDB client instance.
    
    Uses persistent storage in production to maintain the vector index
    across application restarts. The lru_cache decorator ensures we
    reuse the same client throughout the application lifecycle.
    """
    settings = get_settings()
    
    logger.info(
        "initializing_chroma_client",
        persist_dir=settings.chroma_persist_dir
    )
    
    return chromadb.Client(ChromaSettings(
        chroma_db_impl="duckdb+parquet",
        persist_directory=settings.chroma_persist_dir,
        anonymized_telemetry=False
    ))


@lru_cache
def get_vector_store() -> chromadb.Collection:
    """
    Get or create the ChromaDB collection for document vectors.
    
    The collection stores document chunk embeddings along with metadata.
    Using get_or_create_collection ensures idempotent initialization.
    """
    settings = get_settings()
    client = get_chroma_client()
    
    return client.get_or_create_collection(
        name=settings.collection_name,
        metadata={"hnsw:space": "cosine"}  # Use cosine similarity
    )


@lru_cache
def get_embedding_service() -> EmbeddingService:
    """Get cached embedding service instance."""
    settings = get_settings()
    return EmbeddingService(
        api_key=settings.openai_api_key,
        model=settings.embedding_model
    )


@lru_cache
def get_llm_service() -> LLMService:
    """Get cached LLM service instance."""
    settings = get_settings()
    return LLMService(
        api_key=settings.openai_api_key,
        model=settings.llm_model,
        max_tokens=settings.max_tokens,
        temperature=settings.temperature
    )


def get_document_service() -> DocumentService:
    """
    Get document service instance.
    
    Not cached because it depends on the vector store which may
    be updated between requests.
    """
    settings = get_settings()
    return DocumentService(
        vector_store=get_vector_store(),
        embedding_service=get_embedding_service(),
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap
    )


def get_retrieval_service() -> RetrievalService:
    """Get retrieval service instance."""
    settings = get_settings()
    return RetrievalService(
        vector_store=get_vector_store(),
        embedding_service=get_embedding_service(),
        llm_service=get_llm_service(),
        top_k=settings.top_k
    )
