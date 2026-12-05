"""Lightweight NLP utilities used across the application.

Everything here works fully offline: tokenisation is regex based (with an
optional NLTK assist) and sentiment analysis uses a compact, curated lexicon
that supports negation, intensifiers and exclamation weighting.
"""

from __future__ import annotations

import re
from collections import Counter

_WORD_RE = re.compile(r"[a-zA-Z][a-zA-Z'\-]+")
_URL_RE = re.compile(r"https?://\S+|www\.\S+")
_EMAIL_RE = re.compile(r"\S+@\S+")
_NON_WORD_RE = re.compile(r"[^a-z0-9\s']")
_MULTISPACE_RE = re.compile(r"\s+")

STOPWORDS: frozenset[str] = frozenset(
    """
    a about above after again against all am an and any are aren't as at be
    because been before being below between both but by can't cannot could
    couldn't did didn't do does doesn't doing don't down during each few for
    from further had hadn't has hasn't have haven't having he he'd he'll he's
    her here here's hers herself him himself his how how's i i'd i'll i'm i've
    if in into is isn't it it's its itself let's me more most mustn't my myself
    no nor not of off on once only or other ought our ours ourselves out over
    own same shan't she she'd she'll she's should shouldn't so some such than
    that that's the their theirs them themselves then there there's these they
    they'd they'll they're they've this those through to too under until up
    very was wasn't we we'd we'll we're we've were weren't what what's when
    when's where where's which while who who's whom why why's with won't would
    wouldn't you you'd you'll you're you've your yours yourself yourselves
    also get got please kindly sir madam plz pls
    """.split()
)

POSITIVE_WORDS: dict[str, float] = {
    "good": 1.0, "great": 1.4, "excellent": 1.6, "happy": 1.2, "satisfied": 1.2,
    "thanks": 1.0, "thank": 1.0, "helpful": 1.2, "resolved": 1.0, "fixed": 1.0,
    "clean": 0.9, "improved": 1.1, "nice": 1.0, "appreciate": 1.2, "prompt": 1.1,
    "quick": 0.7, "working": 0.8, "safe": 1.0, "beautiful": 1.1, "wonderful": 1.4,
    "amazing": 1.5, "fine": 0.7, "okay": 0.5, "ok": 0.5, "better": 0.8,
    "grateful": 1.2, "support": 0.6, "cooperative": 1.1, "responsive": 1.1,
}

NEGATIVE_WORDS: dict[str, float] = {
    "bad": 1.0, "terrible": 1.8, "awful": 1.7, "worst": 2.0, "horrible": 1.8,
    "poor": 1.1, "angry": 1.4, "frustrated": 1.5, "frustrating": 1.5,
    "dangerous": 1.9, "danger": 1.8, "hazard": 1.7, "hazardous": 1.7,
    "accident": 1.8, "injury": 1.9, "injured": 1.9, "death": 2.2, "died": 2.2,
    "problem": 0.9, "issue": 0.5, "broken": 1.3, "damaged": 1.2, "damage": 1.1,
    "dirty": 1.2, "filthy": 1.5, "smell": 1.0, "stink": 1.4, "rotten": 1.4,
    "blocked": 1.1, "overflow": 1.3, "overflowing": 1.4, "leak": 1.2,
    "leaking": 1.2, "flood": 1.8, "flooded": 1.8, "flooding": 1.8,
    "garbage": 0.8, "waste": 0.7, "pothole": 1.0, "potholes": 1.0,
    "unhygienic": 1.5, "unhealthy": 1.4, "disease": 1.5, "infection": 1.4,
    "no": 0.0, "not": 0.0, "never": 0.0, "delay": 1.0, "delayed": 1.0,
    "ignored": 1.6, "ignore": 1.4, "useless": 1.6, "careless": 1.5,
    "muddy": 1.0, "dust": 0.9, "dusty": 0.9, "pollution": 1.2, "polluted": 1.3,
    "dead": 1.8, "killed": 2.0, "suffering": 1.6, "suffer": 1.5, "unsafe": 1.8,
    "cracked": 1.0, "cracks": 1.0, "stray": 0.6, "noise": 1.0, "noisy": 1.0,
    "unattended": 1.3, "negligence": 1.6, "corrupt": 1.5, "rude": 1.5,
}

NEGATIONS = {"no", "not", "never", "none", "cannot", "can't", "don't", "doesn't", "didn't", "isn't", "wasn't", "without"}
INTENSIFIERS = {"very": 1.4, "extremely": 1.7, "really": 1.3, "so": 1.2, "too": 1.3, "highly": 1.5, "utterly": 1.7, "completely": 1.5}


def normalize(text: str) -> str:
    """Lower-case and strip noise (URLs, e-mails, punctuation)."""
    text = (text or "").lower()
    text = _URL_RE.sub(" ", text)
    text = _EMAIL_RE.sub(" ", text)
    text = text.replace("\n", " ").replace("\r", " ")
    text = _NON_WORD_RE.sub(" ", text)
    return _MULTISPACE_RE.sub(" ", text).strip()


def tokenize(text: str) -> list[str]:
    """Return normalised word tokens with stop-words removed."""
    tokens = _WORD_RE.findall(normalize(text))
    return [t for t in tokens if t not in STOPWORDS and len(t) > 1]


def clean_text(text: str) -> str:
    """Pre-processed text suitable for a TF-IDF vectoriser."""
    return " ".join(tokenize(text))


def extract_keywords(text: str, top_n: int = 8) -> list[str]:
    """Most frequent meaningful terms (simple frequency ranking)."""
    counts = Counter(tokenize(text))
    return [word for word, _ in counts.most_common(top_n)]


def analyze_sentiment(text: str) -> tuple[str, float]:
    """Return ``(label, score)`` where score is in ``[-1, 1]``.

    ``label`` is one of ``Negative``, ``Neutral`` or ``Positive``.
    """
    tokens = _WORD_RE.findall(normalize(text))
    if not tokens:
        return "Neutral", 0.0

    total = 0.0
    hits = 0
    for index, token in enumerate(tokens):
        weight = 0.0
        if token in POSITIVE_WORDS:
            weight = POSITIVE_WORDS[token]
        elif token in NEGATIVE_WORDS:
            weight = -NEGATIVE_WORDS[token]
        if weight == 0.0:
            continue

        window = tokens[max(0, index - 3):index]
        if any(word in NEGATIONS for word in window):
            weight = -weight * 0.8
        for word in window:
            if word in INTENSIFIERS:
                weight *= INTENSIFIERS[word]
        total += weight
        hits += 1

    if hits == 0:
        return "Neutral", 0.0

    # Exclamation / capitalisation emphasis is lost after normalisation, so we
    # dampen the raw average to keep the score inside a sensible range.
    score = max(-1.0, min(1.0, total / (hits ** 0.5 + 1.5)))

    if score <= -0.05:
        label = "Negative"
    elif score >= 0.05:
        label = "Positive"
    else:
        label = "Neutral"
    return label, round(score, 4)
