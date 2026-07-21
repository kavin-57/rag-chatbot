"""
rag_pipeline.py
---------------
Retrieval-Augmented Generation pipeline.

1. Embed the user query (via ChromaDB).
2. Retrieve the top-k chunks.
3. Build a grounded prompt.
4. Generate a response with Ollama.
5. Return the answer + source citations.
"""

from src.vector_store import VectorStore
from src.llm import OllamaLLM, SYSTEM_PROMPT
from config import TOP_K
from src.logger import get_logger

logger = get_logger(__name__)

# Prompt template — the retrieved context is injected here
RAG_PROMPT_TEMPLATE = """\
You are a helpful document assistant.  Use ONLY the context below to answer the question.

────────────── CONTEXT ──────────────
{context}
─────────────────────────────────────

Question: {question}

Answer (cite the source document name where relevant):
"""


class RAGPipeline:
    """End-to-end RAG: retrieve → augment → generate."""

    def __init__(self, vector_store: VectorStore, llm: OllamaLLM):
        self.vector_store = vector_store
        self.llm = llm

    def query(self, question: str, top_k: int = TOP_K) -> dict:
        """
        Run the full RAG pipeline for a single question.

        Returns:
            {
                "answer": str,
                "sources": [
                    {"content": str, "source": str, "chunk_index": int, "relevance": float},
                    ...
                ],
                "model": str,
            }
        """
        logger.info("RAG query: '%s' (top_k=%d)", question[:80], top_k)

        # ── 1. Retrieve ────────────────────────────────────────────
        results = self.vector_store.query(question, n_results=top_k)

        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        dists = results.get("distances", [[]])[0]

        if not docs:
            return {
                "answer": (
                    "No documents have been ingested yet. "
                    "Please upload some documents first."
                ),
                "sources": [],
                "model": self.llm.model,
            }

        # ── 2. Build context & source list ─────────────────────────
        context_parts: list[str] = []
        sources: list[dict] = []

        for i, (doc, meta, dist) in enumerate(zip(docs, metas, dists)):
            relevance = round(max(0.0, 1.0 - dist), 4)  # cosine distance → similarity
            tag = f"[Source {i + 1}: {meta.get('source', '?')}]"
            context_parts.append(f"{tag}\n{doc}")
            sources.append({
                "content": doc,
                "source": meta.get("source", "unknown"),
                "chunk_index": meta.get("chunk_index", 0),
                "total_chunks": meta.get("total_chunks", 1),
                "relevance_score": relevance,
            })

        context = "\n\n".join(context_parts)

        # ── 3. Generate ────────────────────────────────────────────
        prompt = RAG_PROMPT_TEMPLATE.format(context=context, question=question)

        try:
            answer = self.llm.generate(prompt, system_prompt=SYSTEM_PROMPT)
        except Exception as exc:
            answer = f"⚠️  Error generating response: {exc}"
            logger.error("Generation failed: %s", exc)

        return {
            "answer": answer,
            "sources": sources,
            "model": self.llm.model,
        }