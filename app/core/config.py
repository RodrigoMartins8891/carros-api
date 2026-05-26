from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    # API
    PROJECT_NAME: str = "Carros API"
    PROJECT_DESCRIPTION: str = (
        "API REST para gerenciamento de veículos com funcionalidades inteligentes. "
        "Permite CRUD de Marcas, Modelos e Carros, além de geração automática de "
        "descrições e análise de preço via IA."
    )
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./carros.db"

    # CORS
    CORS_ORIGINS: List[str] = ["*"]

    # Anthropic (optional — AI features)
    ANTHROPIC_API_KEY: str = ""

    # Auth (JWT)
    SECRET_KEY: str = "change-me-in-production-use-openssl-rand-hex-32"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 1 day

    # Default admin user (created on first run)
    FIRST_SUPERUSER_EMAIL: str = "admin@carros.api"
    FIRST_SUPERUSER_PASSWORD: str = "admin123"


settings = Settings()
