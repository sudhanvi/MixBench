import json

from mixbench.reporting import write_reports


def test_reports_are_written(tmp_path):
    result = {"summary": {"passed": True}, "results": [{"id": "sample"}]}
    results_path, summary_path = write_reports(result, tmp_path)
    assert json.loads(results_path.read_text(encoding="utf-8"))[0]["id"] == "sample"
    assert json.loads(summary_path.read_text(encoding="utf-8"))["passed"] is True
