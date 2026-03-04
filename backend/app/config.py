"""Application configuration using Pydantic settings"""

from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional
from urllib.parse import quote_plus


class Settings(BaseSettings):
    """Application settings from environment variables"""

    # Application
    APP_NAME: str = "AI Integration Platform"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "production"

    # Oracle Database
    ORACLE_USER: str
    ORACLE_PASSWORD: str
    ORACLE_DSN: str
    ORACLE_POOL_MIN: int = 2
    ORACLE_POOL_MAX: int = 10

    # Oracle Wallet
    ORACLE_WALLET_LOCATION: Optional[str] = None
    ORACLE_WALLET_PASSWORD: Optional[str] = None

    # Anthropic API
    ANTHROPIC_API_KEY: str
    ANTHROPIC_MODEL: str = "claude-opus-4-6"
    ANTHROPIC_MAX_TOKENS: int = 4096

    # Celery (uses Oracle as broker/backend — override via env if needed)
    CELERY_BROKER_URL: Optional[str] = None
    CELERY_RESULT_BACKEND: Optional[str] = None

    def _oracle_sqlalchemy_url(self, scheme: str) -> str:
        """Build a SQLAlchemy-compatible Oracle URL from Oracle settings."""
        user = quote_plus(self.ORACLE_USER)
        password = quote_plus(self.ORACLE_PASSWORD)
        dsn = self.ORACLE_DSN
        # DSN format: host:port/service  or  host/service
        if "/" in dsn:
            host_port, service = dsn.rsplit("/", 1)
        else:
            host_port, service = dsn, ""
        host, port = (host_port.rsplit(":", 1) + ["1521"])[:2]
        return f"{scheme}://{user}:{password}@{host}:{port}/?service_name={service}"

    def get_celery_broker_url(self) -> str:
        return self.CELERY_BROKER_URL or self._oracle_sqlalchemy_url("sqla+oracle+oracledb")

    def get_celery_result_backend(self) -> str:
        return self.CELERY_RESULT_BACKEND or self._oracle_sqlalchemy_url("db+oracle+oracledb")

    # Security
    SECRET_KEY: str
    ENCRYPTION_KEY: str

    # File Storage
    UPLOAD_DIR: str = "/tmp/uploads"
    MAX_UPLOAD_SIZE: int = 10485760  # 10MB

    # API Settings
    API_V1_PREFIX: str = "/api/v1"
    CORS_ORIGINS: list = ["http://localhost:5173", "http://localhost:3000"]

    # Logging
    LOG_LEVEL: str = "INFO"

    class Config:
        env_file = ".env"
        case_sensitive = True


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance"""
    return Settings()
