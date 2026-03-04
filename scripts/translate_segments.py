#!/usr/bin/env python3
"""Translate segments with glossary lock."""

from __future__ import annotations

import argparse
import json
import os
import re
import time
from pathlib import Path
from urllib import error, request

from common import parse_glossary_map, parse_segments, read_json, write_json


def build_glossary_lock(text: str, glossary: dict[str, str]) -> tuple[str, dict[str, str]]:
    placeholders: dict[str, str] = {}
    protected = text

    for idx, source_term in enumerate(sorted(glossary.keys(), key=len, reverse=True)):
        if not source_term:
            continue
        pattern = re.compile(re.escape(source_term))
        placeholder = f"__TERM_{idx}__"
        replacement_count = len(pattern.findall(protected))
        if replacement_count == 0:
            continue
        protected = pattern.sub(placeholder, protected)
        target_term = glossary.get(source_term, "").strip() or source_term
        placeholders[placeholder] = target_term

    return protected, placeholders


def restore_glossary_lock(text: str, placeholders: dict[str, str]) -> str:
    restored = text
    for token, target in placeholders.items():
        restored = restored.replace(token, target)
    return restored


def call_openai_chat(prompt: str, model: str) -> str:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise ValueError("OPENAI_API_KEY is required when provider=openai")

    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    endpoint = f"{base_url}/chat/completions"
    payload = {
        "model": model,
        "temperature": 0,
        "messages": [
            {"role": "user", "content": prompt},
        ],
    }
    data = json.dumps(payload).encode("utf-8")
    req = request.Request(
        endpoint,
        data=data,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    last_error: Exception | None = None
    for _ in range(5):
        try:
            with request.urlopen(req, timeout=90) as resp:
                body = resp.read().decode("utf-8", errors="ignore")
                obj = json.loads(body)
                return str(obj["choices"][0]["message"]["content"]).strip()
        except Exception as exc:
            last_error = exc
            time.sleep(1.0)

    raise RuntimeError(f"OpenAI request failed: {last_error}")


def translate_text(
    source_text: str,
    source_lang: str,
    target_lang: str,
    provider: str,
    domain: str = "general",
) -> str:
    if provider == "mock":
        return f"[{target_lang}] {source_text}"
    if provider == "openai":
        model = os.getenv("FILETRANSLATOR_OPENAI_MODEL", os.getenv("COTRANSLATOR_OPENAI_MODEL", "gpt-4o-mini"))
        prompt = (
            f"Translate from {source_lang} to {target_lang}.\n"
            f"Domain: {domain}\n"
            "Rules:\n"
            "- Keep placeholders like __TERM_0__ exactly unchanged.\n"
            "- Keep numbers, URLs, and code-like tokens unchanged.\n"
            "- Return only translated text.\n\n"
            f"Source:\n{source_text}"
        )
        output = call_openai_chat(prompt, model=model)
        return output or source_text
    raise ValueError(f"Unsupported provider: {provider}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Translate segments using glossary lock.")
    parser.add_argument("--segments", required=True, help="Input segments JSON")
    parser.add_argument("--glossary", required=True, help="Translated glossary JSON")
    parser.add_argument("--source-lang", required=True, help="Source language code")
    parser.add_argument("--target-lang", required=True, help="Target language code")
    parser.add_argument("--domain", default="general", help="Domain hint")
    parser.add_argument("--provider", default="mock", help="Translator provider (default: mock)")
    parser.add_argument("--out", required=True, help="Output translated segments JSON")
    args = parser.parse_args()

    raw_segments = read_json(Path(args.segments).resolve())
    segments = parse_segments(raw_segments)

    raw_glossary = read_json(Path(args.glossary).resolve())
    if not isinstance(raw_glossary, list):
        raise ValueError("glossary must be a JSON list")
    glossary = parse_glossary_map(raw_glossary)

    output: list[dict[str, object]] = []
    for seg in segments:
        protected, locks = build_glossary_lock(seg.text, glossary)
        translated_core = translate_text(
            protected,
            args.source_lang,
            args.target_lang,
            args.provider,
            domain=args.domain,
        )
        translated_text = restore_glossary_lock(translated_core, locks)
        output.append(
            {
                "id": seg.id,
                "member": seg.member,
                "index_in_member": seg.index_in_member,
                "source_text": seg.text,
                "translated_text": translated_text,
            }
        )

    write_json(Path(args.out).resolve(), output)
    print(f"Translated segments: {len(output)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
