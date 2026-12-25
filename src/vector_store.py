"""
vector_store.py
---------------
ChromaDB wrapper — manages the document chunk collection
with sentence-transformer embeddings.
"""

from chromadb import PersistentClient
from chromadb.utils import embedding_functions

from config import CHROMA_DIR, EMBEDDING_MODEL
from src.logger import get_logger

logger = get_logger(__name__)


class VectorStore:
    """ChromaDB-backed vector store with local sentence-transformer embeddings."""

    COLLECTION_NAME = "documents"

    def __init__(self):
        # Sentence-transformer embedding function (runs locally, no API)
        self._ef = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=EMBEDDING_MODEL,
        )

        # Persistent client — data survives restarts
        self._client = PersistentClient(path=str(CHROMA_DIR))

        # Get or create the collection
        self._collection = self._client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            embedding_function=self._ef,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info(
            "ChromaDB collection '%s' loaded — %d existing chunks",
            self.COLLECTION_NAME,
            self._collection.count(),
        )

    # ──────────────── Add Documents ─────────────────────────────────

    def add_documents(self, chunks: list[dict]) -> int:
        """
        Add a list of chunk dicts to the collection.

        Each dict must have keys: id, text, metadata
        Returns the number of chunks added.
        """
        if not chunks:
            return 0

        ids = [c["id"] for c in chunks]
        documents = [c["text"] for c in chunks]
        metadatas = [c["metadata"] for c in chunks]

        # Replace earlier versions, so a shorter re-upload leaves no old chunks.
        for source in {m["source"] for m in metadatas}:
            self.delete_document(source)

        # ChromaDB limits how much one call may hold.
        for i in range(0, len(ids), 1000):
            self._collection.upsert(ids=ids[i:i + 1000], documents=documents[i:i + 1000],
                                    metadatas=metadatas[i:i + 1000])
        logger.info("Added / updated %d chunks in ChromaDB", len(ids))
        return len(ids)

    # ──────────────── Query ─────────────────────────────────────────

    def query(self, query_text: str, n_results: int = 3) -> dict:
        """
        Semantic search — returns the top-n most relevant chunks.

        Returns dict with keys: documents, metadatas, distances, ids
        """
        if self._collection.count() == 0:
            logger.warning("Query on empty collection — returning no results.")
            return {"documents": [[]], "metadatas": [[]], "distances": [[]], "ids": [[]]}

        results = self._collection.query(
            query_texts=[query_text],
            n_results=min(n_results, self._collection.count()),
        )
        logger.debug(
            "Retrieved %d chunks for query '%s…'",
            len(results["ids"][0]),
            query_text[:50],
        )
        return results

    # ──────────────── List / Delete ─────────────────────────────────

    def list_documents(self) -> dict[str, int]:
        """Return {source_filename: chunk_count} for all ingested files."""
        all_meta = self._collection.get()["metadatas"]
        counts: dict[str, int] = {}
        for meta in all_meta:
            src = meta.get("source", "unknown")
            counts[src] = counts.get(src, 0) + 1
        return counts

    def delete_document(self, source: str) -> int:
        """Delete all chunks belonging to *source*. Returns count deleted."""
        results = self._collection.get(where={"source": source})
        if results["ids"]:
            self._collection.delete(ids=results["ids"])
            logger.info("Deleted %d chunks for source '%s'", len(results["ids"]), source)
            return len(results["ids"])
        return 0

    def get_stats(self) -> dict:
        """Return basic collection statistics."""
        return {
            "total_chunks": self._collection.count(),
            "total_documents": len(self.list_documents()),
            "documents": self.list_documents(),
        }

    def reset(self) -> None:
        """Delete the entire collection and recreate it."""
        self._client.delete_collection(self.COLLECTION_NAME)
        self._collection = self._client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            embedding_function=self._ef,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info("Vector store reset.")