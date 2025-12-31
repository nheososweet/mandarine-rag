"""
File parser utility for extracting text from various document formats.
Supports PDF, DOCX, TXT, and Markdown files.
"""

import io
import logging
from pathlib import Path

from app.core.exceptions import FileParsingException, UnsupportedFileTypeException

logger = logging.getLogger(__name__)

# Supported MIME types and their handlers
SUPPORTED_MIME_TYPES = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "text/plain": "text",
    "text/markdown": "text",
    "text/x-markdown": "text",
}


def extract_text_from_pdf(content: bytes) -> str:
    """Extract text from PDF file."""
    try:
        from pypdf import PdfReader
        
        reader = PdfReader(io.BytesIO(content))
        text_parts = []
        
        for page_num, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text()
            if page_text:
                # Add page marker for citation
                text_parts.append(f"[PAGE {page_num}]\n{page_text}")
        
        return "\n\n".join(text_parts)
    except Exception as e:
        logger.error(f"PDF extraction error: {e}")
        raise FileParsingException("unknown", f"PDF parsing failed: {str(e)}")


def extract_text_from_docx(content: bytes) -> str:
    """Extract text from DOCX file."""
    try:
        from docx import Document
        
        doc = Document(io.BytesIO(content))
        text_parts = []
        
        for para in doc.paragraphs:
            if para.text.strip():
                text_parts.append(para.text)
        
        # Also extract text from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                if row_text:
                    text_parts.append(row_text)
        
        return "\n\n".join(text_parts)
    except Exception as e:
        logger.error(f"DOCX extraction error: {e}")
        raise FileParsingException("unknown", f"DOCX parsing failed: {str(e)}")


def extract_text_from_text(content: bytes) -> str:
    """Extract text from plain text or markdown file."""
    try:
        # Try UTF-8 first, then fall back to other encodings
        for encoding in ["utf-8", "utf-16", "latin-1", "cp1252"]:
            try:
                return content.decode(encoding)
            except UnicodeDecodeError:
                continue
        
        # Last resort: decode with errors ignored
        return content.decode("utf-8", errors="ignore")
    except Exception as e:
        logger.error(f"Text extraction error: {e}")
        raise FileParsingException("unknown", f"Text parsing failed: {str(e)}")


def extract_text(
    content: bytes,
    mime_type: str,
    file_name: str,
) -> str:
    """
    Extract text from file content based on MIME type.
    
    Args:
        content: Raw file bytes
        mime_type: MIME type of the file
        file_name: Original file name (for error messages)
    
    Returns:
        Extracted text content
    
    Raises:
        UnsupportedFileTypeException: If file type is not supported
        FileParsingException: If parsing fails
    """
    # Check if MIME type is supported
    if mime_type not in SUPPORTED_MIME_TYPES:
        raise UnsupportedFileTypeException(mime_type, file_name)
    
    handler_type = SUPPORTED_MIME_TYPES[mime_type]
    
    try:
        if handler_type == "pdf":
            text = extract_text_from_pdf(content)
        elif handler_type == "docx":
            text = extract_text_from_docx(content)
        elif handler_type == "text":
            text = extract_text_from_text(content)
        else:
            raise UnsupportedFileTypeException(mime_type, file_name)
        
        # Clean up extracted text
        text = clean_text(text)
        
        if not text.strip():
            raise FileParsingException(file_name, "No text content extracted")
        
        logger.info(f"Extracted {len(text)} characters from {file_name}")
        return text
        
    except (UnsupportedFileTypeException, FileParsingException):
        raise
    except Exception as e:
        logger.error(f"Unexpected error parsing {file_name}: {e}")
        raise FileParsingException(file_name, str(e))


def clean_text(text: str) -> str:
    """
    Clean extracted text by removing excess whitespace and normalizing.
    """
    import re
    
    # Replace multiple newlines with double newline
    text = re.sub(r'\n{3,}', '\n\n', text)
    
    # Replace multiple spaces with single space
    text = re.sub(r' {2,}', ' ', text)
    
    # Remove leading/trailing whitespace from each line
    lines = [line.strip() for line in text.split('\n')]
    text = '\n'.join(lines)
    
    return text.strip()


def detect_mime_type(file_name: str, content: bytes | None = None) -> str:
    """
    Detect MIME type from file name or content.
    
    Args:
        file_name: Name of the file
        content: Optional file content for magic number detection
    
    Returns:
        Detected MIME type
    """
    # Try magic number detection first if content provided
    if content:
        try:
            import magic
            mime = magic.from_buffer(content, mime=True)
            if mime:
                return mime
        except Exception:
            pass
    
    # Fall back to extension-based detection
    suffix = Path(file_name).suffix.lower()
    extension_map = {
        ".pdf": "application/pdf",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".txt": "text/plain",
        ".md": "text/markdown",
        ".markdown": "text/markdown",
    }
    
    return extension_map.get(suffix, "application/octet-stream")


def get_supported_extensions() -> list[str]:
    """Get list of supported file extensions."""
    return [".pdf", ".docx", ".txt", ".md", ".markdown"]


def is_supported_mime_type(mime_type: str) -> bool:
    """Check if MIME type is supported."""
    return mime_type in SUPPORTED_MIME_TYPES
