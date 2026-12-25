from mixbench.evaluator import evaluate
from mixbench.providers.mock import MockProvider
from mixbench.schema import PairedExample


def make_example():
    return PairedExample("test-1", "te-en", "qa", "Explain Python file saving", "Python lo file save cheyyadam explain cheyyandi", ("python", "file"))


def test_evaluate_returns_both_variants():
    result = evaluate([make_example()], MockProvider())
    assert len(result["results"]) == 1
    assert result["summary"]["examples"] == 1
    assert result["summary"]["passed"] is True
    assert result["results"][0]["english_score"] == 1.0
    assert result["results"][0]["mixed_score"] == 1.0


def test_gap_gate_detects_regression():
    class EnglishBiasedProvider:
        name = "english-biased"

        def generate(self, prompt):
            return "Python file" if prompt.startswith("Explain") else "No useful result"

    result = evaluate([make_example()], EnglishBiasedProvider(), max_gap=0.0)
    assert result["summary"]["gap"] == 1.0
    assert result["summary"]["passed"] is False
