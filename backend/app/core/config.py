from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "DMyou API"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "sqlite:///./dmyou.db"
    redis_url: str = "redis://localhost:6379/0"
    frontend_origin: str = "http://localhost:3000"
    
    # Meta / Instagram Graph API Configuration
    meta_app_id: str = ""
    meta_app_secret: str = ""
    meta_verify_token: str = "dmyou_verify_token"
    meta_page_access_token: str = ""
    instagram_account_id: str = ""
    meta_api_version: str = "v21.0"
    
    # Security & Extras
    token_encryption_key: str = ""
    gemini_api_key: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
