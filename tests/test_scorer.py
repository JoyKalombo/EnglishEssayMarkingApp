"""Unit tests for the EssayScorer class."""

from EnglishEssayMarkingApp.src.rubric_loader import load_rubric
from EnglishEssayMarkingApp.src.scorer import EssayScorer


def test_score_essay_structure() -> None:
    rubric = load_rubric("EnglishEssayMarkingApp/data/knowledge_pack.yaml")
    scorer = EssayScorer(rubric)
    essay = (
        "Macbeth shows his ambition when he says, 'Stars, hide your fires' and this demonstrates "
        "his desire to conceal his dark thoughts. The play also reveals Jacobean beliefs about kingship."
    )
    results = scorer.score_essay("AQA", "Macbeth Extract", essay)
    assert "ao_scores" in results
    assert "overall_band" in results
    assert "overall_mark" in results
    # There should be four AO entries
    assert len(results["ao_scores"]) == 4
    # Bands should be integers between 1 and 6
    for ao, info in results["ao_scores"].items():
        assert 1 <= info["band"] <= 6
