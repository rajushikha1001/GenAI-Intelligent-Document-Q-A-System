"""
API route definitions.

Defines all HTTP endpoints for the document Q&A system.
Each route function receives dependencies via FastAPI's Depends() mechanism
and transforms results into appropriate HTTP responses.
"""

import uuid
from datetime import datetime
from pathlib import Path
from typing import List

import structlog
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.config import get_settings
from app.api.dependencies import get_document_service, get_retrieval_service
from app.models.schemas import (
    DocumentUploadResponse,
    DocumentInfo,
    QuestionRequest,
    AnswerResponse,
    ErrorResponse,
)
from app.models.exceptions import (
    DocumentProcessingError,
    DocumentNotFoundError,
    EmbeddingError,
    LLMError,
    UnsupportedFileTypeError,
)
from app.services.document_service import DocumentService
from app.services.retrieval_service import RetrievalService


logger = structlog.get_logger()
router = APIRouter()


@router.post(
    "/documents/upload",
    response_model=DocumentUploadResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid file"},
        500: {"model": ErrorResponse, "description": "Processing error"},
    },
    summary="Upload a document",
    description="Upload a PDF, TXT, DOCX, or MD file for processing and indexing."
)
async def upload_document(
    file: UploadFile = File(..., description="Document file to upload"),
    document_service: DocumentService = Depends(get_document_service)
):
    """
    Upload and process a document for Q&A.
    
    The document is:
    1. Validated for file type and size
    2. Saved to disk
    3. Parsed into text
    4. Chunked into smaller segments
    5. Embedded and stored in the vector database
    
    Returns document metadata and chunk count on success.
    """
    settings = get_settings()
    
    # Extract and validate file extension
    filename = file.filename or "unnamed"
    extension = Path(filename).suffix.lower().lstrip(".")
    
    if extension not in settings.allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '.{extension}' not supported. "
                   f"Allowed: {settings.allowed_extensions}"
        )
    
    # Read file content
    content = await file.read()
    file_size = len(content)
    
    # Validate file size
    max_size = settings.max_file_size_mb * 1024 * 1024
    if file_size > max_size:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Maximum size: {settings.max_file_size_mb}MB"
        )
    
    # Generate unique document ID
    doc_id = str(uuid.uuid4())
    
    # Save file to disk
    upload_path = Path(settings.upload_dir) / f"{doc_id}.{extension}"
    upload_path.write_bytes(content)
    
    logger.info(
        "document_uploaded",
        doc_id=doc_id,
        filename=filename,
        size_bytes=file_size,
        extension=extension
    )
    
    try:
        # Process document: parse, chunk, embed, store
        chunk_count = await document_service.process_document(
            doc_id=doc_id,
            file_path=upload_path,
            filename=filename,
            file_type=extension
        )
        
        return DocumentUploadResponse(
            document=DocumentInfo(
                id=doc_id,
                filename=filename,
                file_type=extension,
                chunk_count=chunk_count,
                uploaded_at=datetime.utcnow(),
                file_size_bytes=file_size
            )
        )
        
    except UnsupportedFileTypeError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except (DocumentProcessingError, EmbeddingError) as e:
        logger.error("document_processing_failed", error=str(e), doc_id=doc_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process document: {e.message}"
        )


@router.get(
    "/documents",
    response_model=List[DocumentInfo],
    summary="List all documents",
    description="Get metadata for all uploaded documents."
)
async def list_documents(
    document_service: DocumentService = Depends(get_document_service)
):
    """
    Retrieve a list of all uploaded documents with their metadata.
    
    Returns document IDs, filenames, chunk counts, and upload timestamps.
    Useful for displaying available documents in the UI.
    """
    return await document_service.list_documents()


@router.delete(
    "/documents/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a document",
    description="Remove a document and its vectors from the system."
)
async def delete_document(
    document_id: str,
    document_service: DocumentService = Depends(get_document_service)
):
    """
    Delete a document and all its associated data.
    
    Removes:
    - The original file from disk
    - All chunk embeddings from the vector store
    - Document metadata
    
    Returns 204 No Content on success.
    """
    try:
        await document_service.delete_document(document_id)
        logger.info("document_deleted", doc_id=document_id)
    except DocumentNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document '{document_id}' not found"
        )


@router.post(
    "/ask",
    response_model=AnswerResponse,
    responses={
        400: {"model": ErrorResponse, "description": "Invalid question"},
        500: {"model": ErrorResponse, "description": "Generation error"},
    },
    summary="Ask a question",
    description="Ask a question and get an answer based on uploaded documents."
)
async def ask_question(
    request: QuestionRequest,
    retrieval_service: RetrievalService = Depends(get_retrieval_service)
):
    """
    Answer a question using the RAG pipeline.
    
    The pipeline:
    1. Embeds the question
    2. Retrieves the most relevant document chunks
    3. Constructs a prompt with the question and retrieved context
    4. Generates an answer using the LLM
    5. Returns the answer with source citations
    
    Optionally filters to specific documents if document_ids is provided.
    """
    logger.info(
        "question_received",
        question_length=len(request.question),
        document_filter=request.document_ids
    )
    
    try:
        answer_response = await retrieval_service.answer_question(
            question=request.question,
            document_ids=request.document_ids,
            top_k=request.top_k
        )
        
        logger.info(
            "answer_generated",
            sources_count=len(answer_response.sources),
            tokens_used=answer_response.tokens_used
        )
        
        return answer_response
        
    except EmbeddingError as e:
        logger.error("embedding_failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to process question"
        )
    except LLMError as e:
        logger.error("llm_failed", error=str(e))
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to generate answer"
        )
