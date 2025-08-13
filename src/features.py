"""Feature extraction for essay scoring.

This module provides functions to extract simple quantitative features from an
essay.  The scoring engine uses these features to infer how well an essay
addresses each assessment objective.  Features are deliberately lightweight
to ensure they run quickly in a CPU‑only environment.
"""
from __future__ import annotations

from typing import Dict, List

from . import nlp_utils


def extract_features(text: str) -> Dict[str, float]:
    """Extract a dictionary of numerical features from an essay.

    The returned dictionary contains values normalised where appropriate.  If
    the essay is empty, all features default to zero.

    Features include:
    * ``sentence_count`` – number of sentences
    * ``word_count`` – number of words
    * ``avg_sentence_length`` – average number of words per sentence
    * ``lexical_richness`` – unique word ratio
    * ``quote_count`` – count of quotation marks (indicative of textual references)
    * ``noun_ratio`` – proportion of noun tokens
    * ``verb_ratio`` – proportion of verb tokens
    * ``adj_ratio`` – proportion of adjective tokens
    * ``adv_ratio`` – proportion of adverb tokens
    * ``readability`` – Flesch reading ease score
    * ``analysis_word_density`` – proportion of sentences containing analysis verbs
    """
    text = text.strip()
    if not text:
        return {
            "sentence_count": 0,
            "word_count": 0,
            "avg_sentence_length": 0.0,
            "lexical_richness": 0.0,
            "quote_count": 0,
            "noun_ratio": 0.0,
            "verb_ratio": 0.0,
            "adj_ratio": 0.0,
            "adv_ratio": 0.0,
            "readability": 0.0,
            "analysis_word_density": 0.0,
        }

    # Basic counts
    sentences = nlp_utils.sentence_split(text)
    num_sentences = len(sentences)
    num_words = nlp_utils.word_count(text)
    avg_sentence_length = (num_words / num_sentences) if num_sentences > 0 else 0.0
    lexical_richness = nlp_utils.lexical_richness(text)
    quote_count = nlp_utils.count_quotes(text)
    pos_dist = nlp_utils.pos_distribution(text)
    readability = nlp_utils.readability_score(text)

    # Analysis verbs (common words used in analytical writing)
    analysis_verbs = [
        "analyse", "explore", "suggest", "imply", "demonstrate", "illustrate",
        "indicate", "reveal", "portray", "convey", "highlight",
    ]
    analysis_sentence_hits = 0
    for sent in sentences:
        lowered = sent.lower()
        if any(word in lowered for word in analysis_verbs):
            analysis_sentence_hits += 1
    analysis_density = (analysis_sentence_hits / num_sentences) if num_sentences else 0.0

    return {
        "sentence_count": float(num_sentences),
        "word_count": float(num_words),
        "avg_sentence_length": float(avg_sentence_length),
        "lexical_richness": float(lexical_richness),
        "quote_count": float(quote_count),
        "noun_ratio": float(pos_dist.get("NOUN", 0.0)),
        "verb_ratio": float(pos_dist.get("VERB", 0.0)),
        "adj_ratio": float(pos_dist.get("ADJ", 0.0)),
        "adv_ratio": float(pos_dist.get("ADV", 0.0)),
        "readability": float(readability),
        "analysis_word_density": float(analysis_density),
    }
