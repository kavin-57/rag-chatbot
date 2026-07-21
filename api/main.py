"""
main.py
-------
FastAPI application with static-file serving, CORS, and lifespan.
"""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from api.routes import router, initialise
from api.schemas import HealthResponse
from config import API_TITLE, API_VERSION, BASE_DIR
from src.logger import get_logger

logger = get_logger("api")

STATIC_DIR = BASE_DIR / "static"


# ────────────────────── Lifespan ───────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown hooks."""
    logger.info("Starting RAG Chatbot API …")
    try:
        initialise()
    except Exception as exc:
        logger.error("Startup failed: %s", exc)
    yield
    logger.info("Shutting down …")


# ────────────────────── App ────────────────────────────────────────

app = FastAPI(
    title=API_TITLE,
    version=API_VERSION,
    description="A local RAG chatbot powered by Ollama + ChromaDB.",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static assets (CSS / JS)
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# ────────────────────── Root → Chat UI ─────────────────────────────

@app.get("/", include_in_schema=False)
async def serve_ui():
    """Serve the single-page chat interface."""
    return FileResponse(str(STATIC_DIR / "index.html"))


# ────────────────────── Global error handler ───────────────────────

@app.exception_handler(Exception)
async def global_handler(request: Request, exc: Exception):
    logger.error("Unhandled: %s", exc, exc_info=True)
    return JSONResponse(status_code=500, content={"detail": str(exc)})


# ────────────────────── Routes ─────────────────────────────────────

app.include_router(router, prefix="/api", tags=["rag"])