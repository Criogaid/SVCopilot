"""Synthetic captures, WAV files and in-process command lines for audio tests."""

from __future__ import annotations

import io
import json
import math
import os
import runpy
import sys
import unittest
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from importlib.util import find_spec
from inspect import getfile
from pathlib import Path
from tempfile import TemporaryDirectory
from types import ModuleType
from typing import TYPE_CHECKING, ClassVar
from unittest.mock import patch

AUDIO = all(find_spec(name) for name in ("numpy", "scipy", "soundfile"))
VOCAL = AUDIO and all(find_spec(name) for name in ("torch", "torchaudio", "torchcrepe"))
if TYPE_CHECKING or AUDIO:
    # NumPy 和 SciPy 各自的 OpenBLAS 会按线程预留内存，限制离线测试及其子进程的默认用量。
    _ = os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

    import numpy as np
    import soundfile as sf
    from numpy.typing import NDArray

if TYPE_CHECKING or VOCAL:
    from tools.audio import pitch_gesture, voice_features

RATE = 48_000


@contextmanager
def phoneme_network(root: Path):
    """保留真实的重采样、概率换算和 CTC 解码，只替换模型和词表。"""
    from tools.audio import reference_prep

    (root / "vocab.json").write_text('{"PAD": 0, "k": 1, "a": 2}', encoding="utf-8")
    labels = [0] * 18 + [1, 1, 0, 2, 2, 2] + [0] * 25
    with patch.object(reference_prep, "RECOGNIZER", root), patch("onnxruntime.InferenceSession") as session:
        session.return_value.run.return_value = [4 * np.eye(3, dtype=np.float32)[labels][None]]
        yield


def harmonic(hz: float) -> NDArray[np.float64]:
    phase = 2 * np.pi * hz * np.arange(RATE) / RATE
    order = np.arange(1, 13)[:, None]
    return 0.2 * (np.sin(order * phase) / order).sum(axis=0)


def timing(root: Path, end: float = 0.8):
    """One か at 120 BPM. The captured pitch already includes the group's five semitones."""
    groups, phones = root / f"分组 うた {end}.json", root / f"音素 か {end}.json"
    blicks_per_second = 2 * 705600000
    common = {"onset": round(0.25 * blicks_per_second), "duration": round((end - 0.25) * blicks_per_second)}
    note = {**common, "lyrics": "か", "startSeconds": 0.25, "endSeconds": end, "pitch": 69, "detune": 12}
    group = {"name": "歌", "track": "主唱", "offset": 0, "pitchOffset": 5, "muted": False, "notes": [note]}
    timed = {**common, "scoreStart": 0.25, "scoreEnd": end,
             "phonemes": [{"symbol": "k", "start": 0.2, "end": 0.3}, {"symbol": "a", "start": 0.3, "end": end}]}
    _ = groups.write_text(json.dumps({"groups": [group]}, ensure_ascii=False), encoding="utf-8")
    _ = phones.write_text(json.dumps({"歌": [timed]}, ensure_ascii=False), encoding="utf-8")
    return "--groups", groups, "--phones", phones, "--track", "主唱"


def cli(module: ModuleType, *args: str | Path | float):
    out = io.StringIO()
    with patch.object(sys, "argv", [module.__name__, *map(str, args)]), redirect_stdout(out):
        if hasattr(module, "main"):
            module.main()
        else:
            # Some scripts configure the shared parser only in their __main__ block.
            _ = runpy.run_path(getfile(module), run_name="__main__")
    return json.loads(out.getvalue())


@unittest.skipUnless(AUDIO, "Requires the audio environment in tuning/.venv")
class AudioCase(unittest.TestCase):
    root: ClassVar[Path]

    @classmethod
    def setUpClass(cls):
        cls.root = Path(cls.enterClassContext(TemporaryDirectory()))

    @classmethod
    def wav(cls, name: str, samples: NDArray[np.float64]) -> Path:
        path = cls.root / name
        sf.write(path, samples, RATE, subtype="FLOAT")
        return path

    def reject(self, module: ModuleType, *args: str | Path | float, hint: str) -> None:
        errors = io.StringIO()
        with redirect_stderr(errors), self.assertRaises(SystemExit) as stop:
            cli(module, *args)
        self.assertEqual(stop.exception.code, 2, errors.getvalue())
        self.assertIn(hint, errors.getvalue().strip().splitlines()[-1])


@unittest.skipUnless(VOCAL, "Requires torchcrepe and its PyTorch dependencies")
class VocalCase(AudioCase):
    pitches: ClassVar[dict[Path, float]]

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.addClassCleanup(np.random.set_state, np.random.get_state())  # Voice seeds the global RNG.
        cls.pitches = {}

        def track(path: Path, start: float, end: float, *, leaps: bool = False, window=None):
            return [[i / 100, cls.pitches[path], 1.0] for i in range(round(start * 100), round(end * 100))]

        _ = cls.enterClassContext(patch.object(voice_features, "crepe_pitch", track))
        _ = cls.enterClassContext(patch.object(pitch_gesture, "crepe_pitch", track))

    @classmethod
    def pitched_wav(cls, name: str, samples: NDArray[np.float64], hz: float) -> Path:
        path = cls.wav(name, samples)
        cls.pitches[path] = 69 + 12 * math.log2(hz / 440)
        return path
