"""
V1 API router aggregator.
"""

from fastapi import APIRouter

from app.routers.v1.departments import router as departments_router
from app.routers.v1.documents import router as documents_router

router = APIRouter(prefix="/v1")

# Register routers
router.include_router(departments_router)
router.include_router(documents_router)
