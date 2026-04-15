"""Configuration for Clean Code Bot, loaded from env vars / .env file."""

from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


GROQ_BASE_URL = "https://api.groq.com/openai/v1"
OPENAI_BASE_URL = "https://api.openai.com/v1"

# default model per provider — groq free tier is fast enough for this
DEFAULT_MODELS = {
    "groq": "llama3-70b-8192",
    "openai": "gpt-4o",
}


class Settings(BaseSettings):
    """App config — all fields can be set via environment variables or a .env file."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    llm_provider: Literal["openai", "groq"] = "groq"
    api_key: str
    model: str = ""
    max_file_size_kb: int = 100

    @field_validator("model", mode="before")
    @classmethod
    def set_default_model(cls, value: str, info) -> str:
        if value:
            return value
        provider = (info.data or {}).get("llm_provider", "groq")
        return DEFAULT_MODELS.get(provider, DEFAULT_MODELS["groq"])

    @property
    def base_url(self) -> str:
        return GROQ_BASE_URL if self.llm_provider == "groq" else OPENAI_BASE_URL
