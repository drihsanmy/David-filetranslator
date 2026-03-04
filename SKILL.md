---
name: davids-filetranslator-skill
description: Translate enterprise documents with terminology-first workflow and formatting preservation for docx, xlsx, pptx, and pdf files. Use when asked to translate office documents, keep style/layout as much as possible, enforce glossary consistency, run QA checks, or produce bilingual translation artifacts.
---

# David's Filetranslator Skill

## Overview

Run a deterministic translation pipeline for office documents.
Extract content first, build and translate glossary, translate full text with glossary lock, then write back translated text while preserving original structure.

## Supported Formats

- `.docx`: supported with XML text extraction and writeback
- `.xlsx`: supported through `sharedStrings.xml` extraction and writeback
- `.pptx`: supported with slide text extraction and writeback
- `.pdf`: extraction depends on environment (text PDF with `pypdf` works best; scanned PDFs need OCR)

## Workflow

1. Parse file and emit `segments.json` with stable location IDs.
2. Extract key terms and build `glossary.csv`.
3. Translate glossary first.
4. Translate segments with glossary lock.
5. Write back translated content to output document.
6. Run QA checks and output `qa_report.json`.

## Quick Start

```bash
python3 scripts/run_pipeline.py \
  --input /path/to/file.docx \
  --source-lang en \
  --target-lang zh \
  --domain "AI infra" \
  --output-dir /tmp/david-filetranslator-output
```

Outputs:

- `segments.json`: extracted segments with location metadata
- `glossary.csv`: source terms and target terms
- `translated_segments.json`: translated segments
- `qa_report.json`: consistency and coverage checks
- `translated_<original-name>.<ext>`: translated document output

## Glossary Lock Rules

- Translate glossary before full-text translation.
- Keep one source term mapped to exactly one target term.
- Preserve placeholders, numbers, URLs, and code tokens.
- If a glossary target term is missing, keep source term and flag in QA.

## PDF Rules

- Prefer text PDF path (`pypdf`) when available.
- For scanned PDFs, run OCR before this skill.
- If writeback cannot preserve layout safely, output sidecar translation and note the limitation explicitly.

## Translator Adapter

Default provider is `mock` for pipeline testing.
Built-in real provider: `openai`.

Set environment variables before using `--provider openai`:

- `OPENAI_API_KEY`: required
- `OPENAI_BASE_URL`: optional (default `https://api.openai.com/v1`)
- `FILETRANSLATOR_OPENAI_MODEL`: optional (default `gpt-4o-mini`)
- `COTRANSLATOR_OPENAI_MODEL`: legacy fallback (still supported)

## Resources

- `scripts/run_pipeline.py`: end-to-end orchestrator
- `scripts/parse_document.py`: format-specific extraction
- `scripts/extract_terms.py`: key term extraction heuristics
- `scripts/translate_terms.py`: glossary translation step
- `scripts/translate_segments.py`: glossary-locked segment translation
- `scripts/writeback_office.py`: writeback for docx/xlsx/pptx
- `scripts/writeback_pdf.py`: fallback writeback path for pdf
- `scripts/qa_check.py`: translation coverage and consistency checks
- `references/glossary_policy.md`: glossary governance
- `references/format_limits.md`: known format limitations
- `references/translation_prompts.md`: prompt templates for model adapters
