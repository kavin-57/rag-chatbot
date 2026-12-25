"""
routes.py
---------
All API endpoints.

GET  /health                → Health check
GET  /model/info            → Ollama model details
POST /chat                  → RAG question-answering
POST /upload                → Upload & ingest documents
GET  /documents             → List ingested documents
DELETE /documents/{source}  → Delete a document
DELETE /documents           → Wipe entire vector store
"""

import shutil
from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile, File

from api.schemas import (
    ChatRequest,
    ChatResponse,
    SourceChunk,
    UploadResponse,
    DocumentsResponse,
    DocumentInfo,
    HealthResponse,
    ModelInfoResponse,
)
from config import DOCUMENTS_DIR, MAX_UPLOAD_MB, SUPPORTED_EXTENSIONS
from src.document_processor import DocumentProcessor
from src.vector_store import VectorStore
from src.llm import OllamaLLM
from src.rag_pipeline import RAGPipeline
from src.logger import get_logger

logger = get_logger(__name__)

router = APIRouter()

# ── Module-level singletons (initialised once) ─────────────────────
_vector_store: VectorStore | None = None
_llm: OllamaLLM | None = None
_rag: RAGPipeline | None = None
_processor: DocumentProcessor | None = None


def initialise() -> None:
    """Create all shared objects. Called once on startup."""
    global _vector_store, _llm, _rag, _processor

    logger.info("Initialising RAG components …")
    _processor = DocumentProcessor()
    _vector_store = VectorStore()
    _llm = OllamaLLM()
    _rag = RAGPipeline(_vector_store, _llm)

    # Auto-pull the model if missing
    if _llm.is_available():
        _llm.pull_model()
    else:
        logger.warning("⚠  Ollama is not running. Start it with: ollama serve")

    logger.info("RAG components ready ✓")


def _get_rag() -> RAGPipeline:
    """Lazy guard — raise 503 if RAG pipeline is not ready."""
    if _rag is None:
        raise HTTPException(status_code=503, detail="RAG pipeline not initialised.")
    return _rag


# ──────────────────────────── Endpoints ────────────────────────────

@router.get("/health", response_model=HealthResponse, summary="Health check")
def health() -> HealthResponse:
    """Check API, Ollama, and vector store status."""
    stats = _vector_store.get_stats() if _vector_store else {}
    return HealthResponse(
        status="healthy",
        ollama_running=_llm.is_available() if _llm else False,
        model=_llm.model if _llm else "none",
        total_documents=stats.get("total_documents", 0),
        total_chunks=stats.get("total_chunks", 0),
    )


@router.get("/model/info", response_model=ModelInfoResponse, summary="Model information")
def model_info() -> ModelInfoResponse:
    """Return Ollama model metadata."""
    if _llm is None:
        raise HTTPException(status_code=503, detail="LLM not initialised.")
    info = _llm.model_info()
    return ModelInfoResponse(**info)


@router.post("/chat", response_model=ChatResponse, summary="Ask a question")
def chat(req: ChatRequest) -> ChatResponse:
    """
    Send a question and receive a grounded answer with source citations.

    The pipeline:
      1. Embed the question.
      2. Retrieve the top-k relevant chunks from ChromaDB.
      3. Build a prompt with the retrieved context.
      4. Generate a response via Ollama.
    """
    rag = _get_rag()

    try:
        result = rag.query(req.question, top_k=req.top_k)
    except ConnectionError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except TimeoutError as exc:
        raise HTTPException(status_code=504, detail=str(exc))
    except RuntimeError as exc:  # Ollama answered with an error
        raise HTTPException(status_code=502, detail=str(exc))
    except Exception as exc:
        logger.error("RAG pipeline error: %s", exc)
        raise HTTPException(status_code=500, detail=f"Pipeline error: {exc}")

    sources = [SourceChunk(**s) for s in result["sources"]]
    return ChatResponse(answer=result["answer"], sources=sources, model=result["model"])


@router.post("/upload", response_model=UploadResponse, summary="Upload documents")
def upload_documents(files: list[UploadFile] = File(...)) -> UploadResponse:
    """
    Upload one or more files.
    They are saved, chunked, embedded, and stored in ChromaDB.
    """
    if _processor is None or _vector_store is None:
        raise HTTPException(status_code=503, detail="Components not ready.")

    saved_paths: list[Path] = []

    for upload in files:
        # Keep only the last path part: the client chooses this name.
        name = Path((upload.filename or "").replace("\\", "/")).name
        ext = Path(name).suffix.lower()
        if ext not in SUPPORTED_EXTENSIONS:
            logger.warning("Skipping unsupported file: %s", upload.filename)
            continue

        dest = DOCUMENTS_DIR / name
        content = upload.file.read(MAX_UPLOAD_MB * 1024 * 1024 + 1)
        if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
            raise HTTPException(status_code=413, detail=f"'{name}' is over {MAX_UPLOAD_MB} MB.")
        dest.write_bytes(content)
        saved_paths.append(dest)
        logger.info("Saved uploaded file: %s (%d bytes)", dest.name, len(content))

    if not saved_paths:
        raise HTTPException(
            status_code=400,
            detail=f"No supported files. Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}",
        )

    chunks = _processor.process_files(saved_paths)
    added = _vector_store.add_documents(chunks)

    ingested = list(dict.fromkeys(c["metadata"]["source"] for c in chunks))
    if not ingested:
        raise HTTPException(status_code=422, detail="No text could be read from the file(s).")

    return UploadResponse(
        message=f"Successfully ingested {len(ingested)} file(s).",
        files=ingested,
        chunks_added=added,
    )


@router.get("/documents", response_model=DocumentsResponse, summary="List documents")
def list_documents() -> DocumentsResponse:
    """Return all ingested documents with chunk counts."""
    if _vector_store is None:
        raise HTTPException(status_code=503, detail="Vector store not ready.")

    stats = _vector_store.get_stats()
    docs = [DocumentInfo(source=k, chunks=v) for k, v in stats["documents"].items()]
    return DocumentsResponse(
        total_chunks=stats["total_chunks"],
        total_documents=stats["total_documents"],
        documents=docs,
    )


@router.delete("/documents/{source}", summary="Delete a document")
def delete_document(source: str) -> dict:
    """Delete all chunks from a specific source file."""
    if _vector_store is None:
        raise HTTPException(status_code=503, detail="Vector store not ready.")

    deleted = _vector_store.delete_document(source)
    if deleted == 0:
        raise HTTPException(status_code=404, detail=f"Document '{source}' not found.")

    # Also remove the file from disk
    file_path = DOCUMENTS_DIR / source
    if file_path.exists():
        file_path.unlink()

    return {"message": f"Deleted '{source}' ({deleted} chunks).", "chunks_deleted": deleted}


@router.delete("/documents", summary="Wipe all documents")
def delete_all_documents() -> dict:
    """Delete every document from the vector store."""
    if _vector_store is None:
        raise HTTPException(status_code=503, detail="Vector store not ready.")

    stats = _vector_store.get_stats()
    _vector_store.reset()

    # Clean uploaded files
    shutil.rmtree(DOCUMENTS_DIR, ignore_errors=True)
    DOCUMENTS_DIR.mkdir(exist_ok=True)

    return {
        "message": "All documents deleted.",
        "chunks_deleted": stats["total_chunks"],
        "documents_deleted": stats["total_documents"],
    }