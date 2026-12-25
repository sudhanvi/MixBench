"""JSON report output."""

import json
from pathlib import Path
from typing import Any


def write_reports(evaluation: dict[str, Any], output_dir: str | Path) -> tuple[Path, Path]:
    """Write case-level and summary JSON reports."""
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    results_path = output / "results.json"
    summary_path = output / "summary.json"
    results_path.write_text(json.dumps(evaluation["results"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary_path.write_text(json.dumps(evaluation["summary"], ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return results_path, summary_path
