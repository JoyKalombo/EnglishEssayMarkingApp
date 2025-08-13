"""Unit tests for feedback generation."""

from EnglishEssayMarkingApp.src.rubric_loader import load_rubric, get_question_type
from EnglishEssayMarkingApp.src.scorer import EssayScorer
from EnglishEssayMarkingApp.src.feedback import generate_feedback


def test_generate_feedback_keys() -> None:
    rubric = load_rubric("EnglishEssayMarkingApp/data/knowledge_pack.yaml")
    scorer = EssayScorer(rubric)
    essay = (
        "Lady Macbeth persuades her husband when she says 'look like the innocent flower' and he feels "
        "compelled to follow. This indicates the manipulation of gender roles in the Jacobean era."
    )
    results = scorer.score_essay("AQA", "Macbeth Extract", essay)
    rubric_section = get_question_type(rubric, "AQA", "Macbeth Extract")
    feedback = generate_feedback(essay, results, rubric_section)
    # Feedback should include four sections
    assert set(feedback.keys()) == {"strengths", "weaknesses", "next_steps", "mini_goals"}
    # Each section should be a string
    for val in feedback.values():
        assert isinstance(val, str)
