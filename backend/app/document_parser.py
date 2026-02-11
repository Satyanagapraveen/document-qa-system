"""
Document parsing utilities for PDF, DOCX, and TXT files.
"""
import io
from typing import List
from PyPDF2 import PdfReader
from docx import Document


def parse_pdf(file_content: bytes) -> str:
    """Extract text from a PDF file."""
    text_content = []
    try:
        reader = PdfReader(io.BytesIO(file_content))
        for page in reader.pages:
            page_text = page.extract_text()
            if page_text:
                text_content.append(page_text)
    except Exception as e:
        raise ValueError(f"Error parsing PDF: {str(e)}")
    
    return "\n".join(text_content)


def parse_docx(file_content: bytes) -> str:
    """Extract text from a DOCX file."""
    text_content = []
    try:
        doc = Document(io.BytesIO(file_content))
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_content.append(paragraph.text)
        
        # Also extract text from tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        text_content.append(cell.text)
    except Exception as e:
        raise ValueError(f"Error parsing DOCX: {str(e)}")
    
    return "\n".join(text_content)


def parse_txt(file_content: bytes) -> str:
    """Extract text from a TXT file."""
    try:
        return file_content.decode("utf-8")
    except UnicodeDecodeError:
        try:
            return file_content.decode("latin-1")
        except Exception as e:
            raise ValueError(f"Error parsing TXT: {str(e)}")


def parse_document(file_content: bytes, filename: str) -> str:
    """Parse a document based on its file extension."""
    filename_lower = filename.lower()
    
    if filename_lower.endswith(".pdf"):
        return parse_pdf(file_content)
    elif filename_lower.endswith(".docx"):
        return parse_docx(file_content)
    elif filename_lower.endswith(".txt"):
        return parse_txt(file_content)
    else:
        raise ValueError(f"Unsupported file format: {filename}")


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 100) -> List[str]:
    """
    Split text into chunks with overlap.
    
    Args:
        text: The text to split
        chunk_size: Maximum characters per chunk
        overlap: Number of characters to overlap between chunks
    
    Returns:
        List of text chunks
    """
    if not text or not text.strip():
        return []
    
    chunks = []
    start = 0
    text_length = len(text)
    
    while start < text_length:
        # Calculate end position
        end = start + chunk_size
        
        # If this isn't the last chunk, try to break at a sentence or word boundary
        if end < text_length:
            # Look for sentence boundary (., !, ?)
            last_sentence = max(
                text.rfind(". ", start, end),
                text.rfind("! ", start, end),
                text.rfind("? ", start, end),
                text.rfind("\n", start, end)
            )
            
            if last_sentence > start + chunk_size // 2:
                end = last_sentence + 1
            else:
                # Look for word boundary
                last_space = text.rfind(" ", start, end)
                if last_space > start + chunk_size // 2:
                    end = last_space
        
        # Extract chunk and clean it
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        
        # Move start position with overlap
        start = end - overlap if end < text_length else text_length
    
    return chunks
