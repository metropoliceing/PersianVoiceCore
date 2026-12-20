"""Offline comparisons of reference and candidate transcripts."""

import re
from dataclasses import dataclass
from unicodedata import decimal

from .context import normalize


def _distance(left, right):
    """Levenshtein edit count with a single previous row."""
    if len(left) < len(right):
        left, right = right, left
    row = list(range(len(right) + 1))
    for i, a in enumerate(left, 1):
        previous, row = row, [i]
        for j, b in enumerate(right, 1):
            row.append(min(row[-1] + 1, previous[j] + 1,
                           previous[j - 1] + (a != b)))
    return row[-1]


def _numbers(text):
    # Compare written digits, keeping signs, grouping and leading zeros.
    text = "".join(str(decimal(c)) if c.isdecimal() else c for c in text)
    text = text.translate(str.maketrans("٫٬−", ".,-"))
    return re.findall(r"[+-]?(?:\d+(?:[.,]\d+)*|\.\d+)", text)


@dataclass(frozen=True)
class TranscriptScore:
    wer: float
    cer: float
    numbers_match: bool


def score(reference: str, candidate: str) -> TranscriptScore:
    """Compare a single utterance. Rates are fractions and can exceed 1."""
    ref, hyp = (" ".join(normalize(s).split()) for s in (reference, candidate))
    if not ref:
        raise ValueError("reference must contain text")
    words = ref.split()
    return TranscriptScore(
        wer=_distance(words, hyp.split()) / len(words),
        cer=_distance(ref, hyp) / len(ref),
        numbers_match=_numbers(ref) == _numbers(hyp),
    )
