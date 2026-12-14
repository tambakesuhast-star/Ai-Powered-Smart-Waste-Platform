from functools import lru_cache
import os
from pathlib import Path
from typing import List

from dotenv import load_dotenv
from pydantic import BaseModel

BASE_DIR = Path(__file__).resolve().parent.parent.parent
load_dotenv(BASE_DIR / ".env")


class Settings(BaseModel):
    APP_NAME: str = os.getenv("APP_NAME", "WASTEWISE")
    APP_TAGLINE: str = os.getenv("APP_TAGLINE", "Turn Waste Into Worth.")
    APP_ENV: str = os.getenv("APP_ENV", "development")
    DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"

    SECRET_KEY: str = os.getenv("SECRET_KEY", "wastewise-dev-secret-key-please-override-in-prod-2026")
    REFRESH_SECRET_KEY: str = os.getenv("REFRESH_SECRET_KEY", "wastewise-dev-refresh-key-please-override-in-prod-2026")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
    REFRESH_TOKEN_EXPIRE_DAYS: int = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "7"))

    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"sqlite:///{(BASE_DIR / 'wastewise.db').as_posix()}",
    )

    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

    CORS_ORIGINS: str = os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://localhost:3000,http://localhost:8081,http://127.0.0.1:5173",
    )
    MAX_UPLOAD_BYTES: int = int(os.getenv("MAX_UPLOAD_BYTES", str(5 * 1024 * 1024)))
    UPLOAD_DIR: Path = BASE_DIR / "uploads"

    RATE_LIMIT_REQUESTS: int = int(os.getenv("RATE_LIMIT_REQUESTS", "120"))
    RATE_LIMIT_WINDOW_SECONDS: int = int(os.getenv("RATE_LIMIT_WINDOW_SECONDS", "60"))

    FIREBASE_SERVER_KEY: str = os.getenv("FIREBASE_SERVER_KEY", "")
    SMTP_HOST: str = os.getenv("SMTP_HOST", "")
    SMS_PROVIDER_KEY: str = os.getenv("SMS_PROVIDER_KEY", "")
    MUNICIPAL_WEBHOOK_URL: str = os.getenv("MUNICIPAL_WEBHOOK_URL", "")
    PAYMENT_GATEWAY_ENABLED: bool = os.getenv("PAYMENT_GATEWAY_ENABLED", "false").lower() == "true"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def is_postgres(self) -> bool:
        return self.DATABASE_URL.startswith("postgresql")

    @property
    def gemini_configured(self) -> bool:
        return bool(self.GEMINI_API_KEY and self.GEMINI_API_KEY.strip())


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    return settings
