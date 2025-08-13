"""Span‑level highlighting and heat‑map generation for essays.

This module computes simple weights for each sentence in an essay and
produces HTML that highlights sentences based on those weights.  The aim
is to visually indicate which parts of the essay are strong (e.g. those
containing quotations or analytical language) and which might need
improvement.  Colours are applied using semi‑transparent backgrounds with
varying alpha values.
"""
from __future__ import annotations

from typing import List, Tuple

from .nlp_utils import sentence_split


def compute_sentence_weights(essay: str) -> Tuple[List[str], List[float]]:
    """Compute a simple weight for each sentence based on quotation and analysis.

    Sentences containing embedded quotes (single or double quotation marks)
    and analysis verbs receive higher weights.  Sentence length also
    contributes modestly to the score, rewarding more developed points.

    Parameters
    ----------
    essay: str
        The essay text.

    Returns
    -------
    tuple of (list of sentences, list of floats)
        Each float in the second list is in the range [0, 1], where
        0 corresponds to a weak sentence and 1 corresponds to a strong one.
    """
    sentences = sentence_split(essay)
    weights: List[float] = []
    for sent in sentences:
        weight = 0.0
        # Quotation marks are strong indicators of evidence (AO1)
        quote_count = sent.count('"') + sent.count("'")
        if quote_count > 0:
            weight += 0.5
        # Presence of analysis verbs suggests deeper analysis (AO2)
        lowered = sent.lower()
        analysis_verbs = [
            "analyse",
            "explore",
            "suggest",
            "imply",
            "demonstrate",
            "illustrate",
            "indicate",
            "reveal",
            "portray",
            "convey",
            "highlight",
        ]
        if any(v in lowered for v in analysis_verbs):
            weight += 0.3
        # Longer sentences may indicate developed points but limit effect
        tokens = sent.split()
        if len(tokens) > 15:
            weight += 0.1
        # Cap weight at 1.0
        if weight > 1.0:
            weight = 1.0
        weights.append(weight)
    return sentences, weights


def to_html(sentences: List[str], weights: List[float]) -> str:
    """Convert sentences and weights into an HTML string with highlights.

    Each sentence is wrapped in a ``span`` whose background colour opacity
    corresponds to its weight.  A higher weight produces a more opaque
    highlight.  A subtle amber colour is used to avoid overwhelming the
    reader.  This HTML can be passed directly to ``st.markdown`` with
    ``unsafe_allow_html=True``.

    Parameters
    ----------
    sentences: list of str
        Sentences to highlight.
    weights: list of float
        Normalised weights for each sentence in the same order.

    Returns
    -------
    str
        An HTML fragment with coloured spans.
    """
    html_parts: List[str] = []
    for sent, weight in zip(sentences, weights):
        # Choose an amber background colour (RGB: 255, 236, 179) with alpha
        alpha = max(0.05, min(weight, 1.0))  # ensure a minimum tint
        rgba = f"rgba(255, 236, 179, {alpha:.2f})"
        html_parts.append(
            f'<span style="background-color: {rgba}; padding:2px; margin-bottom:2px; display:inline-block;">{sent.strip()} </span>'
        )
    return " ".join(html_parts)
