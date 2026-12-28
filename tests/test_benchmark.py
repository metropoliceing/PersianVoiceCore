from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from voicecore.benchmark import benchmark, read_references


class BenchmarkTests(unittest.TestCase):
    def test_paired_scores_use_one_transcription_and_count_silence_insertions(self):
        clips = {Path("speech.wav"): ("speech.wav", "۷۰"),
                 Path("silence.wav"): ("silence.wav", "")}
        adapter = Mock()
        adapter.transcribe.side_effect = ["هفتاد", "۹"]
        report = benchmark(adapter, clips, language="fa", context="context",
                           normalize_digits=lambda text: text.replace("هفتاد", "70"))
        raw = report["summary"]["raw"]
        converted = report["summary"]["with_digits"]
        self.assertEqual(adapter.transcribe.call_count, 2)
        adapter.transcribe.assert_any_call(Path("speech.wav"), language="fa", context="context")
        self.assertEqual(raw["wer"], 2)
        self.assertEqual(converted["wer"], 1)
        self.assertEqual(raw["number_integrity"], 0)
        self.assertEqual(converted["number_integrity"], 1)
        self.assertEqual(converted["unexpected_number_clips"], 1)
        self.assertGreaterEqual(converted["seconds_per_clip"], raw["seconds_per_clip"])

    def test_tsv_validates_all_paths_before_transcribing(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "clip.wav").touch()
            tsv = root / "refs.tsv"
            tsv.write_text("file\treference\nclip.wav\t\n", encoding="utf-8-sig")
            self.assertEqual(read_references(root, tsv), {root.resolve() / "clip.wav": ("clip.wav", "")})
            for name in ("../outside.wav", "clip.wav", "missing.wav", "invalid.mp3"):
                with self.subTest(name=name):
                    tsv.write_text(f"file\treference\nclip.wav\tصدا\n{name}\tمتن\n", encoding="utf-8")
                    with self.assertRaises((ValueError, FileNotFoundError)):
                        read_references(root, tsv)
