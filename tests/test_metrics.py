import json
import unittest
from pathlib import Path

from voicecore.metrics import score


class MetricsTests(unittest.TestCase):
    def test_synthetic_pairs(self):
        path = Path(__file__).with_name("fixtures") / "transcripts.json"
        pairs = json.loads(path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(pairs), 12)
        for ref, hyp, same_numbers, word_edits, word_count in pairs:
            with self.subTest(reference=ref):
                result = score(ref, hyp)
                self.assertEqual(result.numbers_match, same_numbers)
                self.assertAlmostEqual(result.wer, word_edits / word_count)
                self.assertEqual(result.cer == 0, word_edits == 0)

    def test_character_edits(self):
        self.assertAlmostEqual(score("کار", "بار").cer, 1 / 3)
        self.assertEqual(score("آ ب", "آب").cer, 1 / 3)
        self.assertEqual(score("آ", "آ ب ج").wer, 2)
        self.assertEqual(score("آ", "آ ب ج").cer, 4)

    def test_empty(self):
        with self.assertRaises(ValueError):
            score("  ", "سلام")
        result = score("شماره ۲", "")
        self.assertEqual((result.wer, result.cer, result.numbers_match), (1, 1, False))
