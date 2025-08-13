"""Generate personalised feedback for essays.

This module constructs human‑readable feedback based on the scoring
information produced by the ``EssayScorer``.  Feedback is split into
strengths, weaknesses and next steps.  A small SMART mini‑goal block
encourages the student to take concrete actions to improve their writing.
"""
from __future__ import annotations

import random
from typing import Any, Dict, List

from . import nlp_utils


def _select_quoted_sentences(text: str, max_sentences: int = 2) -> List[str]:
    """Return up to ``max_sentences`` from the essay that contain quotation marks.

    If there are fewer than the requested number, returns sentences with
    analytical verbs as an alternative.  This helps highlight student
    evidence in the feedback.
    """
    sentences = nlp_utils.sentence_split(text)
    quoted = [s.strip() for s in sentences if '"' in s or "'" in s]
    if len(quoted) < max_sentences:
        analysis_verbs = [
            "analyse", "explore", "suggest", "imply", "demonstrate",
            "illustrate", "indicate", "reveal", "portray", "convey",
            "highlight",
        ]
        for s in sentences:
            ls = s.lower()
            if any(v in ls for v in analysis_verbs) and s not in quoted:
                quoted.append(s.strip())
            if len(quoted) >= max_sentences:
                break
    return quoted[:max_sentences]


def generate_feedback(essay: str, results: Dict[str, Any], rubric_section: Dict[str, Any]) -> Dict[str, str]:
    """Generate strengths, weaknesses and next steps based on scoring results.

    Parameters
    ----------
    essay: str
        Original student essay.
    results: dict
        Output from ``EssayScorer.score_essay``, containing ``ao_scores`` and
        ``features``.
    rubric_section: dict
        The part of the knowledge pack relevant to the chosen board and question.

    Returns
    -------
    dict
        A dictionary with keys ``strengths``, ``weaknesses``, ``next_steps``
        and ``mini_goals``.
    """
    ao_scores = results.get("ao_scores", {})
    strengths: List[str] = []
    weaknesses: List[str] = []
    next_steps: List[str] = []

    # Strengths and weaknesses based on band scores
    for ao, score_info in ao_scores.items():
        band = score_info.get("band", 0)
        justification = score_info.get("justification", "")
        if band >= 4:
            strengths.append(f"{ao}: {justification}.")
        else:
            weaknesses.append(f"{ao}: {justification}.")

    # Quote some of the student’s sentences for positive reinforcement
    quoted = _select_quoted_sentences(essay, max_sentences=2)
    if quoted:
        quote_section = "\n\nExamples from your writing:\n" + "\n".join(f"• {q}" for q in quoted)
    else:
        quote_section = ""

    # Next steps based on missing features
    if ao_scores.get("AO1", {}).get("band", 0) < 4:
        next_steps.append("Use more short, embedded quotations to support your points and link them clearly to the question.")
    if ao_scores.get("AO2", {}).get("band", 0) < 4:
        next_steps.append("Analyse the writer’s language, imagery and structural choices in more depth and explain their effects on the audience.")
    if ao_scores.get("AO3", {}).get("band", 0) < 4:
        next_steps.append("Consider historical, cultural or social context and how it influences meaning.  Mention relevant context explicitly.")
    if ao_scores.get("AO4", {}).get("band", 0) < 4:
        next_steps.append("Work on sentence variety, precise vocabulary and accurate spelling and punctuation.  Proof‑read carefully.")

    # Construct mini goals (SMART: Specific, Measurable, Achievable, Relevant, Time‑bound)
    mini_goals = [
        "Embed at least two short quotations from the text in your next essay.",
        "Identify and comment on three language or structural techniques used by the writer.",
        "Add one sentence linking your point to historical or social context.",
        "Before submitting, spend five minutes proofreading to correct grammar and punctuation.",
    ]
    # Shuffle to provide variety
    random.shuffle(mini_goals)
    selected_goals = mini_goals[:3]
    mini_goal_block = "\n".join(f"- {goal}" for goal in selected_goals)

    return {
        "strengths": "\n".join(strengths) + quote_section,
        "weaknesses": "\n".join(weaknesses) if weaknesses else "No major weaknesses were detected.",
        "next_steps": "\n".join(next_steps) if next_steps else "Continue to refine and polish your analysis.",
        "mini_goals": mini_goal_block,
    }
