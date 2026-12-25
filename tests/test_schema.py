import json
import pytest

from mixbench.schema import load_dataset


def test_duplicate_ids_are_rejected(tmp_path):
    row = {"id": "same", "language_pair": "te-en", "task": "qa", "english_prompt": "English", "mixed_prompt": "Mixed", "expected_concepts": ["x"]}
    path = tmp_path / "data.jsonl"
    path.write_text(json.dumps(row) + "\n" + json.dumps(row) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate example id"):
        load_dataset(path)


def test_empty_dataset_is_rejected(tmp_path):
    path = tmp_path / "empty.jsonl"
    path.write_text("# empty\n", encoding="utf-8")
    with pytest.raises(ValueError, match="No examples found"):
        load_dataset(path)


def test_valid_record_loads(tmp_path):
    row = {"id": "one", "language_pair": "hi-en", "task": "qa", "english_prompt": "What is a list?", "mixed_prompt": "List kya hoti hai?", "expected_concepts": ["list"]}
    path = tmp_path / "data.jsonl"
    path.write_text(json.dumps(row) + "\n", encoding="utf-8")
    assert load_dataset(path)[0].id == "one"
