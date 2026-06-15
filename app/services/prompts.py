from __future__ import annotations


def build_translation_prompt(*, source_text: str, target_language: str) -> str:
    return f"""You are a professional translation engine.
Automatically detect the source language.
Translate the source text into {target_language}.
Return only the translated text. Do not include explanations, labels, Markdown, or quotes.

Source text:
<source>
{source_text}
</source>
"""

