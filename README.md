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

## Paired evaluation and regression gate

Fail CI when the overall English-minus-code-mixed score gap exceeds 0.10:

```bash
mixbench evaluate --dataset data/starter.jsonl --provider mock --max-gap 0.10
```

## Optional LLM-as-judge evaluation

Run the deterministic mock judge offline:

```bash
mixbench evaluate --dataset data/starter.jsonl --provider mock --judge mock
```

Run an OpenAI-compatible judge model:

```bash
export MIXBENCH_API_KEY="your-api-key"
export MIXBENCH_MODEL="your-tested-model"
export MIXBENCH_JUDGE_MODEL="your-judge-model"
mixbench evaluate --dataset data/starter.jsonl --provider openai-compatible --judge llm
```

On Windows PowerShell, set these with `$env:MIXBENCH_API_KEY`, `$env:MIXBENCH_MODEL`, and `$env:MIXBENCH_JUDGE_MODEL`.

The judge grades English and code-mixed responses independently on correctness, instruction following, naturalness, and fluency, and assigns a small error taxonomy. It receives the English intent, actual prompt, expected concepts, and optional reference answer. Outputs are written to `reports/judge.json` and `reports/dashboard.html`.

**Important:** LLM-judge scores are estimates, not ground truth. The mock judge is only a plumbing fixture. A reference answer and expected concepts provide grading context but do not guarantee semantic correctness. Use the human calibration workflow below and language-competent reviewers before using judge scores as research findings.

### Human annotation and calibration

Create a review file from the model outputs:

```bash
mixbench annotation-template --results reports/results.json --output reports/reviewer-01.jsonl --annotator-id reviewer-01
```

Have each reviewer independently fill all four scores (integers 1–5) and applicable error labels for every English and mixed response. Use pseudonymous reviewer IDs. Do not include names or contact details. See [Human Evaluation Guide](docs/HUMAN_EVALUATION.md) for rating anchors and reviewer guidance.

After reviewers complete their files, combine their JSONL records into one file (one record per reviewer, case, and variant), then run:

```bash
mixbench calibrate --judge-file reports/judge.json --annotations reports/all_reviewers.jsonl --output reports/calibration.json
```

The report includes judge-versus-human mean absolute error, exact and within-one agreement, quadratic-weighted Cohen's kappa, breakdowns by prompt variant and language pair, inter-annotator agreement, and error-label precision/recall/F1. Human consensus uses the median score (rounded to the nearest integer) and strict majority for error labels. Partial annotation coverage is reported explicitly; missing cases are not silently treated as agreement.

## How it works

1. **Paired examples** store equivalent English and code-mixed prompts, a language pair, task category, and expected concepts.
2. **Model adapter** implements `generate(prompt) -> str`; the core does not depend on a model vendor.
3. **Baseline scoring** uses expected-concept coverage, a transparent lexical proxy.
4. **Optional judge scoring** adds rubric-based estimates and error labels.
5. **Gap analysis** compares mean English and code-mixed scores overall and by language pair.
6. **CI gate** tests the code and fails when the configured lexical gap threshold is exceeded.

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
  "reference_answer": "Use open() with a file mode and close the file or use a context manager.",
  "notes": "Illustrative example; native-speaker review required."
}
```

Required fields: `id`, `language_pair`, `task`, `english_prompt`, `mixed_prompt`, and non-empty `expected_concepts`. `reference_answer` and `notes` are optional strings. IDs must be unique within a dataset.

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
- [x] OpenAI-compatible chat-completions adapter
- [x] Optional LLM-as-judge and HTML dashboard
- [ ] Native-speaker reviewed Telugu–English and Hindi–English corpus
- [x] Human annotation templates and judge calibration metrics
- [ ] Semantic and task-specific evaluation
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

The current baseline score remains expected-concept lexical coverage. A live model run makes the generated answers real, but does **not** make this metric semantic or human-validated. Review failures manually.
