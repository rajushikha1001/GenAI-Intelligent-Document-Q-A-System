"""
Custom exception classes for the application.

Defines domain-specific exceptions that are caught and transformed
into appropriate HTTP responses by the API layer.
"""


class DocumentQAException(Exception):
    """Base exception for all application errors."""
    
    def __init__(self, message: str, details: dict = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class DocumentProcessingError(DocumentQAException):
    """Raised when document parsing or chunking fails."""
    pass


class EmbeddingError(DocumentQAException):
    """Raised when embedding generation fails."""
    pass


class LLMError(DocumentQAException):
    """Raised when LLM API calls fail."""
    pass


class DocumentNotFoundError(DocumentQAException):
    """Raised when a requested document doesn't exist."""
    pass


class UnsupportedFileTypeError(DocumentQAException):
    """Raised when an unsupported file type is uploaded."""
    pass
