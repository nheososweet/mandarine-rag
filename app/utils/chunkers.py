"""
Text chunking utilities using LangChain text splitters.
Implements various chunking strategies for document processing.
"""

import logging
import re
from dataclasses import dataclass
from typing import Any

from langchain_text_splitters import (
    CharacterTextSplitter,
    RecursiveCharacterTextSplitter,
)

from app.core.config import get_settings
from app.core.exceptions import ChunkingException
from app.models.enums import ChunkedBy, ChunkingStrategy

logger = logging.getLogger(__name__)
settings = get_settings()


@dataclass
class TextChunk:
    """Represents a chunk of text with metadata."""
    
    content: str
    index: int
    token_count: int
    metadata: dict[str, Any]


def estimate_token_count(text: str) -> int:
    """
    Estimate token count for text.
    Simple heuristic: ~4 characters per token for English.
    """
    return len(text) // 4


def chunk_by_fixed_size(
    text: str,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
    base_metadata: dict[str, Any] | None = None,
) -> list[TextChunk]:
    """
    Chunk text into fixed-size pieces with overlap using LangChain CharacterTextSplitter.
    
    Args:
        text: Text to chunk
        chunk_size: Target size in characters (default from settings)
        chunk_overlap: Overlap between chunks (default from settings)
        base_metadata: Metadata to include in all chunks
    
    Returns:
        List of TextChunk objects
    """
    # Convert token-based settings to character-based (approx 4 chars per token)
    chunk_size = chunk_size or settings.DEFAULT_CHUNK_SIZE * 4
    chunk_overlap = chunk_overlap or settings.DEFAULT_CHUNK_OVERLAP * 4
    base_metadata = base_metadata or {}
    
    if not text.strip():
        return []
    
    # Use RecursiveCharacterTextSplitter for better sentence boundary handling
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        length_function=len,
        separators=["\n\n", "\n", ". ", "? ", "! ", " ", ""],
        keep_separator=True,
    )
    
    # Split text into chunks
    split_texts = splitter.split_text(text)
    
    # Convert to TextChunk objects with metadata
    chunks = []
    current_pos = 0
    
    for index, chunk_text in enumerate(split_texts):
        chunk_text = chunk_text.strip()
        if not chunk_text:
            continue
        
        # Find position of this chunk in original text
        start_char = text.find(chunk_text, current_pos)
        if start_char == -1:
            start_char = current_pos
        end_char = start_char + len(chunk_text)
        current_pos = start_char + 1  # Move past to handle overlaps
        
        chunk_metadata = {
            **base_metadata,
            "start_char": start_char,
            "end_char": end_char,
        }
        
        chunks.append(TextChunk(
            content=chunk_text,
            index=index,
            token_count=estimate_token_count(chunk_text),
            metadata=chunk_metadata,
        ))
    
    logger.info(f"Created {len(chunks)} chunks from {len(text)} characters using RecursiveCharacterTextSplitter")
    return chunks


def chunk_by_recursive(
    text: str,
    chunk_size: int | None = None,
    chunk_overlap: int | None = None,
    base_metadata: dict[str, Any] | None = None,
) -> list[TextChunk]:
    """
    Chunk text using RecursiveCharacterTextSplitter.
    Same as fixed_size but explicitly named for future differentiation.
    
    Args:
        text: Text to chunk
        chunk_size: Target size in characters
        chunk_overlap: Overlap between chunks
        base_metadata: Metadata to include in all chunks
    
    Returns:
        List of TextChunk objects
    """
    return chunk_by_fixed_size(text, chunk_size, chunk_overlap, base_metadata)


def chunk_text(
    text: str,
    strategy: ChunkingStrategy,
    base_metadata: dict[str, Any] | None = None,
    **kwargs,
) -> tuple[list[TextChunk], ChunkedBy]:
    """
    Chunk text using the specified strategy.
    
    Args:
        text: Text to chunk
        strategy: Chunking strategy to use
        base_metadata: Metadata to include in all chunks
        **kwargs: Additional arguments for chunking
    
    Returns:
        Tuple of (list of chunks, actual strategy used)
    
    Raises:
        ChunkingException: If chunking fails
    """
    try:
        # Resolve strategy: AUTO falls back to FIXED_SIZE
        if strategy == ChunkingStrategy.AUTO:
            actual_strategy = ChunkedBy.FIXED_SIZE
        elif strategy == ChunkingStrategy.FIXED_SIZE:
            actual_strategy = ChunkedBy.FIXED_SIZE
        elif strategy == ChunkingStrategy.RECURSIVE:
            # Future: implement recursive chunking
            # For now, fall back to fixed size
            logger.warning("Recursive chunking not implemented, using fixed_size")
            actual_strategy = ChunkedBy.FIXED_SIZE
        elif strategy == ChunkingStrategy.DOCUMENT_BASED:
            # Future: implement document-based chunking
            logger.warning("Document-based chunking not implemented, using fixed_size")
            actual_strategy = ChunkedBy.FIXED_SIZE
        else:
            actual_strategy = ChunkedBy.FIXED_SIZE
        
        # Execute chunking based on resolved strategy
        if actual_strategy == ChunkedBy.FIXED_SIZE:
            chunks = chunk_by_fixed_size(text, base_metadata=base_metadata, **kwargs)
        else:
            chunks = chunk_by_fixed_size(text, base_metadata=base_metadata, **kwargs)
        
        if not chunks:
            raise ChunkingException("unknown", "No chunks created from text")
        
        return chunks, actual_strategy
        
    except ChunkingException:
        raise
    except Exception as e:
        logger.error(f"Chunking failed: {e}")
        raise ChunkingException("unknown", str(e))


def extract_page_from_text(text: str) -> dict[int, str]:
    """
    Extract page information from text with [PAGE N] markers.
    Returns dict mapping page number to text content.
    """
    pages = {}
    current_page = 1
    current_content = []
    
    for line in text.split('\n'):
        page_match = re.match(r'\[PAGE (\d+)\]', line)
        if page_match:
            if current_content:
                pages[current_page] = '\n'.join(current_content)
            current_page = int(page_match.group(1))
            current_content = []
        else:
            current_content.append(line)
    
    if current_content:
        pages[current_page] = '\n'.join(current_content)
    
    return pages


def get_page_for_position(text: str, start_char: int) -> int | None:
    """
    Determine which page a character position falls on.
    Requires text with [PAGE N] markers.
    """
    current_page = None
    current_pos = 0
    
    for line in text.split('\n'):
        page_match = re.match(r'\[PAGE (\d+)\]', line)
        if page_match:
            current_page = int(page_match.group(1))
        
        current_pos += len(line) + 1  # +1 for newline
        
        if current_pos > start_char:
            return current_page
    
    return current_page
