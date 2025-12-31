"""
Mandarine RAG API - Main Application

FastAPI application with lifespan events, exception handlers,
and router registration.
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.core.exceptions import MandarineException
from app.routers import v1_router

# Configure logging
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan context manager.
    Handles startup and shutdown events.
    """
    # Startup
    logger.info("🚀 Starting Mandarine RAG API...")
    logger.info(f"Environment: {'Development' if settings.DEBUG else 'Production'}")
    logger.info(f"Database: {settings.DATABASE_URL.split('@')[-1] if '@' in settings.DATABASE_URL else 'configured'}")
    
    # Initialize services (lazy loaded on first use, but we can validate config)
    try:
        # Validate embedding service can be configured
        from app.services.embedding_service import get_embedding_service
        es = get_embedding_service()
        logger.info(f"✅ Embedding service configured with model: {settings.EMBEDDING_MODEL}")
        
        # Validate vector service
        from app.services.vector_service import get_vector_service
        vs = get_vector_service()
        logger.info(f"✅ Vector service configured at: {settings.CHROMA_PERSIST_DIRECTORY}")
        
    except Exception as e:
        logger.error(f"❌ Failed to initialize services: {e}")
        raise
    
    logger.info("✅ Mandarine RAG API started successfully!")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Mandarine RAG API...")


# Create FastAPI app
app = FastAPI(
    title="Mandarine RAG API",
    description="""
Agentic RAG platform with multi-department knowledge bases.

## Features
- **Department Management**: Create and manage knowledge base departments
- **Document Upload**: Upload PDF, DOCX, TXT, and Markdown files
- **Smart Chunking**: Automatic text chunking with LangChain
- **Vector Search**: Semantic search powered by Gemini embeddings
- **RAG Queries**: Ask questions about your documents (coming soon)

## Architecture
- **Database**: PostgreSQL with SQLAlchemy 2.0 (async)
- **Vector Store**: ChromaDB with persistent storage
- **Embeddings**: Google Gemini text-embedding-004
- **Agents**: LangGraph for multi-agent orchestration (coming soon)
    """,
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Exception handlers
@app.exception_handler(MandarineException)
async def mandarine_exception_handler(
    request: Request,
    exc: MandarineException,
):
    """Handle all Mandarine exceptions."""
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": exc.error_code,
            "message": exc.message,
            "detail": exc.detail,
        },
    )


@app.exception_handler(Exception)
async def generic_exception_handler(
    request: Request,
    exc: Exception,
):
    """Handle unexpected exceptions."""
    logger.exception(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "INTERNAL_ERROR",
            "message": "An unexpected error occurred",
            "detail": str(exc) if settings.DEBUG else None,
        },
    )


# Register routers
app.include_router(v1_router, prefix="/api")


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check():
    """
    Health check endpoint.
    Returns API status and version.
    """
    return {
        "status": "healthy",
        "version": "0.1.0",
        "service": "mandarine-rag",
    }


@app.get("/", tags=["Root"])
async def root():
    """
    Root endpoint.
    Redirects to documentation.
    """
    return {
        "message": "Welcome to Mandarine RAG API",
        "docs": "/docs",
        "health": "/health",
    }
