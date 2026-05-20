"""
Embedding service for generating vector representations.

Wraps the OpenAI embeddings API with retry logic and error handling.
Embeddings convert text into dense vectors that capture semantic meaning,
enabling similarity search in the vector database.
"""

from typing import List

import structlog
from openai import OpenAI
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)

from app.models.exceptions import EmbeddingError


logger = structlog.get_logger()


class EmbeddingService:
    """
    Service for generating text embeddings using OpenAI's API.
    
    The embedding model converts text into fixed-dimensional vectors
    that capture semantic similarity. Two texts with similar meanings
    will have vectors that are close together in the embedding space.
    
    Attributes:
        client: OpenAI API client
        model: Name of the embedding model to use
        dimensions: Output vector dimensions (model-dependent)
    """
    
    def __init__(
        self,
        api_key: str,
        model: str = "text-embedding-3-small"
    ):
        """
        Initialize the embedding service.
        
        Args:
            api_key: OpenAI API key
            model: Embedding model name. Options:
                   - text-embedding-3-small (1536 dims, cheaper)
                   - text-embedding-3-large (3072 dims, better quality)
                   - text-embedding-ada-002 (1536 dims, legacy)
        """
        self.client = OpenAI(api_key=api_key)
        self.model = model
        
        logger.info("embedding_service_initialized", model=model)
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(Exception),
        reraise=True
    )
    async def embed_text(self, text: str) -> List[float]:
        """
        Generate an embedding vector for a single text.
        
        The text is sent to OpenAI's embedding API which returns
        a fixed-dimensional vector representation.
        
        Uses tenacity for automatic retries with exponential backoff
        to handle transient API errors gracefully.
        
        Args:
            text: The text to embed
            
        Returns:
            List of floats representing the embedding vector
            
        Raises:
            EmbeddingError: If embedding generation fails after retries
        """
        try:
            response = self.client.embeddings.create(
                model=self.model,
                input=text
            )
            return response.data[0].embedding
            
        except Exception as e:
            logger.error(
                "embedding_failed",
                error=str(e),
                text_length=len(text)
            )
            raise EmbeddingError(
                f"Failed to generate embedding: {str(e)}",
                details={"text_length": len(text)}
            )
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(Exception),
        reraise=True
    )
    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in a single API call.
        
        Batching is more efficient than individual calls when you have
        multiple texts to embed. The API accepts up to ~8000 tokens
        total per batch.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors, one per input text
            
        Raises:
            EmbeddingError: If embedding generation fails
        """
        if not texts:
            return []
        
        try:
            response = self.client.embeddings.create(
                model=self.model,
                input=texts
            )
            
            # Sort by index to ensure order matches input
            sorted_data = sorted(response.data, key=lambda x: x.index)
            return [item.embedding for item in sorted_data]
            
        except Exception as e:
            logger.error(
                "batch_embedding_failed",
                error=str(e),
                batch_size=len(texts)
            )
            raise EmbeddingError(
                f"Failed to generate batch embeddings: {str(e)}",
                details={"batch_size": len(texts)}
            )
