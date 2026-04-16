from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    database_url: str = "sqlite+aiosqlite:///./wprebuilder.db"
    redis_url: str = ""
    jwt_secret: str = "your-super-secret-key-change-this"
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 72
    anthropic_api_key: str = ""
    stripe_secret_key: str = ""
    stripe_webhook_secret: str = ""
    vercel_token: str = ""

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
