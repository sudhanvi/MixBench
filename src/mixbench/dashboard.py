"""Self-contained HTML comparison of English against each code-mixed pair."""

from collections import Counter
from html import escape
from pathlib import Path

from mixbench.judge import DIMENSIONS, ERRORS


def render(verdicts: list[dict], judge_name: str, record: dict | None = None) -> str:
    groups = sorted({verdict["group"] for verdict in verdicts}, key=lambda group: (group != "english", group))
    by_group = {group: [verdict for verdict in verdicts if verdict["group"] == group] for group in groups}

    def row(label: str, cells: list[str]) -> str:
        return f"<tr><th>{escape(label)}</th>" + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>"

    head = row("Metric", [escape(group) for group in groups])
    body = [row("Replies", [str(len(by_group[group])) for group in groups])]
    for name in DIMENSIONS:
        means = []
        for group in groups:
            scores = [verdict["scores"][name] for verdict in by_group[group]]
            if not scores:
                means.append("N/A")
            else:
                mean = sum(scores) / len(scores)
                means.append(f"{mean:.2f} <meter min=1 max=5 value={mean:.2f}></meter>")
        body.append(row(name, means))

    counts = {
        group: Counter(error for verdict in by_group[group] for error in set(verdict["errors"]))
        for group in groups
    }
    for error in ERRORS:
        body.append(row(f"error: {error}", [str(counts[group][error]) for group in groups]))

    metadata = "".join(
        f"<p>{escape(key)}: {escape(str(record[key]))}</p>"
        for key in ("timestamp", "tested_model", "dataset_sha256", "examples")
        if record is not None and key in record
    )
    return (
        "<!doctype html><html lang=\"en\"><meta charset=\"utf-8\"><title>MixBench</title>"
        "<style>body{font-family:sans-serif;margin:2rem}td,th{border:1px solid #ccc;"
        "padding:.4rem .8rem;text-align:left}table{border-collapse:collapse}</style>"
        f"<h1>MixBench comparison</h1><p>Judge: {escape(judge_name)}. Scores run from 1 to 5 "
        "and are judge estimates, not human-validated. The English column pools the English "
        "prompts from all pairs.</p>"
        f"<table>{head}{''.join(body)}</table>{metadata}</html>"
    )


def write_dashboard(
    verdicts: list[dict], judge_name: str, output_dir: str | Path, record: dict | None = None
) -> Path:
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    path = output_path / "dashboard.html"
    path.write_text(render(verdicts, judge_name, record), encoding="utf-8")
    return path
