#!/usr/bin/env python3
"""Translate glossary terms before full document translation."""

from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path
from urllib import error, request

from common import TermItem, read_json, write_glossary_csv, write_json


def load_override_map(path: Path | None) -> dict[str, str]:
    if path is None:
        return {}
    raw = read_json(path)
    if not isinstance(raw, dict):
        raise ValueError("Override glossary JSON must be an object mapping source->target")
    return {str(k): str(v) for k, v in raw.items()}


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
            with request.urlopen(req, timeout=60) as resp:
                body = resp.read().decode("utf-8", errors="ignore")
                obj = json.loads(body)
                content = obj["choices"][0]["message"]["content"]
                return str(content).strip()
        except Exception as exc:
            last_error = exc
            time.sleep(1.0)

    raise RuntimeError(f"OpenAI request failed: {last_error}")


def normalize_term_output(text: str) -> str:
    normalized = text.strip()
    if normalized.startswith('"') and normalized.endswith('"') and len(normalized) >= 2:
        normalized = normalized[1:-1].strip()
    return normalized


def translate_term(
    source: str,
    target_lang: str,
    provider: str,
    source_lang: str = "auto",
    domain: str = "general",
) -> str:
    if provider == "mock":
        return source
    if provider == "openai":
        model = os.getenv("FILETRANSLATOR_OPENAI_MODEL", os.getenv("COTRANSLATOR_OPENAI_MODEL", "gpt-4o-mini"))
        prompt = (
            f"Translate this term from {source_lang} to {target_lang}.\n"
            f"Domain: {domain}\n"
            f"Term: {source}\n"
            "Return only translated term."
        )
        translated = call_openai_chat(prompt, model=model)
        return normalize_term_output(translated) or source
    raise ValueError(f"Unsupported provider: {provider}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Translate glossary terms.")
    parser.add_argument("--terms-json", required=True, help="Input terms JSON from extract_terms.py")
    parser.add_argument("--source-lang", default="auto", help="Source language code")
    parser.add_argument("--target-lang", required=True, help="Target language code")
    parser.add_argument("--domain", default="general", help="Domain hint")
    parser.add_argument("--provider", default="mock", help="Translator provider (default: mock)")
    parser.add_argument("--override-map", default="", help="Optional JSON map source->target")
    parser.add_argument("--terms-out-json", required=True, help="Output translated terms JSON")
    parser.add_argument("--terms-out-csv", required=True, help="Output translated glossary CSV")
    args = parser.parse_args()

    raw_terms = read_json(Path(args.terms_json).resolve())
    if not isinstance(raw_terms, list):
        raise ValueError("terms-json must be a JSON list")

    overrides = load_override_map(Path(args.override_map).resolve() if args.override_map else None)

    translated: list[TermItem] = []
    for item in raw_terms:
        source_term = str(item.get("source_term", "")).strip()
        if not source_term:
            continue
        count = int(item.get("count", 0))
        target_term = overrides.get(source_term) or translate_term(
            source_term,
            args.target_lang,
            args.provider,
            source_lang=args.source_lang,
            domain=args.domain,
        )
        translated.append(TermItem(source_term=source_term, target_term=target_term, count=count))

    write_json(Path(args.terms_out_json).resolve(), [item.__dict__ for item in translated])
    write_glossary_csv(Path(args.terms_out_csv).resolve(), translated)

    print(f"Translated terms: {len(translated)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
