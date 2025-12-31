"""
Document schemas for API request/response.
"""

from datetime import datetime
from uuid import UUID

from pydantic import Field

from app.models.enums import ChunkedBy, ChunkingStrategy, DocumentStatus
from app.schemas.common import BaseSchema, TimestampSchema, UUIDSchema


class DocumentBase(BaseSchema):
    """Base schema for document data."""
    
    file_name: str = Field(..., description="Original file name")
    mime_type: str = Field(..., description="File MIME type")
    file_size: int = Field(..., ge=0, description="File size in bytes")


class DocumentUploadRequest(BaseSchema):
    """Schema for document upload request metadata."""
    
    department_id: UUID = Field(..., description="Department to upload to")
    chunking_strategy: ChunkingStrategy = Field(
        default=ChunkingStrategy.AUTO,
        description="Chunking strategy to use",
    )


class DocumentResponse(DocumentBase, UUIDSchema, TimestampSchema):
    """Full document response schema."""
    
    department_id: UUID
    file_path: str
    chunking_strategy: ChunkingStrategy
    chunked_by: ChunkedBy | None = None
    status: DocumentStatus
    error_message: str | None = None
    chunk_count: int = 0


class DocumentListResponse(UUIDSchema):
    """Lightweight schema for document list."""
    
    file_name: str
    mime_type: str
    file_size: int
    status: DocumentStatus
    chunk_count: int
    department_id: UUID
    created_at: datetime


class DocumentStatusResponse(UUIDSchema):
    """Schema for document status check."""
    
    status: DocumentStatus
    chunk_count: int
    error_message: str | None = None
