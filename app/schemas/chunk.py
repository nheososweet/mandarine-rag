"""
Chunk schemas for API request/response.
"""

from typing import Any
from uuid import UUID

from pydantic import Field

from app.schemas.common import BaseSchema, TimestampSchema, UUIDSchema


class ChunkBase(BaseSchema):
    """Base schema for chunk data."""
    
    content: str = Field(..., description="Chunk text content")
    chunk_index: int = Field(..., ge=0, description="Position in document")
    token_count: int = Field(..., ge=0, description="Number of tokens")


class ChunkResponse(ChunkBase, UUIDSchema, TimestampSchema):
    """Full chunk response schema."""
    
    document_id: UUID
    chroma_id: str | None = None
    chunk_metadata: dict[str, Any] = Field(default_factory=dict)


class ChunkListResponse(UUIDSchema):
    """Lightweight schema for chunk list."""
    
    document_id: UUID
    chunk_index: int
    token_count: int
    content_preview: str = Field(..., description="First 200 chars of content")
    
    @classmethod
    def from_chunk(cls, chunk: Any) -> "ChunkListResponse":
        """Create from Chunk model with content preview."""
        return cls(
            id=chunk.id,
            document_id=chunk.document_id,
            chunk_index=chunk.chunk_index,
            token_count=chunk.token_count,
            content_preview=chunk.content[:200] + "..." if len(chunk.content) > 200 else chunk.content,
        )


class ChunkWithCitation(BaseSchema):
    """Chunk with citation information for RAG responses."""
    
    chunk_id: UUID
    document_id: UUID
    content: str
    score: float = Field(..., description="Similarity score")
    citation: dict[str, Any] = Field(
        ...,
        description="Citation info: file_name, page, section, department_id",
    )
