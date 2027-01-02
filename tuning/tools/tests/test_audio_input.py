"""Local audio input checks; no network, credentials or project media."""

import base64
import hashlib
import io
import json
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path
from unittest.mock import patch

from tools.audio_input import RATE, compress, excerpt, preview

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

    def test_adjacent_fractional_boundaries_partition_the_same_half_open_samples(self):
        path = self.source()
        with wave.open(str(path), "rb") as stream:
            source = stream.readframes(stream.getnframes())

        def frames(a, b):
            with wave.open(io.BytesIO(excerpt(path, a / RATE, b / RATE, 1)), "rb") as clip:
                return clip.readframes(clip.getnframes())

        # Rounding duration separately loses a sample in the first case and doubles one in the second.
        # Both endpoints at an exact half sample must advance, including ties at even indices.
        for a, b, c, start, cut, end in (
            (12000.4, 24001.6, 30001.6, 12000, 24002, 30002),
            (12000.6, 24001.4, 30001.4, 12001, 24001, 30001),
            (12000.5, 24000.5, 30000.5, 12001, 24001, 30001),
        ):
            with self.subTest(a=a, b=b, c=c):
                left, right = frames(a, b), frames(b, c)
                self.assertEqual((len(left), len(right)), (2 * (cut - start), 2 * (end - cut)))
                self.assertTrue(left + right == source[2 * start:2 * end])
                self.assertTrue(left + right == frames(a, c))

    def test_too_short_or_empty_windows_are_rejected_before_decoding(self):
        path = self.source()
        with patch("tools.audio_input.subprocess.run", side_effect=AssertionError("unexpected decode")):
            for size in (0.1, 1, 299):
                with self.subTest(samples=size), self.assertRaisesRegex(ValueError, "12.5 ms"):
                    excerpt(path, .5, .5 + size / RATE, 1)
        self.assertEqual(preview(excerpt(path, .5, .5 + 300 / RATE, 1))["duration"], .0125)

    def test_preview_follows_selected_samples(self):
        path = self.source()
        data = preview(excerpt(path, 0, None, 2))
        self.assertEqual(data["duration"], 1.5)
        self.assertEqual(data["waveform"], "·" * 16 + "▃" * 16 + "▁" * 16)
        self.assertEqual(data, preview(excerpt(path, 0, 1.5, 2)))
        self.assertEqual(preview(excerpt(path, 0, 1, 2)),
                         {"duration": 1, "waveform": "·" * 24 + "▃" * 24})

    def test_compress_is_repeatable_and_preserves_timing(self):
        wav = excerpt(self.source(), .375, .75, 1)
        encoded = compress(wav)
        self.assertTrue(encoded.startswith(b"OggS"))
        self.assertIn(b"OpusHead", encoded)
        self.assertEqual(compress(wav), encoded)

        pcm = subprocess.check_output([FFMPEG, "-nostdin", "-v", "error", "-i", "pipe:0",
                                       "-ar", str(RATE), "-f", "s16le", "pipe:1"], input=encoded)
        samples = memoryview(pcm).cast("h")
        self.assertEqual(len(samples), 3 * RATE // 8)
        # The step out of silence at 0.5 s is 125 ms into this excerpt.
        onset = max(range(1, len(samples)), key=lambda i: abs(samples[i] - samples[i - 1]))
        self.assertAlmostEqual(onset, RATE // 8, delta=2)

    def test_compress_rejects_non_wav(self):
        with self.assertRaises(ValueError):
            _ = compress(b"not a WAV")

    def test_cli_emits_repeatable_opus_and_digest_for_20_ms(self):
        cmd = [sys.executable, "-B", "-X", "utf8", "-m", "tools.audio_input", self.source(), ".49", ".51", "1"]
        output = subprocess.check_output(cmd)
        self.assertEqual(output, subprocess.check_output(cmd))
        info, payload = output.splitlines()
        encoded = base64.b64decode(payload, validate=True)
        self.assertTrue(encoded.startswith(b"OggS"))
        self.assertIn(b"OpusHead", encoded)
        self.assertEqual(json.loads(info), {"waveform": "·" * 24 + "▃" * 24, "duration": .02,
                                           "sha256": hashlib.sha256(encoded).hexdigest()})

    def test_excerpt_accepts_limit_300_and_rejects_301(self):
        path = self.source()
        self.assertEqual(preview(excerpt(path, 0, None, 300))["duration"], 1.5)
        with self.assertRaises(ValueError):
            _ = excerpt(path, 0, None, 301)

    def test_refuses_silent_truncation_and_invalid_windows(self):
        path = self.source()
        for start, end in [(0, None), (0, 1.1), (-1, .1), (0, 0), (1, 2), (2, None), (0, .001),
                           (1, 1.5 + 1 / RATE), (1e308, None), (float("nan"), .5), (0, float("inf"))]:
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
