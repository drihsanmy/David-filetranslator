#!/usr/bin/env python3
"""Run David's Filetranslator end-to-end pipeline."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from common import (  # noqa: E402
    TermItem,
    detect_format,
    ensure_dir,
    parse_glossary_map,
    serialize_segments,
    write_glossary_csv,
    write_json,
)
from extract_terms import extract_terms_from_texts  # noqa: E402
from parse_document import parse_document  # noqa: E402
from translate_segments import (  # noqa: E402
    build_glossary_lock,
    restore_glossary_lock,
    translate_text,
)
from translate_terms import load_override_map, translate_term  # noqa: E402
from writeback_office import writeback_office  # noqa: E402


def translated_output_name(input_file: Path) -> str:
    return f"translated_{input_file.name}"


def write_pdf_sidecar(output_pdf: Path, translated_segments: list[dict[str, object]]) -> Path:
    sidecar = output_pdf.with_suffix(".translation.md")
    lines: list[str] = []
    lines.append("# PDF Translation Sidecar")
    lines.append("")
    lines.append("Original PDF is preserved. Translation lines are listed below.")
    lines.append("")
    for item in translated_segments:
        lines.append(f"## {item.get('id', '')} ({item.get('member', '')})")
        lines.append(f"- Source: {item.get('source_text', '')}")
        lines.append(f"- Translated: {item.get('translated_text', '')}")
        lines.append("")
    sidecar.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return sidecar


def run_qa(translated_segments_path: Path, glossary_path: Path, qa_out: Path) -> None:
    cmd = [
        sys.executable,
        str(SCRIPT_DIR / "qa_check.py"),
        "--translated-segments",
        str(translated_segments_path),
        "--glossary",
        str(glossary_path),
        "--out",
        str(qa_out),
    ]
    subprocess.run(cmd, check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run David's Filetranslator pipeline.")
    parser.add_argument("--input", required=True, help="Input document path (.docx/.xlsx/.pptx/.pdf)")
    parser.add_argument("--source-lang", required=True, help="Source language code")
    parser.add_argument("--target-lang", required=True, help="Target language code")
    parser.add_argument("--domain", default="general", help="Domain hint for glossary and prompts")
    parser.add_argument("--top-k-terms", type=int, default=80, help="Number of glossary candidates")
    parser.add_argument("--provider", default="mock", help="Translator provider (default: mock)")
    parser.add_argument("--override-map", default="", help="Optional JSON map source->target")
    parser.add_argument("--output-dir", required=True, help="Output directory")
    args = parser.parse_args()

    input_file = Path(args.input).resolve()
    fmt = detect_format(input_file)

    output_dir = Path(args.output_dir).resolve()
    ensure_dir(output_dir)

    segments_path = output_dir / "segments.json"
    extraction_meta_path = output_dir / "extraction_meta.json"
    glossary_candidates_json = output_dir / "glossary_candidates.json"
    glossary_candidates_csv = output_dir / "glossary_candidates.csv"
    glossary_translated_json = output_dir / "glossary_translated.json"
    glossary_translated_csv = output_dir / "glossary_translated.csv"
    translated_segments_path = output_dir / "translated_segments.json"
    qa_report_path = output_dir / "qa_report.json"
    translated_output = output_dir / translated_output_name(input_file)

    # Step 1. Parse
    segments, extraction_meta = parse_document(input_file)
    write_json(segments_path, serialize_segments(segments))
    extraction_meta["domain"] = args.domain
    extraction_meta["pipeline_started_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
    write_json(extraction_meta_path, extraction_meta)

    # Step 2. Extract terms
    candidates = extract_terms_from_texts([item.text for item in segments], top_k=max(1, args.top_k_terms))
    write_json(glossary_candidates_json, [item.__dict__ for item in candidates])
    write_glossary_csv(glossary_candidates_csv, candidates)

    # Step 3. Translate terms
    overrides = load_override_map(Path(args.override_map).resolve() if args.override_map else None)
    translated_terms: list[TermItem] = []
    for item in candidates:
        target_term = overrides.get(item.source_term) or translate_term(
            item.source_term,
            args.target_lang,
            args.provider,
            source_lang=args.source_lang,
            domain=args.domain,
        )
        translated_terms.append(TermItem(source_term=item.source_term, target_term=target_term, count=item.count))
    write_json(glossary_translated_json, [item.__dict__ for item in translated_terms])
    write_glossary_csv(glossary_translated_csv, translated_terms)

    glossary_map = parse_glossary_map([item.__dict__ for item in translated_terms])

    # Step 4. Translate segments
    translated_segments: list[dict[str, object]] = []
    for seg in segments:
        protected, locks = build_glossary_lock(seg.text, glossary_map)
        core = translate_text(
            protected,
            args.source_lang,
            args.target_lang,
            args.provider,
            domain=args.domain,
        )
        final_text = restore_glossary_lock(core, locks)
        translated_segments.append(
            {
                "id": seg.id,
                "member": seg.member,
                "index_in_member": seg.index_in_member,
                "source_text": seg.text,
                "translated_text": final_text,
            }
        )
    write_json(translated_segments_path, translated_segments)

    # Step 5. Writeback
    if fmt in {"docx", "xlsx", "pptx"}:
        writeback_office(input_file, translated_segments, translated_output)
        pdf_sidecar = None
    else:
        shutil.copy2(input_file, translated_output)
        pdf_sidecar = write_pdf_sidecar(translated_output, translated_segments)

    # Step 6. QA
    run_qa(translated_segments_path, glossary_translated_json, qa_report_path)

    summary = {
        "input_file": str(input_file),
        "output_file": str(translated_output),
        "pdf_sidecar": str(pdf_sidecar) if pdf_sidecar else None,
        "format": fmt,
        "segment_count": len(segments),
        "term_count": len(translated_terms),
        "provider": args.provider,
        "source_lang": args.source_lang,
        "target_lang": args.target_lang,
        "output_dir": str(output_dir),
    }
    write_json(output_dir / "summary.json", summary)

    print(f"Output directory: {output_dir}")
    print(f"Translated file: {translated_output}")
    print(f"Segments: {len(segments)}")
    print(f"Glossary terms: {len(translated_terms)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
