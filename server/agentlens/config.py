import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    SQLITE_PATH: str = "agentlens.db"
    REDIS_URL: str = "redis://localhost:6379/0"
    
    CLICKHOUSE_HOST: str = "localhost"
    CLICKHOUSE_PORT: int = 8123  # clickhouse-connect HTTP port
    CLICKHOUSE_USER: str = "default"
    CLICKHOUSE_PASSWORD: str = "default_password"
    CLICKHOUSE_DATABASE: str = "default"
    
    BLOB_STORAGE_PATH: str = "data/blobs"

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()

# Ensure directories exist
os.makedirs(os.path.dirname(os.path.abspath(settings.SQLITE_PATH)), exist_ok=True)
os.makedirs(settings.BLOB_STORAGE_PATH, exist_ok=True)
