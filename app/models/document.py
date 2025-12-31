"""
Document model - represents uploaded files.
Tracks chunking intent vs execution and processing status.
"""

import uuid
from typing import TYPE_CHECKING, Optional

from sqlalchemy import BigInteger, Enum, ForeignKey, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel
from app.models.enums import ChunkedBy, ChunkingStrategy, DocumentStatus

if TYPE_CHECKING:
    from app.models.chunk import Chunk
    from app.models.department import Department


class Document(BaseModel):
    """
    Document entity - represents an uploaded file.
    
    Key design decisions:
    - chunking_strategy: User's INTENT (what they requested)
    - chunked_by: System's EXECUTION (what actually happened)
    - status: Processing lifecycle state
    
    This separation enables:
    - Auditing and traceability
    - Debugging chunking issues
    - Safe future evolution of chunking logic
    """
    
    __tablename__ = "documents"
    
    # Foreign key to department
    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("departments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    
    # File metadata
    file_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    
    file_path: Mapped[str] = mapped_column(
        String(1024),
        nullable=False,
    )
    
    file_size: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
    )
    
    mime_type: Mapped[str] = mapped_column(
        String(127),
        nullable=False,
    )
    
    # Chunking: Intent vs Execution
    chunking_strategy: Mapped[ChunkingStrategy] = mapped_column(
        Enum(ChunkingStrategy, name="chunking_strategy_enum"),
        nullable=False,
        default=ChunkingStrategy.AUTO,
    )
    
    chunked_by: Mapped[Optional[ChunkedBy]] = mapped_column(
        Enum(ChunkedBy, name="chunked_by_enum"),
        nullable=True,  # Null until processing completes
    )
    
    # Processing status
    status: Mapped[DocumentStatus] = mapped_column(
        Enum(DocumentStatus, name="document_status_enum"),
        nullable=False,
        default=DocumentStatus.PENDING,
        index=True,
    )
    
    # Optional error message if processing failed
    error_message: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    
    # Total chunks created (denormalized for quick access)
    chunk_count: Mapped[int] = mapped_column(
        default=0,
        nullable=False,
    )
    
    # Relationships
    department: Mapped["Department"] = relationship(
        "Department",
        back_populates="documents",
        lazy="selectin",
    )
    
    chunks: Mapped[list["Chunk"]] = relationship(
        "Chunk",
        back_populates="document",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
        order_by="Chunk.chunk_index",
    )
    
    def __repr__(self) -> str:
        return f"<Document(id={self.id}, file_name='{self.file_name}', status={self.status.value})>"
