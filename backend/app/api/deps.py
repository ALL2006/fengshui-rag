# Dependency injection for the FastAPI application

from fastapi import Depends
from app.services.rag_pipeline import RAGPipeline
from app.services.vector_store import VectorStore
from app.services.embedding import EmbeddingService

# Singleton instances
rag_pipeline = RAGPipeline()
vector_store = VectorStore()
embedding_service = EmbeddingService()

def get_rag_pipeline() -> RAGPipeline:
    """Get RAG pipeline instance."""
    return rag_pipeline

def get_vector_store() -> VectorStore:
    """Get vector store instance."""
    return vector_store

def get_embedding_service() -> EmbeddingService:
    """Get embedding service instance."""
    return embedding_service