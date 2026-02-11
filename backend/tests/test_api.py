"""
Unit tests for Document Q&A Backend API
"""
import pytest
from fastapi.testclient import TestClient
from io import BytesIO

# Import the FastAPI app
from app.main import app

client = TestClient(app)


class TestHealthEndpoint:
    """Tests for the health check endpoint."""
    
    def test_health_check_returns_ok(self):
        """Test that health endpoint returns status ok."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestDocumentUpload:
    """Tests for document upload functionality."""
    
    def test_upload_txt_file(self):
        """Test uploading a TXT file."""
        content = b"This is a test document with some content."
        files = {"file": ("test.txt", BytesIO(content), "text/plain")}
        response = client.post("/upload", files=files)
        
        assert response.status_code == 202
        data = response.json()
        assert "document_id" in data
        assert data["filename"] == "test.txt"
        assert data["message"] == "Document accepted for processing."
    
    def test_upload_unsupported_format(self):
        """Test that uploading unsupported formats returns 400."""
        content = b"image data"
        files = {"file": ("image.jpg", BytesIO(content), "image/jpeg")}
        response = client.post("/upload", files=files)
        
        assert response.status_code == 400


class TestDocumentStatus:
    """Tests for document status endpoint."""
    
    def test_get_status_of_uploaded_document(self):
        """Test getting status of an uploaded document."""
        # First upload a document
        content = b"Test document content."
        files = {"file": ("test.txt", BytesIO(content), "text/plain")}
        upload_response = client.post("/upload", files=files)
        document_id = upload_response.json()["document_id"]
        
        # Check status
        response = client.get(f"/documents/{document_id}/status")
        assert response.status_code == 200
        data = response.json()
        assert data["document_id"] == document_id
        assert data["status"] in ["processing", "completed"]
    
    def test_get_status_of_nonexistent_document(self):
        """Test getting status of a non-existent document returns 404."""
        response = client.get("/documents/nonexistent-id/status")
        assert response.status_code == 404


class TestDocumentChunks:
    """Tests for document chunks retrieval."""
    
    def test_get_chunks_of_nonexistent_document(self):
        """Test getting chunks of a non-existent document returns 404."""
        response = client.get("/documents/nonexistent-id/chunks")
        assert response.status_code == 404


class TestAskEndpoint:
    """Tests for the Q&A endpoint."""
    
    def test_ask_with_no_documents(self):
        """Test asking without valid documents returns error."""
        payload = {
            "session_id": "test-session",
            "document_ids": ["nonexistent-doc"],
            "question": "What is this about?"
        }
        response = client.post("/ask", json=payload)
        assert response.status_code == 404


class TestSessionEndpoint:
    """Tests for session history endpoint."""
    
    def test_get_nonexistent_session(self):
        """Test getting a non-existent session returns 404."""
        response = client.get("/session/nonexistent-session")
        assert response.status_code == 404


class TestSessionExport:
    """Tests for session PDF export."""
    
    def test_export_nonexistent_session(self):
        """Test exporting a non-existent session returns 404."""
        response = client.get("/session/nonexistent-session/export")
        assert response.status_code == 404


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
