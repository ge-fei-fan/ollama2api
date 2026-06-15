from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Annotated, Any

import httpx
from fastapi import Depends

from app.core.config import Settings, get_settings


class OllamaError(RuntimeError):
    """Raised when Ollama cannot produce a usable response."""


class OllamaClient:
    def __init__(
        self,
        *,
        base_url: str,
        connect_timeout_seconds: float,
        request_timeout_seconds: float,
    ) -> None:
        self._base_url = base_url
        self._timeout = httpx.Timeout(
            request_timeout_seconds,
            connect=connect_timeout_seconds,
        )

    async def generate(self, *, model: str, prompt: str, temperature: float) -> str:
        payload = self._payload(
            model=model,
            prompt=prompt,
            temperature=temperature,
            stream=False,
        )
        async with httpx.AsyncClient(base_url=self._base_url, timeout=self._timeout) as client:
            try:
                response = await client.post("/api/generate", json=payload)
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                raise OllamaError(self._format_http_error(exc.response)) from exc
            except httpx.HTTPError as exc:
                raise OllamaError(f"Failed to reach Ollama: {exc}") from exc

        try:
            data = response.json()
        except ValueError as exc:
            raise OllamaError("Ollama returned invalid JSON") from exc

        translated = data.get("response")
        if not isinstance(translated, str):
            raise OllamaError("Ollama response did not include text")
        return translated.strip()

    async def stream_generate(
        self,
        *,
        model: str,
        prompt: str,
        temperature: float,
    ) -> AsyncIterator[str]:
        payload = self._payload(
            model=model,
            prompt=prompt,
            temperature=temperature,
            stream=True,
        )

        async with httpx.AsyncClient(base_url=self._base_url, timeout=self._timeout) as client:
            try:
                async with client.stream("POST", "/api/generate", json=payload) as response:
                    if response.status_code >= 400:
                        body = await response.aread()
                        message = body.decode("utf-8", errors="replace")
                        raise OllamaError(
                            f"Ollama returned HTTP {response.status_code}: {message}"
                        )

                    async for line in response.aiter_lines():
                        if not line:
                            continue
                        data = self._decode_stream_line(line)
                        if data.get("error"):
                            raise OllamaError(str(data["error"]))
                        chunk = data.get("response")
                        if isinstance(chunk, str) and chunk:
                            yield chunk
                        if data.get("done") is True:
                            break
            except httpx.HTTPError as exc:
                raise OllamaError(f"Failed to reach Ollama: {exc}") from exc

    @staticmethod
    def _payload(*, model: str, prompt: str, temperature: float, stream: bool) -> dict[str, Any]:
        return {
            "model": model,
            "prompt": prompt,
            "stream": stream,
            "options": {
                "temperature": temperature,
            },
        }

    @staticmethod
    def _decode_stream_line(line: str) -> dict[str, Any]:
        try:
            data = json.loads(line)
        except json.JSONDecodeError as exc:
            raise OllamaError("Ollama stream returned invalid JSON") from exc
        if not isinstance(data, dict):
            raise OllamaError("Ollama stream returned a non-object JSON value")
        return data

    @staticmethod
    def _format_http_error(response: httpx.Response) -> str:
        body = response.text.strip()
        if body:
            return f"Ollama returned HTTP {response.status_code}: {body}"
        return f"Ollama returned HTTP {response.status_code}"


def get_ollama_client(
    settings: Annotated[Settings, Depends(get_settings)],
) -> OllamaClient:
    return OllamaClient(
        base_url=settings.ollama_base_url,
        connect_timeout_seconds=settings.connect_timeout_seconds,
        request_timeout_seconds=settings.request_timeout_seconds,
    )

