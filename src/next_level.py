"""Generate a next‑level rewrite of a student essay.

This module provides a simple mechanism to produce an improved version of the
student’s essay while retaining their overall voice.  It uses a small set
of vocabulary upgrades and appends analytical clauses to encourage deeper
analysis.  The function returns both the improved text and a set of
annotations explaining the changes.  This rewrite does **not** attempt to
exactly mirror official examiner expectations—it merely offers a helpful
example for students to consider.
"""
from __future__ import annotations

import re
from typing import Dict, List, Tuple

from .nlp_utils import sentence_split, download_nltk_resources


# Manual synonym mapping for common, simplistic words.  This small dictionary
# upgrades vocabulary without relying on large external models.  Keys are
# lowercase; values are slightly more sophisticated synonyms.  Only a few
# entries are needed to demonstrate the concept.
_SYNONYM_MAP: Dict[str, str] = {
    "shows": "demonstrates",
    "show": "demonstrates",
    "tells": "conveys",
    "tell": "conveys",
    "says": "states",
    "say": "states",
    "good": "effective",
    "bad": "ineffective",
    "very": "extremely",
    "big": "significant",
    "small": "minor",
    "happy": "joyful",
    "sad": "sorrowful",
}

# Analysis verbs used to determine whether a sentence already contains a
# critical clause.  If none are present, the improve function appends an
# analytical sentence to strengthen AO2/AO3 commentary.
_ANALYSIS_VERBS: List[str] = [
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


def improve_text(essay: str, results: Dict[str, any]) -> Tuple[str, str]:
    """Return an improved rewrite of the given essay with annotations.

    The function upgrades certain simplistic words using a synonym map,
    ensures sentences end with proper punctuation and appends a short
    analytical clause to sentences that lack critical language.  It also
    generates a brief annotation describing each change made.  This
    implementation is deliberately lightweight; it does not use large
    language models and therefore runs comfortably on free Streamlit tiers.

    Parameters
    ----------
    essay: str
        The original student essay.
    results: dict
        The output from ``EssayScorer.score_essay``.  Currently unused but
        included for potential future enhancements (e.g. tailoring the
        rewrite based on AO scores).

    Returns
    -------
    tuple of (str, str)
        The improved essay text and a single string containing
        newline‑separated annotations explaining modifications.
    """
    download_nltk_resources()  # ensure resources for sentence splitting
    sentences = sentence_split(essay)
    improved_sentences: List[str] = []
    annotations: List[str] = []

    for sent in sentences:
        original = sent.strip()
        # Tokenise by splitting on whitespace and punctuation.  Keep apostrophe
        # within words (e.g., "it's").  We rebuild the sentence without
        # introducing extraneous spaces by joining on single spaces later.
        tokens = re.findall(r"\w+['’]?\w+|\w+", original)
        improved_tokens: List[str] = []
        for tok in tokens:
            lower = tok.lower()
            if lower in _SYNONYM_MAP:
                new_tok = _SYNONYM_MAP[lower]
                # Preserve original capitalisation if at sentence start or
                # capitalised in the source.
                if tok[0].isupper():
                    new_tok = new_tok.capitalize()
                improved_tokens.append(new_tok)
                annotations.append(f"Replaced '{tok}' with '{new_tok}' to enhance vocabulary.")
            else:
                improved_tokens.append(tok)

        # Reconstruct the sentence and preserve trailing punctuation
        # (If punctuation is present at the end of the original sentence, it
        # may not be captured by the regex, so we append it later.)
        core_sentence = " ".join(improved_tokens)
        # Extract trailing punctuation
        trailing_punct_match = re.search(r"[.!?]+$", original)
        trailing_punct = trailing_punct_match.group(0) if trailing_punct_match else ""

        # Append an analytical clause if the sentence lacks analysis verbs or quotes
        lower_core = core_sentence.lower()
        if not any(v in lower_core for v in _ANALYSIS_VERBS) and '"' not in original and "'" not in original:
            core_sentence += " This illustrates the writer's intent"
            annotations.append("Added an analytical clause to clarify significance.")

        # Ensure sentence ends with punctuation
        if trailing_punct:
            improved_sentence = f"{core_sentence}{trailing_punct}"
        else:
            improved_sentence = core_sentence.strip() + "."
        improved_sentences.append(improved_sentence)

    # Join improved sentences with a space for readability
    improved_text = " ".join(improved_sentences)
    # Remove duplicate annotations while preserving order
    seen = set()
    unique_annotations: List[str] = []
    for note in annotations:
        if note not in seen:
            unique_annotations.append(note)
            seen.add(note)
    annotation_text = "\n".join(unique_annotations)
    return improved_text, annotation_text
