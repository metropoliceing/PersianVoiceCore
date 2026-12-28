import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from voicecore.nava import NavaASR, is_silence_or_steady_noise


class NavaTests(unittest.TestCase):
    def test_guard_rejects_silence_and_steady_room_noise(self):
        self.assertTrue(is_silence_or_steady_noise([]))
        self.assertTrue(is_silence_or_steady_noise([0.0] * 239))
        self.assertTrue(is_silence_or_steady_noise([0.006, -0.006] * 1200))

    def test_guard_retains_quiet_changes_and_short_audio(self):
        self.assertFalse(is_silence_or_steady_noise([0.001] * 960 + [0.006] * 480))
        self.assertFalse(is_silence_or_steady_noise([0.006] * 240))

    def test_adapter_routes_calls_and_reuses_engine(self):
        with tempfile.TemporaryDirectory() as folder:
            wrapper = Path(folder) / "engine.py"
            model = Path(folder) / "model.bin"
            wrapper.touch()
            model.touch()
            read_wav = Mock(side_effect=[[0.0] * 480, [0.1] * 480])
            engine = Mock()
            engine.transcribe.return_value = ("سلام", 0.1, "truncated")
            factory = Mock(return_value=engine)
            with patch.dict(os.environ, {"VOICECORE_NAVA_ENGINE": str(wrapper),
                                         "VOICECORE_NAVA_MODEL": str(model)}):
                with patch("voicecore.nava.run_path",
                           return_value={"read_wav": read_wav, "Engine": factory}) as load:
                    adapter = NavaASR(gpu=False)
            load.assert_called_once_with(str(wrapper.resolve()))
            factory.assert_called_once_with(str(model.resolve()), gpu=False)
            self.assertEqual(adapter.transcribe(Path("noise.wav"), language="fa"), "")
            engine.transcribe.assert_not_called()
            with self.assertWarnsRegex(RuntimeWarning, "truncated"):
                self.assertEqual(adapter.transcribe(Path("speech.wav"), language="fa"), "سلام")
            read_wav.assert_called_with("speech.wav")
            engine.transcribe.assert_called_once_with([0.1] * 480, language="fa")
            with self.assertRaises(NotImplementedError):
                adapter.transcribe(Path("speech.wav"), language="fa", context="بتن")
            adapter.close()
            adapter.close()
            engine.close.assert_called_once()
            with self.assertRaises(RuntimeError):
                adapter.transcribe(Path("speech.wav"), language="fa")
