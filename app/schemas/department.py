"""
Department schemas for API request/response.
"""

from uuid import UUID

from pydantic import Field

from app.schemas.common import BaseSchema, TimestampSchema, UUIDSchema


class DepartmentBase(BaseSchema):
    """Base schema for department data."""
    
    name: str = Field(..., min_length=1, max_length=255, description="Department name")
    description: str | None = Field(None, description="Department description")


class DepartmentCreate(DepartmentBase):
    """Schema for creating a new department."""
    pass


class DepartmentUpdate(BaseSchema):
    """Schema for updating a department."""
    
    name: str | None = Field(None, min_length=1, max_length=255)
    description: str | None = None


class DepartmentResponse(DepartmentBase, UUIDSchema, TimestampSchema):
    """Schema for department response."""
    
    document_count: int = Field(default=0, description="Number of documents in department")


class DepartmentListResponse(DepartmentBase, UUIDSchema):
    """Lightweight schema for department list."""
    
    document_count: int = 0
