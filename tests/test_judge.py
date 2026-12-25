import pytest

from mixbench.dashboard import render
from mixbench.judge import MockJudge, judge_results, parse_verdict

ROW = {
    "id": "x",
    "language_pair": "te-en",
    "english_prompt": "a",
    "mixed_prompt": "b",
    "english_response": "c",
    "mixed_response": "d",
    "expected_concepts": ["file"],
    "reference_answer": "Use a file context manager.",
}


def test_both_variants_are_judged_and_shown():
    verdicts = judge_results([ROW], MockJudge())
    assert [verdict["group"] for verdict in verdicts] == ["english", "te-en"]
    html = render(verdicts, "<script>")
    assert "te-en" in html
    assert "<script>" not in html
    assert "&lt;script&gt;" in html


def test_reference_answer_is_included_in_judge_prompt():
    class CapturingJudge(MockJudge):
        prompt = ""

        def generate(self, prompt):
            self.prompt = prompt
            return super().generate(prompt)

    judge = CapturingJudge()
    judge_results([ROW], judge)
    assert "Use a file context manager." in judge.prompt


@pytest.mark.parametrize(
    "bad",
    [
        "no json",
        '{"scores": {}, "errors": []}',
        '{"scores": {"correctness": 3, "instruction_following": 3, "naturalness": 3, "fluency": 3}, "errors": ""}',
        '{"scores": {"correctness": 3, "instruction_following": 3, "naturalness": 3, "fluency": 3}, "errors": [3]}',
        '{"scores": {"correctness": 3, "instruction_following": 3, "naturalness": 3, "fluency": 3}, "errors": ["not_a_real_error"]}',
    ],
)
def test_bad_judge_output_is_rejected(bad):
    with pytest.raises(RuntimeError):
        parse_verdict(bad)


def test_duplicate_error_labels_are_deduplicated():
    verdict = parse_verdict(
        '{"scores": {"correctness": 3, "instruction_following": 3, "naturalness": 3, "fluency": 3},'
        ' "errors": ["factual_error", "factual_error"]}'
    )
    assert verdict["errors"] == ["factual_error"]
