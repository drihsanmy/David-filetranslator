#!/usr/bin/env python3
"""Shared types and helpers for David's Filetranslator scripts."""

from __future__ import annotations

import csv
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


SUPPORTED_FORMATS = {"docx", "xlsx", "pptx", "pdf"}


@dataclass
class Segment:
    id: str
    text: str
    member: str
    index_in_member: int


@dataclass
class TermItem:
    source_term: str
    target_term: str
    count: int


def detect_format(path: Path) -> str:
    ext = path.suffix.lower().lstrip(".")
    if ext not in SUPPORTED_FORMATS:
        raise ValueError(f"Unsupported file format: .{ext}")
    return ext


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def compact_spaces(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def write_json(path: Path, data: object) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def read_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def serialize_segments(segments: Iterable[Segment]) -> list[dict[str, object]]:
    return [asdict(item) for item in segments]


def parse_segments(raw: Iterable[dict[str, object]]) -> list[Segment]:
    items: list[Segment] = []
    for obj in raw:
        items.append(
            Segment(
                id=str(obj.get("id", "")),
                text=str(obj.get("text", "")),
                member=str(obj.get("member", "")),
                index_in_member=int(obj.get("index_in_member", 0)),
            )
        )
    return items


def write_glossary_csv(path: Path, terms: list[TermItem]) -> None:
    with path.open("w", encoding="utf-8", newline="") as fp:
        writer = csv.writer(fp)
        writer.writerow(["source_term", "target_term", "count"])
        for item in terms:
            writer.writerow([item.source_term, item.target_term, item.count])


def parse_glossary_map(raw_terms: list[dict[str, object]]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for item in raw_terms:
        source = str(item.get("source_term", "")).strip()
        target = str(item.get("target_term", "")).strip()
        if source:
            mapping[source] = target
    return mapping
