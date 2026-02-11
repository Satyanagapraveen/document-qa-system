"""
Document Question-Answering System - FastAPI Backend
"""
import os
import uuid
from typing import List
from contextlib import asynccontextmanager
from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.models import (
    HealthResponse, DocumentUploadResponse, DocumentStatusResponse,
    DocumentChunksResponse, ChunkModel, AskRequest, AskResponse,
    SourceChunk, TokenUsage, SessionHistoryResponse, HistoryEntry
)
from app.storage import storage
from app.document_parser import parse_document, chunk_text
from app.gemini_service import get_gemini_service, GeminiService
from app.pdf_export import pdf_exporter


# Supported file extensions
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".docx"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    print("Starting Document Q&A API...")
    yield
    # Shutdown
    print("Shutting down Document Q&A API...")


app = FastAPI(
    title="Document Question-Answering API",
    description="A document Q&A system using batched requests to Google Gemini API",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def process_document_task(document_id: str, file_content: bytes, filename: str):
    """
    Background task to process uploaded document.
    
    Args:
        document_id: The document identifier
        file_content: Raw file content
        filename: Original filename
    """
    try:
        # Parse document
        text = parse_document(file_content, filename)
        
        # Chunk the text
        chunks = chunk_text(text, settings.chunk_size, settings.chunk_overlap)
        
        # Create chunk objects
        chunk_objects = [
            {"chunk_id": i, "text": chunk}
            for i, chunk in enumerate(chunks)
        ]
        
        # Update document in storage
        storage.update_document(
            document_id,
            status="completed",
            text=text,
            chunks=chunk_objects
        )
        print(f"Document {document_id} processed successfully with {len(chunks)} chunks")
        
    except Exception as e:
        storage.update_document(
            document_id,
            status="failed",
            error_message=str(e)
        )
        print(f"Document {document_id} processing failed: {str(e)}")


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(status="ok")


@app.post("/upload", response_model=DocumentUploadResponse, status_code=202)
async def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """
    Upload a document for processing.
    
    Accepts .pdf, .txt, and .docx files.
    """
    # Validate file extension
    filename = file.filename or "unknown"
    file_ext = os.path.splitext(filename)[1].lower()
    
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format. Allowed formats: {', '.join(ALLOWED_EXTENSIONS)}"
        )
    
    # Read file content
    file_content = await file.read()
    
    # Generate document ID
    document_id = str(uuid.uuid4())
    
    # Create document entry
    storage.create_document(document_id, filename)
    
    # Process document in background
    background_tasks.add_task(process_document_task, document_id, file_content, filename)
    
    return DocumentUploadResponse(
        document_id=document_id,
        filename=filename,
        message="Document accepted for processing."
    )


@app.get("/documents/{document_id}/status", response_model=DocumentStatusResponse)
async def get_document_status(document_id: str):
    """Get the processing status of a document."""
    doc = storage.get_document(document_id)
    
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    return DocumentStatusResponse(
        document_id=document_id,
        status=doc.status
    )


@app.get("/documents/{document_id}/chunks", response_model=DocumentChunksResponse)
async def get_document_chunks(document_id: str):
    """Get all text chunks for a processed document."""
    doc = storage.get_document(document_id)
    
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    
    if doc.status != "completed":
        raise HTTPException(
            status_code=400,
            detail=f"Document is not ready. Current status: {doc.status}"
        )
    
    chunks = [ChunkModel(chunk_id=c["chunk_id"], text=c["text"]) for c in doc.chunks]
    
    return DocumentChunksResponse(
        document_id=document_id,
        chunks=chunks
    )


@app.post("/ask", response_model=AskResponse)
async def ask_question(request: AskRequest):
    """
    Ask a question about uploaded documents.
    
    Uses batched requests to the Gemini API for efficiency.
    """
    # Validate documents exist and are processed
    documents_data = []
    for doc_id in request.document_ids:
        doc = storage.get_document(doc_id)
        if not doc:
            raise HTTPException(status_code=404, detail=f"Document {doc_id} not found")
        if doc.status != "completed":
            raise HTTPException(
                status_code=400,
                detail=f"Document {doc_id} is not ready. Current status: {doc.status}"
            )
        documents_data.append({
            "document_id": doc_id,
            "chunks": doc.chunks
        })
    
    # Get or create session
    session = storage.get_or_create_session(request.session_id)
    
    # Get Gemini service
    try:
        gemini = get_gemini_service()
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e))
    
    # Find relevant chunks
    relevant_chunks = gemini.find_relevant_chunks(
        request.question, 
        documents_data,
        max_chunks=5
    )
    
    # Ask Gemini
    answer, token_usage, batch_size = await gemini.ask_question(
        request.question,
        relevant_chunks,
        session.history
    )
    
    # Update session history
    storage.add_to_history(request.session_id, "user", request.question)
    storage.add_to_history(request.session_id, "assistant", answer)
    
    # Update token usage
    storage.update_session_tokens(
        request.session_id,
        token_usage["prompt_tokens"],
        token_usage["candidates_tokens"],
        token_usage["total_tokens"]
    )
    
    # Build response
    source_chunks = [
        SourceChunk(
            document_id=chunk["document_id"],
            chunk_id=chunk["chunk_id"],
            text=chunk["text"]
        )
        for chunk in relevant_chunks
    ]
    
    return AskResponse(
        answer=answer,
        session_id=request.session_id,
        source_chunks=source_chunks,
        batch_size=batch_size,
        tokens_used=TokenUsage(**token_usage)
    )


@app.get("/session/{session_id}", response_model=SessionHistoryResponse)
async def get_session_history(session_id: str):
    """Get the conversation history for a session."""
    session = storage.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    history = [
        HistoryEntry(role=entry["role"], content=entry["content"])
        for entry in session.history
    ]
    
    return SessionHistoryResponse(
        session_id=session_id,
        history=history
    )


@app.get("/session/{session_id}/export")
async def export_session_pdf(session_id: str):
    """Export a conversation session to PDF."""
    session = storage.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if not session.history:
        raise HTTPException(status_code=400, detail="Session has no conversation history")
    
    # Generate PDF
    pdf_content = pdf_exporter.export_conversation(
        session_id,
        session.history,
        session.total_tokens
    )
    
    return Response(
        content=pdf_content,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="session_{session_id}.pdf"'
        }
    )


@app.get("/session/{session_id}/tokens")
async def get_session_tokens(session_id: str):
    """Get token usage summary for a session."""
    session = storage.get_session(session_id)
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return {
        "session_id": session_id,
        "tokens_used": session.total_tokens
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=settings.api_port)
