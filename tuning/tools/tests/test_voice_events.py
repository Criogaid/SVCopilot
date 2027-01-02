"""Known pulse, dropout, clipping and breathing times in synthetic dry vocals."""

import json
from typing import TYPE_CHECKING

from tools.phrase_captions import Syllable
from tools.tests.audio_fixtures import AUDIO, RATE, AudioCase, cli, harmonic, timing

if TYPE_CHECKING or AUDIO:
    import numpy as np
    from scipy.signal import butter, sosfiltfilt
    from scipy.signal.windows import tukey

    from tools.audio import voice_events


class EventTests(AudioCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        rng = np.random.default_rng(17)
        tone = 0.3 * harmonic(200)
        voiced = tone.copy()
        voiced[::RATE // 200] += 0.05  # A glottal pulse every 5 ms.
        for start in (0.1, 0.4, 0.8):
            first, size = round(start * RATE), round(0.008 * RATE)
            voiced[first:first + size] += 0.035 * rng.standard_normal(size)
        cls.clean = cls.wav("干声 き.wav", voiced)

        # Two real impulses will land exactly on the first and last selected samples.
        for at in (RATE // 5, RATE // 2, 4 * RATE // 5 - 1):
            voiced[at] = 0.95
        cls.impulses = cls.wav("尖峰.wav", voiced)
        cls.full = cli(voice_events, cls.impulses, "--origin", 10)

        for first, last in ((0.3, 0.302), (0.5, 0.53)):
            tone[round(first * RATE):round(last * RATE)] = 0
        peaks = slice(round(0.7 * RATE), round(0.73 * RATE))
        tone[peaks] = np.clip(10 * tone[peaks], -0.3, 0.3)
        cls.damaged = cli(voice_events, cls.wav("断声与削顶.wav", tone))

    def test_periodic_pulses_and_eight_ms_noise_bursts_give_clean_json(self):
        result = cli(voice_events, self.clean)
        self.assertEqual(result["seconds"], [0, 1])
        for key in ("clicks", "gaps", "flats", "breaths"):
            self.assertEqual(result[key], [], key)

    def test_single_sample_impulses_are_located_in_project_seconds(self):
        for click, expected in zip(self.full["clicks"], (10.2, 10.5, 10.8), strict=True):
            self.assertAlmostEqual(click["seconds"], expected, delta=0.004)
            self.assertGreaterEqual(click["aboveDb"], 14)

    def test_selection_edges_are_excluded_but_interior_click_remains(self):
        result = cli(voice_events, self.impulses, "--origin", 10, "--range", 10.2, 10.8)
        self.assertEqual(result["seconds"], [10.2, 10.8])
        click, = result["clicks"]
        self.assertAlmostEqual(click["seconds"], 10.5, delta=0.004)

    def test_both_dropouts_have_the_inserted_start_and_duration(self):
        for gap, (start, ms) in zip(self.damaged["gaps"], ((0.3, 2), (0.5, 30)), strict=True):
            self.assertAlmostEqual(gap["seconds"], start, delta=0.004)
            self.assertAlmostEqual(gap["ms"], ms, delta=0.1)

    def test_flat_peaks_are_grouped_at_the_start_of_clipping(self):
        flat, = self.damaged["flats"]
        self.assertAlmostEqual(flat["seconds"], 0.7, delta=0.004)
        self.assertGreater(flat["count"], 1)
        self.assertAlmostEqual(flat["levelDb"], 20 * np.log10(0.3), delta=0.1)


class ReleaseTests(AudioCase):
    def setUp(self):
        # A voiced ending, a quiet gap with non-zero noise and the next consonant.
        self.audio = np.random.default_rng(148).normal(0, 1.e-4, RATE)
        self.tone = harmonic(200)
        self.audio[:RATE // 4] += self.tone[:RATE // 4]
        self.audio[RATE * 3 // 4:] += self.tone[RATE * 3 // 4:]
        self.notes = [Syllable(1, "a", (("a", 10.0, 10.25),)),
                      Syllable(2, "ta", (("t", 10.75, 10.8), ("a", 10.8, 11.0)))]

    def detect(self, start=0, stop=RATE, breaths=()):
        stereo = np.column_stack((self.audio, -self.audio))
        clip = voice_events.Clip(stereo[start:stop], 10.0 + start / RATE)
        return voice_events.release_rises(clip, self.notes, list(breaths))

    def pulse(self, start, ms):
        i, n = start * RATE // 1000, ms * RATE // 1000
        self.audio[i:i + n] += 0.02 * self.tone[:n]

    def test_antiphase_quiet_return_uses_project_seconds_and_channel_power(self):
        self.pulse(410, 55)
        first, = self.detect()
        self.assertEqual(first["gap"], [10.25, 10.75])
        self.assertAlmostEqual(first["seconds"], 10.41, delta=.005)
        self.assertAlmostEqual(first["ms"], 55, delta=5)
        self.assertAlmostEqual(first["belowPreviousDb"], 34, delta=.3)
        self.assertLess(first["quietDb"], -74)
        self.assertGreater(first["levelDb"], -55)
        self.assertEqual(self.detect(RATE // 8), [first])
        self.pulse(600, 40)
        self.assertEqual([v["seconds"] for v in self.detect()], [10.41, 10.6])

    def test_one_quiet_frame_cannot_end_a_burst_or_split_off_a_new_consonant(self):
        self.pulse(410, 55)
        self.pulse(470, 5)
        row, = self.detect()
        self.assertEqual(row["seconds"], 10.41)
        self.assertEqual(row["ms"], 65)
        self.pulse(675, 30)
        self.pulse(710, 40)
        self.assertEqual(self.detect(), [row])

    def test_repeated_impulses_are_not_sustained_energy(self):
        for ms in (410, 420, 430, 440):
            self.audio[ms * RATE // 1000] = .6
        self.assertEqual(self.detect(), [])

    def test_continuous_release_impulse_and_advance_of_next_attack_are_excluded(self):
        self.pulse(250, 120)
        self.audio[RATE // 2] = 1.0
        self.pulse(690, 60)
        self.assertEqual(self.detect(), [])

    def test_unbounded_gap_and_unobserved_previous_voice_are_excluded(self):
        self.pulse(410, 55)
        self.assertEqual(self.detect(start=RATE * 3 // 10), [])
        self.assertEqual(self.detect(stop=RATE * 7 // 10), [])
        self.audio[:RATE // 4] = 0.0
        self.assertEqual(self.detect(), [])

    def test_breath_and_an_earlier_overlapping_note_exclude_a_false_return(self):
        self.pulse(410, 55)
        self.assertEqual(self.detect(breaths=[{"seconds": 10.43, "ms": 150}]), [])
        nxt = self.notes[1]
        self.notes[1] = Syllable(2, "br", (("br", 10.75, 11.),))
        self.assertEqual(self.detect(), [])
        self.notes[1] = nxt
        self.notes.insert(0, Syllable(0, "o", (("o", 9.9, 10.51),)))
        self.assertEqual(self.detect(), [])

    def test_fractional_seconds_on_a_clip_edge_use_sample_coordinates(self):
        self.pulse(410, 55)
        self.notes[0] = Syllable(1, "a", (("a", 10.0, 10.29),))
        full, = self.detect()
        self.assertEqual(self.detect(start=RATE * 23 // 100), [full])

    def test_visible_note_without_a_phone_table_is_not_empty_space(self):
        self.pulse(410, 55)
        audio = self.wav("空白.wav", self.audio)
        args = timing(self.root, .3)
        _, groups, _, phones, *_ = args
        doc = json.loads(groups.read_text(encoding="utf-8"))
        times = json.loads(phones.read_text(encoding="utf-8"))
        notes, timed = doc["groups"][0]["notes"], times["歌"]
        notes.clear()
        timed.clear()
        for a, b, text, symbols in ((.01, .25, "a", ["a"]), (.41, .465, "ma", []), (.75, 1., "u", ["u"])):
            point = {"onset": round(a * RATE), "duration": round((b - a) * RATE)}
            notes.append({**point, "lyrics": text, "startSeconds": a, "endSeconds": b})
            parts = [{"symbol": s, "start": a, "end": b} for s in symbols]
            timed.append({**point, "scoreStart": a, "scoreEnd": b, "phonemes": parts})
        groups.write_text(json.dumps(doc), encoding="utf-8")
        phones.write_text(json.dumps(times), encoding="utf-8")
        self.assertEqual(cli(voice_events, audio, *args)["releaseRises"], [])
        notes.pop(1)
        timed.pop(1)
        groups.write_text(json.dumps(doc), encoding="utf-8")
        phones.write_text(json.dumps(times), encoding="utf-8")
        row, = cli(voice_events, audio, *args)["releaseRises"]
        self.assertEqual(row["seconds"], .41)

    def test_optional_capture_is_all_or_nothing_and_old_json_stays_unchanged(self):
        audio = self.wav("边界.wav", self.audio)
        self.assertNotIn("releaseRises", cli(voice_events, audio))
        self.reject(voice_events, audio, "--track", "主唱", hint="--groups")
        args = timing(self.root)
        self.assertEqual(cli(voice_events, audio, *args)["releaseRises"], [])
        self.reject(voice_events, audio, *args[:-1], "不存在", hint="不存在")


class BreathTests(AudioCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        rng = np.random.default_rng(12)

        def noise(ms: int, band: tuple[int, int]):
            white = rng.standard_normal(ms * RATE // 1000)
            return 0.05 * sosfiltfilt(butter(4, band, fs=RATE, btype="bandpass", output="sos"), white)

        short = noise(60, (1000, 5000))
        air = noise(150, (1000, 5000))
        hiss = noise(150, (7000, 9000))
        vowel = harmonic(200)[:RATE // 4]
        samples = np.zeros(2 * RATE)
        for start, burst in ((0.1, air), (0.4, hiss), (0.7, short), (1.0, vowel), (1.5, air)):
            first = round(start * RATE)
            samples[first:first + len(burst)] = burst * np.hanning(len(burst))
        cls.breaths = cli(voice_events, cls.wav("换气.wav", samples))["breaths"]

        isolated = np.zeros(RATE)
        isolated[RATE // 5:RATE // 5 + len(short)] = short * tukey(len(short), 0.1)
        cls.short = cli(voice_events, cls.wav("短噪声.wav", isolated))["breaths"]

    def test_only_long_midband_noise_is_detected_among_hiss_short_noise_and_a_vowel(self):
        for breath, start in zip(self.breaths, (0.1, 1.5), strict=True):
            self.assertAlmostEqual(breath["seconds"], start, delta=0.02)
            self.assertAlmostEqual(breath["ms"], 150, delta=20)

    def test_only_a_louder_following_sound_gives_a_level_difference(self):
        first, last = self.breaths
        self.assertGreater(first["belowNextDb"], 0)
        self.assertIsNone(last["belowNextDb"])

    def test_isolated_60_ms_noise_with_three_ms_fades_is_not_a_breath(self):
        self.assertEqual(self.short, [])
