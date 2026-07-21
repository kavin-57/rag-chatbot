#!/usr/bin/env python3
"""
run.py
------
Launch the RAG Chatbot (API + Web UI).

Usage:
    python run.py
"""

import uvicorn
from config import API_HOST, API_PORT
from src.logger import get_logger

logger = get_logger("runner")


def main() -> None:
    logger.info("Starting RAG Chatbot on %s:%d …", API_HOST, API_PORT)
    uvicorn.run(
        "api.main:app",
        host=API_HOST,
        port=API_PORT,
        reload=True,
        log_level="info",
    )


if __name__ == "__main__":
    main()