"""
config.py
---------
Central configuration for the RAG Chatbot project.
"""

import os
from pathlib import Path

# ─────────────────────────── Paths ─────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR)))
DOCUMENTS_DIR = DATA_DIR / "documents"
CHROMA_DIR = DATA_DIR / "chroma_db"
LOGS_DIR = DATA_DIR / "logs"

for _folder in (DOCUMENTS_DIR, CHROMA_DIR, LOGS_DIR):
    _folder.mkdir(parents=True, exist_ok=True)

# ─────────────────────────── Ollama LLM ────────────────────────────
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "tinyllama")       # smallest model
OLLAMA_TIMEOUT = int(os.getenv("OLLAMA_TIMEOUT", "180"))     # 3 min for slow PCs

# ─────────────────────────── Embeddings ────────────────────────────
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

# ─────────────────────────── Chunking ──────────────────────────────
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "500"))      # characters
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "50"))  # characters

# ─────────────────────────── Retrieval ─────────────────────────────
TOP_K = int(os.getenv("TOP_K", "3"))  # chunks to retrieve per query

# ─────────────────────────── Supported file types ──────────────────
SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf", ".csv", ".json", ".py", ".html"}

# ─────────────────────────── Logging ───────────────────────────────
LOG_FILE = LOGS_DIR / "app.log"
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# ─────────────────────────── API ───────────────────────────────────
API_HOST = os.getenv("API_HOST", "127.0.0.1")  # this computer only
API_PORT = int(os.getenv("API_PORT", "8000"))
API_TITLE = "RAG Document Q&A Chatbot"
API_VERSION = "1.0.0"
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "20"))