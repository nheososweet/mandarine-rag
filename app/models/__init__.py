# SQLAlchemy Models - Export all models for Alembic discovery
from app.models.base import Base
from app.models.department import Department
from app.models.document import Document
from app.models.chunk import Chunk

__all__ = [
    "Base",
    "Department",
    "Document",
    "Chunk",
]
