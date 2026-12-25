# Contributing

Thanks for helping improve evaluation of multilingual and code-mixed systems.

Before opening a pull request:
1. Install development dependencies with `python -m pip install -e ".[dev]"`.
2. Run `ruff check src tests` and `pytest`.
3. Add tests for code changes.
4. Keep the evaluator vendor-independent; provider-specific code belongs in adapters.

For dataset contributions, follow [Dataset Guidelines](docs/DATASET_GUIDELINES.md). Describe provenance, language variety, script/transliteration, and review status. Do not add private or identifying personal data.

For bugs, include Python version, command, minimal reproduction, and output with credentials removed.
