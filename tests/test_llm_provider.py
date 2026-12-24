import asyncio
import json

import httpx
import pytest

from app.services.openai_compatible import LLMProviderError, OpenAICompatibleProvider
from app.services.llm_provider import LLMMessage


def test_openai_compatible_provider_sends_messages_and_parses_response():
    requests = []

    def handler(request):
        requests.append(request)
        return httpx.Response(
            200,
            json={
                "model": "test-model",
                "choices": [{"message": {"content": "Potential issue found."}}],
            },
        )

    provider = OpenAICompatibleProvider(
        api_key="test-key",
        model="test-model",
        transport=httpx.MockTransport(handler),
    )
    result = asyncio.run(provider.generate([LLMMessage(role="user", content="Review this code.")]))
    assert result.content == "Potential issue found."
    assert result.model == "test-model"
    assert result.provider == "openai-compatible"
    assert requests[0].url.path == "/v1/chat/completions"
    assert requests[0].headers["Authorization"] == "Bearer test-key"
    assert json.loads(requests[0].content)["messages"][0]["content"] == "Review this code."


def test_provider_requires_api_key():
    with pytest.raises(LLMProviderError, match="LLM_API_KEY"):
        OpenAICompatibleProvider(api_key="", model="test-model")


def test_provider_rejects_empty_completion():
    def handler(request):
        return httpx.Response(200, json={"choices": [{"message": {"content": ""}}]})

    provider = OpenAICompatibleProvider(
        api_key="test-key",
        model="test-model",
        transport=httpx.MockTransport(handler),
    )
    with pytest.raises(LLMProviderError, match="empty completion"):
        asyncio.run(provider.generate([LLMMessage(role="user", content="Review.")]))
