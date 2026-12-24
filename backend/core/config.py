"""Application configuration loaded from environment variables."""

from functools import lru_cache
import json
from pathlib import Path
from typing import List
from urllib.parse import urlparse

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
SUPPORTED_SQLITE_SCHEMES = {"sqlite+aiosqlite"}
SUPPORTED_POSTGRES_SCHEMES = {"postgresql+asyncpg"}
SUPPORTED_DATABASE_SCHEMES = SUPPORTED_SQLITE_SCHEMES | SUPPORTED_POSTGRES_SCHEMES
ALLOWED_JWT_ALGORITHMS = {"HS256"}
PLACEHOLDER_SECRET_MARKERS = ("<generate", "changeme", "your-secret", "example")


def resolve_database_url(database_url: str, base_dir: Path = BASE_DIR) -> str:
    """Validate and resolve a database URL.

    - Supports ``sqlite+aiosqlite://...`` and ``postgresql+asyncpg://...``.
    - Resolves relative SQLite file paths against ``base_dir`` (the ``backend/`` directory)
      so the same SQLite database is used regardless of working directory.
    - Leaves PostgreSQL URLs (including TLS query parameters) intact.
    - Never logs or includes raw credentials in error messages.
    """
    if not database_url or not isinstance(database_url, str):
        raise ValueError("DATABASE_URL must be a non-empty string.")

    url = database_url.strip()
    if "://" not in url:
        raise ValueError("DATABASE_URL must include an explicit async scheme.")

    scheme, rest = url.split("://", 1)
    scheme_lower = scheme.lower()

    if scheme_lower not in SUPPORTED_DATABASE_SCHEMES:
        supported = ", ".join(sorted(SUPPORTED_DATABASE_SCHEMES))
        raise ValueError(
            f"Unsupported DATABASE_URL scheme '{scheme_lower}'. Supported async schemes: {supported}."
        )

    if scheme_lower in SUPPORTED_SQLITE_SCHEMES:
        stripped_rest = rest.lstrip("/")
        if stripped_rest == ":memory:" or stripped_rest.startswith(":memory:?"):
            return url

        path_part = stripped_rest
        query = ""
        if "?" in path_part:
            path_part, query = path_part.split("?", 1)
            query = f"?{query}"

        db_path = Path(path_part)
        if not db_path.is_absolute():
            db_path = (base_dir / db_path).resolve()
        else:
            db_path = db_path.resolve()

        return f"sqlite+aiosqlite:///{db_path.as_posix()}{query}"

    parsed = urlparse(url)
    if not parsed.hostname:
        raise ValueError("PostgreSQL DATABASE_URL must include a hostname.")
    if not parsed.path or parsed.path == "/":
        raise ValueError("PostgreSQL DATABASE_URL must include a database name.")
    return url


def get_database_type(database_url: str) -> str:
    """Return a normalized public database type label ('sqlite' or 'postgresql')."""
    scheme = database_url.split("://", 1)[0].lower() if "://" in database_url else ""
    if scheme.startswith("sqlite"):
        return "sqlite"
    if scheme.startswith("postgresql") or scheme.startswith("postgres"):
        return "postgresql"
    return "unknown"


def _validate_signing_secret(value: str, field_name: str) -> str:
    if not value or not isinstance(value, str):
        raise ValueError(f"{field_name} must be configured.")
    cleaned = value.strip()
    if len(cleaned) < 32:
        raise ValueError(f"{field_name} must be at least 32 characters long.")
    lowered = cleaned.lower()
    if any(marker in lowered for marker in PLACEHOLDER_SECRET_MARKERS):
        raise ValueError(f"{field_name} must not use a placeholder value.")
    return cleaned


class Settings(BaseSettings):
    """Typed runtime settings for the TalentOrbit backend."""

    APP_NAME: str = "TalentOrbit"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    HOST: str = "127.0.0.1"
    PORT: int = 8000
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]
    DATABASE_URL: str = "sqlite+aiosqlite:///./storage/talentorbit.db"
    DATABASE_ECHO: bool = False

    # Authentication & JWT settings (no hardcoded default signing keys)
    JWT_ACCESS_SECRET_KEY: str
    JWT_REFRESH_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_ISSUER: str = "talentorbit"
    JWT_ACCESS_AUDIENCE: str = "talentorbit-api"
    JWT_REFRESH_AUDIENCE: str = "talentorbit-refresh"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    BCRYPT_ROUNDS: int = 12

    # Local process-local authentication rate limiting
    AUTH_RATE_LIMIT_ENABLED: bool = True
    AUTH_RATE_LIMIT_MAX_REQUESTS: int = 30
    AUTH_RATE_LIMIT_WINDOW_SECONDS: int = 60

    # LLM / Groq settings (API key protected via SecretStr; never exposed in logs/frontend)
    LLM_PROVIDER: str = "groq"
    GROQ_API_KEY: SecretStr = SecretStr("")
    GROQ_BASE_URL: str = "https://api.groq.com/openai/v1"
    GROQ_MODEL: str = "openai/gpt-oss-120b"
    GROQ_FALLBACK_MODEL: str = "openai/gpt-oss-20b"
    LLM_FALLBACK_ENABLED: bool = False
    LLM_TIMEOUT_SECONDS: int = 45
    LLM_MAX_RETRIES: int = 2
    LLM_MAX_OUTPUT_TOKENS: int = 6000
    LLM_TEMPERATURE: float = 0.1

    # Resume upload & parsing settings
    RESUME_MAX_FILE_SIZE_MB: int = 5
    RESUME_MAX_PAGES: int = 10
    RESUME_MAX_CHARACTERS: int = 30000
    RESUME_STORAGE_DIR: str = "storage/resumes"
    RESUME_ALLOWED_EXTENSIONS: str = "pdf,docx"

    # RAG, Embeddings & Qdrant settings
    QDRANT_MODE: str = "local"
    QDRANT_LOCAL_PATH: str = "storage/qdrant"
    QDRANT_URL: str = ""
    QDRANT_API_KEY: SecretStr = SecretStr("")
    QDRANT_COLLECTION: str = "talentorbit_knowledge_bge_v1"
    EMBEDDING_MODEL: str = "BAAI/bge-small-en-v1.5"
    EMBEDDING_DIMENSION: int = 384
    EMBEDDING_DEVICE: str = "cpu"
    EMBEDDING_BATCH_SIZE: int = 16
    NORMALIZE_EMBEDDINGS: bool = True
    DISTANCE_METRIC: str = "cosine"
    EMBEDDING_QUERY_INSTRUCTION: str = (
        "Represent this sentence for searching relevant passages: "
    )
    RAG_CHUNK_TOKENS: int = 280
    RAG_CHUNK_OVERLAP_TOKENS: int = 40
    RAG_CHUNK_SIZE: int = 500
    RAG_CHUNK_OVERLAP: int = 80
    RAG_TOP_K: int = 5
    RAG_MAX_TOP_K: int = 20
    RAG_MIN_SCORE: float = 0.58
    RAG_CONTEXT_TOKEN_BUDGET: int = 2200
    KNOWLEDGE_BASE_DIR: str = "../data/knowledge_base"
    RAG_ALLOW_INGEST_ENDPOINT: bool = False

    # Phase 7: Web Agent & Skill Gap settings
    WEB_AGENT_ENABLED: bool = True
    WEB_SEARCH_PROVIDER: str = "none"
    TAVILY_API_KEY: SecretStr = SecretStr("")
    WEB_AGENT_TIMEOUT_SECONDS: int = 10
    WEB_AGENT_MAX_SOURCES: int = 3
    WEB_AGENT_CACHE_HOURS: int = 24
    WEB_AGENT_FAILURE_CACHE_MINUTES: int = 15
    WEB_AGENT_MAX_RESPONSE_BYTES: int = 2_000_000

    SKILL_GAP_AI_ENABLED: bool = True
    SKILL_GAP_AGENT_TIMEOUT_SECONDS: int = 30
    SKILL_GAP_MAX_RECOMMENDATIONS: int = 5
    SKILL_GAP_ALGORITHM_VERSION: str = "1.0"

    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors_origins(cls, value):
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("["):
                return json.loads(stripped)
            return [origin.strip() for origin in stripped.split(",") if origin.strip()]
        return value

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, value: str) -> str:
        return resolve_database_url(value, base_dir=BASE_DIR)

    @field_validator("JWT_ALGORITHM")
    @classmethod
    def validate_jwt_algorithm(cls, value: str) -> str:
        algo = value.strip().upper()
        if algo not in ALLOWED_JWT_ALGORITHMS:
            allowed = ", ".join(sorted(ALLOWED_JWT_ALGORITHMS))
            raise ValueError(f"Unsupported JWT_ALGORITHM '{algo}'. Allowed: {allowed}.")
        return algo

    @field_validator("JWT_ACCESS_SECRET_KEY")
    @classmethod
    def validate_access_secret(cls, value: str) -> str:
        return _validate_signing_secret(value, "JWT_ACCESS_SECRET_KEY")

    @field_validator("JWT_REFRESH_SECRET_KEY")
    @classmethod
    def validate_refresh_secret(cls, value: str) -> str:
        return _validate_signing_secret(value, "JWT_REFRESH_SECRET_KEY")

    @field_validator("ACCESS_TOKEN_EXPIRE_MINUTES")
    @classmethod
    def validate_access_expiry(cls, value: int) -> int:
        if value < 1 or value > 1440:
            raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES must be between 1 and 1440.")
        return value

    @field_validator("REFRESH_TOKEN_EXPIRE_DAYS")
    @classmethod
    def validate_refresh_expiry(cls, value: int) -> int:
        if value < 1 or value > 90:
            raise ValueError("REFRESH_TOKEN_EXPIRE_DAYS must be between 1 and 90.")
        return value

    @field_validator("BCRYPT_ROUNDS")
    @classmethod
    def validate_bcrypt_rounds(cls, value: int) -> int:
        if value < 4 or value > 16:
            raise ValueError("BCRYPT_ROUNDS must be between 4 and 16.")
        return value

    @field_validator("QDRANT_MODE")
    @classmethod
    def validate_qdrant_mode(cls, value: str) -> str:
        mode = value.strip().lower()
        if mode not in {"local", "cloud"}:
            raise ValueError("QDRANT_MODE must be either 'local' or 'cloud'.")
        return mode

    @field_validator("RAG_MIN_SCORE")
    @classmethod
    def validate_rag_min_score(cls, value: float) -> float:
        if value < 0.0 or value > 1.0:
            raise ValueError("RAG_MIN_SCORE must be between 0.0 and 1.0.")
        return value

    @field_validator("RAG_CHUNK_OVERLAP")
    @classmethod
    def validate_rag_overlap(cls, value: int) -> int:
        if value < 0:
            raise ValueError("RAG_CHUNK_OVERLAP must be non-negative.")
        return value

    @model_validator(mode="after")
    def ensure_distinct_secrets(self):
        if self.JWT_ACCESS_SECRET_KEY == self.JWT_REFRESH_SECRET_KEY:
            raise ValueError("JWT_ACCESS_SECRET_KEY and JWT_REFRESH_SECRET_KEY must be distinct.")
        return self

    @property
    def database_type(self) -> str:
        return get_database_type(self.DATABASE_URL)

    @property
    def is_sqlite(self) -> bool:
        return self.database_type == "sqlite"

    @property
    def is_postgresql(self) -> bool:
        return self.database_type == "postgresql"

    @property
    def has_groq_api_key(self) -> bool:
        return bool(self.GROQ_API_KEY.get_secret_value().strip())

    @property
    def resume_storage_path(self) -> Path:
        raw = Path(self.RESUME_STORAGE_DIR)
        return raw.resolve() if raw.is_absolute() else (BASE_DIR / raw).resolve()

    @property
    def resume_max_file_bytes(self) -> int:
        return self.RESUME_MAX_FILE_SIZE_MB * 1024 * 1024

    @property
    def allowed_resume_extensions(self) -> set[str]:
        return {
            ext.strip().lower().lstrip(".")
            for ext in self.RESUME_ALLOWED_EXTENSIONS.split(",")
            if ext.strip()
        }

    @property
    def qdrant_storage_path(self) -> Path:
        raw = Path(self.QDRANT_LOCAL_PATH)
        return raw.resolve() if raw.is_absolute() else (BASE_DIR / raw).resolve()

    @property
    def knowledge_base_path(self) -> Path:
        raw = Path(self.KNOWLEDGE_BASE_DIR)
        return raw.resolve() if raw.is_absolute() else (BASE_DIR / raw).resolve()

    @property
    def has_qdrant_cloud_config(self) -> bool:
        return bool(self.QDRANT_URL.strip() and self.QDRANT_API_KEY.get_secret_value().strip())

    @property
    def has_tavily_api_key(self) -> bool:
        return bool(self.TAVILY_API_KEY.get_secret_value().strip())


@lru_cache()
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()


settings = get_settings()
