"""
llm.py
------
Thin HTTP client for a locally hosted Ollama LLM.
"""

import requests

from config import OLLAMA_BASE_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT
from src.logger import get_logger

logger = get_logger(__name__)

# System prompt that guides every RAG generation
SYSTEM_PROMPT = """\
You are a helpful assistant that answers questions based on the \
provided document context.  Follow these rules strictly:

1. ONLY use information found in the context below.
2. If the context does not contain enough information to answer, \
say honestly: "I don't have enough information in the provided \
documents to answer this question."
3. Be concise and accurate.
4. When referencing information, mention the source document name.
"""


class OllamaLLM:
    """Wrapper around the Ollama chat API."""

    def __init__(
        self,
        model: str = OLLAMA_MODEL,
        base_url: str = OLLAMA_BASE_URL,
        timeout: int = OLLAMA_TIMEOUT,
    ):
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    # ──────────────── Core Generation ───────────────────────────────

    def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        """
        Send a prompt to Ollama and return the generated text.

        Args:
            prompt:        The user prompt (includes context + question).
            system_prompt: Optional system-level instruction.

        Returns:
            The assistant's response text.
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model,
                    "messages": messages,
                    "stream": False,
                    "options": {
                        "temperature": 0.3,
                        "num_ctx": 2048,
                    },
                },
                timeout=self.timeout,
            )
            response.raise_for_status()
            data = response.json()
            answer = data["message"]["content"].strip()
            logger.info("Ollama response length: %d chars", len(answer))
            return answer

        except requests.exceptions.ConnectionError:
            msg = (
                "Cannot connect to Ollama. "
                "Make sure it is running:  ollama serve"
            )
            logger.error(msg)
            raise ConnectionError(msg)

        except requests.exceptions.Timeout:
            msg = f"Ollama request timed out after {self.timeout}s."
            logger.error(msg)
            raise TimeoutError(msg)

        except Exception as exc:
            msg = f"Ollama error: {exc}"
            logger.error(msg)
            raise RuntimeError(msg)

    # ──────────────── Model Management ──────────────────────────────

    def is_available(self) -> bool:
        """Check if Ollama server is reachable."""
        try:
            r = requests.get(f"{self.base_url}/api/tags", timeout=5)
            return r.status_code == 200
        except Exception:
            return False

    def list_models(self) -> list[str]:
        """Return names of locally pulled models."""
        try:
            r = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if r.status_code == 200:
                return [m["name"] for m in r.json().get("models", [])]
        except Exception:
            pass
        return []

    def pull_model(self) -> bool:
        """Pull the configured model if it is not already available."""
        models = self.list_models()
        # Ollama may append ':latest' to names
        model_names = [m.split(":")[0] for m in models]
        base_name = self.model.split(":")[0]

        if base_name in model_names:
            logger.info("Model '%s' already available.", self.model)
            return True

        logger.info("Pulling model '%s' (this may take a while) …", self.model)
        try:
            r = requests.post(
                f"{self.base_url}/api/pull",
                json={"name": self.model},
                timeout=600,
            )
            r.raise_for_status()
            logger.info("Model '%s' pulled successfully ✓", self.model)
            return True
        except Exception as exc:
            logger.error("Failed to pull model: %s", exc)
            return False

    def model_info(self) -> dict:
        """Return metadata about the configured model."""
        return {
            "model_name": self.model,
            "base_url": self.base_url,
            "ollama_running": self.is_available(),
            "available_models": self.list_models(),
        }