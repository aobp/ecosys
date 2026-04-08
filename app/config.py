from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="COMMERCE_WORLD_", env_file=".env", extra="ignore")

    app_name: str = "PydanticAI Commerce World"
    database_path: Path = Field(default=Path("data") / "commerce_world.db")
    openai_api_key: str | None = None
    openai_base_url: str = "https://api.zhizengzeng.com/v1"
    llm_model: str = "gpt-5.4-nano"
    default_use_test_model: bool = False
    pricing_url: str = "https://openai.com/api/pricing/"
    models_url: str = "https://platform.openai.com/docs/models"

    @property
    def llm_enabled(self) -> bool:
        return bool(self.openai_api_key)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
