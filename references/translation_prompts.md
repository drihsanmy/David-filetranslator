# Translation Prompt Templates

## Glossary Translation Prompt

Translate each term into the target language.
Rules:
- Keep one-to-one mapping.
- Keep product names untranslated when appropriate.
- Return strict JSON array: [{"source_term":"...","target_term":"..."}]

## Segment Translation Prompt

Translate each segment into the target language using glossary lock.
Rules:
- Preserve placeholders, numbers, units, URLs, and code tokens.
- Enforce glossary mapping exactly.
- Keep sentence meaning complete and concise.
- Return strict JSON array ordered by id: [{"id":"...","translated_text":"..."}]

## QA Recheck Prompt

Given source segment, translated segment, and glossary, detect:
- term inconsistency
- missing translation
- changed numbers/units
- broken placeholders
Return issues in JSON.
