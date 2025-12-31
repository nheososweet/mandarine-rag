"""
Enum definitions for the application.
Defines both Python enums and their SQLAlchemy mappings.
"""

import enum


class ChunkingStrategy(str, enum.Enum):
    """
    Chunking strategy INTENT - selected by user during upload.
    Represents what the user requested, not necessarily what was executed.
    """
    
    AUTO = "auto"
    """System automatically selects the best strategy."""
    
    FIXED_SIZE = "fixed_size"
    """Fixed token/character size chunks with optional overlap."""
    
    RECURSIVE = "recursive"
    """Recursive character text splitter (future)."""
    
    DOCUMENT_BASED = "document_based"
    """Respects document structure like headers/sections (future)."""


class ChunkedBy(str, enum.Enum):
    """
    Chunking strategy EXECUTION - the actual method applied.
    Records what the system actually did during processing.
    
    Current rules:
    - chunking_strategy = fixed_size → chunked_by = fixed_size
    - chunking_strategy = auto → chunked_by = fixed_size (fallback)
    """
    
    FIXED_SIZE = "fixed_size"
    """Fixed token/character size chunks with overlap."""
    
    RECURSIVE = "recursive"
    """Recursive character text splitter."""
    
    DOCUMENT_BASED = "document_based"
    """Document structure-aware chunking."""


class DocumentStatus(str, enum.Enum):
    """
    Document processing status.
    Tracks the lifecycle of a document from upload to embedding.
    """
    
    PENDING = "pending"
    """Document uploaded, awaiting processing."""
    
    PROCESSING = "processing"
    """Document is being chunked and embedded."""
    
    EMBEDDED = "embedded"
    """Document successfully processed and indexed."""
    
    FAILED = "failed"
    """Processing failed, may be retried."""
    
    DELETED = "deleted"
    """Soft-deleted, vectors removed from Chroma."""
