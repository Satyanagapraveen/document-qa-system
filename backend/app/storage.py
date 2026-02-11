"""
In-memory storage for documents and sessions.
"""
from typing import Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
import threading


@dataclass
class DocumentData:
    """Data class for storing document information."""
    document_id: str
    filename: str
    status: str  # 'processing', 'completed', 'failed'
    text: str = ""
    chunks: List[Dict] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    error_message: Optional[str] = None


@dataclass
class SessionData:
    """Data class for storing session information."""
    session_id: str
    history: List[Dict] = field(default_factory=list)
    total_tokens: Dict = field(default_factory=lambda: {
        "prompt_tokens": 0,
        "candidates_tokens": 0,
        "total_tokens": 0
    })
    created_at: datetime = field(default_factory=datetime.now)


class Storage:
    """Thread-safe in-memory storage for documents and sessions."""
    
    def __init__(self):
        self._documents: Dict[str, DocumentData] = {}
        self._sessions: Dict[str, SessionData] = {}
        self._lock = threading.Lock()
    
    # Document operations
    def create_document(self, document_id: str, filename: str) -> DocumentData:
        """Create a new document entry."""
        with self._lock:
            doc = DocumentData(
                document_id=document_id,
                filename=filename,
                status="processing"
            )
            self._documents[document_id] = doc
            return doc
    
    def get_document(self, document_id: str) -> Optional[DocumentData]:
        """Get a document by ID."""
        with self._lock:
            return self._documents.get(document_id)
    
    def update_document(self, document_id: str, **kwargs) -> Optional[DocumentData]:
        """Update a document's fields."""
        with self._lock:
            doc = self._documents.get(document_id)
            if doc:
                for key, value in kwargs.items():
                    if hasattr(doc, key):
                        setattr(doc, key, value)
            return doc
    
    def get_all_documents(self) -> List[DocumentData]:
        """Get all documents."""
        with self._lock:
            return list(self._documents.values())
    
    # Session operations
    def create_session(self, session_id: str) -> SessionData:
        """Create a new session."""
        with self._lock:
            session = SessionData(session_id=session_id)
            self._sessions[session_id] = session
            return session
    
    def get_session(self, session_id: str) -> Optional[SessionData]:
        """Get a session by ID."""
        with self._lock:
            return self._sessions.get(session_id)
    
    def get_or_create_session(self, session_id: str) -> SessionData:
        """Get existing session or create a new one."""
        with self._lock:
            if session_id not in self._sessions:
                self._sessions[session_id] = SessionData(session_id=session_id)
            return self._sessions[session_id]
    
    def add_to_history(self, session_id: str, role: str, content: str):
        """Add an entry to session history."""
        with self._lock:
            session = self._sessions.get(session_id)
            if session:
                session.history.append({"role": role, "content": content})
    
    def update_session_tokens(self, session_id: str, prompt_tokens: int, 
                              candidates_tokens: int, total_tokens: int):
        """Update token usage for a session."""
        with self._lock:
            session = self._sessions.get(session_id)
            if session:
                session.total_tokens["prompt_tokens"] += prompt_tokens
                session.total_tokens["candidates_tokens"] += candidates_tokens
                session.total_tokens["total_tokens"] += total_tokens


# Global storage instance
storage = Storage()
