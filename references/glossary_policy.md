# Glossary Policy

## Goal

Maintain term consistency across the full document translation.

## Term Priority

1. Product and feature names
2. Technical standards and protocol names
3. Business process terms
4. Domain abbreviations and acronyms

## Mapping Rules

- One source term maps to one target term.
- Keep original casing behavior where possible.
- Keep trademark/product names untranslated when required.
- Avoid translating code identifiers unless explicitly requested.

## Conflict Handling

- If one source term has multiple target candidates, choose one and record reason.
- If term is ambiguous, keep source term and tag for human review.

## QA Gate

- Fail QA if a mapped source term appears in translated text where target term should be used.
- Fail QA if glossary term has empty target translation.
