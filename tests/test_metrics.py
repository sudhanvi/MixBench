from mixbench.metrics import concept_coverage, normalize_text


def test_normalize_text_handles_case_and_punctuation():
    assert normalize_text("Python, FILE-save!") == "python file save"


def test_concept_coverage_full_match():
    assert concept_coverage("Save the file in Python.", ["save", "file", "python"]) == 1.0


def test_concept_coverage_partial_match():
    assert concept_coverage("Save the file.", ["save", "file", "python"]) == 2 / 3


def test_concept_coverage_empty_expected_terms():
    assert concept_coverage("Any answer", []) == 0.0


def test_concept_coverage_unicode():
    assert concept_coverage("తెలుగు language", ["తెలుగు", "language"]) == 1.0
