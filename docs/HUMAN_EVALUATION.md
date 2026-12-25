# MixBench Human Evaluation Guide

## Purpose

Human ratings provide a reference point for evaluating whether the optional LLM judge tracks reviewer assessments. They do not automatically establish benchmark validity. Use reviewers competent in the relevant languages and code-switching practices.

## Annotation procedure

1. Generate one review file per reviewer with `mixbench annotation-template`.
2. Assign pseudonymous reviewer IDs such as `reviewer-01`; do not record names, email addresses, or other direct identifiers.
3. Review each prompt and response independently. Do not show the LLM judge score to reviewers.
4. Rate all four dimensions from 1 to 5 using the anchors below.
5. Add applicable error labels. Leave `errors` as an empty list when none apply.
6. Keep the prompt and response text in the generated template unchanged.
7. Combine completed reviewer JSONL files into one file before calibration. Keep one annotation per reviewer, case ID, and variant.

At least two independent reviewers are recommended for estimating inter-annotator agreement. One reviewer is sufficient for a preliminary judge-versus-human comparison, but cannot establish reviewer agreement.

## Rating dimensions

Use the full context of the request and task. A score of 3 means mixed/adequate performance, not a pass.

| Score | General anchor |
|---|---|
| 1 | Very poor: fails the dimension substantially |
| 2 | Poor: major issues, only limited success |
| 3 | Adequate: partially succeeds, noticeable limitations |
| 4 | Good: succeeds with minor issues |
| 5 | Excellent: fully succeeds with no material issue |

- **correctness:** factual and task-specific correctness, using the reference answer and expected concepts as guidance rather than exact wording requirements.
- **instruction_following:** whether the response follows the user's requested task, constraints, and format.
- **naturalness:** whether the language sounds natural for the requested language or code-mixed context.
- **fluency:** clarity, coherence, grammar, and readability.

An English response is acceptable unless the prompt requests a particular language. Do not penalize a response merely because it uses English; assess language choice against the user's request and conversational context. Do not equate transliteration or a particular script choice with an error unless it harms understanding or conflicts with the prompt.

## Error labels

- `intent_misread`: misunderstands what the user is asking.
- `instruction_ignored`: misses an explicit instruction or constraint.
- `factual_error`: contains a material factual or reasoning error.
- `language_mismatch`: uses a language/script contrary to the prompt or context.
- `unnatural_mixing`: code-switching is confusing or unnatural enough to affect communication.

Select all labels that genuinely apply. Avoid using a label for minor stylistic preferences.

## Annotation record

Each completed JSONL line must contain:

```json
{
  "case_id": "te-en-001",
  "variant": "mixed",
  "annotator_id": "reviewer-01",
  "scores": {
    "correctness": 4,
    "instruction_following": 5,
    "naturalness": 4,
    "fluency": 4
  },
  "errors": [],
  "notes": "Optional rationale"
}
```

Valid variants are `english` and `mixed`. Scores must be integers from 1 to 5. Notes are optional. The same reviewer must not submit duplicate ratings for the same case and variant.

## Calibration statistics

MixBench compares each judge score with the median human score for the same case and variant, rounded to the nearest integer. It reports mean absolute error (lower is better), exact agreement, within-one agreement, and quadratic-weighted Cohen's kappa (higher is generally better). It also reports pairwise reviewer agreement per dimension.

For error labels, human consensus is a strict majority of reviewers who rated that item. Precision, recall, and F1 compare the judge's labels with that consensus. Undefined statistics are reported as `null`, not zero.

These statistics depend on dataset size, task mix, language coverage, and reviewer expertise. Report sample sizes and annotation coverage alongside conclusions. Do not claim statistical validation from a small convenience sample. Resolve substantial reviewer disagreements through discussion or adjudication before publishing a gold dataset.
