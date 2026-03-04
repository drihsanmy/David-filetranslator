#!/usr/bin/env python3
"""Fallback writer for translated PDF content."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from common import read_json


def main() -> int:
    parser = argparse.ArgumentParser(description="Fallback PDF writeback.")
    parser.add_argument("--input", required=True, help="Input PDF path")
    parser.add_argument("--translated-segments", required=True, help="Translated segments JSON")
    parser.add_argument("--output", required=True, help="Output PDF path (copied from source)")
    parser.add_argument("--sidecar", required=True, help="Output sidecar markdown path")
    args = parser.parse_args()

    input_file = Path(args.input).resolve()
    output_file = Path(args.output).resolve()
    sidecar = Path(args.sidecar).resolve()

    translated_segments = read_json(Path(args.translated_segments).resolve())
    if not isinstance(translated_segments, list):
        raise ValueError("translated-segments must be a JSON list")

    output_file.parent.mkdir(parents=True, exist_ok=True)
    sidecar.parent.mkdir(parents=True, exist_ok=True)

    # Keep original PDF unchanged to avoid corrupting layout.
    shutil.copy2(input_file, output_file)

    lines: list[str] = []
    lines.append("# PDF Translation Sidecar")
    lines.append("")
    lines.append("The original PDF is copied unchanged.")
    lines.append("Use this sidecar for translated text review or manual re-typesetting.")
    lines.append("")
    for item in translated_segments:
        seg_id = str(item.get("id", ""))
        member = str(item.get("member", ""))
        source = str(item.get("source_text", ""))
        translated = str(item.get("translated_text", ""))
        lines.append(f"## {seg_id} ({member})")
        lines.append(f"- Source: {source}")
        lines.append(f"- Translated: {translated}")
        lines.append("")

    sidecar.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Output PDF (copied): {output_file}")
    print(f"Sidecar: {sidecar}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
