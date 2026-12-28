"""Optional spoken-number conversion using a trusted local parser."""

from decimal import Decimal
import os
from pathlib import Path
import re
from runpy import run_path


_WORD = re.compile(r"[\w\u064b-\u065f\u0670\u200c\u200d-]+")
_SPACE = re.compile(r"[^\S\r\n]+")
_WEEKDAY = re.compile(r"[^\S\r\n]+شنبه(?![\w\u200c\u200d])")
_WEEKDAY_PREFIXES = {"یک", "دو", "سه", "چهار", "پنج"}
_AMBIGUOUS_SINGLE = {"یک", "یه", "یکی", "نه"}


class SpokenDigits:
    """Load textnorm.py and numbers_fa.py from a trusted local directory.

    With no path (including VOICECORE_DIGITS_PARSER), calls return the original text.
    Numbers below minimum stay as words, so fixed phrases such as «هر دو» survive.
    """

    def __init__(self, path=None, *, minimum=None):
        self._minimum = None if minimum is None else Decimal(str(minimum))
        path = path if path is not None else os.environ.get("VOICECORE_DIGITS_PARSER")
        self.enabled = bool(path)
        if self.enabled:
            root = Path(path).resolve(strict=True)
            self._tokenize = run_path(str(root / "textnorm.py"))["tokenize"]
            self._parse = run_path(str(root / "numbers_fa.py"))["parse_number_at"]

    def _runs(self, text):
        spans, tokens = [], []
        for word in _WORD.finditer(text):
            surface = word.group()
            # Keep written numbers, hyphenated identifiers and joined words intact.
            eligible = all(
                c.isalpha() or "\u064b" <= c <= "\u065f" or c == "\u0670" for c in surface
            )
            parts = self._tokenize(surface) if eligible else []
            if spans and (len(parts) != 1 or not _SPACE.fullmatch(text, spans[-1].end(), word.start())):
                yield spans, tokens
                spans, tokens = [], []
            if len(parts) == 1:
                spans.append(word)
                tokens.append(parts[0])
        if spans:
            yield spans, tokens

    def __call__(self, text):
        if not self.enabled:
            return text
        output = []
        last = 0
        for spans, tokens in self._runs(text):
            i = 0
            while i < len(tokens):
                value, end = self._parse(tokens, i)
                if value is None:
                    i += 1
                    continue
                if not i < end <= len(tokens):
                    raise ValueError("number parser returned an invalid token range")
                start_pos, end_pos = spans[i].start(), spans[end - 1].end()
                ambiguous = (
                    (end == i + 1 and tokens[i].key in _AMBIGUOUS_SINGLE)
                    or tokens[i].key == "نه"
                    # Preserve a partial parse such as «بیست و چهارمی».
                    or (end < len(tokens) and tokens[end].key == "و")
                    or (tokens[end - 1].key in _WEEKDAY_PREFIXES and _WEEKDAY.match(text, end_pos))
                )
                if not ambiguous:
                    number = Decimal(str(value))
                    if not number.is_finite():
                        raise ValueError("number parser returned a non-finite value")
                    if self._minimum is None or number >= self._minimum:
                        output.extend((text[last:start_pos], format(number, "f")))
                        last = end_pos
                i = end
        output.append(text[last:])
        return "".join(output)
