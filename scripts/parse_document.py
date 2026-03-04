#!/usr/bin/env python3
"""Extract translatable segments from docx/xlsx/pptx/pdf."""

from __future__ import annotations

import argparse
import fnmatch
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Iterable

from common import Segment, detect_format, serialize_segments, write_json


def local_name(tag: str) -> str:
    if "}" in tag:
        return tag.split("}", 1)[1]
    return tag


def iter_text_elements(root: ET.Element) -> Iterable[ET.Element]:
    for node in root.iter():
        if local_name(node.tag) == "t":
            yield node


def select_members(fmt: str, names: list[str]) -> list[str]:
    if fmt == "docx":
        patterns = ["word/document.xml", "word/header*.xml", "word/footer*.xml"]
    elif fmt == "pptx":
        patterns = ["ppt/slides/slide*.xml"]
    elif fmt == "xlsx":
        patterns = ["xl/sharedStrings.xml"]
    else:
        return []

    selected: list[str] = []
    for name in names:
        if any(fnmatch.fnmatch(name, pattern) for pattern in patterns):
            selected.append(name)
    selected.sort()
    return selected


def extract_office_segments(path: Path, fmt: str) -> tuple[list[Segment], list[str]]:
    segments: list[Segment] = []
    notes: list[str] = []

    with zipfile.ZipFile(path, "r") as zf:
        members = select_members(fmt, zf.namelist())
        if not members:
            notes.append("No supported XML members found for extraction.")
            return segments, notes

        running_index = 1
        for member in members:
            xml_bytes = zf.read(member)
            try:
                root = ET.fromstring(xml_bytes)
            except ET.ParseError:
                notes.append(f"Failed to parse XML member: {member}")
                continue

            local_index = 0
            for element in iter_text_elements(root):
                text = (element.text or "").strip()
                if not text:
                    continue
                seg = Segment(
                    id=f"S{running_index}",
                    text=text,
                    member=member,
                    index_in_member=local_index,
                )
                segments.append(seg)
                local_index += 1
                running_index += 1

    return segments, notes


def extract_pdf_segments(path: Path) -> tuple[list[Segment], list[str]]:
    notes: list[str] = []
    segments: list[Segment] = []

    try:
        import pypdf  # type: ignore
    except Exception:
        notes.append("pypdf is not installed. Install it for text PDF extraction.")
        notes.append("For scanned PDFs, run OCR before translation.")
        return segments, notes

    reader = pypdf.PdfReader(str(path))
    running = 1
    for page_index, page in enumerate(reader.pages):
        text = (page.extract_text() or "").strip()
        if not text:
            continue
        chunks = [line.strip() for line in text.splitlines() if line.strip()]
        for chunk_index, chunk in enumerate(chunks):
            segments.append(
                Segment(
                    id=f"S{running}",
                    text=chunk,
                    member=f"pdf/page-{page_index + 1}",
                    index_in_member=chunk_index,
                )
            )
            running += 1

    if not segments:
        notes.append("PDF parsing returned no text. File may be scanned/image-based.")

    return segments, notes


def parse_document(input_file: Path) -> tuple[list[Segment], dict[str, object]]:
    fmt = detect_format(input_file)

    if fmt in {"docx", "xlsx", "pptx"}:
        segments, notes = extract_office_segments(input_file, fmt)
    else:
        segments, notes = extract_pdf_segments(input_file)

    meta = {
        "input_file": str(input_file),
        "format": fmt,
        "segment_count": len(segments),
        "notes": notes,
    }
    return segments, meta


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract translatable segments from document.")
    parser.add_argument("--input", required=True, help="Input document path")
    parser.add_argument("--segments-out", required=True, help="Output JSON path for segments")
    parser.add_argument("--meta-out", required=True, help="Output JSON path for extraction metadata")
    args = parser.parse_args()

    input_file = Path(args.input).resolve()
    segments, meta = parse_document(input_file)

    write_json(Path(args.segments_out).resolve(), serialize_segments(segments))
    write_json(Path(args.meta_out).resolve(), meta)

    print(f"Extracted segments: {len(segments)}")
    print(f"Format: {meta['format']}")
    if meta["notes"]:
        print("Notes:")
        for note in meta["notes"]:
            print(f"- {note}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
