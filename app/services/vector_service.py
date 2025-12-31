"""
Vector database service using ChromaDB.
Handles vector storage, retrieval, and management.
"""

import logging
from typing import Any
from uuid import UUID

import chromadb
from chromadb.config import Settings as ChromaSettings

from app.core.config import get_settings
from app.core.exceptions import VectorStoreException

logger = logging.getLogger(__name__)
settings = get_settings()


class VectorService:
    """
    Service for managing vectors in ChromaDB.
    Each department has its own collection for isolation.
    """
    
    def __init__(self):
        self._client: chromadb.ClientAPI | None = None
    
    def _get_client(self) -> chromadb.ClientAPI:
        """Lazy initialization of Chroma client."""
        if self._client is None:
            try:
                # Use persistent client for production
                self._client = chromadb.PersistentClient(
                    path="./chroma_data",
                    settings=ChromaSettings(
                        anonymized_telemetry=False,
                        allow_reset=True,
                    ),
                )
                logger.info("Initialized ChromaDB persistent client")
            except Exception as e:
                logger.error(f"Failed to initialize ChromaDB: {e}")
                raise VectorStoreException(f"ChromaDB initialization failed: {e}")
        
        return self._client
    
    def _get_collection_name(self, department_id: UUID) -> str:
        """Get collection name for a department."""
        return f"{settings.CHROMA_COLLECTION_PREFIX}{department_id}"
    
    def _get_or_create_collection(
        self,
        department_id: UUID,
    ) -> chromadb.Collection:
        """Get or create a collection for a department."""
        try:
            client = self._get_client()
            collection_name = self._get_collection_name(department_id)
            
            collection = client.get_or_create_collection(
                name=collection_name,
                metadata={"department_id": str(department_id)},
            )
            
            return collection
        except Exception as e:
            logger.error(f"Failed to get/create collection: {e}")
            raise VectorStoreException(f"Collection operation failed: {e}")
    
    async def add_vectors(
        self,
        department_id: UUID,
        ids: list[str],
        embeddings: list[list[float]],
        documents: list[str],
        metadatas: list[dict[str, Any]],
    ) -> list[str]:
        """
        Add vectors to the department's collection.
        
        Args:
            department_id: Department UUID
            ids: List of unique IDs for each vector
            embeddings: List of embedding vectors
            documents: List of text documents
            metadatas: List of metadata dicts
        
        Returns:
            List of added IDs
        """
        if not ids:
            return []
        
        try:
            collection = self._get_or_create_collection(department_id)
            
            # Ensure all metadatas are JSON-serializable
            clean_metadatas = []
            for meta in metadatas:
                clean_meta = {}
                for k, v in meta.items():
                    if isinstance(v, UUID):
                        clean_meta[k] = str(v)
                    elif isinstance(v, (str, int, float, bool)) or v is None:
                        clean_meta[k] = v
                    else:
                        clean_meta[k] = str(v)
                clean_metadatas.append(clean_meta)
            
            collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=clean_metadatas,
            )
            
            logger.info(f"Added {len(ids)} vectors to collection {collection.name}")
            return ids
            
        except Exception as e:
            logger.error(f"Failed to add vectors: {e}")
            raise VectorStoreException(f"Failed to add vectors: {e}")
    
    async def search(
        self,
        department_id: UUID,
        query_embedding: list[float],
        top_k: int = 5,
        where: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        """
        Search for similar vectors in a department's collection.
        
        Args:
            department_id: Department UUID
            query_embedding: Query vector
            top_k: Number of results to return
            where: Optional filter conditions
        
        Returns:
            List of results with id, document, metadata, and distance
        """
        try:
            collection = self._get_or_create_collection(department_id)
            
            results = collection.query(
                query_embeddings=[query_embedding],
                n_results=top_k,
                where=where,
                include=["documents", "metadatas", "distances"],
            )
            
            # Format results
            formatted = []
            if results and results['ids'] and results['ids'][0]:
                for i, id_ in enumerate(results['ids'][0]):
                    formatted.append({
                        "id": id_,
                        "document": results['documents'][0][i] if results['documents'] else None,
                        "metadata": results['metadatas'][0][i] if results['metadatas'] else {},
                        "distance": results['distances'][0][i] if results['distances'] else 0,
                    })
            
            logger.debug(f"Found {len(formatted)} results for query")
            return formatted
            
        except Exception as e:
            logger.error(f"Search failed: {e}")
            raise VectorStoreException(f"Search failed: {e}")
    
    async def delete_vectors(
        self,
        department_id: UUID,
        ids: list[str],
    ) -> int:
        """
        Delete vectors by IDs from a department's collection.
        
        Args:
            department_id: Department UUID
            ids: List of vector IDs to delete
        
        Returns:
            Number of deleted vectors
        """
        if not ids:
            return 0
        
        try:
            collection = self._get_or_create_collection(department_id)
            
            collection.delete(ids=ids)
            
            logger.info(f"Deleted {len(ids)} vectors from collection {collection.name}")
            return len(ids)
            
        except Exception as e:
            logger.error(f"Failed to delete vectors: {e}")
            raise VectorStoreException(f"Failed to delete vectors: {e}")
    
    async def delete_by_document(
        self,
        department_id: UUID,
        document_id: UUID,
    ) -> int:
        """
        Delete all vectors for a specific document.
        
        Args:
            department_id: Department UUID
            document_id: Document UUID
        
        Returns:
            Number of deleted vectors
        """
        try:
            collection = self._get_or_create_collection(department_id)
            
            # Delete by metadata filter
            collection.delete(
                where={"document_id": str(document_id)},
            )
            
            logger.info(f"Deleted vectors for document {document_id}")
            return 1  # Chroma doesn't return count
            
        except Exception as e:
            logger.error(f"Failed to delete document vectors: {e}")
            raise VectorStoreException(f"Failed to delete document vectors: {e}")
    
    async def delete_collection(self, department_id: UUID) -> bool:
        """
        Delete an entire department's collection.
        
        Args:
            department_id: Department UUID
        
        Returns:
            True if deleted successfully
        """
        try:
            client = self._get_client()
            collection_name = self._get_collection_name(department_id)
            
            client.delete_collection(name=collection_name)
            
            logger.info(f"Deleted collection {collection_name}")
            return True
            
        except Exception as e:
            logger.warning(f"Failed to delete collection (may not exist): {e}")
            return False
    
    async def get_collection_stats(self, department_id: UUID) -> dict[str, Any]:
        """
        Get statistics for a department's collection.
        
        Args:
            department_id: Department UUID
        
        Returns:
            Dict with collection stats
        """
        try:
            collection = self._get_or_create_collection(department_id)
            
            return {
                "name": collection.name,
                "count": collection.count(),
                "metadata": collection.metadata,
            }
            
        except Exception as e:
            logger.error(f"Failed to get collection stats: {e}")
            return {"error": str(e)}
    
    async def health_check(self) -> bool:
        """Check if ChromaDB is accessible."""
        try:
            client = self._get_client()
            client.heartbeat()
            return True
        except Exception as e:
            logger.error(f"ChromaDB health check failed: {e}")
            return False


# Singleton instance
_vector_service: VectorService | None = None


def get_vector_service() -> VectorService:
    """Get or create the vector service singleton."""
    global _vector_service
    if _vector_service is None:
        _vector_service = VectorService()
    return _vector_service
