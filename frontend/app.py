"""
Document Question-Answering System - Streamlit Frontend
"""
import os
import uuid
import time
import requests
import streamlit as st
from typing import Optional

# Configuration
API_URL = os.getenv("API_URL", "http://localhost:8000")

# Page configuration
st.set_page_config(
    page_title="Document Q&A System",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 1rem;
    }
    .sub-header {
        font-size: 1.2rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .source-chunk {
        background-color: #f0f2f6;
        padding: 10px;
        border-radius: 5px;
        margin: 5px 0;
        font-size: 0.9rem;
        color: #1f1f1f !important;
    }
    .token-info {
        background-color: #e8f4ea;
        padding: 10px;
        border-radius: 5px;
        font-size: 0.9rem;
        color: #1f1f1f !important;
    }
</style>
""", unsafe_allow_html=True)


def init_session_state():
    """Initialize session state variables."""
    if "session_id" not in st.session_state:
        st.session_state.session_id = str(uuid.uuid4())
    if "documents" not in st.session_state:
        st.session_state.documents = {}
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "total_tokens" not in st.session_state:
        st.session_state.total_tokens = {
            "prompt_tokens": 0,
            "candidates_tokens": 0,
            "total_tokens": 0
        }
    if "pdf_data" not in st.session_state:
        st.session_state.pdf_data = None


def check_api_health() -> bool:
    """Check if the API is healthy."""
    try:
        response = requests.get(f"{API_URL}/health", timeout=5)
        return response.status_code == 200
    except Exception:
        return False


def upload_document(file) -> Optional[dict]:
    """Upload a document to the API."""
    try:
        files = {"file": (file.name, file.getvalue(), file.type)}
        response = requests.post(f"{API_URL}/upload", files=files, timeout=30)
        
        if response.status_code == 202:
            return response.json()
        else:
            st.error(f"Upload failed: {response.json().get('detail', 'Unknown error')}")
            return None
    except Exception as e:
        st.error(f"Upload error: {str(e)}")
        return None


def check_document_status(document_id: str) -> str:
    """Check the processing status of a document."""
    try:
        response = requests.get(f"{API_URL}/documents/{document_id}/status", timeout=10)
        if response.status_code == 200:
            return response.json().get("status", "unknown")
        return "error"
    except Exception:
        return "error"


def ask_question(session_id: str, document_ids: list, question: str) -> Optional[dict]:
    """Send a question to the API."""
    try:
        payload = {
            "session_id": session_id,
            "document_ids": document_ids,
            "question": question
        }
        response = requests.post(f"{API_URL}/ask", json=payload, timeout=120)
        
        if response.status_code == 200:
            return response.json()
        else:
            st.error(f"Question failed: {response.json().get('detail', 'Unknown error')}")
            return None
    except requests.exceptions.Timeout:
        st.error("Request timed out. The API is taking too long to respond.")
        return None
    except Exception as e:
        st.error(f"Question error: {str(e)}")
        return None


def fetch_pdf_export(session_id: str) -> Optional[bytes]:
    """Fetch the PDF export from the API."""
    try:
        response = requests.get(f"{API_URL}/session/{session_id}/export", timeout=30)
        if response.status_code == 200:
            return response.content
        return None
    except Exception:
        return None


def render_sidebar():
    """Render the sidebar with document management."""
    st.sidebar.markdown("## 📁 Document Management")
    
    # File uploader
    uploaded_file = st.sidebar.file_uploader(
        "Upload a document",
        type=["pdf", "txt", "docx"],
        help="Supported formats: PDF, TXT, DOCX"
    )
    
    if uploaded_file is not None:
        # Check if already uploaded
        if uploaded_file.name not in [d.get("filename") for d in st.session_state.documents.values()]:
            with st.sidebar.status("Uploading document...", expanded=True) as status:
                result = upload_document(uploaded_file)
                
                if result:
                    doc_id = result["document_id"]
                    st.session_state.documents[doc_id] = {
                        "filename": result["filename"],
                        "status": "processing"
                    }
                    
                    # Poll for processing status
                    status.update(label="Processing document...")
                    max_attempts = 30
                    for _ in range(max_attempts):
                        doc_status = check_document_status(doc_id)
                        if doc_status == "completed":
                            st.session_state.documents[doc_id]["status"] = "completed"
                            status.update(label="Document ready!", state="complete")
                            break
                        elif doc_status == "failed":
                            st.session_state.documents[doc_id]["status"] = "failed"
                            status.update(label="Processing failed!", state="error")
                            break
                        time.sleep(0.5)
                    else:
                        st.session_state.documents[doc_id]["status"] = "timeout"
                        status.update(label="Processing timeout", state="error")
    
    # Display uploaded documents
    st.sidebar.markdown("---")
    st.sidebar.markdown("### Uploaded Documents")
    
    if not st.session_state.documents:
        st.sidebar.info("No documents uploaded yet")
    else:
        for doc_id, doc_info in st.session_state.documents.items():
            status_icon = "✅" if doc_info["status"] == "completed" else "⏳" if doc_info["status"] == "processing" else "❌"
            st.sidebar.text(f"{status_icon} {doc_info['filename']}")
    
    # Session info
    st.sidebar.markdown("---")
    st.sidebar.markdown("### 📊 Session Info")
    st.sidebar.text(f"Session: {st.session_state.session_id[:8]}...")
    
    # Token usage
    st.sidebar.markdown("### 🔢 Token Usage")
    tokens = st.session_state.total_tokens
    st.sidebar.markdown(f"- **Prompt**: {tokens['prompt_tokens']:,}")
    st.sidebar.markdown(f"- **Response**: {tokens['candidates_tokens']:,}")
    st.sidebar.markdown(f"- **Total**: {tokens['total_tokens']:,}")
    
    # Action buttons section
    st.sidebar.markdown("---")
    
    # Export PDF section - single download button
    if st.session_state.messages:
        # Fetch PDF and show download button directly
        pdf_content = fetch_pdf_export(st.session_state.session_id)
        if pdf_content:
            st.sidebar.download_button(
                label="📄 Export to PDF",
                data=pdf_content,
                file_name=f"conversation_{st.session_state.session_id[:8]}.pdf",
                mime="application/pdf",
                use_container_width=True,
                key="download_pdf"
            )
        else:
            st.sidebar.warning("PDF export unavailable")
    else:
        st.sidebar.info("💬 Start a conversation to enable PDF export")
    
    # Clear session button
    if st.sidebar.button("🗑️ Clear Session", use_container_width=True, key="clear_session"):
        st.session_state.session_id = str(uuid.uuid4())
        st.session_state.documents = {}
        st.session_state.messages = []
        st.session_state.total_tokens = {
            "prompt_tokens": 0,
            "candidates_tokens": 0,
            "total_tokens": 0
        }
        st.session_state.pdf_data = None
        st.rerun()


def render_chat():
    """Render the chat interface."""
    st.markdown('<div class="main-header">📄 Document Q&A System</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">Ask questions about your uploaded documents powered by Google Gemini</div>', unsafe_allow_html=True)
    
    # Check API health
    if not check_api_health():
        st.error("⚠️ Cannot connect to the API. Please ensure the backend service is running.")
        return
    
    # Display chat messages
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            
            # Show source chunks for assistant messages
            if message["role"] == "assistant" and "sources" in message and message["sources"]:
                with st.expander("📚 Source Chunks"):
                    for source in message["sources"]:
                        st.info(f"**Document:** {source['document_id'][:8]}... | **Chunk:** {source['chunk_id']}\n\n{source['text'][:300]}...")
                
                # Show token info if available
                if "tokens" in message:
                    st.markdown(f"""
                    <div class="token-info">
                        🔢 Tokens used: {message['tokens']} | 📦 Batch size: {message.get('batch_size', 'N/A')}
                    </div>
                    """, unsafe_allow_html=True)
    
    # Chat input
    if prompt := st.chat_input("Ask a question about your documents..."):
        # Check if documents are uploaded
        completed_docs = [
            doc_id for doc_id, doc in st.session_state.documents.items()
            if doc["status"] == "completed"
        ]
        
        if not completed_docs:
            st.warning("⚠️ Please upload at least one document before asking questions.")
            return
        
        # Add user message
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        # Clear cached PDF when new message is added
        st.session_state.pdf_data = None
        
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Get response
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                response = ask_question(
                    st.session_state.session_id,
                    completed_docs,
                    prompt
                )
                
                if response:
                    answer = response.get("answer", "I couldn't generate a response.")
                    sources = response.get("source_chunks", [])
                    tokens_used = response.get("tokens_used", {})
                    batch_size = response.get("batch_size", 0)
                    total_tokens = tokens_used.get('total_tokens', 0)
                    
                    st.markdown(answer)
                    
                    # Show source chunks
                    if sources:
                        with st.expander("📚 Source Chunks"):
                            for source in sources:
                                st.info(f"**Document:** {source['document_id'][:8]}... | **Chunk:** {source['chunk_id']}\n\n{source['text'][:300]}...")
                    
                    # Show token info
                    st.markdown(f"""
                    <div class="token-info">
                        🔢 Tokens used: {total_tokens} | 📦 Batch size: {batch_size}
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # Update session state
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": answer,
                        "sources": sources,
                        "tokens": total_tokens,
                        "batch_size": batch_size
                    })
                    
                    # Update token count
                    st.session_state.total_tokens["prompt_tokens"] += tokens_used.get("prompt_tokens", 0)
                    st.session_state.total_tokens["candidates_tokens"] += tokens_used.get("candidates_tokens", 0)
                    st.session_state.total_tokens["total_tokens"] += total_tokens
                else:
                    error_msg = "Failed to get response from the API"
                    st.error(error_msg)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": error_msg,
                        "sources": []
                    })


def main():
    """Main application entry point."""
    init_session_state()
    render_sidebar()
    render_chat()


if __name__ == "__main__":
    main()
