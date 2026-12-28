"""Offline ASR adapter for the locally installed Parsyar-Voice wrapper."""

import os
from pathlib import Path
from runpy import run_path
from threading import Lock
import warnings


def is_silence_or_steady_noise(samples):
    """Apply the AIBridge Nava worker's RMS thresholds to 16 kHz audio."""
    frame_size = 480  # 30 ms
    levels = []
    for start in range(0, len(samples), frame_size):
        frame = samples[start:start + frame_size]
        levels.append((sum(sample * sample for sample in frame) / len(frame)) ** 0.5)
    if not levels or max(levels) < 0.0008:
        return True
    levels.sort()
    peak = levels[-1]
    return len(levels) > 1 and peak < 0.02 and peak < 2.5 * levels[len(levels) // 5]


class NavaASR:
    """Reuse one model session. Call close() when finished."""

    def __init__(self, engine_path=None, model_path=None, *, gpu=True, guard=True):
        engine_path = engine_path or os.environ.get("VOICECORE_NAVA_ENGINE")
        model_path = model_path or os.environ.get("VOICECORE_NAVA_MODEL")
        if not engine_path or not model_path:
            raise ValueError("set VOICECORE_NAVA_ENGINE and VOICECORE_NAVA_MODEL, or pass both paths")
        model = Path(model_path).resolve(strict=True)
        if not model.is_file():
            raise ValueError("model path must point to a file")
        wrapper = run_path(str(Path(engine_path).resolve(strict=True)))
        self._read_wav = wrapper["read_wav"]
        self._engine = wrapper["Engine"](str(model), gpu=gpu)
        self._guard = guard
        self._lock = Lock()

    def transcribe(self, audio: Path, *, language: str, context: str = "") -> str:
        if context:
            raise NotImplementedError("the installed Nava wrapper does not accept context")
        with self._lock:
            if self._engine is None:
                raise RuntimeError("Nava session is closed")
            samples = self._read_wav(os.fspath(audio))
            if self._guard and is_silence_or_steady_noise(samples):
                return ""
            text, _, warning = self._engine.transcribe(samples, language=language)
        if warning:
            warnings.warn(f"Nava: {warning}", RuntimeWarning, stacklevel=2)
        return text

    def close(self):
        with self._lock:
            if self._engine is not None:
                self._engine.close()
                self._engine = None
