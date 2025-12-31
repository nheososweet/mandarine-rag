"""
Department model - represents organizational departments.
Documents are organized by department for access control and filtering.
"""

from typing import TYPE_CHECKING, Optional

from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel

if TYPE_CHECKING:
    from app.models.document import Document


class Department(BaseModel):
    """
    Department entity - organizational unit that owns documents.
    
    Used for:
    - Document organization and access control
    - Filtering vector search by department
    - Chroma collection naming (dept_{id})
    """
    
    __tablename__ = "departments"
    
    # Department name (required, unique)
    name: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
    )
    
    # Optional description
    description: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
    )
    
    # Relationships
    documents: Mapped[list["Document"]] = relationship(
        "Document",
        back_populates="department",
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
    )
    
    def __repr__(self) -> str:
        return f"<Department(id={self.id}, name='{self.name}')>"
    
    @property
    def chroma_collection_name(self) -> str:
        """Get the Chroma collection name for this department."""
        return f"dept_{self.id}"
