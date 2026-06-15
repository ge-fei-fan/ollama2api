from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class TranslateRequest(BaseModel):
    text: str = Field(..., description="Source text to translate.")
    target_language: str | None = Field(
        default=None,
        description="Target language code or name. Defaults to the service setting.",
    )
    stream: bool = Field(
        default=True,
        description="Return Server-Sent Events when true, otherwise return a JSON object.",
    )
    model: str | None = Field(
        default=None,
        description="Configured Ollama model name. Defaults to the translation model setting.",
    )

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("text must not be blank")
        return stripped

    @field_validator("target_language")
    @classmethod
    def target_language_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("target_language must not be blank")
        return stripped

    @field_validator("model")
    @classmethod
    def model_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("model must not be blank")
        return stripped


class TranslateResponse(BaseModel):
    model: str
    source_language: Literal["auto"] = "auto"
    target_language: str
    translation: str

