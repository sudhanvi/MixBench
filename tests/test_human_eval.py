import json

import pytest

from mixbench.human_eval import calibrate, load_annotations, write_annotation_template

DIMENSIONS = ("correctness", "instruction_following", "naturalness", "fluency")


def annotation(case_id="a", variant="english", reviewer="r1", score=4, errors=None):
    return {
        "case_id": case_id, "variant": variant, "annotator_id": reviewer,
        "scores": dict.fromkeys(DIMENSIONS, score), "errors": errors or [],
    }


def judge_payload():
    return {"verdicts": [
        {"id": "a", "variant": "english", "scores": dict.fromkeys(DIMENSIONS, 5), "errors": ["factual_error"]},
        {"id": "a", "variant": "mixed", "scores": dict.fromkeys(DIMENSIONS, 3), "errors": []},
    ]}


def test_template_contains_both_variants_and_context(tmp_path):
    results = [{
        "id": "a", "language_pair": "te-en", "english_prompt": "English prompt",
        "mixed_prompt": "Mixed prompt", "english_response": "English reply", "mixed_response": "Mixed reply",
    }]
    source = tmp_path / "results.json"
    source.write_text(json.dumps(results), encoding="utf-8")
    output = write_annotation_template(source, tmp_path / "review.jsonl", "reviewer-01")
    rows = [json.loads(line) for line in output.read_text(encoding="utf-8").splitlines() if line and not line.startswith("#")]
    assert [row["variant"] for row in rows] == ["english", "mixed"]
    assert rows[1]["response"] == "Mixed reply"


def test_annotations_are_validated_and_duplicate_entries_rejected(tmp_path):
    path = tmp_path / "annotations.jsonl"
    row = annotation()
    path.write_text(json.dumps(row) + "\n" + json.dumps(row) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="duplicate annotation"):
        load_annotations(path)


def test_calibration_reports_judge_and_inter_annotator_agreement():
    annotations = [
        annotation(score=4, errors=["factual_error"]), annotation(reviewer="r2", score=5, errors=["factual_error"]),
        annotation(variant="mixed", score=3), annotation(variant="mixed", reviewer="r2", score=3),
    ]
    report = calibrate(judge_payload(), annotations)
    assert report["calibration"]["matched_items"] == 2
    assert report["judge_vs_human"]["correctness"]["mae"] == 0.0
    assert report["inter_annotator"]["correctness"]["reviewer_pairs"] == 1
    assert report["by_variant"]["mixed"]["correctness"]["n"] == 1
    assert report["by_language_pair"]["unknown"]["correctness"]["n"] == 1
    assert report["error_label_agreement"]["precision"] == 1.0


def test_calibration_requires_variant_in_judge_records():
    with pytest.raises(ValueError, match="variant"):
        calibrate([{"id": "a", "scores": {}}], [annotation()])


def test_annotation_schema_rejects_unfinished_scores(tmp_path):
    path = tmp_path / "unfinished.jsonl"
    row = annotation()
    row["scores"]["correctness"] = None
    path.write_text(json.dumps(row), encoding="utf-8")
    with pytest.raises(ValueError, match="integer"):
        load_annotations(path)
