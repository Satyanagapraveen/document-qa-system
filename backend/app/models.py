"""
Pydantic models for API request and response schemas.
"""
from typing import List, Optional
from pydantic import BaseModel


# Document Upload Models
class DocumentUploadResponse(BaseModel):
    """Response model for document upload."""
    document_id: str
    filename: str
    message: str


class DocumentStatusResponse(BaseModel):
    """Response model for document processing status."""
    document_id: str
    status: str  # 'processing', 'completed', or 'failed'


# Chunk Models
class ChunkModel(BaseModel):
    """Model for a single text chunk."""
    chunk_id: int
    text: str


class DocumentChunksResponse(BaseModel):
    """Response model for document chunks."""
    document_id: str
    chunks: List[ChunkModel]


# Q&A Models
class AskRequest(BaseModel):
    """Request model for asking a question."""
    session_id: str
    document_ids: List[str]
    question: str


class SourceChunk(BaseModel):
    """Model for source attribution."""
    document_id: str
    chunk_id: int
    text: str


class TokenUsage(BaseModel):
    """Model for token usage tracking."""
    prompt_tokens: int
    candidates_tokens: int
    total_tokens: int


class AskResponse(BaseModel):
    """Response model for Q&A endpoint."""
    answer: str
    session_id: str
    source_chunks: List[SourceChunk]
    batch_size: int
    tokens_used: TokenUsage


# Session Models
class HistoryEntry(BaseModel):
    """Model for a single conversation history entry."""
    role: str  # 'user' or 'assistant'
    content: str


class SessionHistoryResponse(BaseModel):
    """Response model for session history."""
    session_id: str
    history: List[HistoryEntry]


# Health Check Model
class HealthResponse(BaseModel):
    """Response model for health check."""
    status: str
