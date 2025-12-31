"""
Department API router.
Handles CRUD operations for departments.
"""

import logging
from uuid import UUID

from fastapi import APIRouter, HTTPException, status

from app.core.dependencies import DBSession, Pagination
from app.core.exceptions import DuplicateException, NotFoundException
from app.schemas.common import PaginatedResponse
from app.schemas.department import (
    DepartmentCreate,
    DepartmentListResponse,
    DepartmentResponse,
    DepartmentUpdate,
)
from app.services.department_service import DepartmentService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/departments", tags=["Departments"])


@router.post(
    "",
    response_model=DepartmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new department",
)
async def create_department(
    data: DepartmentCreate,
    db: DBSession,
):
    """
    Create a new department.
    
    - **name**: Unique department name (required)
    - **description**: Optional description
    """
    try:
        service = DepartmentService(db)
        department = await service.create(data)
        
        return DepartmentResponse(
            id=department.id,
            name=department.name,
            description=department.description,
            created_at=department.created_at,
            updated_at=department.updated_at,
            document_count=0,
        )
    except DuplicateException as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )


@router.get(
    "",
    response_model=PaginatedResponse[DepartmentListResponse],
    summary="List all departments",
)
async def list_departments(
    db: DBSession,
    pagination: Pagination,
):
    """
    List all departments with pagination.
    """
    service = DepartmentService(db)
    departments, total = await service.list_all(
        offset=pagination.offset,
        limit=pagination.page_size,
    )
    
    # Get document counts
    items = []
    for dept in departments:
        doc_count = await service.get_document_count(dept.id)
        items.append(DepartmentListResponse(
            id=dept.id,
            name=dept.name,
            description=dept.description,
            document_count=doc_count,
        ))
    
    return PaginatedResponse.create(
        items=items,
        total=total,
        page=pagination.page,
        page_size=pagination.page_size,
    )


@router.get(
    "/{department_id}",
    response_model=DepartmentResponse,
    summary="Get department by ID",
)
async def get_department(
    department_id: UUID,
    db: DBSession,
):
    """
    Get a specific department by ID.
    """
    try:
        service = DepartmentService(db)
        department = await service.get_or_raise(department_id)
        doc_count = await service.get_document_count(department_id)
        
        return DepartmentResponse(
            id=department.id,
            name=department.name,
            description=department.description,
            created_at=department.created_at,
            updated_at=department.updated_at,
            document_count=doc_count,
        )
    except NotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )


@router.patch(
    "/{department_id}",
    response_model=DepartmentResponse,
    summary="Update a department",
)
async def update_department(
    department_id: UUID,
    data: DepartmentUpdate,
    db: DBSession,
):
    """
    Update a department.
    """
    try:
        service = DepartmentService(db)
        department = await service.update(department_id, data)
        doc_count = await service.get_document_count(department_id)
        
        return DepartmentResponse(
            id=department.id,
            name=department.name,
            description=department.description,
            created_at=department.created_at,
            updated_at=department.updated_at,
            document_count=doc_count,
        )
    except NotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except DuplicateException as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(e),
        )


@router.delete(
    "/{department_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a department",
)
async def delete_department(
    department_id: UUID,
    db: DBSession,
):
    """
    Delete a department and all its documents.
    
    **Warning**: This will permanently delete all documents in the department.
    """
    try:
        service = DepartmentService(db)
        await service.delete(department_id)
    except NotFoundException as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
