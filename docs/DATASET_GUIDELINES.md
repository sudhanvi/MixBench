# Dataset Guidelines

A small, reviewed dataset is more useful than a large collection of uncertain translations.

## Pair construction
- Define the user intent, then write a natural code-mixed version with equivalent intent.
- Preserve constraints, entities, politeness, and task difficulty.
- Avoid word-for-word translation where it sounds unnatural.
- Include relevant patterns: transliteration, native script, mixed script, and English technical vocabulary.
- Do not make the English version systematically easier or more explicit.

## Recommended metadata
As the corpus grows, consider dialect/region, script, transliteration style, source/collection method, privacy-preserving annotator IDs, review status, task difficulty, ambiguity, cultural context, and safety tags.

## Review process
1. Have a fluent speaker review naturalness and equivalence.
2. Seek a second independent review where practical.
3. Adjudicate disagreement and retain notes for ambiguity.
4. Keep evaluation splits separate where needed.
5. Version the dataset and document annotation changes.

## Ethics and limitations
Do not include private messages or identifying/sensitive personal data without a lawful basis and informed consent. Avoid treating one regional variety as the only correct form.

The bundled `data/starter.jsonl` records are illustrative engineering fixtures, not native-speaker-validated research data.
