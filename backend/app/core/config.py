from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: Literal["development", "test", "production"] = "development"
    cors_origins: list[str] = Field(default_factory=list)
    database_url: str = ""
    migration_database_url: str = ""
    supabase_url: str = ""
    supabase_publishable_key: str = ""
    supabase_jwt_issuer: str = ""
    supabase_jwt_audience: str = "authenticated"
    supabase_secret_key: str = ""
    receipt_bucket: str = "receipts"
    openrouter_api_key: str = ""
    openrouter_base_url: Literal["https://openrouter.ai/api/v1"] = "https://openrouter.ai/api/v1"
    openrouter_approved_providers: list[str] = Field(default_factory=list)
    ai_default_model: str = "openai/gpt-4.1-mini"
    ai_agent_model: str = "openai/gpt-4.1-mini"
    ai_vision_model: str = "openai/gpt-4.1-mini"
    ai_max_tokens: int = Field(default=2048, ge=64, le=4096)
    ai_temperature: float = Field(default=0.2, ge=0, le=1)
    ai_max_agent_steps: int = Field(default=5, ge=1, le=8)
    ai_timeout: int = Field(default=45, ge=5, le=60)
    ai_max_tool_calls: int = Field(default=8, ge=1, le=16)

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")
