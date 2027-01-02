"""Offline checks of backing analysis against calibrated tones and timed noise bursts."""

import io
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import TYPE_CHECKING
from unittest.mock import patch

AUDIO = all(find_spec(name) for name in ("numpy", "scipy", "soundfile", "librosa", "matplotlib", "PIL"))
if TYPE_CHECKING or AUDIO:
    import numpy as np
    import soundfile as sf
    from numpy.typing import NDArray
    from PIL import Image
    from scipy.signal import butter, sosfilt

    from tools.audio import backing_features as backing

RATE = 44_100
BPM = 128  # 468.75 ms is not an integer number of 5 ms analysis frames.
BEAT = 60 / BPM
START = 0.25  # Leave room for the onset detector before the first pulse.
BEATS = 64
SHIFT = 1 / 3
NAMES = "C C# D D# E F F# G G# A A# B".split()
TRIAD_BEATS = 4 * len(NAMES)
DRUMS_ONLY = TRIAD_BEATS + 4  # One more bar for the loud bass probe.


def cli(*args: str | Path | float) -> str:
    out = io.StringIO()
    with patch.object(sys, "argv", ["backing_features", *map(str, args)]), redirect_stdout(out):
        backing.main()
    return out.getvalue()


def drum_hits():
    t = np.arange(round(0.07 * RATE)) / RATE
    noise = np.random.default_rng(42).standard_normal(len(t))
    kick = 0.5 * np.sin(2 * np.pi * (110 * t - 400 * t**2)) * np.exp(-80 * t)
    snare = np.exp(-60 * t) * sosfilt(butter(4, [300, 5000], "bandpass", fs=RATE, output="sos"), noise)
    hat = np.exp(-140 * t) * sosfilt(butter(4, [6000, 10000], "bandpass", fs=RATE, output="sos"), noise)
    return kick, snare, hat


def calibration(shift: float = 0, cents: float = 0):
    """Sweep all roots independently, then test a loud C bass and finally just the pulses."""
    samples = np.zeros(round((START + BEATS * BEAT) * RATE))

    def add(beat: float, burst: NDArray[np.float64]) -> None:
        first = round((START + (beat + shift) * BEAT) * RATE)
        samples[first:first + len(burst)] += burst

    # Each four-beat observation has the same triad throughout, folded into C4..B4.
    t = np.arange(round((4 * BEAT - 0.06) * RATE)) / RATE
    fade = np.clip(np.minimum(t, t[-1] - t) / 0.01, 0, 1)

    def phase(midi: int):
        return 2 * np.pi * 440 * 2 ** ((midi - 69 + cents / 100) / 12) * t

    for bar in range(len(NAMES) + 1):
        loud = bar == len(NAMES)
        root = bar % 12
        intervals = (0, 3, 6) if loud else (0, 4, 7)
        upper = sum(np.sin(phase(60 + (root + step) % 12)) for step in intervals)
        low = phase(36 + root)
        # In the loud probe make the third partial stronger than even the octave.
        gains = (1, 0.15, 0.4) if loud else (1, 0.6, 0.4, 0.22, 0.13, 0.07)
        bass = sum(gain * np.sin(k * low) for k, gain in enumerate(gains, 1))
        add(4 * bar, fade * (0.08 * upper + (0.32 if loud else 0.06) * bass))

    # Alternate low and mid probes, with an isolated high-band transient halfway between.
    kick, snare, hat = drum_hits()
    for beat in range(BEATS):
        add(beat, kick if beat % 2 == 0 else snare)
        add(beat + 0.5, hat)
    return samples / 2


@unittest.skipUnless(AUDIO, "Requires the audio environment in tuning/.venv")
class BackingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(cls.enterClassContext(TemporaryDirectory()))
        audio = root / "伴奏 テスト.wav"
        sf.write(audio, calibration(), RATE, subtype="FLOAT")
        # Compare the same pitches under the right chart, a disjoint chart and no chord.
        chart = root / "和弦表.txt"
        chart.write_text("".join(f"{i + 1} {name}\n{i + 1}:3 {NAMES[(i + 6) % 12]}\n{i + 1}:4 N.C.\n"
                                 for i, name in enumerate(NAMES)), encoding="utf-8")
        cls.result = json.loads(cli(audio, "--bpm", BPM, "--downbeat", START, "--chords", chart))
        cls.rows = cls.result["harmony"][1:]  # Skip the partial beat before START.
        cls.shifted = root / "偏移.wav"
        sf.write(cls.shifted, calibration(SHIFT, 30), RATE, subtype="FLOAT")

    def test_bass_root_and_all_triad_tones_per_beat(self):
        self.assertEqual(len(self.rows), BEATS)
        for i, row in enumerate(self.rows[:TRIAD_BEATS]):
            root = i // 4
            with self.subTest(bar=root + 1, beat=i % 4 + 1):
                self.assertEqual((row["bar"], row["beat"]), (root + 1, i % 4 + 1))
                self.assertEqual(row["bass"].get(NAMES[root]), 100, row)
                # The bass may absorb the upper note of its own pitch class.
                expected = {NAMES[(root + step) % 12] for step in (0, 4, 7)}
                self.assertEqual(set(row["tones"]) | {NAMES[root]}, expected)

    def test_chart_fit_and_no_chord(self):
        for i, name in enumerate(NAMES):
            with self.subTest(root=name):
                right, _, wrong, none = self.rows[i * 4:i * 4 + 4]
                self.assertEqual(right["chord"], name)
                self.assertEqual(wrong["chord"], NAMES[(i + 6) % 12])
                self.assertGreater(right["inChord"], wrong["inChord"])
                self.assertEqual(none["chord"], "N.C.")
                self.assertNotIn("inChord", none)

    def test_loud_bass_third_harmonic_does_not_dominate_the_upper_chord(self):
        # C2's third harmonic is G3, louder here than any actual C diminished chord tone.
        for i in range(TRIAD_BEATS, DRUMS_ONLY):
            row = self.rows[i]
            self.assertEqual(row["bass"].get("C"), 100, row)
            self.assertEqual(max(row["tones"].get(k, 0) for k in ("C", "D#", "F#")), 100, row)
            self.assertNotEqual(row["tones"].get("G"), 100, row)

    def test_drums_only_have_no_upper_tones(self):
        for i in range(DRUMS_ONLY, BEATS):
            self.assertEqual(self.rows[i]["tones"], {}, self.rows[i])

    def test_onsets_match_known_times_and_bands(self):
        remaining = list(self.result["onsets"])
        missed: list[float] = []
        for i in range(2 * BEATS):
            at = START + i * BEAT / 2
            match = next((o for o in remaining if abs(o["seconds"] - at) <= 0.005), None)
            if match is None:
                missed.append(at)
                continue
            remaining.remove(match)
            if i >= 2 * DRUMS_ONLY:
                band = ("low", "high", "mid", "high")[i % 4]
                self.assertEqual(max(("low", "mid", "high"), key=match.get), band, match)
        # Allow at most 1% misses and 1% false positives, with one detection per pulse.
        self.assertLessEqual(len(missed), 0.01 * 2 * BEATS, missed)
        self.assertLessEqual(len(remaining), 0.01 * 2 * BEATS, remaining)

    def test_swung_sixteenths_follow_the_late_snare_and_ignore_quiet_straight_kicks(self):
        kick, snare, hat = drum_hits()
        beats, swing = 8, 0.75
        # The whole pattern is late, so the weaker hat is closer to the grid than the snare.
        hits = [(0, snare), (0.5, 0.1 * kick), (swing, hat)]
        samples = np.zeros(round((START + (beats + 1) * BEAT) * RATE))
        for eighth in range(2 * beats):
            for position, burst in hits:
                first = round((START + (0.09 + (eighth + position) / 2) * BEAT) * RATE)
                samples[first:first + len(burst)] += burst
        audio = self.shifted.with_name("摇摆.wav")
        sf.write(audio, samples / 2, RATE, subtype="FLOAT")
        grid = json.loads(cli(audio, "--bpm", BPM, "--downbeat", START))["grid"]
        sixteenths = grid["offbeats"]["sixteenth"]
        self.assertIsNotNone(sixteenths, grid["offbeats"])
        self.assertIsNotNone(sixteenths["place"], sixteenths)
        self.assertAlmostEqual(sixteenths["place"], swing, delta=0.02)

    def test_tempo_candidates_include_the_true_rate(self):
        rates = [row["bpm"] for row in self.result["tempo"]]
        self.assertLessEqual(len(rates), 4)
        self.assertTrue(any(abs(rate - BPM) <= 0.1 for rate in rates), rates)

    def shifted_report(self, grid_bpm: float):
        end = START + BEATS * 60 / grid_bpm
        return json.loads(cli(self.shifted, "--bpm", grid_bpm, "--downbeat", START, "--range", START, end))

    def test_shift_and_tuning(self):
        result = self.shifted_report(BPM)
        self.assertAlmostEqual(self.result["tuningCents"], 0, delta=5)
        self.assertAlmostEqual(result["tuningCents"], 30, delta=5)
        grid = result["grid"]
        self.assertAlmostEqual(grid["peakBeat"], SHIFT, delta=0.01)
        shares = grid["phaseShare"]
        self.assertEqual(len(shares), 12)
        self.assertAlmostEqual(sum(shares), 1, delta=0.006)
        self.assertEqual(shares.index(max(shares)), round(12 * SHIFT))
        self.assertEqual(len(grid["segments"]), BEATS // 16)
        for segment in grid["segments"]:
            self.assertAlmostEqual(segment["offsetMs"], 1000 * SHIFT * BEAT, delta=5)

    def test_clock_drift_per_sixteen_beats_wraps_at_half_a_beat(self):
        grid_bpm = BPM + 0.5
        period = 60 / grid_bpm
        result = self.shifted_report(grid_bpm)
        rates = [row["bpm"] for row in result["tempo"]]
        self.assertTrue(any(abs(rate - BPM) <= 0.1 for rate in rates), rates)
        segments = result["grid"]["segments"]
        self.assertEqual(len(segments), BEATS // 16)
        for i, segment in enumerate(segments):
            # The pulse train loses one period difference per beat. Use the segment midpoint.
            delay = SHIFT * BEAT + (16 * i + 7.5) * (BEAT - period)
            if delay > period / 2:
                delay -= period
            self.assertAlmostEqual(segment["offsetMs"], 1000 * delay, delta=5, msg=segment)


# One 4/4 bar at 120 BPM, then 6/8 at 80 BPM. Capture can emit integer seconds.
CAPTURE = {
    "quarter": 480,
    "tempo": [{"position": 0, "positionSeconds": 0, "bpm": 120},
              {"position": 1920, "positionSeconds": 2, "bpm": 80}],
    "meter": [{"position": 0, "positionBlick": 0, "numerator": 4, "denominator": 4},
              {"position": 1, "positionBlick": 1920, "numerator": 6, "denominator": 8}],
}


@unittest.skipUnless(AUDIO, "Requires the audio environment in tuning/.venv")
class GridTests(unittest.TestCase):
    def test_tempo_change_and_clipped_eighth_notes_are_json_serializable(self):
        grid = backing.Grid(CAPTURE, None)
        self.assertEqual(grid.seconds(1680), 1.75)
        self.assertEqual(grid.place(1.75), (1, 4.5))
        self.assertEqual(grid.seconds(2280), 2.5625)
        self.assertEqual(grid.place(2.5625), (2, 2.5))
        self.assertEqual(grid.place(4.25), (3, 1))
        beats = grid.beats(1.75, 3)
        self.assertEqual(json.loads(json.dumps(beats)), [
            {"bar": 1, "beat": 4, "blick": 1440, "seconds": [1.75, 2]},
            {"bar": 2, "beat": 1, "blick": 1920, "seconds": [2, 2.375]},
            {"bar": 2, "beat": 2, "blick": 2160, "seconds": [2.375, 2.75]},
            {"bar": 2, "beat": 3, "blick": 2400, "seconds": [2.75, 3]},
        ])

    def test_cut_splits_beat_two_and_a_half_once(self):
        grid = backing.Grid(CAPTURE, None)
        windows = grid.cut(grid.beats(2.375, 2.75), [2160, 2280, 2400])
        self.assertEqual(windows, [
            {"bar": 2, "beat": 2, "blick": 2160, "seconds": [2.375, 2.5625]},
            {"bar": 2, "beat": 2.5, "blick": 2280, "seconds": [2.5625, 2.75]},
        ])


@unittest.skipUnless(AUDIO, "Requires the audio environment in tuning/.venv")
class CliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(cls.enterClassContext(TemporaryDirectory()))
        cls.audio = root / "输入 テスト.wav"
        cls.short = root / "短.wav"
        cls.silent = root / "静音.wav"
        t = np.arange(3 * 48_000) / 48_000
        samples = 0.25 * np.sin(2 * np.pi * 440 * t) * (t >= 1.5)
        sf.write(cls.audio, samples, 48_000)
        sf.write(cls.short, samples[-24_000:], 48_000)
        sf.write(cls.silent, samples[:72_000], 48_000)
        cls.groups = root / "分组 き.json"
        cls.groups.write_text(json.dumps(CAPTURE), encoding="utf-8")
        cls.chart = root / "和弦 あ.txt"
        cls.chart.write_text("1 A\n2:2.5 N.C.\n", encoding="utf-8")

    def reject(self, *args: str | Path | float, hint: str) -> None:
        error = io.StringIO()
        with redirect_stderr(error), self.assertRaises(SystemExit) as stop:
            _ = cli(*args)
        self.assertEqual(stop.exception.code, 2, error.getvalue())
        self.assertIn(hint, error.getvalue().strip().splitlines()[-1])

    def test_rejects_silence_short_audio_and_uncovered_ranges(self):
        self.reject(self.silent, hint="静音")
        self.reject(self.short, hint="1 秒")
        self.reject(self.audio, "--range", 5, 6, hint="--range")
        self.reject(self.audio, "--range", 2, 3.5, hint="--range")

    def test_silent_selection_rejects_loud_audio_in_the_analysis_context(self):
        # The A4 starts at 1.5 s, inside the extra second read after this selection.
        self.reject(self.audio, "--range", 0.25, 1.25, hint="静音")

    def test_lone_a4_has_no_bass(self):
        rows = json.loads(cli(self.audio, "--range", 1.5, 3))["harmony"]
        self.assertEqual(len(rows), 3)
        for row in rows:
            self.assertEqual(row["tones"], {"A": 100})
            self.assertEqual(row["bass"], {})

    def test_rejects_incomplete_or_conflicting_grid_options(self):
        self.reject(self.audio, "--bpm", 120, hint="--downbeat")
        self.reject(self.audio, "--groups", self.groups, "--bpm", 120, "--downbeat", 0, hint="--groups 和 --bpm")
        self.reject(self.audio, "--chords", self.chart, hint="--chords 需要")

    def test_malformed_chart_reports_the_physical_line_number(self):
        chart = self.chart.with_name("和弦表.txt")
        chart.write_text("# comment\n1 A\n\n2:3 invalid\n", encoding="utf-8")
        self.reject(self.audio, "--groups", self.groups, "--chords", chart, hint=f"{chart.name} 第 4 行")

    def test_existing_json_or_plot_is_left_untouched(self):
        for existing in ("result.json", "plot.png"):
            with self.subTest(existing=existing), TemporaryDirectory() as folder:
                root = Path(folder)
                target = root / existing
                target.write_bytes(b"preserve")
                self.reject(self.audio, "-o", root / "result.json", "--plot", root / "plot.png",
                            hint=f"{target.name} 已存在")
                self.assertEqual(target.read_bytes(), b"preserve")
                self.assertEqual(list(root.iterdir()), [target])

    def test_mono_48k_origin_and_half_second_windows_without_grid(self):
        result = json.loads(cli(self.audio, "--origin", 10, "--range", 11.25, 12.625))
        self.assertNotIn("grid", result)
        self.assertEqual(result["seconds"], [11.25, 12.625])
        self.assertEqual([row["seconds"] for row in result["harmony"]],
                         [[11.25, 11.75], [11.75, 12.25], [12.25, 12.625]])
        self.assertEqual(result["harmony"][1]["tones"], {"A": 100})
        # Compare the same samples to isolate the time translation from detection latency.
        reference = json.loads(cli(self.audio, "--range", 1.25, 2.625))
        original, = reference["onsets"]
        shifted, = result["onsets"]
        self.assertAlmostEqual(shifted["seconds"] - original["seconds"], 10, places=4)

    def test_unicode_paths_chart_changes_and_png_from_module(self):
        output, plot = self.audio.with_name("结果 あ.json"), self.audio.with_name("图 い.png")
        command = [sys.executable, "-X", "utf8", "-m", "tools.audio.backing_features", self.audio,
                   "--groups", self.groups, "--chords", self.chart, "--range", "1.75", "3",
                   "--plot", plot, "-o", output]
        run = subprocess.run(command, capture_output=True, encoding="utf-8")
        self.assertEqual(run.returncode, 0, run.stderr)
        result = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual([(r["bar"], r["beat"], r["chord"]) for r in result["harmony"]],
                         [(1, 4, "A"), (2, 1, "A"), (2, 2, "A"), (2, 2.5, "N.C."), (2, 3, "N.C.")])
        with Image.open(plot) as image:
            self.assertEqual(image.format, "PNG")
            dark, light = image.convert("L").getextrema()
            self.assertNotEqual(dark, light)


if __name__ == "__main__":
    unittest.main()
