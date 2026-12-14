from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str = "sqlite:///./runtime/peopleops.db"
    storage_path: str = "runtime/documents"
    frontend_origin: str = "http://localhost:3000"
    llm_provider: str = "extractive"
    llm_base_url: str = "http://localhost:11434/v1"
    llm_api_key: str = ""
    llm_model: str = "llama3.2"
    azure_endpoint: str = ""
    azure_api_version: str = "2024-10-21"
    embedding_provider: str = "local"
    embedding_model: str = "local-hash-v1"
    embedding_dimensions: int = 256
    candidate_count: int = 20
    context_count: int = 6
    chunk_words: int = 380
    overlap_words: int = 75
    session_minutes: int = 15
    refresh_days: int = 7
    max_upload_bytes: int = 10_000_000
    retention_days: int = 90


settings = Settings()
