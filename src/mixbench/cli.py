"""MixBench CLI."""

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import sys

from mixbench.dashboard import write_dashboard
from mixbench.evaluator import evaluate
from mixbench.judge import MockJudge, judge_results, run_record
from mixbench.providers import MockProvider, OpenAICompatibleProvider
from mixbench.reporting import write_reports
from mixbench.schema import load_dataset


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="mixbench", description="Evaluate paired code-mixed prompts.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    command = subparsers.add_parser("evaluate", help="run a paired evaluation")
    command.add_argument("--dataset", required=True, help="JSONL dataset path")
    command.add_argument(
        "--provider",
        choices=("mock", "openai-compatible"),
        default="mock",
        help="model adapter to use",
    )
    command.add_argument("--output-dir", default="reports")
    command.add_argument("--max-gap", type=float, default=None)
    command.add_argument("--judge", choices=("none", "mock", "llm"), default="none")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    if args.max_gap is not None and not 0 <= args.max_gap <= 1:
        parser.error("--max-gap must be between 0 and 1")
    try:
        examples = load_dataset(args.dataset)
        provider = MockProvider() if args.provider == "mock" else OpenAICompatibleProvider()
        result = evaluate(examples, provider, max_gap=args.max_gap)
        paths = write_reports(result, args.output_dir)

        if args.judge != "none":
            judge = MockJudge()
            if args.judge == "llm":
                model = os.getenv("MIXBENCH_JUDGE_MODEL")
                if not model:
                    raise ValueError("MIXBENCH_JUDGE_MODEL is required for --judge llm")
                judge = OpenAICompatibleProvider(model=model)

            verdicts = judge_results(result["results"], judge)
            judge_name = getattr(judge, "model", None) or getattr(judge, "name", "unknown")
            record = run_record(
                judge_provider=judge.name,
                judge_model=judge_name,
                tested_provider=provider.name,
                tested_model=getattr(provider, "model", None) or getattr(provider, "name", "unknown"),
                dataset=args.dataset,
                dataset_sha256=sha256(Path(args.dataset).read_bytes()).hexdigest(),
                timestamp=datetime.now(timezone.utc).isoformat(),
                examples=len(examples),
            )
            output_dir = Path(args.output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            (output_dir / "judge.json").write_text(
                json.dumps({"run": record, "verdicts": verdicts}, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            dashboard = write_dashboard(verdicts, judge_name, output_dir, record)
            print(f"Wrote {dashboard}")
    except (OSError, ValueError, RuntimeError) as exc:
        print(f"mixbench: error: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
    print(f"\nWrote {paths[0]} and {paths[1]}")
    if not result["summary"]["passed"]:
        print("Regression gate failed: code-mixed score gap exceeds the threshold.")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
