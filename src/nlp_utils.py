"""Basic natural language processing utilities.

These functions provide lightweight NLP operations used by the scoring engine
and feedback generator.  They are deliberately simple to avoid heavy
dependencies and to run comfortably on Streamlit’s Community Cloud.

If the optional ``spaCy`` model ``en_core_web_sm`` is available, some
functions (like part‑of‑speech tagging) will use it for better accuracy.  If
not, NLTK’s tagger is used as a fallback.  Before using POS tagging with
NLTK, ensure that the required resources have been downloaded.  The
``download_nltk_resources`` function can be called at start‑up to fetch
``punkt`` and ``averaged_perceptron_tagger``.
"""
from __future__ import annotations

import re
from typing import Dict, List, Tuple

import nltk
from nltk import word_tokenize, sent_tokenize
from nltk.corpus import stopwords

try:
    import spacy  # type: ignore
    _SPACY_AVAILABLE = True
except ImportError:  # pragma: no cover
    spacy = None  # type: ignore
    _SPACY_AVAILABLE = False

try:
    import textstat  # type: ignore
    _TEXTSTAT_AVAILABLE = True
except ImportError:  # pragma: no cover
    textstat = None  # type: ignore
    _TEXTSTAT_AVAILABLE = False


def download_nltk_resources() -> None:
    """Download required NLTK resources if they are not already present.

    This function checks for the ``punkt`` and ``averaged_perceptron_tagger``
    resources and downloads them silently if necessary.  It also downloads
    ``wordnet`` and ``omw-1.4`` which are used by the next‑level rewrite
    module to look up synonyms.  It is safe to call multiple times.
    """
    try:
        nltk.data.find("tokenizers/punkt")
    except LookupError:  # pragma: no cover
        nltk.download("punkt")
    try:
        nltk.data.find("taggers/averaged_perceptron_tagger")
    except LookupError:  # pragma: no cover
        nltk.download("averaged_perceptron_tagger")

    # Download WordNet corpora for synonym lookup.  The wordnet lexicon
    # contains English lexical databases, and omw‑1.4 provides multilingual
    # mappings required by WordNet.  Without these, the next_level module
    # cannot perform synonym substitutions.  Wrap in try/except to avoid
    # noisy errors when resources are already present.
    try:
        nltk.data.find("corpora/wordnet")
    except LookupError:  # pragma: no cover
        nltk.download("wordnet")
    try:
        nltk.data.find("corpora/omw-1.4")
    except LookupError:  # pragma: no cover
        nltk.download("omw-1.4")


def sentence_split(text: str) -> List[str]:
    """Split a text into sentences using NLTK.

    Parameters
    ----------
    text: str
        Input text.

    Returns
    -------
    list of str
        List of sentence strings.
    """
    download_nltk_resources()
    return sent_tokenize(text)


def word_count(text: str) -> int:
    """Count the number of words in a text (simple whitespace/token split)."""
    return len([w for w in re.split(r"\W+", text) if w])


def lexical_richness(text: str) -> float:
    """Compute the lexical diversity (unique words / total words).

    Returns 0 for empty input.
    """
    tokens = [w.lower() for w in re.split(r"\W+", text) if w]
    total = len(tokens)
    if total == 0:
        return 0.0
    unique = len(set(tokens))
    return unique / total


def pos_distribution(text: str) -> Dict[str, float]:
    """Compute a simple distribution of parts of speech.

    Returns a dictionary mapping coarse POS tags to their relative frequency.
    Uses spaCy if available; otherwise falls back to NLTK.  Tag categories
    include nouns, verbs, adjectives and others.
    """
    tokens: List[str]
    if _SPACY_AVAILABLE:
        # lazy load model
        try:
            nlp = spacy.load("en_core_web_sm", disable=["ner"])
        except Exception:  # pragma: no cover
            nlp = spacy.blank("en")
        doc = nlp(text)
        tags = [token.pos_ for token in doc]
    else:
        download_nltk_resources()
        tokens = word_tokenize(text)
        tags = [tag for _, tag in nltk.pos_tag(tokens)]
    total = len(tags)
    if total == 0:
        return {}
    # Map tags to coarse categories
    categories = {"NOUN": ["NN", "NNS", "NNP", "NNPS"],
                  "VERB": ["VB", "VBD", "VBG", "VBN", "VBP", "VBZ"],
                  "ADJ": ["JJ", "JJR", "JJS"],
                  "ADV": ["RB", "RBR", "RBS"],
                  "PRON": ["PRP", "PRP$", "WP", "WP$"],
                  "OTHER": []}
    freq: Dict[str, float] = {key: 0.0 for key in categories}
    # For spaCy tags (UPOS), map directly where possible
    if _SPACY_AVAILABLE:
        for tag in tags:
            if tag in freq:
                freq[tag] += 1
            else:
                freq["OTHER"] += 1
    else:
        for tag in tags:
            placed = False
            for cat, tagset in categories.items():
                if tag in tagset:
                    freq[cat] += 1
                    placed = True
                    break
            if not placed:
                freq["OTHER"] += 1
    # Normalise frequencies
    for key in freq:
        freq[key] = freq[key] / total
    return freq


def readability_score(text: str) -> float:
    """Compute a readability metric using ``textstat`` if available.

    Returns the Flesch Reading Ease score (higher is easier to read).  If
    ``textstat`` is not installed, returns 0.0.  Scores typically range
    between 0 (very difficult) and 100 (very easy).
    """
    if _TEXTSTAT_AVAILABLE:
        try:
            score = textstat.flesch_reading_ease(text)  # type: ignore
            return float(score)
        except Exception:  # pragma: no cover
            return 0.0
    return 0.0


def count_quotes(text: str) -> int:
    """Count the number of quotations (embedded citations) in the text.

    We consider both single and double quotation marks as indicators of quoting
    the source material.  This simple heuristic is used to infer AO1
    performance (use of textual references).
    """
    return text.count("\"") + text.count("'")
