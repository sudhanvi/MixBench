import json

from mixbench.cli import main


def test_mock_judge_writes_reproducible_artifacts(tmp_path, monkeypatch):
    dataset = tmp_path / "dataset.jsonl"
    dataset.write_text(
        json.dumps(
            {
                "id": "case-1",
                "language_pair": "te-en",
                "task": "qa",
                "english_prompt": "Explain files",
                "mixed_prompt": "Files explain cheyyandi",
                "expected_concepts": ["file"],
                "reference_answer": "A file stores data.",
            }
        )
        + "\n",
        encoding="utf-8",
    )
    output_dir = tmp_path / "reports"
    monkeypatch.setattr(
        "sys.argv",
        [
            "mixbench",
            "evaluate",
            "--dataset",
            str(dataset),
            "--provider",
            "mock",
            "--judge",
            "mock",
            "--output-dir",
            str(output_dir),
        ],
    )

    assert main() == 0
    judged = json.loads((output_dir / "judge.json").read_text(encoding="utf-8"))
    assert judged["run"]["human_validated"] is False
    assert judged["run"]["examples"] == 1
    assert len(judged["run"]["dataset_sha256"]) == 64
    assert len(judged["verdicts"]) == 2
    assert (output_dir / "dashboard.html").exists()
