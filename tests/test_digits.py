import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from voicecore.digits import SpokenDigits


class DigitsTests(unittest.TestCase):
    def test_optional_hook_and_explicit_disable(self):
        with patch.dict(os.environ, {"VOICECORE_DIGITS_PARSER": ""}):
            self.assertEqual(SpokenDigits()("هفتاد  "), "هفتاد  ")
        with patch.dict(os.environ, {"VOICECORE_DIGITS_PARSER": "unused"}):
            self.assertEqual(SpokenDigits("")("هفتاد"), "هفتاد")

    def test_minimum_keeps_small_numbers_as_words(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "textnorm.py").write_text(
                'from types import SimpleNamespace\n'
                'def tokenize(text):\n'
                '    return [SimpleNamespace(key=word) for word in text.split()]\n', encoding="utf-8"
            )
            (root / "numbers_fa.py").write_text(
                'def parse_number_at(tokens, i):\n'
                '    value = {"دو": 2, "ده": 10, "هفتاد": 70}.get(tokens[i].key)\n'
                '    return value, i + 1 if value is not None else i\n', encoding="utf-8"
            )
            text = "هر دو نظر، ساعت ده، هفتاد نفر"
            self.assertEqual(SpokenDigits(root)(text), "هر 2 نظر، ساعت 10، 70 نفر")
            self.assertEqual(SpokenDigits(root, minimum=10)(text), "هر دو نظر، ساعت 10، 70 نفر")

    def test_local_parser_and_ambiguous_spans(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "textnorm.py").write_text(
                'from dataclasses import dataclass\n'
                '@dataclass\n'
                'class Token:\n'
                '    key: str\n'
                'def tokenize(text):\n'
                '    return [Token(word) for word in text.split()]\n', encoding="utf-8"
            )
            (root / "numbers_fa.py").write_text(
                'def parse_number_at(tokens, i):\n'
                '    examples = {("هفتاد", "و", "سه"): 73, ("یک", "و", "نیم"): 1.5,\n'
                '                ("هفتاد",): 70, ("یک",): 1, ("سه",): 3}\n'
                '    for phrase, value in examples.items():\n'
                '        end = i + len(phrase)\n'
                '        if tuple(t.key for t in tokens[i:end]) == phrase:\n'
                '            return value, end\n'
                '    return None, i\n', encoding="utf-8"
            )
            with patch.dict(os.environ, {"VOICECORE_DIGITS_PARSER": folder}):
                convert = SpokenDigits()
            self.assertEqual(convert("یک کار؛  هفتاد و سه، یک و نیم."), "یک کار؛  73، 1.5.")
            self.assertEqual(convert("سه‌شنبه، سه شنبه"), "سه‌شنبه، سه شنبه")
            self.assertEqual(convert("هفتاد و سه شنبه"), "هفتاد و سه شنبه")
            self.assertEqual(convert("هفتاد و سومین"), "هفتاد و سومین")
            self.assertEqual(convert("هفتاد، و سه"), "70، و 3")
            self.assertEqual(convert("هفتاد\nو سه"), "70\nو 3")
            self.assertEqual(convert("A-هفتاد ۰۰۷"), "A-هفتاد ۰۰۷")
