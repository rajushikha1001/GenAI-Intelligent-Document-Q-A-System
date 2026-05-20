"""
Text processing utilities for document chunking.

Implements overlapping chunking strategies to split documents into
smaller pieces suitable for embedding while preserving context
across chunk boundaries.
"""

from typing import List, Tuple
import re


def clean_text(text: str) -> str:
    """
    Clean and normalize text content.
    
    Performs:
    - Normalizes whitespace (collapses multiple spaces/newlines)
    - Removes non-printable characters
    - Strips leading/trailing whitespace
    
    Args:
        text: Raw text to clean
        
    Returns:
        Cleaned text string
    """
    # Replace multiple whitespace with single space
    text = re.sub(r'\s+', ' ', text)
    
    # Remove non-printable characters except common whitespace
    text = ''.join(char for char in text if char.isprintable() or char in '\n\t')
    
    return text.strip()


def chunk_text(
    text: str,
    chunk_size: int = 500,
    chunk_overlap: int = 50
) -> List[str]:
    """
    Split text into overlapping chunks for embedding.
    
    Uses a sentence-aware chunking strategy:
    1. Splits text into sentences
    2. Accumulates sentences until chunk_size is reached
    3. Creates overlap by including sentences from the previous chunk
    
    This approach preserves sentence boundaries for more coherent
    retrieval results compared to naive character-based splitting.
    
    Args:
        text: The text to chunk
        chunk_size: Target maximum characters per chunk
        chunk_overlap: Number of characters to overlap between chunks
        
    Returns:
        List of text chunks
    """
    if not text or not text.strip():
        return []
    
    # Clean the text first
    text = clean_text(text)
    
    # Split into sentences using multiple delimiters
    sentence_endings = re.compile(r'(?<=[.!?])\s+')
    sentences = sentence_endings.split(text)
    
    # Filter empty sentences
    sentences = [s.strip() for s in sentences if s.strip()]
    
    if not sentences:
        return [text] if len(text) <= chunk_size else _force_chunk(text, chunk_size, chunk_overlap)
    
    chunks = []
    current_chunk: List[str] = []
    current_length = 0
    
    for sentence in sentences:
        sentence_length = len(sentence)
        
        # If single sentence exceeds chunk size, force-split it
        if sentence_length > chunk_size:
            # Save current chunk if it has content
            if current_chunk:
                chunks.append(' '.join(current_chunk))
                current_chunk = []
                current_length = 0
            
            # Force-split the long sentence
            forced = _force_chunk(sentence, chunk_size, chunk_overlap)
            chunks.extend(forced)
            continue
        
        # Check if adding this sentence would exceed chunk size
        if current_length + sentence_length + 1 > chunk_size and current_chunk:
            # Save current chunk
            chunks.append(' '.join(current_chunk))
            
            # Start new chunk with overlap
            overlap_text = ' '.join(current_chunk)
            overlap_sentences = _get_overlap_sentences(
                current_chunk, 
                chunk_overlap
            )
            current_chunk = overlap_sentences
            current_length = sum(len(s) for s in current_chunk) + len(current_chunk) - 1
        
        # Add sentence to current chunk
        current_chunk.append(sentence)
        current_length += sentence_length + (1 if current_length > 0 else 0)
    
    # Don't forget the last chunk
    if current_chunk:
        chunks.append(' '.join(current_chunk))
    
    return chunks


def _force_chunk(text: str, chunk_size: int, overlap: int) -> List[str]:
    """
    Force-split text that doesn't have natural sentence boundaries.
    
    Falls back to character-based chunking when sentence-based
    chunking isn't possible (e.g., single very long sentence).
    """
    chunks = []
    start = 0
    
    while start < len(text):
        end = start + chunk_size
        
        # Try to break at word boundary
        if end < len(text):
            space_idx = text.rfind(' ', start, end)
            if space_idx > start:
                end = space_idx
        
        chunks.append(text[start:end].strip())
        start = end - overlap
        
        # Avoid infinite loop
        if start >= len(text) - overlap:
            break
    
    return [c for c in chunks if c]


def _get_overlap_sentences(
    sentences: List[str], 
    target_overlap: int
) -> List[str]:
    """
    Get sentences from the end of a list to meet overlap target.
    
    Works backwards through sentences until the cumulative length
    meets or exceeds the target overlap.
    """
    overlap_sentences = []
    current_length = 0
    
    for sentence in reversed(sentences):
        if current_length >= target_overlap:
            break
        overlap_sentences.insert(0, sentence)
        current_length += len(sentence) + 1
    
    return overlap_sentences


def count_tokens_estimate(text: str) -> int:
    """
    Estimate token count for text.
    
    Uses a simple heuristic of ~4 characters per token, which is
    roughly accurate for English text with GPT tokenizers.
    
    For precise counting, use tiktoken with the specific model's
    tokenizer, but this estimate is sufficient for chunking decisions.
    
    Args:
        text: Text to estimate tokens for
        
    Returns:
        Estimated token count
    """
    return len(text) // 4
