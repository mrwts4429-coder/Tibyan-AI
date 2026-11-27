import logging
import hashlib
from typing import List, Literal
from app.core.config import settings

logger = logging.getLogger(__name__)

TaskType = Literal["RETRIEVAL_DOCUMENT", "RETRIEVAL_QUERY", "SEMANTIC_SIMILARITY"]

class EmbeddingService:
    def __init__(self):
        self.model_name = settings.EMBEDDING_MODEL
        self.dimension = settings.EMBEDDING_DIMENSIONS
        self.client = None
        if settings.GEMINI_API_KEY:
            try:
                from google import genai
                self.client = genai.Client(api_key=settings.GEMINI_API_KEY)
            except Exception as e:
                logger.warning(f"Could not initialize google-genai client: {e}")

    @property
    def is_real(self) -> bool:
        """True only when a real Gemini client exists (the dev fallback vectors are meaningless)."""
        return self.client is not None

    def embed_text(self, text: str, task_type: TaskType = "RETRIEVAL_DOCUMENT") -> List[float]:
        """
        Generates 1536-dimensional embeddings using gemini-embedding-001.
        Outside development, NEVER returns a fake vector: it raises instead.
        """
        if not text or not text.strip():
            raise ValueError("Cannot embed empty text")

        is_dev = settings.ENVIRONMENT == "development"

        if self.client:
            try:
                from google.genai import types
                response = self.client.models.embed_content(
                    model=self.model_name,
                    contents=text,
                    config=types.EmbedContentConfig(
                        output_dimensionality=self.dimension,
                        task_type=task_type
                    )
                )
                if not response.embeddings:
                    raise RuntimeError("Gemini returned no embeddings")
                vector = response.embeddings[0].values
                if len(vector) != self.dimension:
                    raise ValueError(
                        f"Vector dimension {len(vector)} does not match schema {self.dimension}"
                    )
                return vector
            except Exception as e:
                logger.error(f"Gemini embedding failed: {e}")
                if not is_dev:
                    raise
        elif not is_dev:
            raise RuntimeError("GEMINI_API_KEY is not configured; refusing fake embeddings")

        logger.warning("DEV ONLY: using deterministic fake embedding (not semantically meaningful).")
        return self._generate_deterministic_vector(text, self.dimension)

    def _generate_deterministic_vector(self, text: str, dim: int) -> List[float]:
        """Generates a normalized deterministic float vector of specified dimension."""
        seed = int(hashlib.sha256(text.encode("utf-8")).hexdigest(), 16)
        import random
        rng = random.Random(seed)
        vec = [rng.gauss(0, 1) for _ in range(dim)]
        # Normalize
        norm = sum(x * x for x in vec) ** 0.5 or 1.0
        return [round(x / norm, 6) for x in vec]

embedding_service = EmbeddingService() 
