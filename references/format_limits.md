# Format Limits

## DOCX

- Supported: paragraph/run text replacement in common document/header/footer files.
- Risk: very complex fields, embedded objects, and tracked changes may need custom handling.

## XLSX

- Supported: shared strings replacement.
- Risk: inline strings not using sharedStrings may not be covered.

## PPTX

- Supported: slide text replacement in common `a:t` nodes.
- Risk: auto-fit behavior may change visual line breaks for longer translations.

## PDF

- Supported: text extraction when PDF has machine-readable text and `pypdf` exists.
- Risk: scanned PDFs require OCR first; visual fidelity writeback is limited.

## General

- Preserve placeholders, numbers, URLs, and code spans.
- For high-stakes output, run human review after QA report.
