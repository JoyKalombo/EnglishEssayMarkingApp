"""Unit tests for rubric_loader module."""

import pytest

from EnglishEssayMarkingApp.src import rubric_loader


def test_load_rubric() -> None:
    # Load the YAML file using absolute path relative to package
    rubric = rubric_loader.load_rubric("EnglishEssayMarkingApp/data/knowledge_pack.yaml")
    assert isinstance(rubric, dict)
    # Ensure at least one board is loaded
    assert "AQA" in rubric


def test_get_question_type() -> None:
    rubric = rubric_loader.load_rubric("EnglishEssayMarkingApp/data/knowledge_pack.yaml")
    qt = rubric_loader.get_question_type(rubric, "AQA", "Macbeth Extract")
    # The returned structure should contain AO definitions
    assert "ao" in qt
