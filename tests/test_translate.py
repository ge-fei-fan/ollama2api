from __future__ import annotations

from collections.abc import AsyncIterator

import pytest
from fastapi.testclient import TestClient

from app.api.translate import get_ollama_client
from app.core.config import get_settings
from app.main import create_app


class FakeOllamaClient:
    async def generate(self, *, model: str, prompt: str, temperature: float) -> str:
        assert model == "transgemma4b"
        assert "Translate the source text into zh-CN." in prompt
        assert temperature == 0.0
        return "你好，世界"

    async def stream_generate(
        self,
        *,
        model: str,
        prompt: str,
        temperature: float,
    ) -> AsyncIterator[str]:
        assert model == "transgemma4b"
        assert "Translate the source text into zh-CN." in prompt
        assert temperature == 0.0
        yield "你好"
        yield "，世界"


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("API_KEYS", "test-key")
    monkeypatch.setenv("DEFAULT_TRANSLATION_MODEL", "transgemma4b")
    monkeypatch.setenv("TRANSLATION_MODELS", "transgemma4b")
    monkeypatch.setenv("DEFAULT_TARGET_LANGUAGE", "zh-CN")
    get_settings.cache_clear()

    app = create_app()
    app.dependency_overrides[get_ollama_client] = lambda: FakeOllamaClient()
    return TestClient(app)


def test_healthz_does_not_require_auth(client: TestClient) -> None:
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_translate_requires_api_key(client: TestClient) -> None:
    response = client.post("/v1/translate", json={"text": "Hello", "stream": False})
    assert response.status_code == 401


def test_translate_non_stream_defaults_to_configured_language(client: TestClient) -> None:
    response = client.post(
        "/v1/translate",
        headers={"Authorization": "Bearer test-key"},
        json={"text": "Hello world", "stream": False},
    )

    assert response.status_code == 200
    assert response.json() == {
        "model": "transgemma4b",
        "source_language": "auto",
        "target_language": "zh-CN",
        "translation": "你好，世界",
    }


def test_translate_stream_returns_sse(client: TestClient) -> None:
    with client.stream(
        "POST",
        "/v1/translate",
        headers={"X-API-Key": "test-key"},
        json={"text": "Hello world", "stream": True},
    ) as response:
        body = response.read().decode("utf-8")

    assert response.status_code == 200
    assert "event: delta\ndata: {\"text\":\"你好\"}\n\n" in body
    assert "event: delta\ndata: {\"text\":\"，世界\"}\n\n" in body
    assert (
        "event: done\ndata: "
        "{\"model\":\"transgemma4b\",\"source_language\":\"auto\",\"target_language\":\"zh-CN\"}"
        "\n\n"
    ) in body


def test_translate_rejects_unknown_model(client: TestClient) -> None:
    response = client.post(
        "/v1/translate",
        headers={"Authorization": "Bearer test-key"},
        json={"text": "Hello world", "model": "unknown", "stream": False},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Unsupported translation model: unknown"

