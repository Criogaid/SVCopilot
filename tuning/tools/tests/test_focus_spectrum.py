"""Synthetic checks for the spectrum at the edges of an acoustic selection."""

import math
import unittest
from typing import TYPE_CHECKING

from tools.tests.audio_fixtures import AUDIO

if TYPE_CHECKING or AUDIO:
    import numpy as np

    from tools.audio.common import band_power, spectrum


@unittest.skipUnless(AUDIO, "Requires the audio environment in tuning/.venv")
class SpectrumTests(unittest.TestCase):
    windows = ((44100, 441), (48000, 480), (48000, 2048))

    def test_separated_attack_and_release_cannot_interfere(self):
        # 60 ms of silence separates these two pulses, more than any analysis
        # frame. Reversing the polarity of the second cannot affect the power.
        for rate, size in self.windows:
            with self.subTest(rate=rate, size=size):
                t = np.arange(rate // 10) / rate
                carrier = .3 * np.cos(2 * np.pi * 330 * t)
                attack = carrier * np.maximum(0, 1 - t / .02) ** 2
                release = carrier * np.maximum(0, 1 - (.1 - t) / .02) ** 2
                _, positive = spectrum(attack + release, size, rate=rate)
                _, negative = spectrum(attack - release, size, rate=rate)
                np.testing.assert_allclose(positive, negative, rtol=1e-12, atol=1e-16)

    def test_low_tone_phase_cannot_mask_a_weak_high_partial(self):
        # Exactly 16.5 low cycles but 160 high cycles in the selected 50 ms.
        # Wrapping the last frame onto the first makes a false broadband step.
        for rate, size in self.windows:
            t = np.arange(rate // 20) / rate
            partial = .01 * np.sin(2 * np.pi * 3200 * t)
            for phase in (0, np.pi / 2):
                with self.subTest(rate=rate, size=size, phase=phase):
                    low = .3 * np.sin(2 * np.pi * 330 * t + phase)
                    leakage = band_power(low, size=size, rate=rate)["2k-5k"]
                    self.assertLess(leakage, .3 ** 2 / 2 * 1e-4)
                    high = band_power(low + partial, size=size, rate=rate)["2k-5k"]
                    self.assertAlmostEqual(10 * math.log10(high / (.01 ** 2 / 2)), 0, delta=.2)

    def test_every_endpoint_contributes_once_including_subframe_selections(self):
        for rate, size in self.windows:
            for n in (0, 1, 2, 3, size - 1, size, size + 1, 2 * size + 7):
                with self.subTest(rate=rate, size=size, n=n):
                    data = np.zeros((n, 2))
                    if n:
                        data[0, 0], data[-1, 1] = 1., -.5
                    freq, energy = spectrum(data, size, rate=rate)
                    self.assertEqual(len(freq), size // 2 + 1)
                    self.assertAlmostEqual(float(energy.sum()), .625 / n if n else 0., places=12)

    def test_steady_tone_tapers_both_edges_and_keeps_its_power(self):
        t = np.arange(33600) / 48000
        for phase in (0, .7, np.pi / 2):
            with self.subTest(phase=phase):
                freq, energy = spectrum(np.sin(2 * np.pi * 1500 * t + phase), steady=True)
                self.assertAlmostEqual(float(energy.sum()), .5, places=5)
                self.assertLess(float(energy[(freq >= 2000) & (freq < 5000)].sum()), .5e-8)
