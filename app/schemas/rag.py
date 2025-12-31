"""
RAG (Retrieval-Augmented Generation) schemas.
Used for /ask endpoints and chat responses.
"""

from typing import Any
from uuid import UUID

from pydantic import Field

from app.schemas.chunk import ChunkWithCitation
from app.schemas.common import BaseSchema


class RAGQueryRequest(BaseSchema):
    """Request schema for RAG query."""
    
    question: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="User's question",
    )
    department_id: UUID | None = Field(
        None,
        description="Filter by department (optional)",
    )
    top_k: int = Field(
        default=5,
        ge=1,
        le=20,
        description="Number of chunks to retrieve",
    )


class Citation(BaseSchema):
    """Citation information for a source chunk."""
    
    chunk_id: UUID
    document_id: UUID
    file_name: str
    page: int | None = None
    section: str | None = None
    department_id: UUID
    relevance_score: float


class RAGResponse(BaseSchema):
    """Response schema for RAG query."""
    
    answer: str = Field(..., description="Generated answer")
    citations: list[Citation] = Field(
        default_factory=list,
        description="Source citations",
    )
    chunks_used: int = Field(..., description="Number of chunks used for context")


class RAGStreamChunk(BaseSchema):
    """Schema for streaming RAG response chunks."""
    
    type: str = Field(..., description="Type: 'token', 'citation', 'done', 'error'")
    content: str | None = None
    citation: Citation | None = None
    error: str | None = None


class RetrievalResult(BaseSchema):
    """Internal schema for retrieval results before LLM processing."""
    
    chunks: list[ChunkWithCitation]
    query_embedding: list[float] | None = None
