"""Synthetic captures, WAV files and in-process command lines for audio tests."""

from __future__ import annotations

import io
import json
import math
import runpy
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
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
    import numpy as np
    import soundfile as sf
    from numpy.typing import NDArray

if TYPE_CHECKING or VOCAL:
    from tools.audio import crepe_cache, voice_features

RATE = 48_000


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


@unittest.skipUnless(AUDIO, "Requires the repository's audio .venv")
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
        # pitch_gesture can request a second decode independently of the Voice stub.
        _ = cls.enterClassContext(patch.object(crepe_cache, "CACHE", cls.root / "crepe.sqlite"))
        cls.pitches = {}

        def track(path: Path, start: float, end: float):
            return [[i / 100, cls.pitches[path], 1.0] for i in range(round(start * 100), round(end * 100))]

        _ = cls.enterClassContext(patch.object(voice_features, "crepe_pitch", track))

    @classmethod
    def pitched_wav(cls, name: str, samples: NDArray[np.float64], hz: float) -> Path:
        path = cls.wav(name, samples)
        cls.pitches[path] = 69 + 12 * math.log2(hz / 440)
        return path
