#!/usr/bin/env python3
"""Extract glossary candidates from source segments."""

from __future__ import annotations

import argparse
import collections
import re
from pathlib import Path

from common import TermItem, parse_segments, read_json, write_glossary_csv, write_json


STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "that",
    "this",
    "from",
    "into",
    "your",
    "you",
    "are",
    "was",
    "were",
    "will",
    "can",
    "not",
    "have",
    "has",
    "had",
    "its",
    "our",
    "their",
    "then",
    "than",
    "when",
    "where",
    "what",
    "which",
    "using",
}

TOKEN_RE = re.compile(r"[A-Za-z][A-Za-z0-9_\-/]{2,}")


def is_candidate(token: str) -> bool:
    lower = token.lower()
    if lower in STOPWORDS:
        return False
    if token.isdigit():
        return False
    return True


def extract_terms_from_texts(texts: list[str], top_k: int) -> list[TermItem]:
    counter: collections.Counter[str] = collections.Counter()

    for text in texts:
        for raw in TOKEN_RE.findall(text):
            token = raw.strip(".,:;()[]{}\"'`")
            if not token:
                continue
            if not is_candidate(token):
                continue
            counter[token] += 1

    ranked = counter.most_common(top_k)
    return [TermItem(source_term=term, target_term="", count=count) for term, count in ranked]


def main() -> int:
    parser = argparse.ArgumentParser(description="Extract glossary candidates from segments.")
    parser.add_argument("--segments", required=True, help="Segments JSON path")
    parser.add_argument("--top-k", type=int, default=80, help="Max number of glossary candidates")
    parser.add_argument("--terms-json-out", required=True, help="Terms JSON output path")
    parser.add_argument("--terms-csv-out", required=True, help="Terms CSV output path")
    args = parser.parse_args()

    raw_segments = read_json(Path(args.segments).resolve())
    segments = parse_segments(raw_segments)
    terms = extract_terms_from_texts([item.text for item in segments], top_k=max(1, args.top_k))

    write_json(Path(args.terms_json_out).resolve(), [item.__dict__ for item in terms])
    write_glossary_csv(Path(args.terms_csv_out).resolve(), terms)

    print(f"Extracted terms: {len(terms)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
