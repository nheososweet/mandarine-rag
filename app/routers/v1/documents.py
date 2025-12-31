"""
Document API router.
Handles document upload, listing, and deletion.
"""

import logging
from uuid import UUID

from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.core.dependencies import DBSession, Pagination
from app.core.exceptions import (
    DocumentException,
    FileParsingException,
    NotFoundException,
    UnsupportedFileTypeException,
)
from app.models.enums import ChunkingStrategy, DocumentStatus
from app.schemas.chunk import ChunkListResponse
from app.schemas.common import PaginatedResponse
from app.schemas.document import (
    DocumentListResponse,
    DocumentResponse,
    DocumentStatusResponse,
)
from app.services.document_service import DocumentService
from app.utils.file_parser import get_supported_extensions

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post(
    "",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload a document",
)
async def upload_document(
    db: DBSession,
    file: UploadFile = File(..., description="Document file to upload"),
    department_id: UUID = Form(..., description="Target department ID"),
    chunking_strategy: ChunkingStrategy = Form(
        default=ChunkingStrategy.AUTO,
        description="Chunking strategy to use",
    ),
):
    """
    Upload and process a document.
    
    Supported file types: PDF, DOCX, TXT, Markdown
    
    The document will be:
    1. Saved to storage
    2. Text extracted
    3. Chunked according to strategy
    4. Embedded using Gemini
    5. Indexed in Chroma vector database
    """
    try:
        # Read file content
        content = await file.read()
        
        if not content:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Empty file uploaded",
            )
        
        service = DocumentService(db)
        document = await service.upload_document(
            department_id=department_id,
            file_name=file.filename or "unnamed",
            file_content=content,
            mime_type=file.content_type,
            chunking_strategy=chunking_strategy,
        )
        
        return DocumentResponse(
            id=document.id,
            department_id=document.department_id,
            file_name=document.file_name,
            file_path=document.file_path,
            file_size=document.file_size,
            mime_type=document.mime_type,
            chunking_strategy=document.chunking_strategy,
            chunked_by=document.chunked_by,
            status=document.status,
            error_message=document.error_message,
            chunk_count=document.chunk_count,
            created_at=document.created_at,
            updated_at=document.updated_at,
        )
        
    except NotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except UnsupportedFileTypeException as e:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"{str(e)}. Supported types: {', '.join(get_supported_extensions())}",
        )
    except FileParsingException as e:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(e),
        )
    except DocumentException as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )


@router.get(
    "",
    response_model=PaginatedResponse[DocumentListResponse],
    summary="List documents",
)
async def list_documents(
    db: DBSession,
    pagination: Pagination,
    department_id: UUID | None = None,
    status_filter: DocumentStatus | None = None,
):
    """
    List documents with optional filtering.
    
    - **department_id**: Filter by department (optional)
    - **status_filter**: Filter by status (optional)
    """
    if not department_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="department_id is required",
        )
    
    service = DocumentService(db)
    documents, total = await service.list_by_department(
        department_id=department_id,
        offset=pagination.offset,
        limit=pagination.page_size,
        status=status_filter,
    )
    
    items = [
        DocumentListResponse(
            id=doc.id,
            file_name=doc.file_name,
            mime_type=doc.mime_type,
            file_size=doc.file_size,
            status=doc.status,
            chunk_count=doc.chunk_count,
            department_id=doc.department_id,
            created_at=doc.created_at,
        )
        for doc in documents
    ]
    
    return PaginatedResponse.create(
        items=items,
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
    )


@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
    summary="Get document by ID",
)
async def get_document(
    document_id: UUID,
    db: DBSession,
):
    """
    Get a specific document by ID.
    """
    try:
        service = DocumentService(db)
        document = await service.get_or_raise(document_id)
        
        return DocumentResponse(
            id=document.id,
            department_id=document.department_id,
            file_name=document.file_name,
            file_path=document.file_path,
            file_size=document.file_size,
            mime_type=document.mime_type,
            chunking_strategy=document.chunking_strategy,
            chunked_by=document.chunked_by,
            status=document.status,
            error_message=document.error_message,
            chunk_count=document.chunk_count,
            created_at=document.created_at,
            updated_at=document.updated_at,
        )
    except NotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.get(
    "/{document_id}/status",
    response_model=DocumentStatusResponse,
    summary="Get document status",
)
async def get_document_status(
    document_id: UUID,
    db: DBSession,
):
    """
    Get the processing status of a document.
    Useful for polling during async processing.
    """
    try:
        service = DocumentService(db)
        document = await service.get_or_raise(document_id)
        
        return DocumentStatusResponse(
            id=document.id,
            status=document.status,
            chunk_count=document.chunk_count,
            error_message=document.error_message,
        )
    except NotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.get(
    "/{document_id}/chunks",
    response_model=PaginatedResponse[ChunkListResponse],
    summary="Get document chunks",
)
async def get_document_chunks(
    document_id: UUID,
    db: DBSession,
    pagination: Pagination,
):
    """
    Get chunks for a specific document.
    """
    try:
        service = DocumentService(db)
        chunks, total = await service.get_document_chunks(
            document_id=document_id,
            offset=pagination.offset,
            limit=pagination.page_size,
        )
        
        items = [ChunkListResponse.from_chunk(chunk) for chunk in chunks]
        
        return PaginatedResponse.create(
            items=items,
            total=total,
            page=pagination.page,
            page_size=pagination.page_size,
        )
    except NotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a document",
)
async def delete_document(
    document_id: UUID,
    db: DBSession,
):
    """
    Delete a document and all its chunks.
    
    This will:
    1. Remove vectors from Chroma
    2. Delete chunks from PostgreSQL
    3. Delete document record
    4. Remove file from storage
    """
    try:
        service = DocumentService(db)
        await service.delete_document(document_id)
    except NotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except DocumentException as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(e),
        )
