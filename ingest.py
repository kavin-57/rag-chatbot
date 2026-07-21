#!/usr/bin/env python3
"""
ingest.py
---------
CLI tool to ingest documents into the vector store.

Usage:
    python ingest.py --path ./my_docs
    python ingest.py --path ./paper.pdf
"""

import argparse
from pathlib import Path

from src.logger import get_logger
from src.document_processor import DocumentProcessor
from src.vector_store import VectorStore

logger = get_logger("ingest")


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest documents into ChromaDB.")
    parser.add_argument("--path", required=True, help="File or directory to ingest.")
    parser.add_argument("--chunk-size", type=int, default=500)
    parser.add_argument("--chunk-overlap", type=int, default=50)
    args = parser.parse_args()

    target = Path(args.path)
    processor = DocumentProcessor(args.chunk_size, args.chunk_overlap)
    store = VectorStore()

    # Collect files
    if target.is_file():
        files = [target]
    elif target.is_dir():
        files = sorted(target.rglob("*"))
        files = [f for f in files if f.is_file() and f.suffix.lower() in {
            ".txt", ".md", ".pdf", ".csv", ".json", ".py", ".html",
        }]
    else:
        logger.error("Path not found: %s", target)
        return

    logger.info("Found %d file(s) to ingest", len(files))
    chunks = processor.process_files(files)
    added = store.add_documents(chunks)
    logger.info("Done — %d chunks stored in ChromaDB ✓", added)
    logger.info("Store stats: %s", store.get_stats())


if __name__ == "__main__":
    main()