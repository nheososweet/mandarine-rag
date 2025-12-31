"""
Custom exceptions for the application.
Provides consistent error handling across all layers.
"""

from typing import Any


class MandarineException(Exception):
    """Base exception for all application errors."""
    
    def __init__(
        self,
        message: str,
        code: str = "INTERNAL_ERROR",
        details: dict[str, Any] | None = None,
    ):
        self.message = message
        self.code = code
        self.details = details or {}
        super().__init__(self.message)


# =============================================================================
# Database Exceptions
# =============================================================================

class DatabaseException(MandarineException):
    """Database-related errors."""
    
    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(message, "DATABASE_ERROR", details)


class NotFoundException(MandarineException):
    """Resource not found."""
    
    def __init__(
        self,
        resource: str,
        identifier: Any,
        details: dict[str, Any] | None = None,
    ):
        message = f"{resource} not found: {identifier}"
        super().__init__(message, "NOT_FOUND", details)
        self.resource = resource
        self.identifier = identifier


class DuplicateException(MandarineException):
    """Duplicate resource error."""
    
    def __init__(
        self,
        resource: str,
        field: str,
        value: Any,
        details: dict[str, Any] | None = None,
    ):
        message = f"{resource} with {field}='{value}' already exists"
        super().__init__(message, "DUPLICATE", details)


# =============================================================================
# Document Processing Exceptions
# =============================================================================

class DocumentException(MandarineException):
    """Document processing errors."""
    
    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(message, "DOCUMENT_ERROR", details)


class FileParsingException(DocumentException):
    """File parsing/extraction errors."""
    
    def __init__(self, file_name: str, reason: str):
        message = f"Failed to parse file '{file_name}': {reason}"
        super().__init__(message, {"file_name": file_name, "reason": reason})
        self.code = "FILE_PARSING_ERROR"


class UnsupportedFileTypeException(DocumentException):
    """Unsupported file type."""
    
    def __init__(self, mime_type: str, file_name: str):
        message = f"Unsupported file type '{mime_type}' for file '{file_name}'"
        super().__init__(message, {"mime_type": mime_type, "file_name": file_name})
        self.code = "UNSUPPORTED_FILE_TYPE"


class ChunkingException(DocumentException):
    """Chunking process errors."""
    
    def __init__(self, document_id: str, reason: str):
        message = f"Failed to chunk document '{document_id}': {reason}"
        super().__init__(message, {"document_id": document_id, "reason": reason})
        self.code = "CHUNKING_ERROR"


# =============================================================================
# External Service Exceptions
# =============================================================================

class EmbeddingException(MandarineException):
    """Embedding service errors."""
    
    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(message, "EMBEDDING_ERROR", details)


class VectorStoreException(MandarineException):
    """Vector database errors."""
    
    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(message, "VECTOR_STORE_ERROR", details)


class LLMException(MandarineException):
    """LLM service errors."""
    
    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(message, "LLM_ERROR", details)


# =============================================================================
# Validation Exceptions
# =============================================================================

class ValidationException(MandarineException):
    """Input validation errors."""
    
    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(message, "VALIDATION_ERROR", details)


class FileSizeException(ValidationException):
    """File size exceeded limit."""
    
    def __init__(self, file_name: str, size: int, max_size: int):
        message = f"File '{file_name}' ({size} bytes) exceeds maximum size ({max_size} bytes)"
        super().__init__(message, {
            "file_name": file_name,
            "size": size,
            "max_size": max_size,
        })
        self.code = "FILE_SIZE_EXCEEDED"
