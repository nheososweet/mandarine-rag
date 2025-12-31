"""
Department service for CRUD operations.
"""

import logging
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import DuplicateException, NotFoundException
from app.models.department import Department
from app.models.document import Document
from app.schemas.department import DepartmentCreate, DepartmentUpdate

logger = logging.getLogger(__name__)


class DepartmentService:
    """Service for department CRUD operations."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    async def create(self, data: DepartmentCreate) -> Department:
        """
        Create a new department.
        
        Raises:
            DuplicateException: If department name already exists
        """
        # Check for duplicate name
        existing = await self.get_by_name(data.name)
        if existing:
            raise DuplicateException("Department", "name", data.name)
        
        department = Department(
            name=data.name,
            description=data.description,
        )
        
        self.db.add(department)
        await self.db.commit()
        await self.db.refresh(department)
        
        logger.info(f"Created department: {department.id} - {department.name}")
        return department
    
    async def get_by_id(self, department_id: UUID) -> Department | None:
        """Get department by ID."""
        result = await self.db.execute(
            select(Department).where(Department.id == department_id)
        )
        return result.scalar_one_or_none()
    
    async def get_by_name(self, name: str) -> Department | None:
        """Get department by name."""
        result = await self.db.execute(
            select(Department).where(Department.name == name)
        )
        return result.scalar_one_or_none()
    
    async def get_or_raise(self, department_id: UUID) -> Department:
        """
        Get department by ID or raise NotFoundException.
        """
        department = await self.get_by_id(department_id)
        if not department:
            raise NotFoundException("Department", department_id)
        return department
    
    async def list_all(
        self,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[Department], int]:
        """
        List all departments with pagination.
        
        Returns:
            Tuple of (departments, total_count)
        """
        # Get total count
        count_result = await self.db.execute(
            select(func.count(Department.id))
        )
        total = count_result.scalar() or 0
        
        # Get departments
        result = await self.db.execute(
            select(Department)
            .order_by(Department.name)
            .offset(offset)
            .limit(limit)
        )
        departments = list(result.scalars().all())
        
        return departments, total
    
    async def update(
        self,
        department_id: UUID,
        data: DepartmentUpdate,
    ) -> Department:
        """
        Update a department.
        
        Raises:
            NotFoundException: If department not found
            DuplicateException: If new name already exists
        """
        department = await self.get_or_raise(department_id)
        
        # Check for duplicate name if name is being changed
        if data.name and data.name != department.name:
            existing = await self.get_by_name(data.name)
            if existing:
                raise DuplicateException("Department", "name", data.name)
            department.name = data.name
        
        if data.description is not None:
            department.description = data.description
        
        await self.db.commit()
        await self.db.refresh(department)
        
        logger.info(f"Updated department: {department_id}")
        return department
    
    async def delete(self, department_id: UUID) -> bool:
        """
        Delete a department and all its documents.
        
        Raises:
            NotFoundException: If department not found
        """
        department = await self.get_or_raise(department_id)
        
        await self.db.delete(department)
        await self.db.commit()
        
        logger.info(f"Deleted department: {department_id}")
        return True
    
    async def get_document_count(self, department_id: UUID) -> int:
        """Get count of documents in a department."""
        result = await self.db.execute(
            select(func.count(Document.id))
            .where(Document.department_id == department_id)
        )
        return result.scalar() or 0
