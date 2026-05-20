"""
Pydantic schemas for API request/response validation.

These models define the contract between the API and its clients,
ensuring type safety and automatic documentation generation.
"""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field


class DocumentInfo(BaseModel):
    """Metadata about an uploaded document."""
    
    id: str = Field(description="Unique document identifier")
    filename: str = Field(description="Original filename")
    file_type: str = Field(description="File extension/type")
    chunk_count: int = Field(description="Number of text chunks created")
    uploaded_at: datetime = Field(description="Upload timestamp")
    file_size_bytes: int = Field(description="File size in bytes")


class DocumentUploadResponse(BaseModel):
    """Response after successful document upload."""
    
    success: bool = Field(default=True)
    document: DocumentInfo
    message: str = Field(default="Document processed successfully")


class QuestionRequest(BaseModel):
    """Request body for asking a question."""
    
    question: str = Field(
        min_length=1,
        max_length=1000,
        description="The question to ask about the documents"
    )
    document_ids: Optional[List[str]] = Field(
        default=None,
        description="Optional list of document IDs to search within"
    )
    top_k: Optional[int] = Field(
        default=None,
        ge=1,
        le=20,
        description="Number of chunks to retrieve (1-20)"
    )


class SourceChunk(BaseModel):
    """A chunk of text retrieved as a source for an answer."""
    
    text: str = Field(description="The chunk text content")
    document_id: str = Field(description="Source document ID")
    document_name: str = Field(description="Source document filename")
    relevance_score: float = Field(
        ge=0,
        le=1,
        description="Relevance score (0-1, higher is more relevant)"
    )


class AnswerResponse(BaseModel):
    """Response containing the generated answer and sources."""
    
    answer: str = Field(description="The generated answer")
    sources: List[SourceChunk] = Field(
        description="Source chunks used to generate the answer"
    )
    model: str = Field(description="LLM model used for generation")
    tokens_used: int = Field(description="Total tokens consumed")


class ErrorResponse(BaseModel):
    """Standard error response format."""
    
    error: str = Field(description="Error type/code")
    message: str = Field(description="Human-readable error message")
    details: Optional[dict] = Field(
        default=None,
        description="Additional error details"
    )
