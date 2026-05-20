"""
Document processing service.

Handles the end-to-end workflow of document ingestion:
parsing, chunking, embedding generation, and vector storage.
"""

from datetime import datetime
from pathlib import Path
from typing import List
import json

import structlog
import chromadb

from app.models.schemas import DocumentInfo
from app.models.exceptions import DocumentNotFoundError, DocumentProcessingError
from app.services.embedding_service import EmbeddingService
from app.utils.file_handlers import parse_file
from app.utils.text_processing import chunk_text


logger = structlog.get_logger()


class DocumentService:
    """
    Service for document processing and storage operations.
    
    Coordinates the pipeline from raw file to searchable vectors:
    1. Parse file to extract text
    2. Chunk text into smaller segments
    3. Generate embeddings for each chunk
    4. Store embeddings with metadata in vector database
    
    Attributes:
        vector_store: ChromaDB collection for storing vectors
        embedding_service: Service for generating embeddings
        chunk_size: Target size for text chunks
        chunk_overlap: Overlap between consecutive chunks
    """
    
    def __init__(
        self,
        vector_store: chromadb.Collection,
        embedding_service: EmbeddingService,
        chunk_size: int = 500,
        chunk_overlap: int = 50
    ):
        """
        Initialize the document service.
        
        Args:
            vector_store: ChromaDB collection for vectors
            embedding_service: Service for generating embeddings
            chunk_size: Target chunk size in characters
            chunk_overlap: Overlap between chunks in characters
        """
        self.vector_store = vector_store
        self.embedding_service = embedding_service
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    async def process_document(
        self,
        doc_id: str,
        file_path: Path,
        filename: str,
        file_type: str
    ) -> int:
        """
        Process a document through the full ingestion pipeline.
        
        Steps:
        1. Parse the file to extract raw text
        2. Split text into overlapping chunks
        3. Generate embeddings for all chunks (batched)
        4. Store chunks with embeddings in vector database
        5. Store document metadata
        
        Args:
            doc_id: Unique identifier for the document
            file_path: Path to the uploaded file
            filename: Original filename for display
            file_type: File extension (pdf, txt, etc.)
            
        Returns:
            Number of chunks created
            
        Raises:
            DocumentProcessingError: If any step fails
        """
        logger.info(
            "processing_document",
            doc_id=doc_id,
            filename=filename,
            file_type=file_type
        )
        
        # Step 1: Parse file to text
        text = parse_file(file_path, file_type)
        
        if not text.strip():
            raise DocumentProcessingError(
                "Document contains no extractable text",
                details={"doc_id": doc_id, "filename": filename}
            )
        
        # Step 2: Chunk the text
        chunks = chunk_text(
            text,
            chunk_size=self.chunk_size,
            chunk_overlap=self.chunk_overlap
        )
        
        logger.info(
            "document_chunked",
            doc_id=doc_id,
            chunk_count=len(chunks),
            total_chars=len(text)
        )
        
        if not chunks:
            raise DocumentProcessingError(
                "Failed to create text chunks",
                details={"doc_id": doc_id}
            )
        
        # Step 3: Generate embeddings for all chunks
        embeddings = await self.embedding_service.embed_texts(chunks)
        
        # Step 4: Store in vector database
        # ChromaDB requires string IDs for each item
        chunk_ids = [f"{doc_id}_chunk_{i}" for i in range(len(chunks))]
        
        # Metadata for each chunk enables filtering and display
        metadatas = [
            {
                "document_id": doc_id,
                "document_name": filename,
                "chunk_index": i,
                "total_chunks": len(chunks),
                "file_type": file_type,
                "uploaded_at": datetime.utcnow().isoformat()
            }
            for i in range(len(chunks))
        ]
        
        # Add to ChromaDB
        self.vector_store.add(
            ids=chunk_ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas
        )
        
        # Persist changes
        self.vector_store._client.persist()
        
        logger.info(
            "document_indexed",
            doc_id=doc_id,
            chunks_stored=len(chunks)
        )
        
        return len(chunks)
    
    async def list_documents(self) -> List[DocumentInfo]:
        """
        List all unique documents in the vector store.
        
        Retrieves metadata from stored chunks and deduplicates
        to get unique document entries.
        
        Returns:
            List of DocumentInfo objects
        """
        # Get all items from the collection
        results = self.vector_store.get(
            include=["metadatas"]
        )
        
        if not results["metadatas"]:
            return []
        
        # Deduplicate by document_id
        documents = {}
        for metadata in results["metadatas"]:
            doc_id = metadata.get("document_id")
            if doc_id and doc_id not in documents:
                documents[doc_id] = metadata
        
        # Convert to DocumentInfo objects
        return [
            DocumentInfo(
                id=doc_id,
                filename=meta.get("document_name", "Unknown"),
                file_type=meta.get("file_type", "unknown"),
                chunk_count=meta.get("total_chunks", 0),
                uploaded_at=datetime.fromisoformat(
                    meta.get("uploaded_at", datetime.utcnow().isoformat())
                ),
                file_size_bytes=0  # Not stored in metadata
            )
            for doc_id, meta in documents.items()
        ]
    
    async def delete_document(self, document_id: str) -> None:
        """
        Delete a document and all its chunks from the vector store.
        
        Args:
            document_id: ID of the document to delete
            
        Raises:
            DocumentNotFoundError: If document doesn't exist
        """
        # Get all chunks for this document
        results = self.vector_store.get(
            where={"document_id": document_id},
            include=["metadatas"]
        )
        
        if not results["ids"]:
            raise DocumentNotFoundError(
                f"Document not found: {document_id}",
                details={"document_id": document_id}
            )
        
        # Delete all chunks
        self.vector_store.delete(ids=results["ids"])
        
        # Persist changes
        self.vector_store._client.persist()
        
        logger.info(
            "document_deleted",
            doc_id=document_id,
            chunks_deleted=len(results["ids"])
        )
