import os
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    ENVIRONMENT: str = "production"
    PORT: int = 8000
    DEBUG: bool = True

    # Google Gemini
    GEMINI_API_KEY: str = ""

    # Supabase
    SUPABASE_URL: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_JWT_SECRET: str = ""
    SUPABASE_USE_JWKS: bool = True

    # RAG Configuration
    RAG_SIMILARITY_THRESHOLD: float = 0.72
    RAG_TOP_K: int = 10
    EMBEDDING_MODEL: str = "gemini-embedding-001"
    EMBEDDING_DIMENSIONS: int = 1536

    # Semantic answer check (off until calibrated on real answers)
    SEMANTIC_MATCH_ENABLED: bool = False
    SEMANTIC_MATCH_THRESHOLD: float = 0.90

    # Security & CORS
    FRONTEND_URL: str = ""
    CORS_ORIGINS: str = "http://localhost:5173,http://localhost:3000"
    RATE_LIMIT_PER_MINUTE: int = 60

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

settings = Settings()
