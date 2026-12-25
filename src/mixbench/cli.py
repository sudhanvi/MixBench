"""MixBench CLI."""

import argparse
import json
import sys

from mixbench.evaluator import evaluate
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
