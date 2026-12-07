from functools import lru_cache
from pydantic import SecretStr, HttpUrl
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')
    database_url: SecretStr
    supabase_url: HttpUrl
    supabase_publishable_key: SecretStr
    cors_origins: str = 'http://localhost:3000'

@lru_cache
def settings():
    return Settings()
