"""
File parsing utilities for different document formats.

Provides a unified interface for extracting text content from
various file types (PDF, DOCX, TXT, Markdown).
"""

from pathlib import Path
from typing import Callable, Dict

from pypdf import PdfReader
from docx import Document

from app.models.exceptions import DocumentProcessingError, UnsupportedFileTypeError


def parse_pdf(file_path: Path) -> str:
    """
    Extract text content from a PDF file.
    
    Uses pypdf to read each page and concatenate the text.
    Handles multi-page documents and basic text extraction.
    
    Note: This basic extraction may not preserve complex layouts
    or extract text from images. For production, consider using
    document AI services for complex PDFs.
    
    Args:
        file_path: Path to the PDF file
        
    Returns:
        Extracted text content
        
    Raises:
        DocumentProcessingError: If PDF parsing fails
    """
    try:
        reader = PdfReader(str(file_path))
        text_parts = []
        
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_parts.append(page_text)
        
        return '\n\n'.join(text_parts)
        
    except Exception as e:
        raise DocumentProcessingError(
            f"Failed to parse PDF: {str(e)}",
            details={"file": str(file_path)}
        )


def parse_docx(file_path: Path) -> str:
    """
    Extract text content from a DOCX (Word) file.
    
    Uses python-docx to read paragraphs and concatenate them.
    Preserves paragraph structure with newlines.
    
    Args:
        file_path: Path to the DOCX file
        
    Returns:
        Extracted text content
        
    Raises:
        DocumentProcessingError: If DOCX parsing fails
    """
    try:
        doc = Document(str(file_path))
        paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
        return '\n\n'.join(paragraphs)
        
    except Exception as e:
        raise DocumentProcessingError(
            f"Failed to parse DOCX: {str(e)}",
            details={"file": str(file_path)}
        )


def parse_text(file_path: Path) -> str:
    """
    Read content from a plain text file.
    
    Attempts UTF-8 encoding first, falls back to latin-1 for
    compatibility with older files.
    
    Args:
        file_path: Path to the text file
        
    Returns:
        File contents as string
        
    Raises:
        DocumentProcessingError: If file reading fails
    """
    try:
        # Try UTF-8 first, then fall back
        try:
            return file_path.read_text(encoding='utf-8')
        except UnicodeDecodeError:
            return file_path.read_text(encoding='latin-1')
            
    except Exception as e:
        raise DocumentProcessingError(
            f"Failed to read text file: {str(e)}",
            details={"file": str(file_path)}
        )


def parse_markdown(file_path: Path) -> str:
    """
    Read content from a Markdown file.
    
    Treats Markdown as plain text for simplicity. The Markdown
    syntax is preserved and will be chunked along with content.
    
    For more sophisticated handling, consider stripping Markdown
    syntax or converting to plain text first.
    
    Args:
        file_path: Path to the Markdown file
        
    Returns:
        File contents as string
    """
    return parse_text(file_path)


# Registry of file type handlers
FILE_HANDLERS: Dict[str, Callable[[Path], str]] = {
    'pdf': parse_pdf,
    'docx': parse_docx,
    'txt': parse_text,
    'md': parse_markdown,
    'markdown': parse_markdown,
}


def parse_file(file_path: Path, file_type: str) -> str:
    """
    Parse a file using the appropriate handler based on type.
    
    This is the main entry point for file parsing. It looks up
    the appropriate parser function and delegates to it.
    
    Args:
        file_path: Path to the file
        file_type: File extension (without dot)
        
    Returns:
        Extracted text content
        
    Raises:
        UnsupportedFileTypeError: If no handler exists for the type
        DocumentProcessingError: If parsing fails
    """
    file_type = file_type.lower().lstrip('.')
    
    handler = FILE_HANDLERS.get(file_type)
    if not handler:
        raise UnsupportedFileTypeError(
            f"No handler for file type: {file_type}",
            details={"supported_types": list(FILE_HANDLERS.keys())}
        )
    
    return handler(file_path)
