from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()


def _csv_env(name: str, default: str) -> tuple[str, ...]:
    raw = os.getenv(name, default)
    return tuple(item.strip() for item in raw.split(",") if item.strip())


@dataclass(frozen=True)
class Settings:
    api_keys: tuple[str, ...]
    ollama_base_url: str
    default_translation_model: str
    translation_models: tuple[str, ...]
    default_target_language: str
    connect_timeout_seconds: float
    request_timeout_seconds: float


@lru_cache
def get_settings() -> Settings:
    default_model = os.getenv("DEFAULT_TRANSLATION_MODEL", "transgemma4b").strip() or "transgemma4b"
    configured_models = _csv_env("TRANSLATION_MODELS", default_model)
    models = configured_models or (default_model,)
    if default_model and default_model not in models:
        models = (default_model, *models)

    return Settings(
        api_keys=_csv_env("API_KEYS", "local-dev-key"),
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/"),
        default_translation_model=default_model,
        translation_models=models,
        default_target_language=os.getenv("DEFAULT_TARGET_LANGUAGE", "zh-CN").strip() or "zh-CN",
        connect_timeout_seconds=float(os.getenv("CONNECT_TIMEOUT_SECONDS", "10")),
        request_timeout_seconds=float(os.getenv("REQUEST_TIMEOUT_SECONDS", "180")),
    )
