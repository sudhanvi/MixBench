"""Transparent baseline metrics."""

import re
from collections.abc import Iterable


def normalize_text(text: str) -> str:
    """Lowercase and retain Unicode letters and numbers."""
    return " ".join(re.findall(r"[^\W_]+", text.casefold(), flags=re.UNICODE))


def concept_coverage(response: str, expected_concepts: Iterable[str]) -> float:
    """Fraction of expected terms found; lexical proxy, not semantic evaluation."""
    concepts = [normalize_text(term) for term in expected_concepts]
    concepts = [term for term in concepts if term]
    if not concepts:
        return 0.0
    normalized = f" {normalize_text(response)} "
    return sum(f" {term} " in normalized for term in concepts) / len(concepts)
