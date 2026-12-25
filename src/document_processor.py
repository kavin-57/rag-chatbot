"""
document_processor.py
---------------------
Load documents from various formats and split them into
overlapping text chunks ready for embedding.
"""

from pathlib import Path
import re

from config import CHUNK_SIZE, CHUNK_OVERLAP, SUPPORTED_EXTENSIONS
from src.logger import get_logger

logger = get_logger(__name__)


class DocumentProcessor:
    """Load, clean, and chunk documents for RAG ingestion."""

    def __init__(self, chunk_size: int = CHUNK_SIZE, chunk_overlap: int = CHUNK_OVERLAP):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    # ──────────────── File Loading ──────────────────────────────────

    def load_file(self, file_path: str | Path) -> str:
        """
        Read a file and return its text content.

        Supports: .txt, .md, .csv, .json, .py, .html, .pdf
        """
        file_path = Path(file_path)
        ext = file_path.suffix.lower()

        if ext not in SUPPORTED_EXTENSIONS:
            raise ValueError(
                f"Unsupported file type '{ext}'. "
                f"Supported: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
            )

        if ext == ".pdf":
            return self._load_pdf(file_path)
        else:
            return self._load_text(file_path)

    def _load_text(self, file_path: Path) -> str:
        """Read a text file with encoding fallback."""
        try:
            return file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            return file_path.read_text(encoding="latin-1")

    def _load_pdf(self, file_path: Path) -> str:
        """Extract text from every page of a PDF."""
        from pypdf import PdfReader

        reader = PdfReader(str(file_path))
        pages = []
        for i, page in enumerate(reader.pages):
            text = page.extract_text()
            if text:
                pages.append(text.strip())
            else:
                logger.warning("Page %d of %s returned empty text.", i + 1, file_path.name)
        return "\n\n".join(pages)

    # ──────────────── Text Cleaning ─────────────────────────────────

    @staticmethod
    def clean_text(text: str) -> str:
        """Normalise whitespace and remove control characters."""
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", text)   # control chars
        text = re.sub(r"[ \t]+", " ", text)                           # multiple spaces
        text = re.sub(r"\n{3,}", "\n\n", text)                       # 3+ newlines → 2
        return text.strip()

    # ──────────────── Chunking ──────────────────────────────────────

    def chunk_text(self, text: str) -> list[str]:
        """
        Split text into overlapping chunks.

        Break-point priority:
          1. Paragraph boundary  (\\n\\n)
          2. Sentence boundary   (. followed by space)
          3. Word boundary       (space)
          4. Hard cut            (chunk_size)
        """
        if not text or not text.strip():
            return []

        if len(text) <= self.chunk_size:
            return [text.strip()]

        chunks: list[str] = []
        start = 0

        while start < len(text):
            end = min(start + self.chunk_size, len(text))

            # Find a natural break-point in the second half of the window
            if end < len(text):
                search_start = start + self.chunk_size // 2

                # 1 — paragraph
                boundary = text.rfind("\n\n", search_start, end)
                if boundary == -1:
                    # 2 — sentence
                    boundary = text.rfind(". ", search_start, end)
                    if boundary != -1:
                        boundary += 1  # include the period
                    else:
                        # 3 — word
                        boundary = text.rfind(" ", search_start, end)

                if boundary != -1:
                    end = boundary + 1

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            if end >= len(text):
                break
            # Step back for overlap, but always move forward.
            start = max(end - self.chunk_overlap, start + 1)

        logger.debug("Chunked text into %d chunks (size=%d, overlap=%d)",
                      len(chunks), self.chunk_size, self.chunk_overlap)
        return chunks

    # ──────────────── Full Pipeline ─────────────────────────────────

    def process_file(self, file_path: str | Path) -> list[dict]:
        """
        Load → clean → chunk a single file.

        Returns a list of dicts:
          {"id": str, "text": str, "metadata": dict}
        """
        file_path = Path(file_path)
        raw_text = self.load_file(file_path)
        cleaned = self.clean_text(raw_text)
        chunks = self.chunk_text(cleaned)

        results = []
        for i, chunk in enumerate(chunks):
            chunk_id = f"{file_path.name}_chunk_{i:04d}"  # a.txt and a.pdf differ
            results.append({
                "id": chunk_id,
                "text": chunk,
                "metadata": {
                    "source": file_path.name,
                    "chunk_index": i,
                    "total_chunks": len(chunks),
                    "file_path": str(file_path),
                },
            })

        logger.info("Processed '%s' → %d chunks", file_path.name, len(chunks))
        return results

    def process_files(self, file_paths: list[str | Path]) -> list[dict]:
        """Process multiple files. Returns a flat list of all chunks."""
        all_chunks: list[dict] = []
        for fp in file_paths:
            try:
                chunks = self.process_file(fp)
                all_chunks.extend(chunks)
            except Exception as exc:
                logger.error("Failed to process '%s': %s", fp, exc)
        logger.info("Total chunks produced: %d", len(all_chunks))
        return all_chunks