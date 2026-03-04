#!/usr/bin/env python3
"""Write translated segments back to docx/xlsx/pptx files."""

from __future__ import annotations

import argparse
import zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

from common import detect_format, read_json


def local_name(tag: str) -> str:
    if "}" in tag:
        return tag.split("}", 1)[1]
    return tag


def iter_text_elements(root: ET.Element):
    for node in root.iter():
        if local_name(node.tag) == "t":
            yield node


def build_member_map(translated_segments: list[dict[str, object]]) -> dict[str, dict[int, str]]:
    member_map: dict[str, dict[int, str]] = defaultdict(dict)
    for seg in translated_segments:
        member = str(seg.get("member", ""))
        index_in_member = int(seg.get("index_in_member", 0))
        translated_text = str(seg.get("translated_text", ""))
        if member:
            member_map[member][index_in_member] = translated_text
    return dict(member_map)


def patch_xml_text(xml_bytes: bytes, replacement_map: dict[int, str]) -> bytes:
    root = ET.fromstring(xml_bytes)

    local_index = 0
    for node in iter_text_elements(root):
        current = (node.text or "")
        if not current.strip():
            continue
        if local_index in replacement_map:
            node.text = replacement_map[local_index]
        local_index += 1

    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def writeback_office(input_file: Path, translated_segments: list[dict[str, object]], output_file: Path) -> int:
    member_map = build_member_map(translated_segments)
    patched_members = 0

    with zipfile.ZipFile(input_file, "r") as zin:
        infos = zin.infolist()
        with zipfile.ZipFile(output_file, "w") as zout:
            for info in infos:
                original = zin.read(info.filename)
                if info.filename in member_map:
                    try:
                        patched = patch_xml_text(original, member_map[info.filename])
                        zout.writestr(info, patched)
                        patched_members += 1
                    except ET.ParseError:
                        zout.writestr(info, original)
                else:
                    zout.writestr(info, original)

    return patched_members


def main() -> int:
    parser = argparse.ArgumentParser(description="Write translated segments back to office document.")
    parser.add_argument("--input", required=True, help="Input office file")
    parser.add_argument("--translated-segments", required=True, help="Translated segments JSON")
    parser.add_argument("--output", required=True, help="Output translated office file")
    args = parser.parse_args()

    input_file = Path(args.input).resolve()
    fmt = detect_format(input_file)
    if fmt not in {"docx", "xlsx", "pptx"}:
        raise ValueError("writeback_office supports only docx/xlsx/pptx")

    translated_segments = read_json(Path(args.translated_segments).resolve())
    if not isinstance(translated_segments, list):
        raise ValueError("translated-segments must be a JSON list")

    output = Path(args.output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    patched = writeback_office(input_file, translated_segments, output)

    print(f"Patched XML members: {patched}")
    print(f"Output file: {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
