"""
Retrieval service for RAG pipeline.

Orchestrates the retrieval-augmented generation process:
1. Embed the question
2. Search for relevant chunks
3. Generate an answer with context
"""

from typing import List, Optional

import structlog
import chromadb

from app.models.schemas import AnswerResponse, SourceChunk
from app.services.embedding_service import EmbeddingService
from app.services.llm_service import LLMService


logger = structlog.get_logger()


class RetrievalService:
    """
    Service for RAG-based question answering.
    
    Combines vector search with LLM generation to answer questions
    based on document content. This is the core of the RAG pipeline.
    
    The retrieval process:
    1. Convert question to embedding vector
    2. Find similar chunks in vector database
    3. Pass retrieved chunks as context to LLM
    4. Return answer with source citations
    
    Attributes:
        vector_store: ChromaDB collection containing document chunks
        embedding_service: Service for generating embeddings
        llm_service: Service for generating answers
        top_k: Default number of chunks to retrieve
    """
    
    def __init__(
        self,
        vector_store: chromadb.Collection,
        embedding_service: EmbeddingService,
        llm_service: LLMService,
        top_k: int = 5
    ):
        """
        Initialize the retrieval service.
        
        Args:
            vector_store: ChromaDB collection
            embedding_service: For embedding questions
            llm_service: For generating answers
            top_k: Default number of chunks to retrieve
        """
        self.vector_store = vector_store
        self.embedding_service = embedding_service
        self.llm_service = llm_service
        self.top_k = top_k
    
    async def answer_question(
        self,
        question: str,
        document_ids: Optional[List[str]] = None,
        top_k: Optional[int] = None
    ) -> AnswerResponse:
        """
        Answer a question using the RAG pipeline.
        
        Full pipeline:
        1. Embed the question to get a query vector
        2. Search vector store for similar chunks
        3. Optionally filter by document IDs
        4. Pass retrieved context to LLM for answer generation
        5. Package answer with source citations
        
        Args:
            question: The user's question
            document_ids: Optional filter to specific documents
            top_k: Number of chunks to retrieve (overrides default)
            
        Returns:
            AnswerResponse with answer and source citations
        """
        k = top_k or self.top_k
        
        logger.info(
            "starting_retrieval",
            question_length=len(question),
            top_k=k,
            document_filter=document_ids
        )
        
        # Step 1: Embed the question
        question_embedding = await self.embedding_service.embed_text(question)
        
        # Step 2: Build query with optional document filter
        where_filter = None
        if document_ids:
            where_filter = {
                "document_id": {"$in": document_ids}
            }
        
        # Step 3: Query vector store
        results = self.vector_store.query(
            query_embeddings=[question_embedding],
            n_results=k,
            where=where_filter,
            include=["documents", "metadatas", "distances"]
        )
        
        # Handle empty results
        if not results["documents"] or not results["documents"][0]:
            logger.warning("no_chunks_retrieved", question=question[:100])
            return AnswerResponse(
                answer="I couldn't find any relevant information in the uploaded documents to answer your question.",
                sources=[],
                model=self.llm_service.model,
                tokens_used=0
            )
        
        # Extract results (ChromaDB returns nested lists)
        chunks = results["documents"][0]
        metadatas = results["metadatas"][0]
        distances = results["distances"][0]
        
        logger.info(
            "chunks_retrieved",
            count=len(chunks),
            avg_distance=sum(distances) / len(distances) if distances else 0
        )
        
        # Step 4: Prepare context for LLM
        source_names = [meta.get("document_name", "Unknown") for meta in metadatas]
        
        # Step 5: Generate answer
        answer, tokens_used = await self.llm_service.generate_answer(
            question=question,
            context_chunks=chunks,
            source_names=source_names
        )
        
        # Step 6: Build source citations
        # Convert distances to relevance scores (cosine distance: 0=identical, 2=opposite)
        # We normalize to 0-1 where 1 is most relevant
        sources = [
            SourceChunk(
                text=chunk[:500] + ("..." if len(chunk) > 500 else ""),
                document_id=meta.get("document_id", ""),
                document_name=meta.get("document_name", "Unknown"),
                relevance_score=max(0, 1 - (distance / 2))
            )
            for chunk, meta, distance in zip(chunks, metadatas, distances)
        ]
        
        return AnswerResponse(
            answer=answer,
            sources=sources,
            model=self.llm_service.model,
            tokens_used=tokens_used
        )
