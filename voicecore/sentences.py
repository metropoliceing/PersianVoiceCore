"""Aggregate edit counts across a set of utterances."""
import unicodedata

from .context import normalize
from .metrics import _distance

def clean(text):
    text = "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in text)
    text = "".join(" " if unicodedata.category(c).startswith("P") else c
                   for c in normalize(text).casefold())
    return " ".join(text.split())


def errors(reference, hypothesis):
    ref, hyp = clean(reference), clean(hypothesis)
    ref_words, hyp_words = ref.split(), hyp.split()
    ref_letters, hyp_letters = "".join(ref_words), "".join(hyp_words)
    return {
        "words": len(ref_words),
        "word_edits": _distance(ref_words, hyp_words),
        "characters": len(ref_letters),
        "character_edits": _distance(ref_letters, hyp_letters),
    }


def aggregate(rows):
    if not rows:
        raise ValueError("no sentences")
    totals = {k: sum(row[k] for row in rows)
              for k in ("words", "word_edits", "characters", "character_edits")}
    words, characters = totals["words"], totals["characters"]
    return dict(
        totals,
        wer=totals["word_edits"] / words if words else None,
        cer=totals["character_edits"] / characters if characters else None,
        sentences=len(rows),
    )
