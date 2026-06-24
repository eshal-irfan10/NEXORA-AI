from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    groq_api_key: str = ""
    groq_model: str = "llama-3.1-8b-instant"
    # auto = Groq → OpenAI → local | groq | openai | local
    ai_mode: str = "auto"
    enable_web_search: bool = True

    database_url: str = "sqlite+aiosqlite:///./data/nexora.db"
    chroma_persist_dir: str = "./data/memory"

    jwt_secret_key: str = "change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    cors_origins: str = "http://localhost:3000,http://localhost:3001"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def has_openai_key(self) -> bool:
        key = (self.openai_api_key or "").strip()
        return bool(key) and not key.startswith("sk-your-") and not key.startswith("your-")

    @property
    def has_groq_key(self) -> bool:
        key = (self.groq_api_key or "").strip()
        return bool(key) and key.startswith("gsk_")


def use_openai() -> bool:
    from app.services.llm_provider import resolve_provider
    return resolve_provider() in ("openai", "groq")


@lru_cache
def get_settings() -> Settings:
    return Settings()
