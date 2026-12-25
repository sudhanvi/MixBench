# MixBench

**A regression test bench for multilingual and code-mixed AI systems.**

MixBench evaluates whether an AI assistant responds consistently when a user switches between English and another language in the same request. It pairs semantically equivalent clean-English and code-mixed prompts, runs them through a model adapter, scores responses, and reports the performance gap.

The initial focus is **Telugu–English** and **Hindi–English**. The core is provider-independent: use the deterministic mock adapter locally, or implement the small provider protocol for your model/API.

> **Research note:** The bundled examples are illustrative engineering fixtures, not a representative or validated benchmark. Have native speakers review data before drawing research conclusions.

## Quick start

Requires Python 3.10+.

```bash
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows: .venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
mixbench evaluate --dataset data/starter.jsonl --provider mock
pytest
```

The command writes `reports/results.json` (case-level outputs) and `reports/summary.json` (aggregate scores).

Fail CI when the overall English-minus-code-mixed score gap exceeds 0.10:

```bash
mixbench evaluate --dataset data/starter.jsonl --provider mock --max-gap 0.10
```

## How it works

1. **Paired examples** store equivalent English and code-mixed prompts, a language pair, task category, and expected concepts.
2. **Model adapter** implements `generate(prompt) -> str`; the core does not depend on a model vendor.
3. **Scoring** uses expected-concept coverage, a transparent lexical proxy.
4. **Gap analysis** compares mean English and code-mixed scores overall and by language pair.
5. **CI gate** tests the code and fails when the configured gap threshold is exceeded.

## Dataset format

JSONL, one object per line:

```json
{
  "id": "te-en-001",
  "language_pair": "te-en",
  "task": "instruction_following",
  "english_prompt": "Please explain how to save a file in Python.",
  "mixed_prompt": "Python lo file ni ela save cheyalo explain cheyyandi.",
  "expected_concepts": ["file", "save", "python"],
  "notes": "Illustrative example; native-speaker review required."
}
```

Required fields: `id`, `language_pair`, `task`, `english_prompt`, `mixed_prompt`, and non-empty `expected_concepts`. IDs must be unique within a dataset.

## Metrics and limitations

The baseline score is:

`matched expected concepts / number of expected concepts`

This metric is reproducible but limited: it can penalize valid paraphrases, reward shallow keyword inclusion, and miss factual errors, naturalness, safety, and task completion. Results must be called **lexical proxy scores**, not semantic understanding or model quality.

A stronger research evaluation should add native-speaker ratings, task-specific correctness rubrics, validated semantic metrics, error taxonomies (script switching, transliteration, dialect, morphology, cultural context), and confidence intervals when sample sizes permit.

## Add a model provider

Implement the `ModelProvider` protocol in `src/mixbench/providers/base.py`, then register your adapter in the CLI. Store credentials in environment variables or GitHub Actions secrets; never commit API keys.

## Project structure

```text
src/mixbench/       Core package, evaluator, metrics, CLI, providers
data/               Starter paired prompt dataset
tests/              Unit and pipeline tests
.github/workflows/  CI and benchmark regression gate
docs/               Dataset guidelines
reports/             Generated reports (git-ignored)
```

## Roadmap

- [x] Paired prompt schema and starter dataset
- [x] Provider interface and deterministic mock provider
- [x] CLI evaluation and JSON reports
- [x] Unit tests and GitHub Actions CI
- [ ] Native-speaker reviewed Telugu–English and Hindi–English corpus
- [ ] Real model-provider integrations
- [ ] Semantic, task-specific, and human evaluation
- [ ] German–English extension with native-speaker review
- [ ] Model-version trend tracking

## Contributing

Read [CONTRIBUTING.md](CONTRIBUTING.md) and [Dataset Guidelines](docs/DATASET_GUIDELINES.md) before contributing linguistic data. Record provenance, dialect/script details where relevant, and review status.

## License

MIT. See [LICENSE](LICENSE).
## Run against a real model

MixBench includes an OpenAI-compatible chat-completions adapter. It can be used with OpenAI or another service exposing the same endpoint shape.

Set the configuration in your shell (do not commit credentials):

```bash
# macOS/Linux
export MIXBENCH_API_KEY="your-api-key"
export MIXBENCH_MODEL="your-model-id"
# Optional for compatible gateways:
export MIXBENCH_BASE_URL="https://api.openai.com/v1"

# Windows PowerShell
$env:MIXBENCH_API_KEY = "your-api-key"
$env:MIXBENCH_MODEL = "your-model-id"

mixbench evaluate --dataset data/starter.jsonl --provider openai-compatible
```

Optional `MIXBENCH_TIMEOUT` sets the request timeout in seconds (default: 60). The adapter sends one user message per prompt with temperature 0. The same model and settings are used for both sides of each pair. API calls may incur charges; check your provider's pricing before running larger datasets.

The current score remains expected-concept lexical coverage. A live model run makes the generated answers real, but does **not** make this metric semantic or human-validated. Compare outputs in `reports/results.json` and review failures manually.

## Model-provider roadmap

- [x] OpenAI-compatible chat-completions adapter (environment-based credentials)
- [ ] Semantic judge with a calibrated rubric and judge-agreement checks
- [ ] Human annotation workflow and adjudication
- [ ] Provider/model metadata and repeated-run variance analysis
