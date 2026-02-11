"""
Gemini API integration service for document Q&A.
"""
import os
from typing import List, Dict, Tuple
import google.generativeai as genai
from app.config import settings


class GeminiService:
    """Service for interacting with Google Gemini API."""
    
    def __init__(self):
        """Initialize the Gemini service."""
        api_key = settings.gemini_api_key or os.getenv("GEMINI_API_KEY", "")
        if not api_key:
            raise ValueError("GEMINI_API_KEY is not set")
        
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(settings.gemini_model)
    
    def _build_prompt(self, question: str, chunks: List[Dict], 
                      history: List[Dict] = None) -> str:
        """
        Build a prompt for the Gemini API with context chunks.
        
        Args:
            question: The user's question
            chunks: List of text chunks with document_id and chunk_id
            history: Optional conversation history
        
        Returns:
            Formatted prompt string
        """
        system_instruction = """You are a helpful document assistant. Answer the user's question based ONLY on the provided text chunks. 
For each part of your answer, cite the source using the format [Doc:X, Chunk:Y] where X is the document ID and Y is the chunk ID.
If the answer cannot be found in the provided text, clearly state that the information is not available in the documents.
Be concise but thorough in your answers."""

        # Build context section
        context_parts = []
        for chunk in chunks:
            context_parts.append(
                f"[Document: {chunk['document_id']}, Chunk: {chunk['chunk_id']}]\n{chunk['text']}"
            )
        
        context_text = "\n\n---\n\n".join(context_parts)
        
        # Build conversation history section
        history_text = ""
        if history:
            history_parts = []
            for entry in history[-6:]:  # Last 3 exchanges
                role = "User" if entry["role"] == "user" else "Assistant"
                history_parts.append(f"{role}: {entry['content']}")
            if history_parts:
                history_text = "\n\nPrevious conversation:\n" + "\n".join(history_parts)
        
        # Combine all parts
        full_prompt = f"""{system_instruction}

CONTEXT CHUNKS:
{context_text}
{history_text}

USER QUESTION: {question}

Please provide a comprehensive answer based on the context above, citing sources for each claim."""

        return full_prompt
    
    def find_relevant_chunks(self, question: str, documents: List[Dict], 
                             max_chunks: int = 5) -> List[Dict]:
        """
        Find relevant chunks using keyword matching.
        
        Args:
            question: The user's question
            documents: List of documents with chunks
            max_chunks: Maximum number of chunks to return
        
        Returns:
            List of relevant chunks sorted by relevance score
        """
        # Extract keywords from question (simple approach)
        stop_words = {'a', 'an', 'the', 'is', 'are', 'was', 'were', 'what', 'who', 
                      'where', 'when', 'why', 'how', 'which', 'this', 'that', 'these',
                      'those', 'do', 'does', 'did', 'have', 'has', 'had', 'be', 'been',
                      'being', 'will', 'would', 'could', 'should', 'can', 'may', 'might',
                      'must', 'shall', 'to', 'of', 'in', 'for', 'on', 'with', 'at', 'by',
                      'from', 'as', 'into', 'about', 'like', 'through', 'after', 'over',
                      'between', 'out', 'against', 'during', 'without', 'before', 'under',
                      'around', 'among', 'and', 'or', 'but', 'not', 'if', 'then', 'else',
                      'so', 'than', 'too', 'very', 'just', 'also', 'now', 'here', 'there',
                      'all', 'each', 'every', 'both', 'few', 'more', 'most', 'other',
                      'some', 'such', 'no', 'nor', 'only', 'own', 'same', 'than', 'its',
                      'it', 'he', 'she', 'they', 'them', 'their', 'my', 'your', 'our',
                      'me', 'him', 'her', 'us', 'i', 'you', 'we'}
        
        question_lower = question.lower()
        words = question_lower.replace("?", "").replace(".", "").replace(",", "").split()
        keywords = [w for w in words if w not in stop_words and len(w) > 2]
        
        # Score each chunk
        scored_chunks = []
        for doc in documents:
            doc_id = doc.get("document_id", "")
            for chunk in doc.get("chunks", []):
                chunk_text = chunk.get("text", "").lower()
                
                # Calculate relevance score
                score = 0
                for keyword in keywords:
                    if keyword in chunk_text:
                        score += chunk_text.count(keyword)
                
                if score > 0:
                    scored_chunks.append({
                        "document_id": doc_id,
                        "chunk_id": chunk.get("chunk_id", 0),
                        "text": chunk.get("text", ""),
                        "score": score
                    })
        
        # Sort by score and return top chunks
        scored_chunks.sort(key=lambda x: x["score"], reverse=True)
        
        # If no matches found, return first few chunks from each document
        if not scored_chunks:
            for doc in documents:
                doc_id = doc.get("document_id", "")
                for chunk in doc.get("chunks", [])[:2]:
                    scored_chunks.append({
                        "document_id": doc_id,
                        "chunk_id": chunk.get("chunk_id", 0),
                        "text": chunk.get("text", ""),
                        "score": 0
                    })
        
        return scored_chunks[:max_chunks]
    
    async def ask_question(self, question: str, chunks: List[Dict], 
                           history: List[Dict] = None) -> Tuple[str, Dict, int]:
        """
        Send a batched request to Gemini API.
        
        Args:
            question: The user's question
            chunks: List of relevant text chunks
            history: Optional conversation history
        
        Returns:
            Tuple of (answer, token_usage, batch_size)
        """
        # Build the prompt with all chunks (batched into single request)
        prompt = self._build_prompt(question, chunks, history)
        
        # The batch_size represents the number of context chunks sent
        batch_size = len(chunks)
        
        try:
            # Generate response
            response = self.model.generate_content(prompt)
            
            # Extract token usage from response
            usage_metadata = getattr(response, 'usage_metadata', None)
            
            if usage_metadata:
                token_usage = {
                    "prompt_tokens": getattr(usage_metadata, 'prompt_token_count', 0),
                    "candidates_tokens": getattr(usage_metadata, 'candidates_token_count', 0),
                    "total_tokens": getattr(usage_metadata, 'total_token_count', 0)
                }
            else:
                # Estimate tokens if metadata not available
                prompt_tokens = len(prompt.split()) * 2  # Rough estimate
                response_tokens = len(response.text.split()) * 2 if response.text else 0
                token_usage = {
                    "prompt_tokens": prompt_tokens,
                    "candidates_tokens": response_tokens,
                    "total_tokens": prompt_tokens + response_tokens
                }
            
            answer = response.text if response.text else "Unable to generate a response."
            
            return answer, token_usage, batch_size
            
        except Exception as e:
            # Handle API errors gracefully
            error_msg = f"Error communicating with Gemini API: {str(e)}"
            return error_msg, {"prompt_tokens": 0, "candidates_tokens": 0, "total_tokens": 0}, batch_size


# Singleton instance
_gemini_service = None


def get_gemini_service() -> GeminiService:
    """Get or create the Gemini service singleton."""
    global _gemini_service
    if _gemini_service is None:
        _gemini_service = GeminiService()
    return _gemini_service
