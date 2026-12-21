import math
import unittest
from voicecore.acoustic import fit, predict, spectrum


class AcousticTest(unittest.TestCase):
    def test_frequency_classes_across_amplitudes(self):
        def features(freq, volume):
            return spectrum([volume * math.sin(2*math.pi*i*freq/16000)
                             for i in range(1600)], 16000)
        model = fit((freq, features(freq, 0.8)) for freq in (500, 1500))
        for freq in (500, 1500):
            self.assertEqual(predict(model, features(freq, 0.25)), freq)

    def test_invalid_input(self):
        for frame in ([], [0.0]*500, [1.0]*500, [float("nan")]*500):
            with self.assertRaises(ValueError):
                spectrum(frame, 8000)
        with self.assertRaises(ValueError):
            fit([])

    def test_cross_validation(self):
        from unittest.mock import patch
        from voicecore.pcvc import evaluate
        rows = [(c, v, [v, c/100]) for c in range(23) for v in range(6)]
        with patch("voicecore.pcvc.spectrum", side_effect=lambda x, rate: x):
            with patch("voicecore.pcvc.fit", wraps=fit) as train:
                self.assertEqual(evaluate(rows)["correct"], 138)
                self.assertEqual(train.call_count, 23)
            with self.assertRaises(ValueError):
                evaluate(rows[:-1])

    def test_unknown_input_refused(self):
        from voicecore.pcvc import load
        with self.assertRaises(ValueError):
            list(load(__file__))
