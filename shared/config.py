"""
AEGIS Shared Configuration
"""
import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class DatabaseConfig:
    """PostgreSQL configuration"""
    host: str = "localhost"
    port: int = 5432
    database: str = "aegis"
    user: str = "aegis"
    password: str = "aegis_secret"
    
    @classmethod
    def from_env(cls) -> "DatabaseConfig":
        url = os.getenv("DATABASE_URL")
        if url:
            # Parse postgresql://user:pass@host:port/db
            import urllib.parse
            parsed = urllib.parse.urlparse(url)
            return cls(
                host=parsed.hostname or "localhost",
                port=parsed.port or 5432,
                database=parsed.path.lstrip("/") or "aegis",
                user=parsed.username or "aegis",
                password=parsed.password or "aegis_secret",
            )
        return cls(
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "5432")),
            database=os.getenv("DB_NAME", "aegis"),
            user=os.getenv("DB_USER", "aegis"),
            password=os.getenv("DB_PASSWORD", "aegis_secret"),
        )
    
    @property
    def url(self) -> str:
        return f"postgresql://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"
    
    @property
    def async_url(self) -> str:
        return f"postgresql+asyncpg://{self.user}:{self.password}@{self.host}:{self.port}/{self.database}"


@dataclass
class RedisConfig:
    """Redis configuration"""
    host: str = "localhost"
    port: int = 6379
    db: int = 0
    
    @classmethod
    def from_env(cls) -> "RedisConfig":
        url = os.getenv("REDIS_URL")
        if url:
            import urllib.parse
            parsed = urllib.parse.urlparse(url)
            return cls(
                host=parsed.hostname or "localhost",
                port=parsed.port or 6379,
                db=int(parsed.path.lstrip("/") or "0"),
            )
        return cls(
            host=os.getenv("REDIS_HOST", "localhost"),
            port=int(os.getenv("REDIS_PORT", "6379")),
            db=int(os.getenv("REDIS_DB", "0")),
        )
    
    @property
    def url(self) -> str:
        return f"redis://{self.host}:{self.port}/{self.db}"


@dataclass
class ServiceConfig:
    """gRPC service configuration"""
    port: int
    host: str = "0.0.0.0"
    
    @classmethod
    def from_env(cls, default_port: int = 50051) -> "ServiceConfig":
        return cls(
            port=int(os.getenv("SERVICE_PORT", str(default_port))),
            host=os.getenv("SERVICE_HOST", "0.0.0.0"),
        )


@dataclass
class GatewayConfig:
    """Service URLs for the API gateway"""
    ingest_url: str = "localhost:50051"
    intelligence_url: str = "localhost:50052"
    programming_url: str = "localhost:50053"
    packaging_url: str = "localhost:50054"
    distribution_url: str = "localhost:50055"
    analytics_url: str = "localhost:50056"
    knowledge_url: str = "localhost:50057"
    
    @classmethod
    def from_env(cls) -> "GatewayConfig":
        return cls(
            ingest_url=os.getenv("INGEST_SERVICE_URL", "localhost:50051"),
            intelligence_url=os.getenv("INTELLIGENCE_SERVICE_URL", "localhost:50052"),
            programming_url=os.getenv("PROGRAMMING_SERVICE_URL", "localhost:50053"),
            packaging_url=os.getenv("PACKAGING_SERVICE_URL", "localhost:50054"),
            distribution_url=os.getenv("DISTRIBUTION_SERVICE_URL", "localhost:50055"),
            analytics_url=os.getenv("ANALYTICS_SERVICE_URL", "localhost:50056"),
            knowledge_url=os.getenv("KNOWLEDGE_SERVICE_URL", "localhost:50057"),
        )


@dataclass
class OpenAIConfig:
    """OpenAI configuration"""
    api_key: Optional[str] = None
    model: str = "gpt-4o"
    embedding_model: str = "text-embedding-3-small"
    
    @classmethod
    def from_env(cls) -> "OpenAIConfig":
        return cls(
            api_key=os.getenv("OPENAI_API_KEY"),
            model=os.getenv("OPENAI_MODEL", "gpt-4o"),
            embedding_model=os.getenv("OPENAI_EMBEDDING_MODEL", "text-embedding-3-small"),
        )


class Config:
    """Main configuration class"""
    
    def __init__(self):
        self.database = DatabaseConfig.from_env()
        self.redis = RedisConfig.from_env()
        self.openai = OpenAIConfig.from_env()
    
    @classmethod
    def load(cls) -> "Config":
        return cls()

