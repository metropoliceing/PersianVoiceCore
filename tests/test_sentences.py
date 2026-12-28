import unittest

from voicecore.sentences import aggregate, clean, errors


class SentenceTests(unittest.TestCase):
    def test_normalized_persian(self):
        self.assertEqual(clean("  كدام‌يك، امروز؟ "), "کدام یک امروز")
        self.assertEqual(errors("امروز باران می‌بارد.", "امروز باران می بارد")["word_edits"], 0)

    def test_weighted_rates_include_missing_output(self):
        rows = [errors("یک دو سه", "یک دو سه"), errors("چهار", "")]
        report = aggregate(rows)
        self.assertEqual(report["wer"], .25)
        self.assertAlmostEqual(report["cer"], 4 / 10)
        with self.assertRaises(ValueError):
            aggregate([])

    def test_joined_words_and_empty_references(self):
        row = errors("به دست", "بدست")
        self.assertEqual(row["character_edits"], 1)
        self.assertEqual(errors("به دست", "بهدست")["character_edits"], 0)
        report = aggregate([errors("", "صدا")])
        self.assertEqual((report["word_edits"], report["character_edits"]), (1, 3))
        self.assertIsNone(report["wer"])
        self.assertIsNone(report["cer"])
