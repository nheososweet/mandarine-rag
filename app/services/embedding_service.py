"""
Embedding service using Google Gemini API.
Generates vector embeddings for text chunks.
"""

import logging
from typing import Any

from tenacity import (
    retry,
    stop_after_attempt,
    wait_exponential,
    retry_if_exception_type,
)

from app.core.config import get_settings
from app.core.exceptions import EmbeddingException

logger = logging.getLogger(__name__)
settings = get_settings()


class EmbeddingService:
    """
    Service for generating text embeddings using Gemini API.
    Implements retry logic and batch processing.
    """
    
    def __init__(self):
        self._client = None
        self._model = None
    
    def _get_client(self):
        """Lazy initialization of Gemini client."""
        if self._client is None:
            try:
                import google.generativeai as genai
                
                if not settings.GEMINI_API_KEY:
                    raise EmbeddingException("GEMINI_API_KEY not configured")
                
                genai.configure(api_key=settings.GEMINI_API_KEY)
                self._client = genai
                self._model = settings.EMBEDDING_MODEL
                logger.info(f"Initialized Gemini embedding service with model: {self._model}")
            except ImportError:
                raise EmbeddingException("google-generativeai package not installed")
            except Exception as e:
                raise EmbeddingException(f"Failed to initialize Gemini client: {e}")
        
        return self._client
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((Exception,)),
        before_sleep=lambda retry_state: logger.warning(
            f"Embedding retry attempt {retry_state.attempt_number}"
        ),
    )
    async def embed_text(self, text: str) -> list[float]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text to embed
        
        Returns:
            List of floats representing the embedding vector
        """
        if not text.strip():
            raise EmbeddingException("Cannot embed empty text")
        
        try:
            client = self._get_client()
            
            # Truncate text if too long (Gemini has token limits)
            max_chars = 10000  # Approximate limit
            if len(text) > max_chars:
                text = text[:max_chars]
                logger.warning(f"Text truncated to {max_chars} characters for embedding")
            
            result = client.embed_content(
                model=f"models/{self._model}",
                content=text,
                task_type="retrieval_document",
            )
            
            embedding = result['embedding']
            logger.debug(f"Generated embedding with {len(embedding)} dimensions")
            return embedding
            
        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            raise EmbeddingException(f"Failed to generate embedding: {e}")
    
    async def embed_query(self, query: str) -> list[float]:
        """
        Generate embedding for a search query.
        Uses different task_type for better retrieval.
        
        Args:
            query: Query text to embed
        
        Returns:
            List of floats representing the embedding vector
        """
        if not query.strip():
            raise EmbeddingException("Cannot embed empty query")
        
        try:
            client = self._get_client()
            
            result = client.embed_content(
                model=f"models/{self._model}",
                content=query,
                task_type="retrieval_query",
            )
            
            return result['embedding']
            
        except Exception as e:
            logger.error(f"Query embedding failed: {e}")
            raise EmbeddingException(f"Failed to generate query embedding: {e}")
    
    async def embed_batch(
        self,
        texts: list[str],
        batch_size: int = 100,
    ) -> list[list[float]]:
        """
        Generate embeddings for multiple texts.
        
        Args:
            texts: List of texts to embed
            batch_size: Number of texts to process in each batch
        
        Returns:
            List of embedding vectors
        """
        if not texts:
            return []
        
        embeddings = []
        
        for i in range(0, len(texts), batch_size):
            batch = texts[i:i + batch_size]
            logger.info(f"Processing embedding batch {i // batch_size + 1}, size: {len(batch)}")
            
            try:
                client = self._get_client()
                
                # Process batch
                batch_embeddings = []
                for text in batch:
                    if not text.strip():
                        # Return zero vector for empty text
                        batch_embeddings.append([0.0] * settings.EMBEDDING_DIMENSION)
                        continue
                    
                    # Truncate if needed
                    if len(text) > 10000:
                        text = text[:10000]
                    
                    result = client.embed_content(
                        model=f"models/{self._model}",
                        content=text,
                        task_type="retrieval_document",
                    )
                    batch_embeddings.append(result['embedding'])
                
                embeddings.extend(batch_embeddings)
                
            except Exception as e:
                logger.error(f"Batch embedding failed at index {i}: {e}")
                raise EmbeddingException(f"Batch embedding failed: {e}")
        
        logger.info(f"Generated {len(embeddings)} embeddings")
        return embeddings
    
    @property
    def dimension(self) -> int:
        """Get the embedding dimension."""
        return settings.EMBEDDING_DIMENSION


# Singleton instance
_embedding_service: EmbeddingService | None = None


def get_embedding_service() -> EmbeddingService:
    """Get or create the embedding service singleton."""
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService()
    return _embedding_service
