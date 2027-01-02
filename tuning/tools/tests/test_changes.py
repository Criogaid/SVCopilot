"""Known edits, residuals and project times in pairs of synthetic WAV files."""

import json
import math
from collections.abc import Callable
from functools import cached_property, partial
from pathlib import Path
from typing import TYPE_CHECKING, NotRequired, TypedDict

from tools.tests.audio_fixtures import AUDIO, RATE, AudioCase, cli, timing
from tools.tests.wav_fixtures import chunk, fmt_chunk, wav


class Change(TypedDict):
    start: float
    end: float
    text: NotRequired[str]
    differencePeakDb: float
    levelDb: dict[str, float]
    bandsDeltaDb: dict[str, float]


class Report(TypedDict):
    seconds: dict[str, list[float]]
    identical: bool
    changedSeconds: float
    outsidePeakDb: float | None
    changes: list[Change]


if TYPE_CHECKING or AUDIO:
    import numpy as np
    import soundfile as sf

    from tools.audio import changes

    report: Callable[[Path, Path, *tuple[str | Path | float, ...]], Report] = partial(cli, changes)


class ChangeTests(AudioCase):
    @cached_property
    def silent(self) -> Path:
        return self.wav("静音.wav", np.zeros(RATE))

    def pcm24(self, level: float, rate: int = RATE) -> Path:
        path = self.root / f"24 位 {rate}.wav"
        sample = round(level * 2 ** 23).to_bytes(3, "little", signed=True)
        _ = path.write_bytes(wav(fmt_chunk(1, 24, channels=1, rate=rate), chunk(b"data", sample * rate)))
        return path

    def test_sample_identity_is_stricter_than_the_change_threshold(self):
        # The same level rounds to different samples in FLOAT and signed 24-bit PCM.
        floating = self.wav("浮点.wav", np.full(RATE, 0.1))
        pcm = self.pcm24(0.1)
        for other, identical in ((floating, True), (pcm, False)):
            with self.subTest(other=other.name):
                result = report(floating, other)
                self.assertIs(result["identical"], identical)
                self.assertEqual(result["changes"], [])
                self.assertEqual(result["changedSeconds"], 0)

    def test_peak_levels_and_signed_band_gains_use_only_the_changed_half_second(self):
        phase = 2 * np.pi * np.arange(RATE // 2) / RATE
        low, mid, high, top = (np.cos(hz * phase) for hz in (300, 1000, 3000, 6000))
        a, b = np.zeros(RATE), np.zeros(RATE)
        middle = slice(RATE // 4, 3 * RATE // 4)
        # Invert the second tone so all three differences peak together at sample zero.
        a[middle] = 0.1 * (low - mid + high + top)
        b[middle] = 0.1 * (2 * low - 0.5 * mid + high + 3 * top)
        result = report(self.wav("原版.wav", a), self.wav("调频段.wav", b))
        row, = result["changes"]
        self.assertEqual((row["start"], row["end"]), (0.25, 0.75))
        self.assertNotIn("text", row)
        self.assertAlmostEqual(row["differencePeakDb"], 20 * math.log10(0.35), delta=0.01)
        # Each cosine contributes half its squared amplitude over whole cycles.
        for key, amplitudes in (("A", [0.1] * 4), ("B", [0.2, 0.05, 0.1, 0.3])):
            power = sum(amp ** 2 for amp in amplitudes) / 2
            self.assertAlmostEqual(row["levelDb"][key], 10 * math.log10(power), delta=0.01, msg=key)
        for band, gain in (("80-500", 2), ("500-2k", 0.5), ("2k-5k", 1), ("5k-12k", 3)):
            self.assertAlmostEqual(row["bandsDeltaDb"][band], 20 * math.log10(gain), delta=0.02, msg=band)

    def test_gap_includes_equal_and_shorter_pauses_but_excludes_longer_ones(self):
        samples = np.zeros(RATE)
        frame = RATE // 100
        # Gaps of 40, 50 and 60 ms. The largest peak belongs to the second span.
        samples[np.array([10, 15, 21, 28]) * frame] = [0.0002, 0.0004, 0.0002, 0.001]
        samples[13 * frame] = 0.00005  # Below threshold but inside the merged span.
        samples[80 * frame] = 0.00001
        result = report(self.silent, self.wav("间隔.wav", samples), "--gap", 0.05)
        self.assertEqual([(r["start"], r["end"]) for r in result["changes"]], [(0.1, 0.22), (0.28, 0.29)])
        self.assertAlmostEqual(result["changes"][0]["differencePeakDb"], 20 * math.log10(0.0004), delta=0.01)
        self.assertEqual(result["changedSeconds"], 0.13)
        self.assertEqual(result["outsidePeakDb"], -100)

    def test_exactly_29_unchanged_frames_fit_a_290_ms_gap(self):
        changed = np.zeros(31, dtype=bool)
        changed[[0, 30]] = True
        self.assertEqual(changes.spans(changed, 0.29), [(0, 31)])

    def test_whole_frame_gaps_up_to_three_seconds_merge_at_the_limit_but_not_one_frame_over(self):
        frames_per_second = 100
        for gap_frames in range(3 * frames_per_second + 1):
            gap = gap_frames / frames_per_second
            with self.subTest(gap=gap):
                # Leave gap_frames unchanged frames before the second change and one more before the third.
                second = gap_frames + 1
                third = second + gap_frames + 2
                changed = np.zeros(third + 1, dtype=bool)
                changed[[0, second, third]] = True
                self.assertEqual(changes.spans(changed, gap), [(0, second + 1), (third, third + 1)])

    def test_only_peaks_strictly_above_threshold_count_and_full_coverage_has_no_residual(self):
        a = self.wav("负电平.wav", np.full(RATE, -0.5))
        b = self.wav("阶梯.wav", np.repeat([0.25, 0.5, 0.75, 0.25], RATE // 4))
        # The absolute differences are 0.75, 1, 1.25 and 0.75. Exactly 1 is 0 dBFS.
        result = report(a, b, "--threshold", 0)
        row, = result["changes"]
        self.assertEqual((row["start"], row["end"]), (0.5, 0.75))
        self.assertEqual(result["outsidePeakDb"], 0)
        full = report(a, b)
        self.assertEqual(full["changedSeconds"], 1)
        self.assertIsNone(full["outsidePeakDb"])

    def test_selection_and_changes_use_project_seconds(self):
        samples = np.zeros(RATE)
        samples[[0, RATE // 2, -1]] = 0.5
        result = report(self.silent, self.wav("三处.wav", samples), "--origin", 10, "--range", 10.2, 10.8)
        self.assertEqual(result["seconds"], {"A": [10.2, 10.8], "B": [10.2, 10.8]})
        row, = result["changes"]
        self.assertEqual((row["start"], row["end"]), (10.5, 10.51))

    def test_unmatched_tail_affects_identity_and_lengths_but_is_not_compared(self):
        short = self.wav("短版.wav", np.zeros(RATE // 2))
        long = self.wav("长版.wav", np.repeat([0.0, 0.5], RATE // 2))
        result = report(long, short, "--origin", 5)
        self.assertEqual(result["seconds"], {"A": [5, 6], "B": [5, 5.5]})
        self.assertIs(result["identical"], False)
        self.assertEqual(result["changes"], [])

        edited = self.wav("短版改动.wav", np.repeat([0.0, 0.25], RATE // 4))
        result = report(edited, long, "--origin", 5)
        self.assertEqual(result["seconds"], {"A": [5, 5.5], "B": [5, 6]})
        row, = result["changes"]
        self.assertEqual((row["start"], row["end"]), (5.25, 5.5))

    def test_only_overlapping_phones_supply_lyrics_even_before_the_score_onset(self):
        samples = np.zeros(RATE)
        # The synthesized か spans [0.20, 0.80), while its score onset is 0.25.
        samples[np.array([19, 21, 80]) * (RATE // 100)] = 0.5
        result = report(self.silent, self.wav("字界.wav", samples), "--gap", 0, *timing(self.root))
        self.assertEqual([r.get("text") for r in result["changes"]], ["", "か", ""])

    def test_change_crossing_a_syllable_boundary_keeps_both_partial_lyrics_in_order(self):
        groups, phones = self.root / "分组.json", self.root / "音素.json"
        notes = [{"onset": i, "duration": 1, "lyrics": lyric} for i, lyric in enumerate("あいうえ")]
        group = {"name": "歌", "track": "主唱", "offset": 0, "notes": notes}
        timed = [{"onset": i, "duration": 1, "phonemes": [{"symbol": symbol, "start": i / 4, "end": (i + 1) / 4}]}
                 for i, symbol in enumerate("aiue")]
        _ = groups.write_text(json.dumps({"groups": [group]}), encoding="utf-8")
        _ = phones.write_text(json.dumps({"歌": timed}), encoding="utf-8")
        samples = np.zeros(RATE)
        samples[2 * RATE // 5:3 * RATE // 5] = 0.25
        result = report(self.silent, self.wav("跨字.wav", samples),
                        "--groups", groups, "--phones", phones, "--track", "主唱")
        row, = result["changes"]
        self.assertEqual(row.get("text"), "いう")

    def test_repeat_keeps_the_original_pair_and_unmerged_evidence(self):
        a = self.silent
        x = np.zeros(RATE)
        x[[12000, 16800]] = .125
        repeat = self.wav("同版自差.wav", x)
        x[14400] = -.25
        b = self.wav("中间一个字.wav", x)
        opts = ("--gap", .2, *timing(self.root))
        first = report(a, b, *opts)
        result = cli(changes, a, b, *opts, "--repeat", repeat)
        extra = result.pop("repeat")
        self.assertEqual(first, result)
        self.assertEqual(len(first["changes"]), 1)
        self.assertEqual([(r["start"], r["pairs"], r["text"]) for r in extra["runs"]], [
            (.25, ["A/B", "A/A2"], "か"), (.3, ["A/B", "A2/B"], "か"), (.35, ["A/B", "A/A2"], "か")])

    def test_repeat_does_not_assume_threshold_transitivity_or_joint_samples(self):
        left = np.zeros((RATE, 2))
        a = self.wav("零点.wav", left)
        again, after = left.copy(), left.copy()
        again[0, 0], after[0, 0] = .75, -.75  # Only A2/B exceeds 0 dBFS.
        again[480, 0], after[480, 1] = .5, .5
        again[960, 0], after[960, 0] = 1.5, -1.5
        repeat, b = self.wav("再唱.wav", again), self.wav("新唱.wav", after)
        first, last = cli(changes, a, b, "--repeat", repeat, "--threshold", 0)["repeat"]["runs"]
        self.assertEqual((first["pairs"], last["sameSampleTimes"]), (["A2/B"], 1))
        rows = cli(changes, a, b, "--repeat", repeat)["repeat"]["runs"]
        self.assertEqual(rows[1]["pairs"], ["A/B", "A/A2", "A2/B"])
        self.assertEqual((rows[1]["sameSampleTimes"], rows[2]["sameSampleTimes"]), (0, 1))

    def test_repeat_only_covers_the_common_range(self):
        a = self.silent
        b = self.wav("独立同PCM.wav", np.zeros(RATE))
        samples = np.zeros(RATE//2+1)
        samples[-1] = .5
        repeat = self.wav("末帧.wav", samples)
        result = cli(changes, a, b, "--repeat", repeat, "--origin", 2, "--range", 2.3, 2.6)
        self.assertIs(result["identical"], True)  # Only the original A/B pair.
        extra = result["repeat"]
        self.assertEqual(extra["tailSamples"], {"A": 4799, "A2": 0, "B": 4799})
        row, = extra["runs"]
        self.assertEqual(row["pairs"], ["A/A2", "A2/B"])
        self.assertEqual((row["start"], row["end"]), (2.5, extra["range"][1]))
        self.assertAlmostEqual(row["end"], 2.5+1/RATE, places=8)

    def test_repeat_uses_native_samples_not_resampled_neighbors(self):
        for rate in (22050, 44100, 96000):
            with self.subTest(rate=rate):
                a, b, again = (self.root / f"{rate}-{name}.wav" for name in ("a", "b", "again"))
                clean = np.zeros((rate, 2))
                sf.write(a, clean, rate, subtype="FLOAT")
                clean[501, 1] = .5
                sf.write(b, clean, rate, subtype="FLOAT")
                clean[501, 1], clean[500, 1] = 0, .5
                sf.write(again, clean[:-1], rate, subtype="FLOAT")
                raw = cli(changes, a, b, "--repeat", again, "--threshold", -60)
                extra = raw.pop("repeat")
                self.assertEqual(raw, report(a, b, "--threshold", -60))
                row, = extra["runs"]
                self.assertEqual(row["sameSampleTimes"], 0)
                self.assertEqual(row["pairs"], ["A/B", "A/A2", "A2/B"])
                self.assertEqual(extra["sampleRate"], rate)
                self.assertEqual(extra["tailSamples"], {"A": 1, "A2": 0, "B": 1})

    def test_repeat_rejects_file_reuse_and_mismatched_format(self):
        a, b = self.silent, self.wav("另存.wav", np.zeros(RATE))
        stereo = self.wav("双声道.wav", np.zeros((RATE, 2)))
        for original, other, repeat, error in ((a, a, b, "独立"), (a, b, b, "独立"), (a, b, a, "独立"),
                                                (a, b, stereo, "声道"), (a, b, self.pcm24(0, 44100), "采样率")):
            with self.subTest(other=other.name, repeat=repeat.name):
                self.reject(changes, original, other, "--repeat", repeat, hint=error)

    def test_invalid_audio_range_or_gap_creates_no_output(self):
        other = self.pcm24(0, rate=44100)
        cases = (
            ((other,), "采样率"),
            ((self.silent, "--range", 2, 3), "--range"),
            ((self.silent, "--origin", 5, "--range", 3, 4), "--range"),
            ((self.silent, "--gap", -0.01), "--gap"),
        )
        for i, (args, hint) in enumerate(cases):
            with self.subTest(args=args):
                output = self.root / f"无效输入 {i}.json"
                self.reject(changes, self.silent, *args, "-o", output, hint=hint)
                self.assertFalse(output.exists())

    def test_incomplete_timing_creates_no_output(self):
        timed = timing(self.root)
        for i in range(0, len(timed), 2):
            for options in (timed[:i] + timed[i + 2:], timed[i:i + 2]):
                with self.subTest(options=options):
                    output = self.root / f"缺参数 {i} {len(options)}.json"
                    missing = next(name for name in timed[::2] if name not in options)
                    self.reject(changes, self.silent, self.silent, *options, "-o", output, hint=str(missing))
                    self.assertFalse(output.exists())

    def test_existing_output_is_preserved(self):
        output = self.root / "已有.json"
        _ = output.write_bytes(b"preserve")
        self.reject(changes, self.silent, self.silent, "-o", output, hint=output.name)
        self.assertEqual(output.read_bytes(), b"preserve")

    def right_channel_tail(self, ms: int) -> Report:
        samples = np.zeros((RATE + ms * RATE // 1000, 2))
        before = self.wav(f"原版 {ms}.wav", samples)
        samples[-1, 1] = -0.25
        return report(before, self.wav(f"右声道 {ms}.wav", samples))

    def test_last_sample_on_the_right_is_detected_in_a_partial_frame(self):
        rows = self.right_channel_tail(4)["changes"]
        self.assertEqual(len(rows), 1, "Expected a change at the last sample of the right channel")
        row = rows[0]
        self.assertEqual(row["start"], 1)
        self.assertLessEqual(row["end"], 1.004)
        self.assertAlmostEqual(row["differencePeakDb"], 20 * math.log10(0.25), delta=0.01)

    def test_four_ms_tail_contributes_its_duration(self):
        self.assertEqual(self.right_channel_tail(4)["changedSeconds"], 0.004)

    def test_six_ms_tail_stops_at_the_file_boundary(self):
        row, = self.right_channel_tail(6)["changes"]
        self.assertEqual((row["start"], row["end"]), (1, 1.006))

    def test_one_to_twenty_four_samples_at_eof_do_not_collapse_to_zero_ms(self):
        for count in (1, 2, 23, 24):
            with self.subTest(tail=count):
                samples = np.zeros((RATE // 2 + count, 2))
                samples[-1, 1] = .25
                result = report(self.silent, self.wav("末尾.wav", samples))
                row, = result["changes"]
                self.assertEqual(row["start"], .5)
                self.assertAlmostEqual(row["end"], .5 + count/RATE, places=9)
                self.assertEqual(row["end"], result["seconds"]["B"][1])
                self.assertAlmostEqual(result["changedSeconds"], count/RATE, places=9)

    def test_checked_windows_are_half_open_and_independent_of_binning_or_display_gap(self):
        a = changes.Clip(np.zeros((RATE, 2)), 5.)
        b = changes.Clip(a.samples.copy(), 5.)
        b.samples[[7200, 14400], 1] = 1.5
        b.samples[9600, 0] = 1.  # Equal to the threshold.
        windows = [(5.15, 5.15), (5.15, 5.15 + 1/RATE), (5.151, 5.158), (5.2, 5.3), (5.3, 5.31)]
        for gap in (0, .25):
            with self.subTest(gap=gap):
                shown, hits = changes.compare_windows(a, b, 0, gap, [], windows)
                self.assertEqual(shown, changes.compare(a, b, 0, gap, []))
                self.assertEqual(len(shown["changes"]), 1 if gap else 2)
                self.assertEqual(hits, {windows[i] for i in (0, 1, 4)})
