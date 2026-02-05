import os
from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Security
    FDE_MASTER_KEY: str

    # CWM Model
    CWM_URL: str = "http://165.245.133.196:8080"
    
    # Sentry (Error Tracking)
    SENTRY_DSN: Optional[str] = None
    
    # LangSmith / Tracing
    LANGCHAIN_TRACING_V2: bool = False
    LANGCHAIN_API_KEY: Optional[str] = None
    LANGCHAIN_PROJECT: str = "fde-agent"

    # Supabase / Postgres
    SUPABASE_URL: Optional[str] = None
    SUPABASE_KEY: Optional[str] = None
    POSTGRES_CONNECTION_STRING: str
    
    # Daytona
    DAYTONA_API_KEY: Optional[str] = None
    DAYTONA_API_URL: str = "https://app.daytona.io/api"
    DAYTONA_TARGET_REPO: Optional[str] = None

    # GitHub Integration
    GITHUB_TOKEN: Optional[str] = None
    GITHUB_USERNAME: Optional[str] = None

    # Deployment
    DEPLOY_WEBHOOK_URL: Optional[str] = None

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

try:
    settings = Settings()
except Exception as e:
    print(f"Warning: Could not load full settings from .env: {e}")
    # Fallback or partial load if needed, but for now we expect a valid .env
