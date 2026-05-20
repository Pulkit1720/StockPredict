from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    database_url: str = "sqlite:///./data/app.db"
    api_base: str = "http://127.0.0.1:8000"
    gemini_api_key: Optional[str] = None
    gemini_model_name: str = "gemini-1.5-flash"


settings = Settings()
