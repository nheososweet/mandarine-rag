# Pydantic Schemas
from app.schemas.common import (
    BaseSchema,
    ErrorResponse,
    HealthResponse,
    PaginatedResponse,
    PaginationParams,
)
from app.schemas.department import (
    DepartmentCreate,
    DepartmentListResponse,
    DepartmentResponse,
    DepartmentUpdate,
)
from app.schemas.document import (
    DocumentListResponse,
    DocumentResponse,
    DocumentStatusResponse,
    DocumentUploadRequest,
)
from app.schemas.chunk import (
    ChunkListResponse,
    ChunkResponse,
    ChunkWithCitation,
)
from app.schemas.rag import (
    Citation,
    RAGQueryRequest,
    RAGResponse,
    RAGStreamChunk,
)

__all__ = [
    # Common
    "BaseSchema",
    "ErrorResponse",
    "HealthResponse",
    "PaginatedResponse",
    "PaginationParams",
    # Department
    "DepartmentCreate",
    "DepartmentListResponse",
    "DepartmentResponse",
    "DepartmentUpdate",
    # Document
    "DocumentListResponse",
    "DocumentResponse",
    "DocumentStatusResponse",
    "DocumentUploadRequest",
    # Chunk
    "ChunkListResponse",
    "ChunkResponse",
    "ChunkWithCitation",
    # RAG
    "Citation",
    "RAGQueryRequest",
    "RAGResponse",
    "RAGStreamChunk",
]
