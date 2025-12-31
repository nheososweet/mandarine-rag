"""
Chunk model - represents text chunks extracted from documents.
Each chunk maps to a vector in Chroma via chroma_id.
"""

import uuid
from typing import TYPE_CHECKING, Any, Optional

from sqlalchemy import ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.document import Document


class Chunk(BaseModel):
    """
    Chunk entity - a text segment from a document.
    
    Key design decisions:
    - chroma_id: Links to vector in Chroma (allows PostgreSQL to be source of truth)
    - metadata: JSONB for flexible storage of page, section, etc.
    - chunk_index: Preserves original order within document
    
    The metadata field stores:
    - file_name: Original file name
    - page: Page number (if available, e.g., PDFs)
    - section: Section heading (if available)
    - department_id: For citation purposes
    - document_id: For traceability
    """
    
    __tablename__ = "chunks"
    
    # Foreign key to document
    document_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    
    # Chunk content
    content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
    )
    
    # Position within document (0-indexed)
    chunk_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    
    # Token count for this chunk
    token_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
    )
    
    # Chroma vector ID - maps this chunk to its vector
    chroma_id: Mapped[Optional[str]] = mapped_column(
        String(255),
        nullable=True,  # Null until embedded
        unique=True,
        index=True,
    )
    
    # Flexible metadata storage (named chunk_metadata to avoid SQLAlchemy reserved word)
    chunk_metadata: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
    )
    
    # Relationships
    document: Mapped["Document"] = relationship(
        "Document",
        back_populates="chunks",
        lazy="selectin",
    )
    
    def __repr__(self) -> str:
        content_preview = self.content[:50] + "..." if len(self.content) > 50 else self.content
        return f"<Chunk(id={self.id}, index={self.chunk_index}, content='{content_preview}')>"
    
    @property
    def citation_info(self) -> dict[str, Any]:
        """
        Get citation information for this chunk.
        Used when returning RAG answers with sources.
        """
        return {
            "chunk_id": str(self.id),
            "document_id": str(self.document_id),
            "file_name": self.chunk_metadata.get("file_name"),
            "page": self.chunk_metadata.get("page"),
            "section": self.chunk_metadata.get("section"),
            "department_id": self.chunk_metadata.get("department_id"),
        }
