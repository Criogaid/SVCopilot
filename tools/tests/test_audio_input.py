"""Local audio input checks; no network, credentials or project media."""

import io
import shutil
import struct
import subprocess
import tempfile
import unittest
import wave
from pathlib import Path

from tools.audio_input import RATE, excerpt, preview

FFMPEG = shutil.which("ffmpeg") or str(Path.home() / ".agent-tools/bin/ffmpeg.exe")


@unittest.skipUnless(Path(FFMPEG).is_file(), "FFmpeg required for Pi audio")
class AudioInputTests(unittest.TestCase):
    def source(self) -> Path:
        path = Path(self.enterContext(tempfile.TemporaryDirectory())) / "人声 A.wav"
        with wave.open(str(path), "wb") as stream:
            stream.setparams((1, 2, RATE, 0, "NONE", "NONE"))
            for value in (0, 4096, -1024):
                stream.writeframes(struct.pack("<h", value) * (RATE // 2))
        return path

    def test_slice_preserves_sample_range_and_gain(self):
        path = self.source()
        original = path.read_bytes()
        with wave.open(io.BytesIO(excerpt(path, .75, 1.25, 1)), "rb") as clip:
            self.assertEqual(clip.getparams()[:4], (1, 2, RATE, RATE // 2))
            self.assertEqual(clip.readframes(RATE), struct.pack("<h", 4096) * (RATE // 4)
                             + struct.pack("<h", -1024) * (RATE // 4))
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(excerpt(path, .5, None, 1), excerpt(path, .5, 1.5, 1))

    def test_preview_follows_selected_samples(self):
        path = self.source()
        data = preview(excerpt(path, 0, None, 2))
        self.assertEqual(data["duration"], 1.5)
        self.assertEqual(data["waveform"], "·" * 16 + "▃" * 16 + "▁" * 16)
        self.assertEqual(data, preview(excerpt(path, 0, 1.5, 2)))
        self.assertEqual(preview(excerpt(path, 0, 1, 2)),
                         {"duration": 1, "waveform": "·" * 24 + "▃" * 24})

    def test_excerpt_accepts_limit_300_and_rejects_301(self):
        path = self.source()
        self.assertEqual(preview(excerpt(path, 0, None, 300))["duration"], 1.5)
        with self.assertRaises(ValueError):
            _ = excerpt(path, 0, None, 301)

    def test_refuses_silent_truncation_and_invalid_windows(self):
        path = self.source()
        for start, end in [(0, None), (0, 1.1), (-1, .1), (0, 0), (1, 2), (2, None), (0, .001)]:
            with self.subTest(start=start, end=end), self.assertRaises(ValueError):
                _ = excerpt(path, start, end, 1)

    def test_aac_priming_does_not_shift_m4a_slices(self):
        src = self.source()
        dst = src.with_suffix(".m4a")
        _ = subprocess.run([FFMPEG, "-nostdin", "-v", "error", "-i", str(src), str(dst)], check=True)
        with wave.open(io.BytesIO(excerpt(dst, 0, None, 2)), "rb") as full:
            full.setpos(RATE // 2)
            with wave.open(io.BytesIO(excerpt(dst, .5, 1.25, 1)), "rb") as part:
                self.assertEqual(part.readframes(RATE), full.readframes(3 * RATE // 4))
