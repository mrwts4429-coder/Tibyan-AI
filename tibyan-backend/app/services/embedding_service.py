import logging
import hashlib
from typing import List, Literal
from app.core.config import settings

logger = logging.getLogger(__name__)

TaskType = Literal["RETRIEVAL_DOCUMENT", "RETRIEVAL_QUERY"]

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

    def embed_text(self, text: str, task_type: TaskType = "RETRIEVAL_DOCUMENT") -> List[float]:
        """
        Generates 1536-dimensional embeddings using gemini-embedding-001.
        Validates that returned vector length strictly equals 1536.
        """
        if not text:
            return [0.0] * self.dimension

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
                if response.embeddings and len(response.embeddings) > 0:
                    vector = response.embeddings[0].values
                    # Critical Validation: Confirm actual returned length is 1536
                    if len(vector) != self.dimension:
                        logger.error(f"Vector dimension mismatch: expected {self.dimension}, got {len(vector)}")
                        raise ValueError(f"Vector dimension {len(vector)} does not match schema {self.dimension}")
                    return vector
            except Exception as e:
                logger.error(f"Gemini embedding API call failed: {e}")
                if settings.ENVIRONMENT != "development":
                    raise

        # Deterministic pseudo-embedding fallback for development/testing when API key is unconfigured
        logger.info("Using deterministic fallback embedding (1536 dims).")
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
