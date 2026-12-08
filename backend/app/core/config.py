from functools import lru_cache
from pydantic import SecretStr, HttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')
    database_url: SecretStr
    supabase_url: HttpUrl
    supabase_publishable_key: SecretStr
    supabase_storage_service_role_key: SecretStr | None = None
    cors_origins: str = 'http://localhost:3000'
    gemini_api_key: SecretStr | None = None
    gemini_model: str = 'gemini-2.5-flash'
    processing_poll_seconds: float = 2.0

@lru_cache
def settings():
    return Settings()
