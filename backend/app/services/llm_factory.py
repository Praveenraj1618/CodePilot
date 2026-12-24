"""Construct the configured provider without coupling agent code to a vendor."""
from app.core.config import get_settings
from app.services.llm_provider import LLMProvider
from app.services.openai_compatible import OpenAICompatibleProvider


def get_llm_provider() -> LLMProvider:
    settings = get_settings()
    provider = settings.llm_provider.strip().lower()
    if provider in {"openai", "openai-compatible"}:
        return OpenAICompatibleProvider(
            api_key=settings.llm_api_key,
            model=settings.llm_model,
            base_url=settings.llm_base_url or "https://api.openai.com/v1",
            timeout_seconds=settings.llm_timeout_seconds,
        )
    raise ValueError(f"Unsupported LLM_PROVIDER: {settings.llm_provider}")
