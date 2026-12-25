"""Human annotation and LLM-judge calibration utilities.

Use pseudonymous reviewer IDs. Calibration compares each judge score with the rounded
median human score for the same example and prompt variant.
"""

from __future__ import annotations

from collections import Counter, defaultdict
import json
import math
from pathlib import Path
from statistics import median
from typing import Any

from mixbench.judge import DIMENSIONS, ERRORS


def load_annotations(path: str | Path) -> list[dict[str, Any]]:
    """Load and validate JSONL human ratings."""
    annotations: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    with Path(path).open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Line {line_number}: invalid annotation JSON") from exc
            if not isinstance(row, dict):
                raise ValueError(f"Line {line_number}: annotation must be a JSON object")
            case_id, variant, annotator = row.get("case_id"), row.get("variant"), row.get("annotator_id")
            if not all(isinstance(value, str) and value.strip() for value in (case_id, annotator)):
                raise ValueError(f"Line {line_number}: case_id and annotator_id are required strings")
            if variant not in ("english", "mixed"):
                raise ValueError(f"Line {line_number}: variant must be 'english' or 'mixed'")
            scores = row.get("scores")
            if not isinstance(scores, dict) or set(scores) != set(DIMENSIONS):
                raise ValueError(f"Line {line_number}: scores must contain exactly {DIMENSIONS}")
            if not all(type(value) is int and 1 <= value <= 5 for value in scores.values()):
                raise ValueError(f"Line {line_number}: each score must be an integer from 1 to 5")
            errors = row.get("errors", [])
            if not isinstance(errors, list) or not all(
                isinstance(error, str) and error in ERRORS for error in errors
            ):
                raise ValueError(f"Line {line_number}: errors must be a list of known error labels")
            key = (case_id, variant, annotator)
            if key in seen:
                raise ValueError(f"Line {line_number}: duplicate annotation for {case_id}/{variant}/{annotator}")
            seen.add(key)
            notes = row.get("notes", "")
            if not isinstance(notes, str):
                raise ValueError(f"Line {line_number}: notes must be a string")
            annotations.append({
                "case_id": case_id, "variant": variant, "annotator_id": annotator,
                "scores": scores, "errors": list(dict.fromkeys(errors)), "notes": notes,
            })
    if not annotations:
        raise ValueError(f"No completed annotations found in: {path}")
    return annotations


def write_annotation_template(
    results_path: str | Path, output_path: str | Path, annotator_id: str
) -> Path:
    """Create a JSONL review sheet with prompt/response context and blank scores."""
    if not annotator_id.strip():
        raise ValueError("annotator_id must not be empty")
    rows = json.loads(Path(results_path).read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("results file must contain a non-empty JSON array")
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Fill every score with an integer from 1 (very poor) to 5 (excellent).",
        "# Use known error labels from the human evaluation guide; use [] if none.",
        "# Use a pseudonymous annotator_id; do not enter names or contact details.",
    ]
    for row in rows:
        for variant in ("english", "mixed"):
            lines.append(json.dumps({
                "case_id": row["id"], "variant": variant, "language_pair": row["language_pair"],
                "annotator_id": annotator_id, "prompt": row[f"{variant}_prompt"],
                "response": row[f"{variant}_response"],
                "scores": {dimension: None for dimension in DIMENSIONS}, "errors": [], "notes": "",
            }, ensure_ascii=False))
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return output


def _weighted_kappa(left: list[int], right: list[int]) -> float | None:
    """Quadratic-weighted Cohen's kappa for paired ordinal ratings."""
    if len(left) != len(right) or not left:
        return None
    n = len(left)
    left_counts, right_counts = Counter(left), Counter(right)
    observed = [[0 for _ in range(5)] for _ in range(5)]
    for a, b in zip(left, right):
        observed[a - 1][b - 1] += 1
    observed_disagreement = expected_disagreement = 0.0
    for i in range(5):
        for j in range(5):
            weight = ((i - j) / 4) ** 2
            observed_disagreement += weight * observed[i][j] / n
            expected_disagreement += weight * left_counts[i + 1] * right_counts[j + 1] / (n * n)
    if expected_disagreement == 0:
        return None
    return round(1 - observed_disagreement / expected_disagreement, 4)


def _agreement(left: list[int], right: list[int]) -> dict[str, Any]:
    if not left:
        return {"n": 0, "mae": None, "exact_agreement": None, "within_one": None, "quadratic_weighted_kappa": None}
    differences = [abs(a - b) for a, b in zip(left, right)]
    n = len(differences)
    return {
        "n": n,
        "mae": round(sum(differences) / n, 4),
        "exact_agreement": round(sum(diff == 0 for diff in differences) / n, 4),
        "within_one": round(sum(diff <= 1 for diff in differences) / n, 4),
        "quadratic_weighted_kappa": _weighted_kappa(left, right),
    }


def calibrate(judge_payload: dict[str, Any], annotations: list[dict[str, Any]]) -> dict[str, Any]:
    """Compare judge ratings with human consensus and report reviewer agreement."""
    verdicts = judge_payload.get("verdicts", judge_payload) if isinstance(judge_payload, dict) else judge_payload
    if not isinstance(verdicts, list) or not verdicts:
        raise ValueError("judge file must contain a non-empty verdicts list")
    judge_by_key: dict[tuple[str, str], dict] = {}
    for verdict in verdicts:
        variant = verdict.get("variant")
        if variant not in ("english", "mixed"):
            raise ValueError("judge verdicts must include variant='english' or 'mixed'")
        key = (verdict["id"], variant)
        if key in judge_by_key:
            raise ValueError(f"duplicate judge verdict for {key[0]}/{key[1]}")
        if not isinstance(verdict.get("scores"), dict) or set(verdict["scores"]) != set(DIMENSIONS):
            raise ValueError(f"invalid judge scores for {key[0]}/{key[1]}")
        if not all(type(value) is int and 1 <= value <= 5 for value in verdict["scores"].values()):
            raise ValueError(f"invalid judge score range for {key[0]}/{key[1]}")
        judge_by_key[key] = verdict

    grouped: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for annotation in annotations:
        key = (annotation["case_id"], annotation["variant"])
        if key not in judge_by_key:
            raise ValueError(f"annotation has no matching judge verdict: {key[0]}/{key[1]}")
        grouped[key].append(annotation)
    if not grouped:
        raise ValueError("no annotations match judge verdicts")

    consensus: dict[tuple[str, str], dict[str, int]] = {}
    for key, reviewers in grouped.items():
        consensus[key] = {
            dimension: int(math.floor(median([review["scores"][dimension] for review in reviewers]) + 0.5))
            for dimension in DIMENSIONS
        }

    def metrics_for(keys: list[tuple[str, str]]) -> dict[str, Any]:
        return {
            dimension: _agreement(
                [judge_by_key[key]["scores"][dimension] for key in keys],
                [consensus[key][dimension] for key in keys],
            )
            for dimension in DIMENSIONS
        }

    all_keys = list(grouped)
    per_dimension = metrics_for(all_keys)
    by_variant = {
        variant: metrics_for([key for key in all_keys if key[1] == variant])
        for variant in ("english", "mixed")
        if any(key[1] == variant for key in all_keys)
    }
    language_groups: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for key in all_keys:
        if key[1] == "mixed":
            language_groups[judge_by_key[key].get("group", "unknown")].append(key)
    by_language_pair = {
        language_pair: metrics_for(keys)
        for language_pair, keys in sorted(language_groups.items())
    }

    reviewer_ids = sorted({row["annotator_id"] for row in annotations})
    reviewer_agreement = {}
    for dimension in DIMENSIONS:
        pairs = []
        for index, reviewer_a in enumerate(reviewer_ids):
            for reviewer_b in reviewer_ids[index + 1:]:
                common = [
                    key for key, rows in grouped.items()
                    if {row["annotator_id"] for row in rows}.issuperset({reviewer_a, reviewer_b})
                ]
                if common:
                    ratings = {
                        key: {row["annotator_id"]: row["scores"][dimension] for row in grouped[key]}
                        for key in common
                    }
                    pairs.append(_agreement(
                        [ratings[key][reviewer_a] for key in common],
                        [ratings[key][reviewer_b] for key in common],
                    ))
        kappas = [pair["quadratic_weighted_kappa"] for pair in pairs if pair["quadratic_weighted_kappa"] is not None]
        reviewer_agreement[dimension] = {
            "reviewer_pairs": len(pairs),
            "mean_quadratic_weighted_kappa": round(sum(kappas) / len(kappas), 4) if kappas else None,
        }

    true_positive = false_positive = false_negative = 0
    for key, reviewers in grouped.items():
        counts = Counter(error for reviewer in reviewers for error in set(reviewer["errors"]))
        human_labels = {label for label, count in counts.items() if count > len(reviewers) / 2}
        judge_labels = set(judge_by_key[key].get("errors", []))
        true_positive += len(human_labels & judge_labels)
        false_positive += len(judge_labels - human_labels)
        false_negative += len(human_labels - judge_labels)
    precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else None
    recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else None
    f1 = 2 * precision * recall / (precision + recall) if precision is not None and recall is not None and precision + recall else None
    return {
        "calibration": {
            "matched_items": len(grouped), "judge_items": len(judge_by_key),
            "annotation_coverage": round(len(grouped) / len(judge_by_key), 4),
            "annotators": reviewer_ids,
            "human_consensus": "median reviewer score, rounded to nearest integer",
            "error_consensus": "strict majority of reviewers", "human_validated": True,
        },
        "judge_vs_human": per_dimension,
        "by_variant": by_variant,
        "by_language_pair": by_language_pair,
        "inter_annotator": reviewer_agreement,
        "error_label_agreement": {
            "true_positive": true_positive, "false_positive": false_positive,
            "false_negative": false_negative,
            "precision": round(precision, 4) if precision is not None else None,
            "recall": round(recall, 4) if recall is not None else None,
            "f1": round(f1, 4) if f1 is not None else None,
        },
    }


def write_calibration_report(report: dict[str, Any], output_path: str | Path) -> Path:
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path
