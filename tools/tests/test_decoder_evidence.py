"""Synthetic decoder paths and contact windows. No model, cache or song assets."""

import json
import math
import sys
import unittest
from dataclasses import replace
from unittest.mock import patch

from tools import f0_gestures as f0, pitch_frames
from tools.tests.audio_fixtures import AUDIO, RATE, VOCAL, AudioCase
from tools.tests.test_f0_gestures import part

if AUDIO:
    import numpy as np

    from tools.audio import blend, pitch_gesture as gesture
    from tools.audio.voice_features import Voice

if VOCAL:
    import torch
    import torchcrepe

    from tools.audio import crepe_cache, crepe_pitch


def note(a, b, midi=60):
    return gesture.Note("a", (("a", a, b),), a, a, b, midi, a)


class TableTests(unittest.TestCase):
    def test_invalid_paths_cannot_be_attached_to_old_or_unvoiced_frames(self):
        raw = [[0., 60., .9], [.01, None, .3], [.02, 60., .9]]
        source = dict(sha256="a"*64, frames=raw)
        native = dict(sampleRate=48000, sourceFrames=960, first=0, last=960)
        for bins in (None, [183, None], [True, None, 183], [183, 183, 183], [183, None, 360]):
            with self.subTest(path=bins), patch.object(pitch_frames, "read",
                    return_value=dict(source, coverage=native, viterbiBins=bins)):
                with self.assertRaisesRegex(ValueError, "Viterbi"):
                    pitch_frames.frames(None, full_hop=True)
        with patch.object(pitch_frames, "read", return_value=dict(source, viterbiBins=[183, None, 183])):
            with self.assertRaisesRegex(ValueError, "Viterbi"):
                pitch_frames.frames(None)
        for data in (source, raw):
            with patch.object(pitch_frames, "read", return_value=data):
                rows, _ = pitch_frames.frames(None)
                self.assertIsNone(f0.dry(rows, 0., .01, .35).viterbi_bins)


@unittest.skipUnless(VOCAL, "requires torchcrepe")
class DecoderEvidenceTests(AudioCase):
    def setUp(self):
        self.addCleanup(np.random.set_state, np.random.get_state())

    @staticmethod
    def dry(v, threshold=.35):
        rows = [[float(t), float(m) if np.isfinite(m) else None, float(q)]
                for t, m, q in zip(v.times, v.midi, v.periodicity, strict=True)]
        return f0.dry(pitch_frames.ViterbiFrames(rows, v.viterbi_bins), 0., .01, threshold)

    def decode(self, path, *, bound=False, low=None, bin_centers=False):
        """Supply a chosen path, leaving real dither, Hz mean and periodicity intact."""
        audio = self.wav("tones.wav", np.zeros(len(path)*RATE//100))
        bins = torch.tensor([*path, path[-1]])  # Include CREPE's decoder tail.
        q = torch.full((len(bins),), .9)
        if low:
            q[slice(*low)] = .2
        score = torch.zeros((len(bins), 360))
        score[torch.arange(len(bins)), bins] = q
        cursor = 0

        def infer(batch):
            nonlocal cursor
            cursor += len(batch)
            return score[cursor-len(batch):cursor]

        def select(logits):
            chosen = logits.argmax(dim=1)
            return chosen, torchcrepe.convert.bins_to_frequency(chosen)

        with (patch.object(crepe_cache, "infer", side_effect=infer) as network,
              patch.object(torchcrepe.decode, "viterbi", side_effect=select) as decoder):
            if bound:
                output = self.root / f"{self.id()}.json"
                flags = ["--bin-centers"] if bin_centers else []
                with patch.object(sys, "argv", ["crepe_pitch", str(audio), str(output), "--bound", *flags]):
                    crepe_pitch.main()
                stored = json.loads(output.read_text(encoding="utf-8"))
                self.assertTrue(all(len(row) == 3 for row in stored["frames"]))
                self.assertEqual(len(stored["viterbiBins"]), len(bins))
                result, _ = pitch_frames.frames(output, audio, full_hop=True)
            else:
                result = Voice(audio, 0., 0., len(path)/100)
        self.assertEqual(cursor, len(bins))
        self.assertEqual(network.call_count, math.ceil(len(bins)/512))
        self.assertEqual(decoder.call_count, network.call_count)
        return result

    def test_sub_hop_audio_cannot_reach_the_median_filter(self):
        path = self.wav("short.wav", np.zeros(RATE//100-1))
        for options in ({}, {"bin_centers": True}, {"leaps": True}):
            with self.subTest(options=options), patch.object(crepe_cache, "infer") as network:
                with self.assertRaisesRegex(ValueError, "10 ms"):
                    crepe_pitch.crepe_pitch(path, **options)
                network.assert_not_called()
        self.assertEqual(len(self.decode([183]).times), 2)

    def test_fixed_centres_keep_the_path_even_if_a_smoothing_ramp_was_clipped(self):
        path = [183] + [184]*20 + [185]*20 + [186]*18
        rows = self.decode(path, bound=True, bin_centers=True)
        self.assertEqual(rows.viterbi_bins, tuple(path+[None]))
        observation = f0.observe(f0.dry(rows, 0., .01, .35), part(0, .59, 60))
        self.assertEqual(observation["valid"], 59)
        self.assertIsNone(observation["centerCents"])

    def test_bound_grid_survives_batches_missing_pitch_and_tail_mask(self):
        bins = [183]*500 + [193]*100
        voice = self.decode(bins, low=(7, 11))
        rows = self.decode(bins, bound=True, low=(7, 11))
        dry = f0.dry(rows, 112., .01, .35)
        self.assertEqual(dry.viterbi_bins, tuple(bins[:7]+[None]*4+bins[11:]+[None]))
        self.assertEqual(dry.viterbi_bins[:-1], voice.viterbi_bins[:-1])
        self.assertIsNone(dry.midi[-1])
        self.assertIsNone(f0.link(dry, part(116.5, 117., 60), part(117., 118., 62)))
        np.testing.assert_array_equal(dry.periodicity, voice.periodicity)
        np.testing.assert_array_equal(np.array(dry.midi[:-1], dtype=float), voice.midi[:-1])
        with self.assertRaisesRegex(ValueError, "10 ms"):
            f0.dry(rows, 112., .005, .35)

    def test_dithered_jump_and_a_real_intermediate_bin_in_both_directions(self):
        for direction in (-1, 1):
            for prefix in (0, 25):
                for interior in (False, True):
                    with self.subTest(sign=direction, prefix=prefix, interior=interior):
                        bins = [183]*(prefix+50) + [183+10*direction]*50
                        if interior:
                            bins[prefix+50] = 183+5*direction
                        voice = self.decode(bins)
                        a = prefix/100
                        old, new = note(a, a+.5), note(a+.5, a+1, 60+2*direction)
                        row = gesture.gesture(voice, new, old, None)
                        self.assertEqual(bool(row["transition"]), interior)
                        self.assertEqual(row["islands"][0]["periodicitySummary"]["above060"], 50)

    def test_a_dip_or_overshoot_is_not_an_intermediate_level(self):
        # Six frames of context put the same seed's dither on both decoder
        # flanks. A true intermediate bin remains measurable by both clients.
        for direction in (-1, 1):
            for middle in ([-1], [6], [-1, 0], [5, 6], [5, 0], [2], [2, 3]):
                with self.subTest(direction=direction, middle=middle):
                    raw = [0]*(56-len(middle)) + middle + [5]*50
                    v = self.decode([183+direction*x for x in raw])
                    pitch = 60+direction
                    move = gesture.gesture(v, note(.56, 1.06, pitch), note(.06, .56), None)["transition"]
                    link = f0.link(self.dry(v), part(.06, .56, 60), part(.56, 1.06, pitch))
                    self.assertEqual(bool(move), 2 in middle)
                    self.assertEqual(bool(link), 2 in middle)

    def test_equal_steps_cannot_tune_the_singer_but_a_longer_hold_can(self):
        for direction in (-1, 1):
            for prefix in (0, 25):
                for tail in (0, 55):
                    with self.subTest(sign=direction, prefix=prefix, tail=tail):
                        bins = [228]*prefix + [228+direction*round(i/20) for i in range(100)]
                        voice = self.decode(bins + [bins[-1]]*tail)
                        voice.backing = voice.clip
                        n = note(prefix/100, (prefix+100+tail)/100, 69)
                        row = gesture.gesture(voice, n, None, None)
                        self.assertEqual(row["islands"][0]["direction"], "上行" if direction == 1 else "下行")
                        result = blend.match(voice, n, n.end, 0.)
                        if tail:
                            self.assertGreaterEqual(row["islands"][0]["platform"]["window"][0], n.onset+.89)
                        else:
                            self.assertIsNone(row["centerCents"])
                            self.assertIsNone(result["platformSeconds"])
                            self.assertIsNone(result["bestShiftCents"])

    def slow_ramp(self, direction=1):
        # Selected bins on a synthetic 440 Hz tone moving 100 cents/s.
        return self.decode([228+direction*step for step, n in enumerate((20, 21, 17, 17, 19, 7))
                            for _ in range(n)])

    def test_clipping_the_label_cannot_turn_a_continuous_ramp_into_a_tuning_target(self):
        for direction in (1, -1):
            v = self.slow_ramp(direction)
            v.backing = v.clip
            for a, b in ((0, .41), (.04, .38), (.25, .70)):
                with self.subTest(direction=direction, label=(a, b)):
                    n = note(a, b, 69)
                    row = gesture.gesture(v, n, None, None)
                    self.assertEqual(row["issue"], f0.QUANTIZED_PLATEAU)
                    self.assertIsNone(row["centerCents"])
                    blended = blend.match(v, n, b, 0.)
                    self.assertIsNone(blended["platformSeconds"])
                    self.assertEqual(blended["issue"], f0.QUANTIZED_PLATEAU)
                    dry = f0.observe(self.dry(v), part(a, b, 69))
                    self.assertIn(f0.QUANTIZED_PLATEAU, dry["issues"])
                    self.assertIsNone(dry["centerCents"])
                    for item in (row, dry):
                        island, = item["islands"]
                        self.assertEqual(island["frames"], round((b-a)*100))
                        found = island["quantizedPlateau"]
                        self.assertEqual(found["stepSeconds"], [.2, .41, .58])
                        self.assertEqual(found["binStep"], direction)
                        self.assertTrue(a <= found["window"][0] < found["window"][1] < b)

    def test_steps_outside_a_held_note_or_across_a_break_cannot_erase_its_platform(self):
        v = self.slow_ramp()
        for a, b in ((.20, .41), (.19, .42), (.15, .40)):
            self.assertIsNotNone(gesture.gesture(v, note(a, b, 69), None, None)["centerCents"])
            self.assertIsNotNone(f0.observe(self.dry(v), part(a, b, 69))["centerCents"])

        # A 1 ms blank between grid points, or a breath, interrupts the path.
        n = note(0., .405, 69)
        tail = note(.405, .95, 69)
        for following in (note(.406, .95, 69), replace(tail, phones=(("br", .405, .95),)),
                          replace(tail, phones=(("a", .405, .435), ("cl", .435, .436), ("i", .436, .95)))):
            self.assertIsNotNone(gesture.gesture(v, n, None, following)["centerCents"])
        head = part(0, .405, 69)
        for b, held in ((.405, False), (.406, True)):
            report = f0.measure({}, [head, part(b, .95, 69)], self.dry(v))
            self.assertEqual(report["notes"][0]["dry"]["centerCents"] is not None, held)

        # A stricter table threshold or a missing sample interrupts the path
        # even if the original decoder still has an unmasked bin there.
        v.periodicity[45] = .55
        self.assertIsNotNone(f0.observe(self.dry(v, .55), head)["centerCents"])
        v.midi[45] = np.nan
        self.assertIsNotNone(gesture.gesture(v, n, None, None)["centerCents"])

    def test_a_closure_outside_the_selected_label_still_limits_the_context(self):
        from tools.tests.test_vocal_design import capture, table

        v = self.slow_ramp()
        v.backing = v.clip
        doc = capture([(0, 810, 69, "a"), (810, 1900, 69, "i")])
        timed = table(doc["groups"][0])
        for gap in (False, True):
            if gap:
                timed["verse"][1]["phonemes"] = [dict(symbol="cl", start=.405, end=.406),
                                                   dict(symbol="i", start=.406, end=.95)]
            with patch("tools.audio.common.read", side_effect=[doc, timed]):
                first, _ = gesture.gather(None, None, "Solo")
            row = gesture.gesture(v, first, None, None)
            self.assertEqual(row["centerCents"] is not None, gap)
            self.assertEqual(blend.match(v, first, first.end, 0.)["platformSeconds"] is not None, gap)

    def test_adjacent_steps_respect_the_phones_of_the_same_note(self):
        from tools.tests.test_vocal_design import capture, table
        from tools.vocal_events import active_phones, locate

        v = self.slow_ramp()
        dry = self.dry(v)
        # A single labelled note can start or end with a closure. The other
        # vowel can disprove a plateau only if it actually touches this one.
        for head in (False, True):
            a, b = (.235, .625) if head else (.04, .385)
            vowel = ("a", a, b)
            closure = ("cl", .234, a) if head else ("cl", b, .386)
            other = ("i", .06, a) if head else ("i", b, .67)
            separated = ("i", .06, .234) if head else ("i", .386, .67)
            for adjacent, held in ((closure, True), (separated, True), (other, False)):
                labels = (adjacent, vowel) if head else (vowel, adjacent)
                with self.subTest(phones=labels):
                    doc = capture([(round(labels[0][1]*2000), round(labels[-1][2]*2000), 69, "ai")])
                    timed = table(doc["groups"][0])
                    timed["verse"][0]["phonemes"] = [dict(symbol=s, start=x, end=y) for s, x, y in labels]
                    with patch("tools.audio.common.read", side_effect=[doc, timed]):
                        n, = gesture.gather(None, None, "Solo")
                    self.assertEqual(gesture.gesture(v, n, None, None)["centerCents"] is not None, held)
                    p, = locate(doc, "Solo", active_phones(doc, timed, "Solo"), ["a", "i"])
                    p.event = 0
                    result = f0.measure(doc, [p], dry)["notes"][0]["dry"]
                    self.assertEqual(result["centerCents"] is not None, held)
                    main = next(s for s in result["islands"] if s["vowel"] == "a")
                    self.assertEqual("quantizedPlateau" in main, not held)
                    self.assertEqual(main["frames"], len(dry.cut(a, b)))


@unittest.skipUnless(AUDIO, "requires NumPy and SciPy")
class VibratoContactTests(unittest.TestCase):
    def test_only_straight_contact_can_anchor_preparation_and_overshoot(self):
        for gap, dip in ((0, 0), (3, 0), (8, 0), (8, 6)):
            for reverse in (False, True):
                with self.subTest(quiet_frames=gap, reverse=reverse, dip=dip):
                    prep = [-dip/2, -dip, -dip/2] if dip else []
                    cents = np.r_[np.zeros(20), 25*np.sin(math.tau*5*np.arange(100)/100),
                                  np.zeros(gap), prep, np.linspace(0, 300, 11), np.full(44, 300)]
                    split = 125+gap+len(prep)
                    if reverse:
                        cents = 300-cents[::-1]
                        split = len(cents)-split
                    voice = Voice.__new__(Voice)
                    voice.times = 112 + np.arange(len(cents))/100
                    voice.midi = 60 + cents/100
                    old = note(112., 112+split/100)
                    new = note(old.end, 112+len(cents)/100, 63)
                    move = gesture.gesture(voice, new, old, None)["transition"]
                    if gap < 8:
                        self.assertIsNone(move)
                    else:
                        self.assertEqual(move["glideMs"], 80)
                        self.assertEqual((move["preparationCents"], move["overshootCents"]),
                                         (0, dip) if reverse else (dip, 0))


if __name__ == "__main__":
    unittest.main()
