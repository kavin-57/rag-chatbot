"""
schemas.py
----------
Pydantic v2 models for request / response validation.
"""

from pydantic import BaseModel, Field

from config import TOP_K


class ChatRequest(BaseModel):
    """User's chat message."""
    question: str = Field(
        ..., min_length=1, max_length=5000,
        description="The user's question about the ingested documents.",
        examples=["What is the main topic of the document?"],
    )
    top_k: int = Field(
        default=TOP_K, ge=1, le=20,
        description="Number of relevant chunks to retrieve.",
    )


class SourceChunk(BaseModel):
    """One retrieved source chunk."""
    content: str = Field(..., description="Text content of the chunk.")
    source: str = Field(..., description="Original file name.")
    chunk_index: int = Field(..., description="Chunk position within the source.")
    total_chunks: int = Field(..., description="Total chunks in the source file.")
    relevance_score: float = Field(..., description="Similarity score (0–1).")


class ChatResponse(BaseModel):
    """RAG-generated answer with source citations."""
    answer: str = Field(..., description="The generated answer.")
    sources: list[SourceChunk] = Field(default_factory=list)
    model: str = Field(..., description="Ollama model used.")


class UploadResponse(BaseModel):
    """Document upload result."""
    message: str
    files: list[str]
    chunks_added: int


class DocumentInfo(BaseModel):
    """One ingested document."""
    source: str
    chunks: int


class DocumentsResponse(BaseModel):
    """List of all ingested documents."""
    total_chunks: int
    total_documents: int
    documents: list[DocumentInfo]


class HealthResponse(BaseModel):
    """Health-check response."""
    status: str
    ollama_running: bool
    model: str
    total_documents: int
    total_chunks: int


class ModelInfoResponse(BaseModel):
    """Ollama model metadata."""
    model_name: str
    base_url: str
    ollama_running: bool
    available_models: list[str]