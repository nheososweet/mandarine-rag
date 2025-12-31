"""
Document service - orchestrates the full document upload flow.
Handles file processing, chunking, embedding, and vector storage.
"""

import logging
import os
import uuid
from pathlib import Path
from typing import Any
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.exceptions import (
    ChunkingException,
    DocumentException,
    EmbeddingException,
    NotFoundException,
    VectorStoreException,
)
from app.models.chunk import Chunk
from app.models.document import Document
from app.models.enums import ChunkedBy, ChunkingStrategy, DocumentStatus
from app.services.department_service import DepartmentService
from app.services.embedding_service import get_embedding_service
from app.services.vector_service import get_vector_service
from app.utils.chunkers import chunk_text, get_page_for_position, TextChunk
from app.utils.file_parser import extract_text, detect_mime_type

logger = logging.getLogger(__name__)
settings = get_settings()


class DocumentService:
    """
    Service for document management.
    Orchestrates the full upload flow with proper transaction handling.
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.embedding_service = get_embedding_service()
        self.vector_service = get_vector_service()
    
    async def upload_document(
        self,
        department_id: UUID,
        file_name: str,
        file_content: bytes,
        mime_type: str | None = None,
        chunking_strategy: ChunkingStrategy = ChunkingStrategy.AUTO,
    ) -> Document:
        """
        Upload and process a document.
        
        Flow:
        1. Validate department exists
        2. Create document record (status=PENDING)
        3. Save file to storage
        4. Extract text from file
        5. Chunk text
        6. Generate embeddings
        7. Store vectors in Chroma
        8. Save chunks to PostgreSQL
        9. Update document status
        
        Implements rollback on any failure.
        
        Args:
            department_id: Target department UUID
            file_name: Original file name
            file_content: Raw file bytes
            mime_type: Optional MIME type (auto-detected if not provided)
            chunking_strategy: Chunking strategy to use
        
        Returns:
            Created Document with status EMBEDDED
        
        Raises:
            NotFoundException: If department not found
            DocumentException: If processing fails
        """
        document = None
        file_path = None
        chroma_ids = []
        
        try:
            # 1. Validate department
            dept_service = DepartmentService(self.db)
            department = await dept_service.get_or_raise(department_id)
            
            # Auto-detect MIME type if not provided
            if not mime_type:
                mime_type = detect_mime_type(file_name, file_content)
            
            # 2. Create document record
            file_path = self._generate_file_path(department_id, file_name)
            
            document = Document(
                department_id=department_id,
                file_name=file_name,
                file_path=file_path,
                file_size=len(file_content),
                mime_type=mime_type,
                chunking_strategy=chunking_strategy,
                status=DocumentStatus.PENDING,
            )
            
            self.db.add(document)
            await self.db.flush()  # Get document ID without committing
            
            logger.info(f"Created document record: {document.id}")
            
            # 3. Save file to storage
            self._save_file(file_path, file_content)
            
            # 4. Update status to PROCESSING
            document.status = DocumentStatus.PROCESSING
            await self.db.flush()
            
            # 5. Extract text
            text = extract_text(file_content, mime_type, file_name)
            logger.info(f"Extracted {len(text)} characters from {file_name}")
            
            # 6. Chunk text
            base_metadata = {
                "file_name": file_name,
                "document_id": str(document.id),
                "department_id": str(department_id),
            }
            
            chunks, chunked_by = chunk_text(
                text,
                chunking_strategy,
                base_metadata=base_metadata,
            )
            
            document.chunked_by = chunked_by
            logger.info(f"Created {len(chunks)} chunks using {chunked_by.value}")
            
            # 7. Generate embeddings
            chunk_texts = [chunk.content for chunk in chunks]
            embeddings = await self.embedding_service.embed_batch(chunk_texts)
            
            # 8. Prepare and store vectors in Chroma
            chroma_ids = [str(uuid.uuid4()) for _ in chunks]
            
            await self.vector_service.add_vectors(
                department_id=department_id,
                ids=chroma_ids,
                embeddings=embeddings,
                documents=chunk_texts,
                metadatas=[
                    {
                        **chunk.metadata,
                        "chunk_index": chunk.index,
                        "page": get_page_for_position(text, chunk.metadata.get("start_char", 0)),
                    }
                    for chunk in chunks
                ],
            )
            
            logger.info(f"Stored {len(chroma_ids)} vectors in Chroma")
            
            # 9. Save chunks to PostgreSQL
            db_chunks = []
            for i, chunk in enumerate(chunks):
                # Add page info to metadata
                chunk_metadata = {
                    **chunk.metadata,
                    "page": get_page_for_position(text, chunk.metadata.get("start_char", 0)),
                }
                
                db_chunk = Chunk(
                    document_id=document.id,
                    content=chunk.content,
                    chunk_index=chunk.index,
                    token_count=chunk.token_count,
                    chroma_id=chroma_ids[i],
                    chunk_metadata=chunk_metadata,
                )
                db_chunks.append(db_chunk)
            
            self.db.add_all(db_chunks)
            
            # 10. Update document status
            document.status = DocumentStatus.EMBEDDED
            document.chunk_count = len(chunks)
            
            await self.db.commit()
            await self.db.refresh(document)
            
            logger.info(f"Document {document.id} processed successfully with {len(chunks)} chunks")
            return document
            
        except NotFoundException:
            # Re-raise without rollback (document not created yet)
            raise
            
        except (ChunkingException, EmbeddingException, VectorStoreException) as e:
            # Rollback: delete from Chroma if vectors were added
            await self._rollback_upload(document, file_path, chroma_ids, department_id)
            
            if document:
                document.status = DocumentStatus.FAILED
                document.error_message = str(e)
                await self.db.commit()
            
            raise DocumentException(f"Document processing failed: {e}")
            
        except Exception as e:
            # Rollback everything
            await self._rollback_upload(document, file_path, chroma_ids, department_id)
            
            if document:
                document.status = DocumentStatus.FAILED
                document.error_message = str(e)
                try:
                    await self.db.commit()
                except Exception:
                    await self.db.rollback()
            
            logger.error(f"Document upload failed: {e}")
            raise DocumentException(f"Document upload failed: {e}")
    
    async def _rollback_upload(
        self,
        document: Document | None,
        file_path: str | None,
        chroma_ids: list[str],
        department_id: UUID,
    ) -> None:
        """Rollback a failed upload."""
        logger.warning("Rolling back document upload...")
        
        # Delete vectors from Chroma
        if chroma_ids:
            try:
                await self.vector_service.delete_vectors(department_id, chroma_ids)
            except Exception as e:
                logger.error(f"Failed to delete vectors during rollback: {e}")
        
        # Delete file
        if file_path:
            try:
                self._delete_file(file_path)
            except Exception as e:
                logger.error(f"Failed to delete file during rollback: {e}")
        
        # Rollback database transaction
        await self.db.rollback()
    
    async def delete_document(self, document_id: UUID) -> bool:
        """
        Delete a document and all its associated data.
        
        Order (defensive):
        1. Get document and chunks
        2. Delete vectors from Chroma FIRST
        3. Delete chunks from PostgreSQL
        4. Delete document from PostgreSQL
        5. Delete file from storage
        
        Args:
            document_id: Document UUID
        
        Returns:
            True if deleted successfully
        
        Raises:
            NotFoundException: If document not found
        """
        # Get document
        document = await self.get_by_id(document_id)
        if not document:
            raise NotFoundException("Document", document_id)
        
        department_id = document.department_id
        file_path = document.file_path
        
        try:
            # 1. Get all chroma_ids for this document
            result = await self.db.execute(
                select(Chunk.chroma_id)
                .where(Chunk.document_id == document_id)
                .where(Chunk.chroma_id.isnot(None))
            )
            chroma_ids = [row[0] for row in result.fetchall()]
            
            # 2. Delete from Chroma FIRST
            if chroma_ids:
                await self.vector_service.delete_vectors(department_id, chroma_ids)
                logger.info(f"Deleted {len(chroma_ids)} vectors from Chroma")
            
            # 3 & 4. Delete document (cascades to chunks)
            await self.db.delete(document)
            await self.db.commit()
            
            # 5. Delete file
            self._delete_file(file_path)
            
            logger.info(f"Deleted document {document_id}")
            return True
            
        except VectorStoreException as e:
            logger.error(f"Failed to delete vectors: {e}")
            # Continue with PostgreSQL deletion anyway
            # Orphan vectors are acceptable, orphan DB records are not
            await self.db.delete(document)
            await self.db.commit()
            self._delete_file(file_path)
            return True
            
        except Exception as e:
            await self.db.rollback()
            logger.error(f"Document deletion failed: {e}")
            raise DocumentException(f"Failed to delete document: {e}")
    
    async def get_by_id(self, document_id: UUID) -> Document | None:
        """Get document by ID."""
        result = await self.db.execute(
            select(Document).where(Document.id == document_id)
        )
        return result.scalar_one_or_none()
    
    async def get_or_raise(self, document_id: UUID) -> Document:
        """Get document or raise NotFoundException."""
        document = await self.get_by_id(document_id)
        if not document:
            raise NotFoundException("Document", document_id)
        return document
    
    async def list_by_department(
        self,
        department_id: UUID,
        offset: int = 0,
        limit: int = 20,
        status: DocumentStatus | None = None,
    ) -> tuple[list[Document], int]:
        """
        List documents in a department with pagination.
        
        Returns:
            Tuple of (documents, total_count)
        """
        # Build query
        query = select(Document).where(Document.department_id == department_id)
        count_query = select(func.count(Document.id)).where(
            Document.department_id == department_id
        )
        
        if status:
            query = query.where(Document.status == status)
            count_query = count_query.where(Document.status == status)
        
        # Get total count
        count_result = await self.db.execute(count_query)
        total = count_result.scalar() or 0
        
        # Get documents
        result = await self.db.execute(
            query
            .order_by(Document.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        documents = list(result.scalars().all())
        
        return documents, total
    
    async def get_document_chunks(
        self,
        document_id: UUID,
        offset: int = 0,
        limit: int = 50,
    ) -> tuple[list[Chunk], int]:
        """
        Get chunks for a document with pagination.
        
        Returns:
            Tuple of (chunks, total_count)
        """
        # Verify document exists
        await self.get_or_raise(document_id)
        
        # Get total count
        count_result = await self.db.execute(
            select(func.count(Chunk.id)).where(Chunk.document_id == document_id)
        )
        total = count_result.scalar() or 0
        
        # Get chunks
        result = await self.db.execute(
            select(Chunk)
            .where(Chunk.document_id == document_id)
            .order_by(Chunk.chunk_index)
            .offset(offset)
            .limit(limit)
        )
        chunks = list(result.scalars().all())
        
        return chunks, total
    
    def _generate_file_path(self, department_id: UUID, file_name: str) -> str:
        """Generate storage path for a file."""
        # Create directory structure: data/departments/{dept_id}/
        base_dir = Path("data/departments") / str(department_id)
        base_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate unique filename
        ext = Path(file_name).suffix
        unique_name = f"{uuid.uuid4()}{ext}"
        
        return str(base_dir / unique_name)
    
    def _save_file(self, file_path: str, content: bytes) -> None:
        """Save file to storage."""
        path = Path(file_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        logger.debug(f"Saved file to {file_path}")
    
    def _delete_file(self, file_path: str) -> None:
        """Delete file from storage."""
        try:
            path = Path(file_path)
            if path.exists():
                path.unlink()
                logger.debug(f"Deleted file {file_path}")
        except Exception as e:
            logger.warning(f"Failed to delete file {file_path}: {e}")
