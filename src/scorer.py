"""Hybrid essay scoring engine.

This module defines an ``EssayScorer`` class that uses a combination of
simple heuristics and lightweight NLP features to assign marks to GCSE
English essays.  It does not attempt to replicate official mark schemes
precisely; rather, it maps quantitative features onto the qualitative
band descriptors summarised in the knowledge pack.  The resulting
scores should be interpreted as **indicative** rather than definitive.
"""
from __future__ import annotations

from typing import Any, Dict, Tuple

from .rubric_loader import get_question_type
from . import features as feature_extractor


class EssayScorer:
    """Score essays against board‑specific criteria using heuristic rules."""

    def __init__(self, rubric: Dict[str, Any]) -> None:
        self.rubric = rubric

    def _compute_band(self, value: float) -> int:
        """Map a normalised metric to a band (1–6).

        The metric should be scaled roughly between 0 and 1.  Thresholds are
        chosen empirically: 0.6+ → band 6, 0.5+ → band 5, 0.4+ → band 4,
        0.3+ → band 3, 0.2+ → band 2, otherwise band 1.
        """
        if value >= 0.6:
            return 6
        elif value >= 0.5:
            return 5
        elif value >= 0.4:
            return 4
        elif value >= 0.3:
            return 3
        elif value >= 0.2:
            return 2
        else:
            return 1

    def _band_to_mark(self, weight: float, band: int) -> float:
        """Convert a band (1–6) to a mark based on the weight.

        Marks are allocated proportionally across the six bands.  For example,
        if the weight is 15, band 6 yields 15, band 5 yields 12.5, etc.
        """
        if weight <= 0:
            return 0.0
        return round((band / 6.0) * weight, 1)

    def score_essay(self, board: str, question_type: str, essay: str) -> Dict[str, Any]:
        """Score an essay for a given board and question type.

        Parameters
        ----------
        board: str
            Exam board identifier (e.g., ``"AQA"``).
        question_type: str
            Question type within the board (e.g., ``"Macbeth Extract"``,
            ``"Q2"``).
        essay: str
            Student’s essay text.

        Returns
        -------
        dict
            A dictionary containing per‑AO scores, overall band/mark and
            extracted features.
        """
        criteria = get_question_type(self.rubric, board, question_type)
        # Extract features
        feats = feature_extractor.extract_features(essay)

        # Compute metrics normalised to [0, 1] range
        # Prevent division by zero
        sentence_count = feats.get("sentence_count", 0.0)
        word_count = feats.get("word_count", 0.0)
        quote_ratio = feats.get("quote_count", 0.0) / (sentence_count + 1e-6)
        analysis_density = feats.get("analysis_word_density", 0.0)
        lexical = feats.get("lexical_richness", 0.0)
        readability = feats.get("readability", 0.0) / 100.0  # scale to 0–1

        # Context detection: simple keyword lookup
        context_keywords = ["context", "audience", "jacobean", "elizabethan",
                            "social", "historical", "religion", "belief"]
        context_hits = 0
        lower_text = essay.lower()
        for ck in context_keywords:
            if ck in lower_text:
                context_hits += 1
        context_density = context_hits / (len(context_keywords) + 1e-6)

        # AO1: critical style & quotations
        ao1_metric = (quote_ratio * 0.6) + (analysis_density * 0.4)
        ao1_band = self._compute_band(ao1_metric)
        ao1_weight = criteria.get("ao", {}).get("AO1", {}).get("weight", 10)
        ao1_mark = self._band_to_mark(ao1_weight, ao1_band)
        ao1_just = (
            "Frequent quotations and analytical phrasing support a critical response"
            if ao1_band >= 4
            else "Limited textual references or analysis reduce the critical impact"
        )

        # AO2: analysis of language, form and structure
        ao2_metric = (analysis_density * 0.5) + (lexical * 0.5)
        ao2_band = self._compute_band(ao2_metric)
        ao2_weight = criteria.get("ao", {}).get("AO2", {}).get("weight", 10)
        ao2_mark = self._band_to_mark(ao2_weight, ao2_band)
        ao2_just = (
            "Demonstrates a wide vocabulary and analytical language when discussing techniques"
            if ao2_band >= 4
            else "Analysis of language and structure is limited or descriptive"
        )

        # AO3: context
        ao3_metric = context_density  # Already scaled roughly 0–1
        ao3_band = self._compute_band(ao3_metric)
        ao3_weight = criteria.get("ao", {}).get("AO3", {}).get("weight", 10)
        ao3_mark = self._band_to_mark(ao3_weight, ao3_band)
        ao3_just = (
            "Integrates contextual references to support interpretation"
            if ao3_band >= 4
            else "Little or no reference to context"
        )

        # AO4: technical accuracy and vocabulary
        ao4_metric = (readability * 0.5) + (lexical * 0.5)
        ao4_band = self._compute_band(ao4_metric)
        ao4_weight = criteria.get("ao", {}).get("AO4", {}).get("weight", 10)
        ao4_mark = self._band_to_mark(ao4_weight, ao4_band)
        ao4_just = (
            "Uses varied sentences, accurate spelling and sophisticated vocabulary"
            if ao4_band >= 4
            else "Technical errors or limited vocabulary hinder clarity"
        )

        # Overall band and mark (simple average of bands/marks)
        bands = [ao1_band, ao2_band, ao3_band, ao4_band]
        overall_band = round(sum(bands) / len(bands), 1)
        marks = [ao1_mark, ao2_mark, ao3_mark, ao4_mark]
        overall_mark = round(sum(marks), 1)

        return {
            "ao_scores": {
                "AO1": {"band": ao1_band, "mark": ao1_mark, "justification": ao1_just},
                "AO2": {"band": ao2_band, "mark": ao2_mark, "justification": ao2_just},
                "AO3": {"band": ao3_band, "mark": ao3_mark, "justification": ao3_just},
                "AO4": {"band": ao4_band, "mark": ao4_mark, "justification": ao4_just},
            },
            "overall_band": overall_band,
            "overall_mark": overall_mark,
            "features": feats,
        }
