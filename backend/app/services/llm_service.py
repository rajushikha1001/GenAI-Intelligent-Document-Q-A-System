"""
LLM service for text generation.

Wraps the OpenAI chat completion API with retry logic and
structured prompt construction for RAG applications.
"""

from typing import List, Tuple

import structlog
from openai import OpenAI
from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type
)

from app.models.exceptions import LLMError


logger = structlog.get_logger()


# System prompt for RAG question-answering
RAG_SYSTEM_PROMPT = """You are a helpful assistant that answers questions based on the provided context.

Instructions:
- Answer the question using ONLY the information in the provided context
- If the context doesn't contain enough information to answer, say so clearly
- Be concise and direct in your answers
- If you quote from the context, indicate which source it came from
- Do not make up information that isn't in the context"""


class LLMService:
    """
    Service for LLM-based text generation.
    
    Handles chat completion calls with automatic retry logic and
    token tracking. Designed for RAG applications where the model
    answers questions based on retrieved context.
    
    Attributes:
        client: OpenAI API client
        model: Name of the chat model to use
        max_tokens: Maximum tokens in generated response
        temperature: Sampling temperature (0=deterministic, 1=creative)
    """
    
    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o",
        max_tokens: int = 1024,
        temperature: float = 0.7
    ):
        """
        Initialize the LLM service.
        
        Args:
            api_key: OpenAI API key
            model: Chat model name (gpt-4o, gpt-4-turbo, gpt-3.5-turbo)
            max_tokens: Maximum response length
            temperature: Creativity setting (0.0-2.0)
        """
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.max_tokens = max_tokens
        self.temperature = temperature
        
        logger.info(
            "llm_service_initialized",
            model=model,
            max_tokens=max_tokens,
            temperature=temperature
        )
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type(Exception),
        reraise=True
    )
    async def generate_answer(
        self,
        question: str,
        context_chunks: List[str],
        source_names: List[str]
    ) -> Tuple[str, int]:
        """
        Generate an answer to a question using retrieved context.
        
        Constructs a prompt with the question and context chunks,
        then calls the LLM to generate a response.
        
        Args:
            question: The user's question
            context_chunks: List of relevant text chunks
            source_names: Names of source documents for each chunk
            
        Returns:
            Tuple of (generated answer, total tokens used)
            
        Raises:
            LLMError: If generation fails after retries
        """
        # Build the context section of the prompt
        context_parts = []
        for i, (chunk, source) in enumerate(zip(context_chunks, source_names), 1):
            context_parts.append(f"[Source {i}: {source}]\n{chunk}")
        
        context_text = "\n\n".join(context_parts)
        
        # Construct the user message
        user_message = f"""Context:
{context_text}

Question: {question}

Answer the question based on the context above."""
        
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": RAG_SYSTEM_PROMPT},
                    {"role": "user", "content": user_message}
                ],
                max_tokens=self.max_tokens,
                temperature=self.temperature
            )
            
            answer = response.choices[0].message.content
            tokens_used = response.usage.total_tokens
            
            logger.info(
                "answer_generated",
                tokens_used=tokens_used,
                answer_length=len(answer)
            )
            
            return answer, tokens_used
            
        except Exception as e:
            logger.error(
                "llm_generation_failed",
                error=str(e),
                question_length=len(question),
                context_chunks=len(context_chunks)
            )
            raise LLMError(
                f"Failed to generate answer: {str(e)}",
                details={
                    "question_length": len(question),
                    "context_chunks": len(context_chunks)
                }
            )
