import os
from typing import Dict

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    ENVIRONMENT: str = "development"
    CORS_ORIGINS: str = "http://localhost:3000"
    ADMIN_TOKEN: str = ""
    JWT_SECRET: str = ""
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    GITHUB_TOKEN_ENCRYPTION_KEY: str = ""
    PROJECT_NAME: str = "VivaPrep"
    VERSION: str = "0.1.0"

    # Database
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", "postgresql+psycopg://postgres:postgrespassword@localhost:5432/vivaprep"
    )

    # LLM Settings
    LLM_PROVIDER: str = "groq"
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"
    LLM_MODEL: str = "openai/gpt-oss-120b"
    LLM_MODEL_SMALL: str = "qwen/qwen3.8-27b"

    # Rate Limiting & Concurrency
    GROQ_RPM_LIMIT: int = 30
    GROQ_CONCURRENCY: int = 4
    GROQ_TIMEOUT_SECONDS: float = 60.0

    # Embeddings
    EMBEDDING_MODEL: str = "BAAI/bge-small-en-v1.5"
    EMBEDDING_DIM: int = 384

    # Response Caching
    RESPONSE_CACHE_ENABLED: bool = True
    RESPONSE_CACHE_DIR: str = "eval/results/cache"

    # Ingestion Limits
    MAX_REPO_FILES: int = 300
    MAX_FILE_SIZE_BYTES: int = 200 * 1024  # 200 KB
    MAX_REPORT_SIZE_BYTES: int = 10 * 1024 * 1024

    # Groq model prices from https://console.groq.com/docs/models (checked 2026-11-22).
    # Stored in USD per 1,000,000 tokens
    PRICE_TABLE: Dict[str, Dict[str, float]] = {
        "openai/gpt-oss-120b": {
            "input_per_m": 0.15,
            "output_per_m": 0.60,
        },
        "qwen/qwen3.8-27b": {
            "input_per_m": 0.80,
            "output_per_m": 4.00,
        },
        "default": {
            "input_per_m": 0.10,
            "output_per_m": 0.20,
        },
    }

    def compute_cost(self, model: str, input_tokens: int, output_tokens: int) -> float:
        """Calculate equivalent paid-tier token cost in USD."""
        pricing = self.PRICE_TABLE.get(model, self.PRICE_TABLE["default"])
        input_cost = (input_tokens / 1_000_000.0) * pricing["input_per_m"]
        output_cost = (output_tokens / 1_000_000.0) * pricing["output_per_m"]
        return round(input_cost + output_cost, 6)


settings = Settings()
