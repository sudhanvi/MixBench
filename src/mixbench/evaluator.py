"""Paired evaluation and aggregate gap calculation."""

from collections import defaultdict
from dataclasses import asdict
from typing import Any

from mixbench.metrics import concept_coverage
from mixbench.providers.base import ModelProvider
from mixbench.schema import PairedExample


def evaluate(
    examples: list[PairedExample],
    provider: ModelProvider,
    max_gap: float | None = None,
) -> dict[str, Any]:
    """Run English and mixed variants.

    Gap = English mean - code-mixed mean. Positive means lower lexical coverage
    on code-mixed prompts. The score is only a lexical proxy.
    """
    rows: list[dict[str, Any]] = []
    grouped: dict[str, dict[str, list[float]]] = defaultdict(
        lambda: {"english": [], "mixed": []}
    )

    for item in examples:
        english_response = provider.generate(item.english_prompt)
        mixed_response = provider.generate(item.mixed_prompt)
        english_score = concept_coverage(english_response, item.expected_concepts)
        mixed_score = concept_coverage(mixed_response, item.expected_concepts)
        grouped[item.language_pair]["english"].append(english_score)
        grouped[item.language_pair]["mixed"].append(mixed_score)
        row = asdict(item)
        row["expected_concepts"] = list(item.expected_concepts)
        row.update({
            "provider": provider.name,
            "english_response": english_response,
            "mixed_response": mixed_response,
            "english_score": round(english_score, 4),
            "mixed_score": round(mixed_score, 4),
            "gap": round(english_score - mixed_score, 4),
            "metric": "lexical_concept_coverage",
        })
        rows.append(row)

    pair_summaries: dict[str, dict[str, float | int]] = {}
    english_all: list[float] = []
    mixed_all: list[float] = []
    for pair, scores in sorted(grouped.items()):
        en = sum(scores["english"]) / len(scores["english"])
        mix = sum(scores["mixed"]) / len(scores["mixed"])
        english_all.extend(scores["english"])
        mixed_all.extend(scores["mixed"])
        pair_summaries[pair] = {
            "examples": len(scores["english"]),
            "english_mean": round(en, 4),
            "mixed_mean": round(mix, 4),
            "gap": round(en - mix, 4),
        }

    english_mean = sum(english_all) / len(english_all)
    mixed_mean = sum(mixed_all) / len(mixed_all)
    gap = english_mean - mixed_mean
    summary = {
        "provider": provider.name,
        "metric": "lexical_concept_coverage",
        "metric_warning": "Lexical proxy only; not semantic correctness, task success, naturalness, or safety.",
        "examples": len(examples),
        "english_mean": round(english_mean, 4),
        "mixed_mean": round(mixed_mean, 4),
        "gap": round(gap, 4),
        "by_language_pair": pair_summaries,
        "max_gap": max_gap,
        "passed": max_gap is None or gap <= max_gap,
    }
    return {"summary": summary, "results": rows}
