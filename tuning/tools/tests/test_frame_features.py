"""Preserve the original 44.1 kHz brightness scale while sharing PCM I/O and report rules."""

import json
import sys
from typing import TYPE_CHECKING
from unittest.mock import patch

from tools.tests.audio_fixtures import AUDIO, AudioCase

if TYPE_CHECKING or AUDIO:
    import numpy as np
    import soundfile as sf

    from tools.audio import frame_features as frames


class FrameFeatures(AudioCase):
    def test_original_rate_mid_and_left_are_never_resampled_via_a_48k_clip(self):
        # Endpoints from the previous 2048/441 implementation on the same seeded noise.
        expected = {44100: ([-23.27, 2.98], [-26.25, 3.52]),
                    48000: ([-23.67, 4.25], [-26.59, 3.21]),
                    96000: ([-26.88, 2.82], [-29.67, 3.88])}
        rng = np.random.default_rng(889)
        for rate, (first_left, last_mid) in expected.items():
            path = self.root / f"{rate}.wav"
            sf.write(path, rng.normal(0, .07, (rate//5, 2)), rate, subtype="FLOAT")
            left = frames.frame_features(path, -.2, "left")
            mid = frames.frame_features(path, -.2)
            self.assertEqual((len(left), len(mid)), (16, 16))
            self.assertEqual(left[0], [-.177, *first_left])
            self.assertEqual(mid[-1], [-.027, *last_mid])

    def test_cli_rejects_non_finite_empty_and_multichannel_input(self):
        output = self.root / "bad.json"
        mono = self.wav("input.wav", np.zeros(4800))
        self.reject(frames, mono, output, "--offset", "nan", hint="有限")
        self.reject(frames, self.wav("many.wav", np.zeros((4800, 4))), output, hint="双声道")
        self.reject(frames, self.wav("non-finite.wav", np.full(50, np.inf)), output, hint="非有限")
        self.reject(frames, self.wav("empty.wav", np.zeros(0)), output, hint="不含")
        self.assertFalse(output.exists())

    def test_cli_refuses_existing_audio_and_report_even_if_created_during_measurement(self):
        source = self.wav("source.wav", np.zeros(4800))
        old = source.read_bytes()
        self.reject(frames, source, source, hint="已存在")
        self.assertEqual(source.read_bytes(), old)
        target = self.root / "new.json"
        with patch.object(sys, "argv", ["frame_features", str(source), str(target)]):
            frames.main()
        self.assertEqual(json.loads(target.read_text("utf8")), frames.frame_features(source))
        self.reject(frames, source, target, hint="已存在")

        other = self.root / "late.json"
        def fill(*args):
            other.write_text("在测量期间产生", encoding="utf8")
            return []
        with patch.object(frames, "frame_features", side_effect=fill):
            self.reject(frames, source, other, hint="late.json")
        self.assertEqual(other.read_text("utf8"), "在测量期间产生")
