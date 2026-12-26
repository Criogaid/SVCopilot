"""原采样窗口与 48 kHz 片段的一致性。用合成数据，不访问宿主、用户音频和持久缓存。"""

import math
import os
import unittest
from typing import TYPE_CHECKING
from unittest.mock import patch

from tools.tests.audio_fixtures import AUDIO, RATE, VOCAL, AudioCase

if TYPE_CHECKING or AUDIO:
    import numpy as np
    import soundfile as sf
    from scipy.signal import resample_poly

    from tools.audio import common, mix_features, studio

if TYPE_CHECKING or VOCAL:
    import torchcrepe

    from tools.audio import crepe_cache, pitch_gesture, voice_features
    from tools.audio.crepe_pitch import crepe_pitch
    from tools.tests.test_crepe_cache import probabilities


class Windows(AudioCase):
    def source(self, rate, channels):
        path = self.root / f"窗口-{rate}-{channels}.wav"
        data = np.random.default_rng(303).normal(0, 0.05, (rate + 53, channels)).astype("float32")
        sf.write(path, data, rate, subtype="FLOAT")
        return path, data.astype("float64")

    def test_crop_at_source_rate_before_resampling_and_never_mix_in_pitch_padding(self):
        for rate in (44100, RATE, 96000):
            for channels in (1, 2):
                with self.subTest(rate=rate, channels=channels):
                    path, data = self.source(rate, channels)
                    origin = -2.5
                    start, stop = (origin + i / rate for i in (111, 40002))
                    window = common.read_window(path, origin, start, stop, pitch=True)
                    np.testing.assert_array_equal(window.samples, data[111:40002])
                    clip = window.clip()
                    expected = data[111:40002]
                    if channels == 1:
                        expected = np.repeat(expected, 2, axis=1)
                    factor = math.gcd(rate, RATE)
                    expected = resample_poly(expected, RATE // factor, rate // factor, axis=0)
                    np.testing.assert_array_equal(clip.samples, expected)
                    self.assertEqual(clip.start, start)
                    if rate == RATE and channels == 2:
                        self.assertTrue(np.shares_memory(clip.samples, window.samples))
                    first, last = start - origin, clip.end - origin
                    raw = window.file_slice(path, first, last)
                    np.testing.assert_array_equal(raw, data[round(first*rate):round(last*rate)])
                    self.assertIsNone(window.file_slice(path, 0.0, last))
                    for view in (raw, window.samples, clip.samples, clip.cut(start, stop)):
                        with self.assertRaises(ValueError):
                            view[0, 0] = 0

    def test_eof_and_half_frame_policies_remain_distinct(self):
        path, data = self.source(RATE, 2)
        window = common.read_window(path, 5, 4, 7)
        np.testing.assert_array_equal(window.file_slice(path, 0, 2), data)
        np.testing.assert_array_equal(window.file_slice(path, 0, None), data)
        half = 0.5 / RATE
        self.assertEqual(common.read_window(path, start=half).first, 1)
        np.testing.assert_array_equal(window.file_slice(path, half, 3/RATE), data[:3])

    def test_replacement_with_same_size_and_timestamp_invalidates_a_held_window(self):
        path, data = self.source(RATE, 2)
        before = common.read_window(path)
        other = self.wav("不同音源.wav", -data)
        with self.assertRaisesRegex(ValueError, "音源"):
            before.file_slice(other, 0, None)
        mtime = path.stat().st_mtime_ns
        os.utime(other, ns=(mtime, mtime))
        other.replace(path)
        with self.assertRaisesRegex(ValueError, "音源"):
            before.file_slice(path, 0, None)
        np.testing.assert_array_equal(common.load(path).samples, -data)
        np.testing.assert_array_equal(before.samples, data)

    def test_change_while_reading_does_not_publish_a_window(self):
        path, _ = self.source(RATE, 1)
        with patch.object(common, "_identity", side_effect=[(1,), (2,)]):
            with self.assertRaisesRegex(ValueError, "读取中改变"):
                common.read_window(path)

    def test_master_keeps_native_peaks_and_resamples_loudness_from_one_decode(self):
        path, data = self.source(44100, 2)
        with patch.object(sf.SoundFile, "read", autospec=True, side_effect=sf.SoundFile.read) as reads:
            report = studio.meter(path)
        self.assertEqual(reads.call_count, 1)
        self.assertEqual(report["peak"], mix_features.peaks(common.Clip(data, 0), rate=44100))
        self.assertEqual(report["loudness"], mix_features.loudness(resample_poly(data, 160, 147, axis=0)))

    @unittest.skipUnless(VOCAL, "requires the repository's torchcrepe environment")
    def test_voice_and_leap_refill_decode_one_native_window_but_never_cache_decisions(self):
        path, _ = self.source(44100, 2)
        self.addCleanup(np.random.set_state, np.random.get_state())
        # This decoder memoizes its first dithered pitch grid on the function itself.
        # Do not leak the grid initialized by the gap test into other decoder tests.
        self.enterContext(patch.dict(vars(torchcrepe.decode.weighted_argmax)))
        self.enterContext(patch.object(crepe_cache, "CACHE", self.root / "test.sqlite"))
        self.enterContext(patch.object(crepe_cache, "torchcrepe", infer=probabilities))
        origin = 6.5
        with patch.object(sf.SoundFile, "read", autospec=True, side_effect=sf.SoundFile.read) as reads:
            v = voice_features.Voice(path, origin, origin + .33, origin + .65)
            lo, hi = v.clip.start - origin, v.clip.end - origin
            np.random.seed(0)
            cold = crepe_pitch(path, lo, hi, window=v.window)
            self.assertTrue(any(row[1] is not None for row in cold))
            rejected = crepe_pitch(path, lo, hi, threshold=1.0, window=v.window)
            self.assertTrue(all(row[1] is None for row in rejected))
            v.midi[:] = 60
            v.midi[30:36] = np.nan
            with patch.object(pitch_gesture, "crepe_pitch", wraps=crepe_pitch) as leaps:
                pitch_gesture.refill(v, v.clip.start, v.clip.end)
                self.assertTrue(leaps.call_args.kwargs["leaps"])
            self.assertEqual(reads.call_count, 1)
        np.random.seed(0)
        self.assertEqual(cold, crepe_pitch(path, lo, hi))
        np.random.seed(0)
        old = crepe_pitch(path, .31, .44, leaps=True)
        np.random.seed(0)
        self.assertEqual(old, crepe_pitch(path, .31, .44, leaps=True, window=v.window))
