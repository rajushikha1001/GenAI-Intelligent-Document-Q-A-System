"""
Application configuration management.

Uses pydantic-settings to load configuration from environment variables
with validation and type coercion. Supports .env files for local development.
"""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    
    All settings have sensible defaults for development but should be
    explicitly configured in production via environment variables.
    """
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )
    
    # API Keys
    openai_api_key: str = Field(
        ...,  # Required - no default
        description="OpenAI API key for embeddings and LLM"
    )
    
    # Application Settings
    environment: str = Field(
        default="development",
        description="Runtime environment (development, staging, production)"
    )
    debug: bool = Field(
        default=False,
        description="Enable debug mode with verbose logging"
    )
    log_level: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR)"
    )
    
    # Server Settings
    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000)
    cors_origins: str = Field(
        default="http://localhost:5173,http://localhost:3000",
        description="Comma-separated list of allowed CORS origins"
    )
    
    # Vector Database
    chroma_persist_dir: str = Field(
        default="./data/chroma",
        description="Directory for ChromaDB persistence"
    )
    collection_name: str = Field(
        default="documents",
        description="ChromaDB collection name"
    )
    
    # LLM Settings
    llm_model: str = Field(default="gpt-4o")
    embedding_model: str = Field(default="text-embedding-3-small")
    max_tokens: int = Field(default=1024)
    temperature: float = Field(default=0.7)
    
    # Chunking Settings
    chunk_size: int = Field(
        default=500,
        description="Target size for text chunks in characters"
    )
    chunk_overlap: int = Field(
        default=50,
        description="Overlap between consecutive chunks"
    )
    
    # Retrieval Settings
    top_k: int = Field(
        default=5,
        description="Number of chunks to retrieve for context"
    )
    
    # Upload Settings
    upload_dir: str = Field(default="./uploads")
    max_file_size_mb: int = Field(default=10)
    allowed_extensions: List[str] = Field(
        default=["pdf", "txt", "docx", "md"]
    )
    
    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, v: str) -> str:
        """Keep as string for storage, parse to list when needed."""
        return v
    
    @property
    def cors_origins_list(self) -> List[str]:
        """Parse CORS origins string into a list."""
        return [origin.strip() for origin in self.cors_origins.split(",")]
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.environment.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    """
    Get cached application settings.
    
    Uses lru_cache to ensure settings are only loaded once,
    improving performance and ensuring consistency.
    """
    return Settings()
