"""OpenAI-compatible chat-completions adapter."""
from __future__ import annotations

import time

import httpx

from app.services.llm_provider import LLMMessage, LLMProvider, LLMResponse


class LLMProviderError(RuntimeError):
    """Raised when an LLM provider cannot return a valid completion."""


class OpenAICompatibleProvider(LLMProvider):
    def __init__(
        self,
        api_key: str,
        model: str,
        base_url: str = "https://api.openai.com/v1",
        timeout_seconds: int = 60,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not api_key.strip():
            raise LLMProviderError("LLM_API_KEY is not configured.")
        if not model.strip():
            raise LLMProviderError("LLM_MODEL is not configured.")
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds
        self.transport = transport

    async def generate(self, messages: list[LLMMessage]) -> LLMResponse:
        started = time.perf_counter()
        payload = {
            "model": self.model,
            "messages": [{"role": item.role, "content": item.content} for item in messages],
            "temperature": 0.1,
        }
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout_seconds,
                transport=self.transport,
            ) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json=payload,
                )
                response.raise_for_status()
                data = response.json()
            content = data["choices"][0]["message"]["content"]
            if not isinstance(content, str) or not content.strip():
                raise LLMProviderError("The LLM provider returned an empty completion.")
            usage = data.get("usage") or {}
            return LLMResponse(
                content=content,
                model=data.get("model", self.model),
                provider="openai-compatible",
                input_tokens=usage.get("prompt_tokens"),
                output_tokens=usage.get("completion_tokens"),
                latency_ms=round((time.perf_counter() - started) * 1000),
            )
        except LLMProviderError:
            raise
        except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
            raise LLMProviderError("The LLM provider request failed or returned an invalid response.") from exc
