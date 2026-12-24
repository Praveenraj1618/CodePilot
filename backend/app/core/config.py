from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """Application settings loaded from environment variables or a local .env file."""
    app_name: str = "CodePilot"
    app_env: str = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"
    llm_provider: str = "openai"
    llm_api_key: str = ""
    llm_model: str = ""
    llm_base_url: str = ""
    llm_timeout_seconds: int = 60
    max_repair_attempts: int = 3
    workspace_root: str = "sample_repositories"
    max_scan_files: int = 500
    max_scan_file_bytes: int = 1000000
    max_scan_depth: int = 12
    sandbox_image: str = "codepilot-sandbox:py310"
    sandbox_timeout_seconds: int = 60
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False)

@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
