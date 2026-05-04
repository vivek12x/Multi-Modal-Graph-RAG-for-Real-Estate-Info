from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "RealEstateIQ — Property Intelligence"
    app_env: str = "development"
    api_prefix: str = "/api"
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173", "http://localhost:4173"])

    openai_api_key: str | None = None
    openai_embedding_model: str = "text-embedding-3-small"
    openai_chat_model: str = "gpt-4o-mini"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-2.5-flash"
    llm_provider: str = "ollama"
    ollama_base_url: str = "http://host.docker.internal:11434"
    ollama_model: str = "qwen2:0.5b"
    ollama_vision_model: str = "moondream"
    ollama_timeout_seconds: float = 300.0
    pinecone_api_key: str | None = None
    pinecone_index_name: str = "realestate-iq"

    chunk_size: int = 300
    chunk_overlap: int = 50
    query_top_k: int = 5
    graph_neighbor_limit: int = 3

    base_dir: Path = Path(__file__).resolve().parents[1]
    data_dir: Path = base_dir / "data"
    uploads_dir: Path = data_dir / "uploads"
    chroma_dir: Path = data_dir / "chroma"
    graph_path: Path = data_dir / "graph" / "knowledge_graph.json"
    registry_path: Path = data_dir / "graph" / "document_registry.json"

    @property
    def use_gemini(self) -> bool:
        return self.llm_provider.lower() == "gemini" and bool(self.gemini_api_key)

    @property
    def use_openai(self) -> bool:
        return self.llm_provider.lower() == "openai" and bool(self.openai_api_key)

    @property
    def use_ollama(self) -> bool:
        return self.llm_provider.lower() == "ollama"

    def ensure_directories(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.uploads_dir.mkdir(parents=True, exist_ok=True)
        self.chroma_dir.mkdir(parents=True, exist_ok=True)
        self.graph_path.parent.mkdir(parents=True, exist_ok=True)
        self.registry_path.parent.mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings
