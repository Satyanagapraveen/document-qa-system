"""
Document Question-Answering System - Backend Configuration
"""
import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    gemini_api_key: str = os.getenv("GEMINI_API_KEY", "")
    api_port: int = int(os.getenv("API_PORT", "8000"))
    
    # Chunking configuration
    chunk_size: int = 800  # Characters per chunk
    chunk_overlap: int = 100  # Overlap between chunks
    
    # Gemini model configuration
    gemini_model: str = "gemini-1.5-flash"
    
    class Config:
        env_file = ".env"
        extra = "allow"


settings = Settings()
