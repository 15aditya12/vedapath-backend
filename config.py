"""
VedaPath Backend — Configuration
Reads settings from environment variables / .env file
"""

from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Core
    app_name: str = "VedaPath"
    app_env: str = "development"
    debug: bool = True
    port: int = 8000

    # API Keys
    openai_api_key: str = ""
    youtube_api_key: str = ""
    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""

    # Supabase (for webhook to update subscriptions)
    supabase_url: str = ""
    supabase_service_key: str = ""

    # CORS — comma-separated origins or "*"
    cors_origins: str = "*"

    @property
    def cors_origin_list(self) -> list[str]:
        if self.cors_origins.strip() == "*":
            return ["*"]
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    # OpenAI models
    chat_model: str = "gpt-4o"
    whisper_model: str = "whisper-1"
    vision_model: str = "gpt-4o"

    # Cache TTL (seconds)
    shloka_cache_ttl: int = 86400   # 24 h — one shloka per day
    panchang_cache_ttl: int = 3600  # 1 h


@lru_cache
def get_settings() -> Settings:
    return Settings()
