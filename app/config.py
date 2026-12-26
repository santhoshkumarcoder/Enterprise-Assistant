import os
from dataclasses import dataclass

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    openai_model: str = ""
    max_workflow_steps: int = 15
    max_retries: int = 2
    max_tokens_per_request: int = 30000
    max_message_chars: int = 4000
    model_timeout_seconds: int = 60
    log_level: str = "INFO"
    database_url_app: str = ""
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536
    pgvector_collection: str = "documents"
    max_document_mb: int = 20
    rag_chunk_chars: int = 1200
    rag_chunk_overlap_chars: int = 150
    rag_top_k: int = 5
    database_url_readonly: str = ""
    sql_row_limit: int = 500
    sql_timeout_seconds: int = 15
    searxng_base_url: str = ""
    research_top_k: int = 5
    api_tokens: str = ""
    rate_limit_per_minute: int = 30
    cors_allow_origins: str = "http://localhost:3000,http://127.0.0.1:3000"


def load_settings() -> Settings:
    load_dotenv()
    env = os.environ.get
    return Settings(
        openai_model=env("OPENAI_MODEL", ""),
        max_workflow_steps=int(env("MAX_WORKFLOW_STEPS", "15")),
        max_retries=int(env("MAX_RETRIES", "2")),
        max_tokens_per_request=int(env("MAX_TOKENS_PER_REQUEST", "30000")),
        max_message_chars=int(env("MAX_MESSAGE_CHARS", "4000")),
        model_timeout_seconds=int(env("MODEL_TIMEOUT_SECONDS", "60")),
        log_level=env("LOG_LEVEL", "INFO"),
        database_url_app=env("DATABASE_URL_APP", ""),
        embedding_model=env("EMBEDDING_MODEL", "text-embedding-3-small"),
        embedding_dimensions=int(env("EMBEDDING_DIMENSIONS", "1536")),
        pgvector_collection=env("PGVECTOR_COLLECTION", "documents"),
        max_document_mb=int(env("MAX_DOCUMENT_MB", "20")),
        rag_chunk_chars=int(env("RAG_CHUNK_CHARS", "1200")),
        rag_chunk_overlap_chars=int(env("RAG_CHUNK_OVERLAP_CHARS", "150")),
        rag_top_k=int(env("RAG_TOP_K", "5")),
        database_url_readonly=env("DATABASE_URL_READONLY", ""),
        sql_row_limit=int(env("SQL_ROW_LIMIT", "500")),
        sql_timeout_seconds=int(env("SQL_TIMEOUT_SECONDS", "15")),
        searxng_base_url=env("SEARXNG_BASE_URL", ""),
        research_top_k=int(env("RESEARCH_TOP_K", "5")),
        api_tokens=env("API_TOKENS", ""),
        rate_limit_per_minute=int(env("RATE_LIMIT_PER_MINUTE", "30")),
        cors_allow_origins=env("CORS_ALLOW_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"),
    )
