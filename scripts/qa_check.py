#!/usr/bin/env python3
"""Run basic QA checks for translated segments."""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from common import parse_glossary_map, read_json, write_json


NUMBER_RE = re.compile(r"\d+(?:\.\d+)?")


def extract_numbers(text: str) -> list[str]:
    return NUMBER_RE.findall(text)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run QA checks for translation artifacts.")
    parser.add_argument("--translated-segments", required=True, help="Translated segments JSON")
    parser.add_argument("--glossary", required=True, help="Translated glossary JSON")
    parser.add_argument("--out", required=True, help="QA JSON output path")
    args = parser.parse_args()

    translated_segments = read_json(Path(args.translated_segments).resolve())
    glossary_raw = read_json(Path(args.glossary).resolve())

    if not isinstance(translated_segments, list):
        raise ValueError("translated-segments must be a JSON list")
    if not isinstance(glossary_raw, list):
        raise ValueError("glossary must be a JSON list")

    glossary = parse_glossary_map(glossary_raw)

    issues: list[dict[str, object]] = []
    translated_count = 0

    for item in translated_segments:
        seg_id = str(item.get("id", ""))
        source = str(item.get("source_text", ""))
        translated = str(item.get("translated_text", ""))

        if translated.strip():
            translated_count += 1
        else:
            issues.append({"id": seg_id, "type": "missing_translation", "detail": "Translated text is empty"})

        if extract_numbers(source) != extract_numbers(translated):
            issues.append(
                {
                    "id": seg_id,
                    "type": "number_mismatch",
                    "detail": "Numbers differ between source and translation",
                }
            )

        for source_term, target_term in glossary.items():
            if not source_term or not target_term:
                continue
            if source_term in source and target_term not in translated:
                issues.append(
                    {
                        "id": seg_id,
                        "type": "glossary_inconsistency",
                        "detail": f"Expected target term '{target_term}' for source term '{source_term}'",
                    }
                )

    report = {
        "segment_total": len(translated_segments),
        "segment_translated": translated_count,
        "coverage_ratio": translated_count / len(translated_segments) if translated_segments else 0.0,
        "issue_count": len(issues),
        "issues": issues,
    }

    write_json(Path(args.out).resolve(), report)
    print(f"QA issues: {len(issues)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
