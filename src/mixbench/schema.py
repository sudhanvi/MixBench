"""Dataset schema and validation."""

from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path


@dataclass(frozen=True, slots=True)
class PairedExample:
    """One pair of semantically equivalent English and code-mixed prompts."""

    id: str
    language_pair: str
    task: str
    english_prompt: str
    mixed_prompt: str
    expected_concepts: tuple[str, ...]
    notes: str = ""
    reference_answer: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, object], line_number: int = 0) -> "PairedExample":
        required = ("id", "language_pair", "task", "english_prompt", "mixed_prompt", "expected_concepts")
        missing = [key for key in required if key not in data]
        if missing:
            raise ValueError(f"Line {line_number}: missing required field(s): {', '.join(missing)}")

        for field in required[:-1]:
            if not isinstance(data[field], str) or not str(data[field]).strip():
                raise ValueError(f"Line {line_number}: {field} must be a non-empty string")

        concepts = data["expected_concepts"]
        if not isinstance(concepts, list) or not concepts or not all(
            isinstance(item, str) and item.strip() for item in concepts
        ):
            raise ValueError(f"Line {line_number}: expected_concepts must be a non-empty list of strings")

        notes = data.get("notes", "")
        if not isinstance(notes, str):
            raise ValueError(f"Line {line_number}: notes must be a string")

        reference = data.get("reference_answer", "")
        if not isinstance(reference, str):
            raise ValueError(f"Line {line_number}: reference_answer must be a string")

        return cls(
            id=str(data["id"]),
            language_pair=str(data["language_pair"]),
            task=str(data["task"]),
            english_prompt=str(data["english_prompt"]),
            mixed_prompt=str(data["mixed_prompt"]),
            expected_concepts=tuple(item.strip() for item in concepts),
            notes=notes,
            reference_answer=reference,
        )


def load_dataset(path: str | Path) -> list[PairedExample]:
    """Load JSONL examples and reject malformed records and duplicate IDs."""
    examples: list[PairedExample] = []
    seen_ids: set[str] = set()
    with Path(path).open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip() or line.lstrip().startswith("#"):
                continue
            try:
                raw = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Line {line_number}: invalid JSON ({exc.msg})") from exc
            if not isinstance(raw, dict):
                raise ValueError(f"Line {line_number}: each JSONL record must be an object")
            item = PairedExample.from_dict(raw, line_number)
            if item.id in seen_ids:
                raise ValueError(f"Line {line_number}: duplicate example id {item.id!r}")
            seen_ids.add(item.id)
            examples.append(item)
    if not examples:
        raise ValueError(f"No examples found in dataset: {path}")
    return examples
