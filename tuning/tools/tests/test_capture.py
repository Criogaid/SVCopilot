"""同一份虚构快照：跨变速、共享引用、局部裁切和缺帧。只用本地数据。"""

import json
import unittest
from copy import deepcopy
from dataclasses import FrozenInstanceError
from pathlib import Path
from tempfile import TemporaryDirectory

from tools import f0_gestures, pitch, score, vocal_events
from tools.capture import Capture
from tools.phrase_review import captions, frame
from tools.project_clock import ProjectClock
from tools.tests.audio_fixtures import AUDIO


def fixture():
    # 1 s 处由每秒 100 blick 变成每秒 200 blick。相同的源组在 0 和 200 处各引用一次。
    doc = {"quarter": 100, "step": 2, "tempo": [{"position": 0, "bpm": 60},
           {"position": 100, "positionSeconds": 1, "bpm": 120}], "groups": []}
    phones = {}
    for offset, first, last, frame, count in [(0, 60, 150, 30, 45), (200, 200, 250, 100, 25)]:
        g = {"track": "Lead", "id": "shared", "name": "A", "offset": offset, "pitchOffset": 3,
             "first": first, "last": last, "frame": frame, "step": 2, "count": count, "muted": False,
             "notes": [], "seconds": [t / 50 if t < 50 else 1 + (t-50)/100 for t in range(frame, frame+count)],
             "f0": [64] * 15 + [0] + [64] * 29 if not offset else [60] * count}
        doc["groups"].append(g)
        rows = phones[f"shared:{offset}"] = []
        for i, (a, b, left, right) in enumerate([(0, 50, 0, .5), (50, 150, .5, 1.25), (150, 200, 1.25, 1.5)]):
            if offset:
                left, right = 1.5 + a / 200, 1.5 + b / 200
            g["notes"].append(dict(onset=offset+a, duration=b-a, pitch=60+i*4, detune=0, type="sing",
                                   startSeconds=left, endSeconds=right, lyrics=str(i), phonemes="a"))
            ph = [dict(symbol="a", start=left, end=right)] if (i, offset) in [(1, 0), (0, 200)] else None
            rows.append(dict(onset=a, duration=b-a, scoreStart=left, scoreEnd=right, phonemes=ph))
    return doc, phones


class CaptureTests(unittest.TestCase):
    def test_coordinate_snapshot_is_immutable_and_independent_of_later_edits(self):
        doc, _ = fixture()
        view = Capture.from_doc(doc)
        source, = view.visible(0)
        self.assertEqual(source.key, ("Lead", "shared", 0, 2))
        self.assertEqual(len(view.groups[0]), 3)
        self.assertIsNone(view.groups[0][0].visible)
        doc["groups"][0]["notes"][1]["onset"] = 99
        doc["tempo"][0]["bpm"] = 180
        self.assertEqual((source.onset, source.visible, view.clock.seconds(50)), (50, (60, 150), .5))
        with self.assertRaises(FrozenInstanceError):
            source.onset = 100

    def test_clock_round_trips_using_host_marks_and_legacy_tempo_only(self):
        doc, _ = fixture()
        for offset in (0, 1e-7):
            doc["tempo"][1]["positionSeconds"] = 1 + offset
            clock = ProjectClock.from_doc(doc)
            self.assertEqual(clock.seconds(100), 1 + offset)
            for p in (-15, 0, 45, 99, 100, 101, 310):
                self.assertEqual(clock.blick(clock.seconds(p)), p)
        del doc["tempo"][1]["positionSeconds"]
        self.assertEqual(score.blick_at(doc, 1.25), 150)
        for patch in (dict(position=0), dict(positionSeconds=.98), dict(positionSeconds=True),
                      dict(positionSeconds=float("nan")), dict(bpm=0)):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                ProjectClock.from_doc(dict(doc, tempo=[doc["tempo"][0], {**doc["tempo"][1], **patch}]))

    def test_source_time_and_effective_edges_are_independent(self):
        doc, phones = fixture()
        g = doc["groups"][0]
        g.update(first=63, last=133)
        score_note = score.load(doc, None)["Lead"][0]
        row = pitch.compare(doc, doc)[0]
        self.assertEqual(row["visible"], (63, 133))
        self.assertEqual(row["sounding"], (.63, 1.165))
        self.assertEqual(row["all"]["frames"], 35)
        self.assertEqual(score_note.report()["sounding"], row["sounding"])
        self.assertEqual(score_note.report()["seconds"], (.5, 1.25))
        word = captions(doc, phones)["Lead"][50]
        self.assertEqual(word.source, score_note.source)
        self.assertEqual((word.start, word.end), row["sounding"])
        self.assertEqual(word.original, (("a", .5, 1.25),))
        self.assertTrue(word.attack_cut and word.release_cut)
        phones["shared:0"][1]["scoreStart"] = .63
        with self.assertRaisesRegex(ValueError, "工程秒"):
            captions(doc, phones)

    def test_clipped_note_does_not_anticipate_an_unheard_beat_or_chord(self):
        doc, _ = fixture()
        doc["groups"][0].update(first=50, last=90)
        first = score.load(doc, None)["Lead"][0]
        meter = score.Meter([dict(position=0, positionBlick=0, numerator=4, denominator=4)], 100)
        score.annotate([first], meter, [(0, score.chord("C")), (100, score.chord("Am"))], [], True)
        self.assertEqual((first.chord, first.later, first.early), ("C", [], False))

    def test_same_written_onset_in_separate_references_uses_full_identity(self):
        doc, _ = fixture()
        left = doc["groups"][0]
        right = deepcopy(left)
        left["last"] = 100
        right.update(id="another", first=100)
        doc["groups"] = [left, right]
        other = deepcopy(doc)
        other["groups"].reverse()
        rows = pitch.compare(doc, other)
        self.assertEqual([r["visible"] for r in rows], [(60, 100), (100, 150)])
        self.assertEqual([r["all"]["frames"] for r in rows], [20, 25])
        with self.assertRaisesRegex(ValueError, "ambiguous"):
            pitch.index(doc)  # 旧版三元键不能静默覆盖。

    def test_inferred_seconds_do_not_hide_a_contradictory_phone_table(self):
        doc, phones = fixture()
        note = doc["groups"][0]["notes"][1]
        del note["startSeconds"], note["endSeconds"]
        self.assertEqual(captions(doc, phones)["Lead"][50].source.seconds, (.5, 1.25))
        phones["shared:0"][1]["scoreEnd"] += .02
        with self.assertRaisesRegex(ValueError, "工程秒"):
            captions(doc, phones)

    def test_an_invisible_breath_cannot_split_a_phrase(self):
        doc, _ = fixture()
        doc["groups"][1]["notes"][0].update(onset=198, startSeconds=1.49, duration=52)
        doc["groups"][1]["first"] = 198
        doc["groups"].append(dict(track="Lead", id="breath", offset=0, first=110, last=120,
                                  notes=[dict(onset=160, duration=20, lyrics="br", type="sing")]))
        parts, breaths = score._parts(doc, None)
        self.assertFalse(breaths["Lead"])
        self.assertEqual(len(score.phrases(parts["Lead"], breaths["Lead"])), 1)
        doc["groups"][2].update(first=160, last=180)
        parts, breaths = score._parts(doc, None)
        self.assertEqual(len(score.phrases(parts["Lead"], breaths["Lead"])), 2)

    def test_actual_prebeat_consonant_is_not_a_score_crop(self):
        doc, phones = fixture()
        g = doc["groups"][1]
        g["notes"][0]["phonemes"] = "k a"
        phones["shared:200"][0]["phonemes"].insert(0, dict(symbol="k", start=1.45, end=1.5))
        word = captions(doc, phones)["Lead"][200]
        self.assertEqual((word.start, word.source.sounding[0]), (1.45, 1.5))

    def test_note_attr_and_reference_mutes_match_without_consulting_mixer_solo(self):
        for mute in ("attr", "note", "reference"):
            with self.subTest(mute=mute):
                doc, phones = fixture()
                doc["tracks"] = [{"name": "Lead", "muted": True}]
                g = doc["groups"][0]
                n = g["notes"][1]
                (g if mute == "reference" else n if mute == "note" else n.setdefault("attr", {}))["muted"] = True
                phones["shared:0"][1]["phonemes"] = None
                self.assertEqual([n.onset for n in score.load(doc, None)["Lead"]], [200])
                self.assertEqual(list(captions(doc, phones)["Lead"]), [200])
                self.assertEqual([r["onset"] for r in pitch.compare(doc, doc)], [200])
                with self.assertRaisesRegex(ValueError, "reference"):
                    pitch.select_window(doc, "Lead", 60, 150)

    def test_muted_slot_cannot_be_bridged_even_with_nonzero_f0(self):
        doc, _ = fixture()
        g = doc["groups"][0]
        g["notes"] = [dict(onset=a, duration=b-a, pitch=63, muted=a == 80)
                      for a, b in ((60, 80), (80, 90), (90, 150))]
        with self.assertRaisesRegex(ValueError, "reference"):
            pitch.select_window(doc, "Lead", 60, 120, crossing=True)

    def test_visible_range_still_needs_full_frame_coverage_and_stable_source_indices(self):
        doc, _ = fixture()
        candidate = deepcopy(doc)
        candidate["groups"][0]["notes"].pop(0)
        with self.assertRaisesRegex(ValueError, "source index"):
            pitch.compare(doc, candidate)
        g = doc["groups"][0]
        g["count"] -= 1
        g["f0"].pop()
        g["seconds"].pop()
        with self.assertRaisesRegex(ValueError, "coverage"):
            pitch.compare(doc, doc)

    def test_score_filters_before_analysis_and_keeps_written_edges(self):
        doc, _ = fixture()
        notes = score.load(doc, ["Lead"])["Lead"]
        self.assertEqual([(n.onset, n.end) for n in notes], [(50, 150), (200, 250)])
        self.assertEqual(notes[0].seconds, (.5, 1.25))
        self.assertEqual(notes[0].sounding, (.6, 1.25))
        self.assertEqual(score.summary(score.phrases(notes, []), 100)[0]["start"], .6)

    def test_pitch_counts_only_visible_frames_and_never_pairs_an_unvoiced_frame(self):
        doc, _ = fixture()
        rows = pitch.compare(doc, doc)
        self.assertEqual([(r["onset"], r["duration"], r["all"]["frames"]) for r in rows],
                         [(50, 100, 45), (200, 50, 25)])
        self.assertEqual(rows[0]["all"]["paired"], 44)
        self.assertEqual(pitch.select_window(doc, "Lead", 60, 150)["seconds"], doc["groups"][0]["seconds"])
        with self.assertRaisesRegex(ValueError, "reference"):
            pitch.select_window(doc, "Lead", 50, 150)
        with self.assertRaisesRegex(ValueError, "zeros"):
            pitch.samples(doc, "Lead", 60, 150)

    def test_phone_alignment_uses_source_slot_then_clips_and_matches_vocal_events(self):
        doc, phones = fixture()
        original = deepcopy((doc, phones))
        rows = captions(doc, phones)["Lead"]
        self.assertEqual(rows, vocal_events.active_phones(doc, phones, "Lead"))
        self.assertEqual([(s.onset, s.start, s.end) for s in rows.values()], [(50, .6, 1.25), (200, 1.5, 1.75)])
        parts = vocal_events.locate(doc, "Lead", rows, ["a"])
        self.assertEqual([p.index for p in parts], [2, 1])
        self.assertEqual(parts[0].sounding, (.6, 1.25))
        self.assertEqual((doc, phones), original)
        phones["shared:0"].pop(0)
        with self.assertRaises(ValueError):
            captions(doc, phones)

    def test_unordered_queries_do_not_carry_the_next_tempo_backwards(self):
        doc, _ = fixture()
        self.assertEqual(pitch.project_seconds(doc, [150, 50, 100, -20, 50]), [1.25, .5, 1, -.2, .5])
        self.assertEqual(score.blick_at(doc, .5), 50)

    def test_host_frame_time_conflict_does_not_pass_even_in_two_identical_captures(self):
        doc, _ = fixture()
        doc["groups"][0]["seconds"][5] += .002
        with self.assertRaisesRegex(ValueError, "seconds"):
            pitch.compare(doc, doc)
        with self.assertRaisesRegex(ValueError, "速度图"):
            f0_gestures.calculated(doc, doc["groups"][0])

    def test_frame_time_reads_host_values_within_tolerance_without_interpolation(self):
        doc, _ = fixture()
        g = doc["groups"][0]
        g["seconds"][5] += 1e-7
        sv = f0_gestures.calculated(doc, g)
        self.assertEqual(sv.times[5], g["seconds"][5])
        self.assertIsNone(sv.midi[15])
        dry = f0_gestures.dry([[0, 60, .9], [.01, 60, .15], [.03, None, .8]], .6, .01, .35)
        self.assertEqual(dry.midi, [60, None, None])
        self.assertEqual(dry.times, [.6, .61, .63])


@unittest.skipUnless(AUDIO, "requires repository audio environment")
class AudioCaptureTests(unittest.TestCase):
    def test_sample_rounding_is_relative_to_file_for_both_readers(self):
        import numpy as np
        from tools.audio.common import Clip, RATE

        origin = 32.0 + .4 / RATE
        start, end = (origin + k / RATE for k in (2.5, 6.5))
        clip = Clip(np.arange(10), origin)
        self.assertEqual((frame(start, origin), frame(end, origin)), (3, 7))
        self.assertEqual(list(clip.cut(start, end)), [3, 4, 5, 6])
        self.assertFalse(clip.cut(origin - 2, origin - 1).size)

    def test_audio_gather_does_not_reintroduce_hidden_ornaments_or_pitch_offset(self):
        import numpy as np
        from tools.audio import common, pitch_gesture

        doc, phones = fixture()
        doc["groups"][0]["notes"][0]["lyrics"] = "-"
        with TemporaryDirectory() as root:
            g, p = Path(root) / "groups.json", Path(root) / "phones.json"
            g.write_text(json.dumps(doc))
            p.write_text(json.dumps(phones))
            words = common.syllables(g, p, "Lead")
            gathered = pitch_gesture.gather(g, p, "Lead")
        self.assertEqual([s.source.key for s in words], [("Lead", "shared", 0, 2), ("Lead", "shared", 200, 1)])
        self.assertEqual([(n.score, n.start, n.end, n.pitch) for n in gathered],
                         [(.5, .6, 1.25, 64), (1.5, 1.5, 1.75, 60)])
        voice = pitch_gesture.Voice.__new__(pitch_gesture.Voice)
        voice.times, voice.midi = np.arange(60, 125)/100, np.full(65, 64.)
        row = pitch_gesture.gesture(voice, gathered[0], None, None)
        self.assertEqual(row["f0Coverage"]["voiced"], 65)
        self.assertEqual(row["centerCents"], 0)
        self.assertIsNone(row["scoreOffsetMs"])
        self.assertIsNone(row["startCents"])

    def test_prefixed_short_vowel_starts_after_long_consonant_and_keeps_original_labels(self):
        from unittest.mock import patch
        from tools.audio import common, pitch_gesture

        doc, phones = fixture()
        doc["groups"][1]["notes"][0]["phonemes"] = "xsampa:k xsampa:i"
        phones["shared:200"][0]["phonemes"] = [
            dict(symbol="xsampa:k", start=1.45, end=1.68),
            dict(symbol="xsampa:i", start=1.68, end=1.75)]
        with patch.object(common, "read", side_effect=[doc, phones]):
            _, note = pitch_gesture.gather(Path("groups"), Path("phones"), "Lead")
        self.assertEqual((note.start, note.onset, note.end), (1.45, 1.68, 1.75))
        self.assertEqual([s for s, _, _ in note.phones], ["xsampa:k", "xsampa:i"])


if __name__ == "__main__":
    unittest.main()
