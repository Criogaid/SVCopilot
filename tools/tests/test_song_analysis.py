"""给录音分析器送入合成波形、和弦投票和逐帧音高，不加载模型。"""

from __future__ import annotations

import json
import unittest
from functools import cached_property
from importlib.util import find_spec
from typing import TYPE_CHECKING
from unittest.mock import patch

from tools import score
from tools.tests.audio_fixtures import AUDIO, RATE, AudioCase, cli, harmonic

if TYPE_CHECKING or AUDIO:
    import numpy as np

    from tools.audio import backing_features as backing, song_analysis as song


class ChordTests(AudioCase):
    def test_model_labels_are_readable_by_score(self):
        for raw, expected in [
            ("N", "N.C."), ("Bb:maj/3", "A#/D"), ("C:min7", "Cm7"), ("F:sus4(b7)", "F7sus4"),
            ("Eb:maj7/5", "D#M7/A#"), ("B:hdim7", "Bm7b5"), ("D:min/b3", "Dm/F"),
            ("G:7/b7", "G7/F"), ("Db:maj9", "C#M9"), ("A:min9", "Am9"),
        ]:
            with self.subTest(raw=raw):
                label = song.label(raw)
                self.assertEqual(label, expected)
                self.assertEqual(score.chord(label).name, expected)

    def test_brief_borrowing_stays_in_key_but_a_sustained_modulation_splits_it(self):
        rows, at = [], 0
        for name in "C F G7 F# C F G7 C F# B C#7 F# B C#7 F#".split():
            end = at + (1 if at == 9 else 3)
            rows.append({"seconds": [at, end], "chord": name})
            at = end
        first, = song.scales(rows[:8])
        self.assertEqual(first["scale"], "C / Am")
        self.assertEqual(first["seconds"], [0, 22])
        self.assertEqual(first["inScale"], round(21 / 22, 3))
        self.assertEqual(song.scales(rows), [first, {"seconds": [22, 43], "scale": "F# / D#m", "inScale": 1}])
        self.assertEqual(song.scales([{"chord": "N.C.", "seconds": [0, 2]}]), [])

    def test_steady_grid_tracks_four_quarter_notes_from_the_downbeat(self):
        doc = backing.steady(96)
        grid = backing.Grid(doc, 0.25)
        self.assertEqual(doc["quarter"], 705600000)
        self.assertEqual(grid.place(0.25), (1, 1))
        self.assertEqual(grid.place(0.875), (1, 2))
        self.assertEqual(grid.place(2.75), (2, 1))
        self.assertEqual(grid.seconds(8 * backing.QUARTER), 5.0)

    def test_chart_rounds_to_half_beats_keeps_longer_chords_and_collapses_repeats(self):
        grid = backing.Grid(backing.steady(120), 0)
        # 两次撞在同一拍位，较长的和弦分别排在后面、前面。
        changes = [(0, 0.69, "C", 1), (0.69, 0.76, "Dm", 0.3), (0.76, 1.19, "G7", 0.85),
                   (1.19, 1.90, "G7", 0.7), (1.90, 2.05, "Am", 0.6), (2.05, 2.11, "Em", 0.4)]
        rows: list[dict[str, object]] = [
            {"seconds": [a, b], "chord": name, "agreement": agreement} for a, b, name, agreement in changes]
        rows[4]["alternative"] = "F"
        text = song.table(rows, grid)
        chart = self.root / "和弦表.txt"
        chart.write_text(text, encoding="utf-8")
        chords, keys = score.chart(chart, grid.meter)
        self.assertEqual(keys, [])
        self.assertEqual([(grid.seconds(at), c.name) for at, c in chords], [(0, "C"), (0.75, "G7"), (2, "Am")])
        comments = [line.split("# ", 1)[1] for line in text.splitlines() if not line.startswith("#")]
        self.assertEqual(comments, ["1.00", "0.85", "0.60，或为 F"])

    def chart_lines(self, grid: backing.Grid, *changes: tuple[float, float, str]) -> list[str]:
        rows: list[dict[str, object]] = [
            {"seconds": [a, b], "chord": name, "agreement": 1} for a, b, name in changes]
        return [" ".join(line.split()[:2]) for line in song.table(rows, grid).splitlines() if not line.startswith("#")]

    def test_chart_rounds_relative_to_the_song_downbeat(self):
        grid = backing.Grid(backing.steady(120), 0.1)
        self.assertEqual(self.chart_lines(grid, (0.1, 0.6, "C"), (0.6, 1.1, "G")), ["1 C", "1:2 G"])

    def test_chart_clips_sustained_chords_and_drops_those_ending_before_bar_one(self):
        grid = backing.Grid(backing.steady(120), 0.6)
        self.assertEqual(self.chart_lines(grid, (0, 2.1, "C"), (2.1, 2.6, "G")), ["1 C", "1:4 G"])
        self.assertEqual(self.chart_lines(grid, (0, 0.5, "F"), (0.5, 0.6, "Dm"), (1.1, 1.6, "G")), ["1:2 G"])
        # 同落在第 1 拍时，只比较小节线之后的时长。
        self.assertEqual(self.chart_lines(grid, (0, 0.65, "C"), (0.65, 1.1, "G")), ["1 G"])

    def test_chart_uses_the_local_half_beat_after_a_tempo_and_meter_change(self):
        grid = backing.Grid({
            "quarter": 480,
            "tempo": [{"position": 0, "positionSeconds": 0, "bpm": 120},
                      {"position": 1440, "positionSeconds": 1.5, "bpm": 60}],
            "meter": [{"position": 0, "positionBlick": 0, "numerator": 3, "denominator": 4},
                      {"position": 1, "positionBlick": 1440, "numerator": 6, "denominator": 8}],
        }, None)
        # 第 2 小节从 1.5 秒开始，八分音符一拍，2.25 秒是第 2 拍半。
        lines = self.chart_lines(grid, (0, 1.5, "C"), (1.5, 2.25, "F"), (2.25, 4.5, "G"), (4.5, 5, "C"))
        self.assertEqual(lines, ["1 C", "2 F", "2:2.5 G", "3 C"])

    @unittest.skipUnless(find_spec("librosa"), "Requires librosa")
    def test_chord_votes_use_overlapping_time_and_only_report_a_rival_above_twenty_percent(self):
        path = self.wav("伴奏.wav", np.concatenate((harmonic(261.63), harmonic(196))))
        whole = [(0, 1, "C"), (1, 2, "G7")]
        # C 与 CM7 同票，Cm 占 1.5/5。下一秒 Am 恰好占 1/5。
        votes = [whole, whole, [(0, 1, "CM7"), (1, 2, "G")],
                 [(0, 0.5, "C"), (0.5, 1, "Cm"), (1, 2, "G7")], [(0, 1, "Cm"), (1, 2, "Am")]]
        with patch.object(song, "recognize", return_value=(whole, votes)) as recognize:
            result = cli(song, "chords", path, "--origin", 10.25, "--bpm", 120, "--downbeat", 0.25)
        recognize.assert_called_once_with(path)
        first, second = result["chords"]
        self.assertEqual([row["seconds"] for row in (first, second)], [[10.25, 11.25], [11.25, 12.25]])
        self.assertEqual([(row["bar"], row["beat"]) for row in (first, second)], [(6, 1), (6, 3)])
        self.assertEqual(first["agreement"], 0.7)
        self.assertEqual(first["alternative"], "Cm")
        self.assertEqual(second["agreement"], 0.8)
        self.assertNotIn("alternative", second)


class NoteTests(AudioCase):
    def test_notes_subtract_tuning_before_rounding_and_compare_a_second_take(self):
        source = self.wav("主唱.wav", harmonic(440))
        again = self.wav("人声.wav", harmonic(330))
        # 两个等长短音相对 +25 音分各偏 35 音分，整体音准仍为 +25。
        first = [(0, 0.15, 60.25), (0.25, 0.375, 61.6), (0.5, 0.625, 63.9), (0.625, 1, 68.25)]
        second = [(0.02, 0.15, 60.25), first[1], (0.6, 0.625, 63.9), (0.625, 1, 69.25)]
        with patch.object(song, "transcribe", side_effect=[first, second]) as transcribe:
            result = cli(song, "notes", source, "--again", again, "--origin", 7.5, "--language", "mandarin")
        self.assertEqual([c.args[1] for c in transcribe.call_args_list], ["mandarin", "mandarin"])
        self.assertEqual(result["tuningCents"], 25)
        notes = result["notes"]
        self.assertEqual([r["pitch"] for r in notes], [60, 61, 64, 68])
        self.assertEqual([r["midi"] for r in notes], [60.25, 61.6, 63.9, 68.25])
        self.assertEqual([r["seconds"] for r in notes], [[7.5, 7.65], [7.75, 7.875], [8, 8.125], [8.125, 8.5]])
        self.assertEqual([set(r.get("doubts", [])) for r in notes],
                         [set(), {"short"}, {"short", "disagree"}, {"disagree"}])

    def test_game_seed_precedes_a_fresh_session_once_per_cli_job(self):
        from unittest.mock import Mock

        log = []
        runtime = Mock(__version__="fixture")
        runtime.set_seed.side_effect = lambda n: log.append(("seed", n))
        source = self.wav("seed.wav", harmonic(330))

        def predict(samples, language):
            log.append("transcribe")
            return [(0.1, 0.5, 64)]

        with (patch.dict("sys.modules", {"onnxruntime": runtime}),
              patch.object(song, "networks") as sessions,
              patch.object(song, "transcribe", side_effect=predict)):
            sessions.cache_clear.side_effect = lambda: log.append("fresh")
            result = cli(song, "notes", source, "--seed", 0, "--again", source)
            self.assertEqual(log, ["fresh", ("seed", 0), "transcribe", "transcribe"])
            self.assertEqual(result.pop("gameSeed"), 0)
            self.assertEqual(result.pop("onnxruntime"), "fixture")
            log.clear()
            upper = 2**31 - 1
            self.assertEqual(cli(song, "notes", source, "--seed", upper)["gameSeed"], upper)
            self.assertEqual(log, ["fresh", ("seed", upper), "transcribe"])
            log.clear()
            self.assertEqual(result, cli(song, "notes", source, "--again", source))
            self.assertEqual(log, ["transcribe", "transcribe"])
            log.clear()
            for value in (-1, 2**31):
                self.reject(song, "notes", source, "--seed", value, hint="--seed")
            self.assertFalse(log)

    def test_independent_backing_is_evidence_not_a_deletion_rule(self):
        rng = np.random.default_rng(7506)
        source = rng.normal(0, 0.1, RATE)
        voice = self.wav("shared leak.wav", -0.3 * source + 0.05)
        second = self.wav("shared source.wav", source / 4)
        # The backing arrives 96 samples later, with a different DC level and polarity.
        backing = self.wav("independent.wav", np.roll(source, 96) - 0.08)
        found = [(0.1, 0.9, 64)]
        with patch.object(song, "transcribe", return_value=found):
            base = cli(song, "notes", voice, "--again", second, "--origin", 10)
            result = cli(song, "notes", voice, "--again", second, "--origin", 10, "--backing", backing)
        self.assertEqual(result.pop("backing"), str(backing))
        match = result["notes"][0].pop("backingMatch")
        self.assertEqual(base, result)
        self.assertEqual(match["channel"], "mid")
        self.assertAlmostEqual(match["gain"], -0.3, places=4)
        self.assertAlmostEqual(match["lagMs"], 2.0, places=3)
        self.assertAlmostEqual(match["bestShare"], 1.0, places=5)
        self.assertLess(match["zeroShare"], 0.005)

    def test_only_side_note_uses_difference_on_both_tracks(self):
        rng = np.random.default_rng(414)
        side = rng.normal(0, 0.04, RATE)
        left = rng.normal(0, 0.08, RATE)
        voice = self.wav("side.wav", np.column_stack((left + side, left - side)))
        lead = self.wav("lead.wav", harmonic(220))
        backing = self.wav("stereo.wav", np.column_stack((side, -side)))
        with (patch.object(song, "transcribe", side_effect=[[], [(0, 1, 70)], []]),
              patch.object(song, "Voices") as voices):
            voices.return_value.share.return_value = 1.0
            note, = cli(song, "notes", voice, "--lead", lead, "--backing", backing)["notes"]
        self.assertEqual(note["doubts"], ["oneSide"])
        self.assertEqual(note["backingMatch"]["channel"], "side")
        self.assertEqual(note["backingMatch"]["zeroShare"], 1)

    def test_backing_check_skips_silence_short_or_incomplete_spans_and_rejects_self(self):
        source = self.wav("take.wav", harmonic(220))
        bed = self.wav("cut backing.wav", np.r_[np.zeros(RATE // 4), harmonic(220)[:RATE // 4]])
        with patch.object(song, "transcribe", return_value=[(0, 0.25, 57), (0.3, 0.31, 57), (0.4, 1, 57)]):
            result = cli(song, "notes", source, "--backing", bed)
            self.assertEqual([r["backingMatch"] for r in result["notes"]], [None, None, None])
            self.reject(song, "notes", source, "--backing", source, hint="独立伴奏")

    def test_backing_does_not_fit_a_line_through_two_arbitrary_samples(self):
        first, second = np.random.default_rng(8028).normal(size=(2, 1440, 2))
        for count in (962, 1008, 1439):
            with self.subTest(count=count):
                self.assertIsNone(song.backing_match(first[:count], second[:count], False))
        self.assertIsNotNone(song.backing_match(first, second, False))

    def test_same_pitch_and_different_waveform_cannot_establish_a_copy(self):
        t = np.arange(RATE) / RATE
        clean = self.wav("drifting.wav", 0.2 * np.sin(2 * np.pi * 330 * t + 3 * np.sin(2 * np.pi * 5 * t)))
        bed = self.wav("plain.wav", 0.2 * np.sin(2 * np.pi * 330 * t))
        with patch.object(song, "transcribe", return_value=[(0, 1, 64)]):
            note, = cli(song, "notes", clean, "--backing", bed)["notes"]
        self.assertLess(note["backingMatch"]["bestShare"], 0.15)
        self.assertNotIn("doubts", note)

    def test_harmony_combines_mid_and_side_checks_both_voice_tracks_and_removes_leakage(self):
        signal = np.tile(harmonic(220), 2)
        stereo = np.column_stack((0.75 * signal, 0.25 * signal))
        source = self.wav("和声.wav", stereo)
        lead = self.wav("漏入的主唱.wav", stereo / 2)
        leak, a, b, c, d = [(i / 4, i / 4 + 3 / 16, 60 + i * 2) for i in range(5)]

        # 每个音覆盖四帧。a、c 各有一份听到恰好一半，b 两份都只听到一帧。
        def pitches(groups):
            hz = np.zeros((2, 20))
            for start, count, pitch in groups:
                hz[1, start:start + count] = 440 * 2 ** ((pitch - 69) / 12)
            return {"times": np.arange(20) / 16, "f0": hz}

        mid = pitches([(4, 2, 62), (8, 1, 64)])
        side = pitches([(9, 1, 64), (12, 2, 66), (16, 4, 68)])
        with (
            patch.object(song, "transcribe", side_effect=[[leak, a, b, c], [leak, b, c, d], [leak]]) as transcribe,
            patch.object(song, "ensemble") as ensemble,
        ):
            ensemble.return_value.transcribe.side_effect = [mid, side]
            result = cli(song, "notes", source, "--lead", lead, "--origin", 2)
        for call, gain in zip(transcribe.call_args_list, (0.5, 0.25, 0.25), strict=True):
            np.testing.assert_allclose(call.args[0], gain * signal, atol=1e-7)
        for call, gain in zip(ensemble.return_value.transcribe.call_args_list, (0.5, 0.25), strict=True):
            np.testing.assert_allclose(call.args[0], gain * signal, atol=1e-7)
            self.assertEqual(call.args[1], RATE)
        self.assertEqual(result["leadNotesDropped"], 1)
        notes = result["notes"]
        self.assertEqual([r["pitch"] for r in notes], [62, 64, 66, 68])
        self.assertEqual([r.get("doubts", []) for r in notes], [["oneSide"], ["unheard"], [], ["oneSide"]])
        for row in notes:
            self.assertAlmostEqual(row["overLeadDb"], 6.02, delta=0.1)

    def test_no_transcribed_notes_is_an_input_error(self):
        source = self.wav("空白.wav", np.zeros(RATE))
        with patch.object(song, "transcribe", return_value=[]):
            self.reject(song, "notes", source, hint="没有转出音符")

    def test_late_silence_cannot_leave_a_short_final_piece(self):
        rate = 1000
        mono = np.ones(29 * rate)
        mono[26 * rate:27 * rate] = 0
        (start, cut), (following, end) = song.pieces(mono, rate)
        self.assertEqual((start, following, end), (0, cut, len(mono)))
        self.assertGreaterEqual(cut - start, 12 * rate)
        self.assertGreaterEqual(end - following, 12 * rate)

    def test_long_recording_is_cut_at_quiet_spots_without_gaps_or_lost_samples(self):
        rate = 1000
        mono = np.ones(66 * rate + 503)
        quiet = [15, 35, 54]
        for at in quiet:
            mono[at * rate:(at + 1) * rate] = 0
        pieces = song.pieces(mono, rate)
        self.assertEqual(pieces[0][0], 0)
        self.assertEqual(pieces[-1][1], len(mono))
        for (start, end), following, at in zip(pieces[:-1], pieces[1:], quiet, strict=True):
            self.assertEqual(end, following[0])
            self.assertLessEqual(at, end / rate)
            self.assertLess(end / rate, at + 1)
        for start, end in pieces:
            self.assertTrue(12 <= (end - start) / rate <= 28)


class ComparisonTests(AudioCase):
    pitches = (60, 62, 64, 65, 67, 69, 71)

    @cached_property
    def found(self) -> list[dict[str, object]]:
        return [{"seconds": [i, i + 0.3], "pitch": p} for i, p in enumerate(self.pitches)]

    @cached_property
    def wanted(self) -> list[score.Note]:
        return [score.Note("主旋律", i * 100, i * 100 + 30, (i + 0.7, i + 1), f"字{i}", p + 3)
                for i, p in enumerate(self.pitches)]

    def test_offset_and_transposition_are_added_to_the_recording(self):
        result = song.compare(self.found, self.wanted, 5)
        self.assertEqual(result["offsetSeconds"], 0.7)
        self.assertEqual(result["semitones"], 3)
        self.assertEqual(result["matched"], 7)
        for field in ("otherPitch", "onlyInScore", "onlyInRecording"):
            self.assertEqual(result[field], [])

    def test_changed_missing_and_added_notes_are_reported_in_score_coordinates(self):
        self.found[2]["pitch"] = self.pitches[2] + 1
        del self.found[3]
        self.found.insert(4, {"seconds": [4.5, 4.7], "pitch": 63})
        result = song.compare(self.found, self.wanted, 5)
        self.assertEqual((result["offsetSeconds"], result["semitones"], result["matched"]), (0.7, 3, 5))
        self.assertEqual(result["otherPitch"], [
            {"seconds": [2.7, 3], "lyrics": "字2", "score": 67, "recording": 68}])
        self.assertEqual(result["onlyInScore"], [{"seconds": [3.7, 4], "lyrics": "字3", "score": 68}])
        self.assertEqual(result["onlyInRecording"], [{"seconds": [5.2, 5.4], "recording": 66}])

    def test_simultaneous_pitches_match_once_even_in_reverse_order(self):
        self.wanted.insert(2, score.Note("和声", 200, 230, (2.7, 3), "和", 71))
        self.found[3:3] = [{"seconds": [2, 2.3], "pitch": 68}, {"seconds": [2, 2.3], "pitch": 64}]
        result = song.compare(self.found, self.wanted, 5)
        self.assertEqual((result["notes"], result["scoreNotes"], result["matched"]), (9, 8, 8))
        self.assertEqual(result["otherPitch"], [])
        self.assertEqual(result["onlyInScore"], [])
        self.assertEqual(result["onlyInRecording"], [{"seconds": [2.7, 3], "recording": 67}])

    def test_extra_voice_before_the_correct_pitch_cannot_take_its_match(self):
        self.found.insert(2, {"seconds": [2, 2.3], "pitch": 68})
        result = song.compare(self.found, self.wanted, 5)
        self.assertEqual(result["matched"], len(self.wanted))
        self.assertEqual(result["otherPitch"], [])
        self.assertEqual(result["onlyInScore"], [])
        self.assertEqual(result["onlyInRecording"], [{"seconds": [2.7, 3], "recording": 71}])

    def test_compare_requires_notes_on_both_sides(self):
        for empty, found, wanted in [("recording", [], self.wanted), ("score", self.found, [])]:
            with self.subTest(empty=empty), self.assertRaises(ValueError):
                _ = song.compare(found, wanted, 5)

    def test_no_nearby_onsets_reports_the_search_window(self):
        with self.assertRaisesRegex(ValueError, "--window"):
            song.compare(self.found, self.wanted, 0.2)


class CommandTests(AudioCase):
    def setUp(self):
        for name in ("recognize", "transcribe"):
            _ = self.enterContext(patch.object(song, name, side_effect=AssertionError(f"Unexpected call to {name}")))

    def test_invalid_chart_options_stop_before_recognition(self):
        chart = self.root / "无拍线.txt"
        for args, hint in [
            (("--bpm", 120, "--downbeat", 0, "--groups", "谱.json"), "--groups"),
            (("--bpm", 120), "--downbeat"), (("--chart", chart), "--chart"),
        ]:
            with self.subTest(args=args):
                self.reject(song, "chords", "原曲.wav", *args, hint=hint)
        self.assertFalse(chart.exists())

    def test_compare_rejects_an_empty_recording_or_score(self):
        notes, groups = self.root / "录音.json", self.root / "谱.json"
        recorded = {"seconds": [0, 0.5], "pitch": 60}
        scored = {"type": "sing", "lyrics": "啊", "onset": 0, "duration": 480, "pitch": 60,
                  "detune": 0, "startSeconds": 0, "endSeconds": 0.5}
        for empty in ("recording", "score"):
            with self.subTest(empty=empty):
                group = {"track": "主唱", "notes": [] if empty == "score" else [scored]}
                recording = {"notes": [] if empty == "recording" else [recorded]}
                _ = notes.write_text(json.dumps(recording), encoding="utf-8")
                _ = groups.write_text(json.dumps({"groups": [group]}), encoding="utf-8")
                self.reject(song, "compare", notes, groups, hint="没有音符")

    def test_existing_json_or_chart_blocks_all_outputs(self):
        existing = self.root / "保留.txt"
        other = self.root / "不该写出.json"
        existing.write_bytes(b"preserve")
        for args in [
            ("chords", "伴奏.wav", "--bpm", 120, "--downbeat", 0, "--chart", existing, "-o", other),
            ("chords", "伴奏.wav", "--bpm", 120, "--downbeat", 0, "--chart", other, "-o", existing),
            ("notes", "人声.wav", "-o", existing), ("compare", "录音.json", "谱.json", "-o", existing),
        ]:
            with self.subTest(args=args):
                self.reject(song, *args, hint=existing.name)
                self.assertEqual(existing.read_bytes(), b"preserve")
                self.assertFalse(other.exists())


if __name__ == "__main__":
    unittest.main()
