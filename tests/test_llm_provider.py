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
                "usage": {"prompt_tokens": 10, "completion_tokens": 5},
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
    assert result.input_tokens == 10
    assert result.output_tokens == 5
    assert result.latency_ms is not None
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


def test_repository_analysis_endpoint_uses_provider_without_executing_source(monkeypatch):
    from app.api.repository_routes import get_llm_provider
    from app.main import app
    from fastapi.testclient import TestClient
    from app.services.llm_provider import LLMResponse

    class FakeProvider:
        async def generate(self, messages):
            assert messages[0].role == "system"
            assert "untrusted data" in messages[0].content
            assert "demo.py" in messages[1].content
            return LLMResponse(
                content="## Summary\\nThree potential issues require tests.",
                model="fake-model",
                provider="fake",
            )

    monkeypatch.setattr("app.api.repository_routes.get_llm_provider", lambda: FakeProvider())
    response = TestClient(app).post(
        "/api/v1/repositories/analyze",
        json={"repository_path": "static_findings"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["provider"] == "fake"
    assert body["source_files_reviewed"] == 1
    assert len(body["static_findings"]) == 3
    assert "No repository code was executed" in body["note"]


def test_repository_analysis_returns_service_unavailable_without_api_key(monkeypatch):
    from app.main import app
    from fastapi.testclient import TestClient

    monkeypatch.setattr(
        "app.api.repository_routes.get_llm_provider",
        lambda: OpenAICompatibleProvider(api_key="", model="test-model"),
    )
    response = TestClient(app).post(
        "/api/v1/repositories/analyze",
        json={"repository_path": "static_findings"},
    )
    assert response.status_code == 503
    assert "LLM_API_KEY" in response.json()["detail"]
