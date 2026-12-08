import hashlib
import logging
import math
from typing import List

from app.config import settings

logger = logging.getLogger("vivaprep.retrieval.embed")

_embedder_instance = None


class EmbeddingService:
    """
    Local embedding generator using fastembed with BAAI/bge-small-en-v1.5 (384d).
    Falls back to a deterministic normalized hash vector when offline or in test environments.
    """

    def __init__(self, model_name: str = settings.EMBEDDING_MODEL):
        self.model_name = model_name
        self.dim = settings.EMBEDDING_DIM
        self._model = None
        self._init_model()

    def _init_model(self):
        if settings.ENVIRONMENT in {"testing", "ci"}:
            logger.info("Using deterministic hash embeddings in test/CI mode.")
            return
        try:
            from fastembed import TextEmbedding

            # Lazy initialize fastembed model with bounded threads to avoid OOM
            self._model = TextEmbedding(model_name=self.model_name, threads=2)
            logger.info(f"Loaded fastembed model: {self.model_name}")
        except Exception as e:
            logger.warning(f"Could not initialize fastembed model ({e}). Using deterministic fallback.")
            self._model = None

    def embed_texts(self, texts: List[str]) -> List[List[float]]:
        """Compute 384-dimensional dense vectors for a list of texts."""
        if not texts:
            return []

        if self._model is not None:
            try:
                embeddings = list(self._model.embed(texts, batch_size=16))
                return [emb.tolist() if hasattr(emb, "tolist") else list(emb) for emb in embeddings]
            except Exception as e:
                logger.warning(f"Fastembed inference failed ({e}). Falling back to deterministic vector.")

        # Deterministic pseudo-embedding for testing or offline execution
        return [self._deterministic_hash_vector(t) for t in texts]

    def embed_query(self, query: str) -> List[float]:
        """Compute embedding vector for a single search query."""
        results = self.embed_texts([query])
        return results[0] if results else [0.0] * self.dim

    def _deterministic_hash_vector(self, text: str) -> List[float]:
        """Generate a reproducible, unit-normalized 384-dimensional float vector."""
        vec = []
        base_hash = hashlib.sha256(text.encode("utf-8")).digest()
        for i in range(self.dim):
            byte_idx = (i * 7) % len(base_hash)
            val = (base_hash[byte_idx] / 128.0) - 1.0
            vec.append(val)
        norm = math.sqrt(sum(x * x for x in vec)) or 1.0
        return [round(x / norm, 6) for x in vec]


def get_embedding_service() -> EmbeddingService:
    global _embedder_instance
    if _embedder_instance is None:
        _embedder_instance = EmbeddingService()
    return _embedder_instance


def prepare_unit_embedding_text(unit_source: str, docstring: str = "", signature: str = "") -> str:
    """
    Format specified in Section 5.1 step 5:
    'signature + docstring + first 40 lines of body'
    """
    lines = unit_source.splitlines()
    body_40 = "\n".join(lines[:40])
    parts = []
    if signature:
        parts.append(signature.strip())
    if docstring:
        parts.append(docstring.strip())
    parts.append(body_40.strip())
    return "\n\n".join(parts)
