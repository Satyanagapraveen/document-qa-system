# Document Question-Answering System

A comprehensive document question-answering system powered by Google Gemini API. This system allows users to upload documents (PDF, DOCX, TXT), ask questions about their content, and receive AI-generated answers with source attribution and token usage tracking.

![Python](https://img.shields.io/badge/Python-3.11-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109-green)
![Streamlit](https://img.shields.io/badge/Streamlit-1.31-red)
![Docker](https://img.shields.io/badge/Docker-Compose-blue)

## 🌟 Features

- **Multi-format Document Support**: Upload and process PDF, DOCX, and TXT files
- **AI-Powered Q&A**: Get accurate answers using Google Gemini Pro model
- **Source Attribution**: Every answer includes references to source text chunks
- **Batched API Calls**: Efficient batching strategy for cost-effective API usage
- **Conversation History**: Maintain context across multiple questions
- **Token Usage Tracking**: Monitor API costs with detailed token usage reports
- **PDF Export**: Export conversation history to PDF format
- **Containerized Deployment**: Easy deployment with Docker Compose

## 🏗️ Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│   Streamlit UI  │────▶│   FastAPI API   │────▶│  Google Gemini  │
│   (Port 8501)   │◀────│   (Port 8000)   │◀────│      API        │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                               │
                               ▼
                        ┌─────────────────┐
                        │  In-Memory      │
                        │  Storage        │
                        └─────────────────┘
```

### Components

- **Frontend (Streamlit)**: User-friendly web interface for document upload and Q&A interaction
- **Backend (FastAPI)**: RESTful API handling document processing, chunking, and Gemini integration
- **Storage**: In-memory storage for documents, sessions, and conversation history

## 📋 Prerequisites

- [Docker](https://docs.docker.com/get-docker/) and [Docker Compose](https://docs.docker.com/compose/install/)
- [Google Cloud Platform Account](https://cloud.google.com/) with Vertex AI API enabled
- Gemini API Key from GCP

## 🚀 Quick Start

### 1. Clone the Repository

```bash
git clone <repository-url>
cd document-question-answering
```

### 2. Set Up Environment Variables

Copy the example environment file and add your API key:

```bash
cp .env.example .env
```

Edit the `.env` file and add your Gemini API key:

```env
GEMINI_API_KEY=your_actual_gemini_api_key_here
API_PORT=8000
UI_PORT=8501
```

### 3. Start the Application

Build and start all services with a single command:

```bash
docker-compose up --build
```

Wait for all services to be healthy (this may take 1-2 minutes on first run).

### 4. Access the Application

- **Frontend UI**: http://localhost:8501
- **API Documentation**: http://localhost:8000/docs
- **API Health Check**: http://localhost:8000/health

## 📖 Usage Guide

### Uploading Documents

1. Open the Streamlit UI at http://localhost:8501
2. Use the sidebar file uploader to select a PDF, DOCX, or TXT file
3. Wait for the document to be processed (indicated by ✅)
4. You can upload multiple documents for cross-document Q&A

### Asking Questions

1. Type your question in the chat input at the bottom of the page
2. The system will retrieve relevant text chunks from your documents
3. View the AI-generated answer with source citations
4. Check the source chunks in the expandable section below each answer

### Exporting Conversations

1. Click "Export to PDF" in the sidebar
2. Download the generated PDF file containing your conversation history

## 🔌 API Endpoints

| Endpoint                 | Method | Description                         |
| ------------------------ | ------ | ----------------------------------- |
| `/health`                | GET    | Health check endpoint               |
| `/upload`                | POST   | Upload a document (PDF, DOCX, TXT)  |
| `/documents/{id}/status` | GET    | Check document processing status    |
| `/documents/{id}/chunks` | GET    | Retrieve text chunks for a document |
| `/ask`                   | POST   | Ask a question about documents      |
| `/session/{id}`          | GET    | Get conversation history            |
| `/session/{id}/export`   | GET    | Export session to PDF               |
| `/session/{id}/tokens`   | GET    | Get token usage summary             |

### API Request/Response Examples

#### Upload Document

```bash
curl -X POST "http://localhost:8000/upload" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@document.pdf"
```

Response:

```json
{
  "document_id": "uuid-here",
  "filename": "document.pdf",
  "message": "Document accepted for processing."
}
```

#### Ask Question

```bash
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "session-uuid",
    "document_ids": ["document-uuid"],
    "question": "What is the main topic of the document?"
  }'
```

Response:

```json
{
  "answer": "Based on the document...",
  "session_id": "session-uuid",
  "source_chunks": [...],
  "batch_size": 3,
  "tokens_used": {
    "prompt_tokens": 500,
    "candidates_tokens": 150,
    "total_tokens": 650
  }
}
```

## 🛠️ Development

### Project Structure

```
document-question-answering/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py          # FastAPI application
│   │   ├── config.py        # Configuration settings
│   │   ├── models.py        # Pydantic models
│   │   ├── storage.py       # In-memory storage
│   │   ├── document_parser.py # Document parsing utilities
│   │   ├── gemini_service.py  # Gemini API integration
│   │   └── pdf_export.py    # PDF export functionality
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── app.py              # Streamlit application
│   ├── Dockerfile
│   └── requirements.txt
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

### Running Locally (Without Docker)

#### Backend

```bash
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

#### Frontend

```bash
cd frontend
pip install -r requirements.txt
streamlit run app.py
```

### Configuration Options

| Variable         | Default         | Description                           |
| ---------------- | --------------- | ------------------------------------- |
| `GEMINI_API_KEY` | -               | Your Google Gemini API key (required) |
| `API_PORT`       | 8000            | Port for the backend API              |
| `UI_PORT`        | 8501            | Port for the Streamlit UI             |
| `API_URL`        | http://api:8000 | Internal API URL for frontend         |

## 📊 Batching Strategy

The system implements an efficient batching strategy for Gemini API calls:

1. **Chunk Retrieval**: Relevant text chunks are identified using keyword matching
2. **Context Batching**: Multiple chunks are combined into a single prompt
3. **Single API Call**: One request to Gemini with all context chunks
4. **Token Tracking**: Detailed tracking of prompt and response tokens

This approach minimizes API calls while maximizing context quality.

## 🔒 Security Considerations

- Never commit your `.env` file with real API keys
- The `.gitignore` file excludes sensitive files by default
- API keys are only loaded from environment variables
- No persistent storage of documents (in-memory only)

## 🧪 Testing

Run the API tests:

```bash
# Health check
curl http://localhost:8000/health

# Upload test document
curl -X POST http://localhost:8000/upload -F "file=@test.txt"
```

## 📝 Troubleshooting

### Common Issues

1. **API Connection Error**
   - Ensure the backend service is running and healthy
   - Check if the API_URL environment variable is correct

2. **Gemini API Error**
   - Verify your GEMINI_API_KEY is correct
   - Check if Vertex AI API is enabled in your GCP project

3. **Document Processing Failed**
   - Ensure the file format is supported (PDF, DOCX, TXT)
   - Check file size (very large files may timeout)

### Viewing Logs

```bash
# View all logs
docker-compose logs

# View specific service logs
docker-compose logs api
docker-compose logs ui

# Follow logs in real-time
docker-compose logs -f
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📄 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

- [Google Gemini API](https://ai.google.dev/)
- [FastAPI](https://fastapi.tiangolo.com/)
- [Streamlit](https://streamlit.io/)
- [Docker](https://www.docker.com/)
