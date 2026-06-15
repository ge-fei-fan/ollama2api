from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse

from app.core.config import Settings, get_settings
from app.core.security import require_api_key
from app.models.translation import TranslateRequest, TranslateResponse
from app.services.ollama import OllamaClient, OllamaError, get_ollama_client
from app.services.prompts import build_translation_prompt

router = APIRouter(prefix="/v1", tags=["translation"])


def _sse_event(event: str, data: dict[str, Any]) -> str:
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return f"event: {event}\ndata: {payload}\n\n"


def _resolve_model(request: TranslateRequest, settings: Settings) -> str:
    model = request.model or settings.default_translation_model
    if model not in settings.translation_models:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported translation model: {model}",
        )
    return model


def _resolve_target_language(request: TranslateRequest, settings: Settings) -> str:
    return request.target_language or settings.default_target_language


async def _translation_event_stream(
    *,
    client: OllamaClient,
    model: str,
    prompt: str,
    target_language: str,
) -> AsyncIterator[str]:
    try:
        async for chunk in client.stream_generate(
            model=model,
            prompt=prompt,
            temperature=0.0,
        ):
            if chunk:
                yield _sse_event("delta", {"text": chunk})
        yield _sse_event(
            "done",
            {
                "model": model,
                "source_language": "auto",
                "target_language": target_language,
            },
        )
    except OllamaError as exc:
        yield _sse_event("error", {"message": str(exc)})


@router.post(
    "/translate",
    dependencies=[Depends(require_api_key)],
    response_model=None,
    summary="Translate text with an Ollama model",
)
async def translate(
    request: TranslateRequest,
    settings: Settings = Depends(get_settings),
    client: OllamaClient = Depends(get_ollama_client),
) -> TranslateResponse | StreamingResponse:
    model = _resolve_model(request, settings)
    target_language = _resolve_target_language(request, settings)
    prompt = build_translation_prompt(
        source_text=request.text,
        target_language=target_language,
    )

    if request.stream:
        return StreamingResponse(
            _translation_event_stream(
                client=client,
                model=model,
                prompt=prompt,
                target_language=target_language,
            ),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            },
        )

    try:
        translation = await client.generate(
            model=model,
            prompt=prompt,
            temperature=0.0,
        )
    except OllamaError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc

    return TranslateResponse(
        model=model,
        source_language="auto",
        target_language=target_language,
        translation=translation,
    )

