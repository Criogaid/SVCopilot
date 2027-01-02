"""Synthetic time grids and isolated movements. No voicebank, song files or network."""

from __future__ import annotations

import math
import unittest
from unittest.mock import patch

from tools import f0_gestures as f0, pitch
from tools.tests.audio_fixtures import AUDIO
from tools.tests.test_f0_gestures import cropped_contact, part, series, sustained_vowel

if AUDIO:
    import numpy as np

    from tools.audio import pitch_gesture as audio
    from tools.audio.voice_features import Voice


def drifting_contacts(step):
    """A real change on slowly moving endpoints, or a ramp with no endpoints."""
    times = [step*i for i in range(round(1/step))]
    for sign in (-1, 1):
        for width, interval, ripple in ((.06, 3, 0), (.10, 3, 0), (.10, 3, 2), (.40, 1, 0)):
            values = [sign*(t + interval*100*max(0, min(1, (t-.5)/width+.5))
                            + ripple*math.sin(math.tau*10*t)) for t in times]
            yield sign*interval, width, ripple, values
        for hz, ripple, phase in ((10, 2, 0.), (25, 1, .625), (6, 2, .25), (6, 5, 0.)):
            values = [sign*(50+105*(t-.5)+ripple*math.sin(math.tau*(hz*t+phase))) for t in times]
            yield sign, None, ripple, values


class ProjectTimeTests(unittest.TestCase):
    def test_a_small_drift_can_flank_a_glide_and_a_ripple_can_ride_an_unbroken_ramp(self):
        for step in (.005, .01):
            for jump, width, ripple, values in drifting_contacts(step):
                with self.subTest(step=step, jump=jump, width=width, ripple=ripple):
                    notes = [part(0, .5, 60), part(.5, 1, 60+jump)]
                    doc = dict(step=round(1000*step), quarter=1000, tempo=[dict(position=0, bpm=60)])
                    midi = [60+x/100 for x in values]
                    notes[0].group = notes[1].group = dict(frame=0, step=doc["step"], count=len(midi), f0=midi)
                    report = f0.measure(doc, notes, series(midi, step))
                    for source, changes in report["transitions"].items():
                        first, last = (row[source] for row in report["notes"])
                        if width is None:
                            self.assertFalse(changes)
                            self.assertIsNone(first["centerCents"])
                            self.assertIsNone(last["centerCents"])
                            self.assertNotIn("nearbyPlateaus", report["notes"][1])
                        else:
                            move, = changes
                            self.assertAlmostEqual(move["rise_ms"], 800*width, delta=2)
                            self.assertAlmostEqual(first["centerCents"], 0, delta=1.5)
                            self.assertAlmostEqual(last["centerCents"], 0, delta=1.5)
                            self.assertIsNone(last["entry"])

    def test_small_edge_extremes_around_a_quiet_hold_do_not_imply_a_continuous_slide(self):
        for step in (.005, .01):
            for direction in (-1, 1):
                t = [i*step for i in range(round(.16/step)+1)]
                held = [direction*1.4*math.sin(math.tau*18*x) for x in t]
                held[0], held[-1] = 9*direction, -9*direction
                ramp = [-direction*18*x/.16+2.1*math.sin(math.tau*8*x) for x in t]
                for decoded in (False, True):
                    plateau = f0.contour(t, held, decoded=decoded)["platform"]
                    self.assertLess(abs(plateau["centerCents"]), 1)
                    self.assertGreater(plateau["window"][1]-plateau["window"][0], .12)
                    self.assertIsNone(f0.contour(t, ramp, decoded=decoded)["platform"])

    def test_two_quiet_endpoints_do_not_bridge_a_slow_turn(self):
        for step in (.01, .005):
            for direction in (-1, 1):
                ramp = [round(direction*32*i/35, 1) for i in range(36)]
                y = [0]*10 + ramp + ramp[::-1] + [0]*10
                if step == .005:
                    y = [q for pair in zip(y, y[1:]) for q in (pair[0], sum(pair)/2)] + y[-1:]
                t = [i*step for i in range(len(y))]
                row = f0.contour(t, y, decoded=True)
                self.assertIsNotNone(row["turn"])
                self.assertEqual(row["platform"]["centerCents"], 0)
                self.assertLess(row["platform"]["window"][1], .15)

    def test_a_slight_ripple_does_not_erase_an_independent_hold_at_the_ends_of_a_turn(self):
        for step in (.005, .01):
            for sign in (-1, 1):
                for depth, length, clear in ((60, .35, True), (32, .9, False), (60, .9, False)):
                    with self.subTest(step=step, sign=sign, depth=depth, length=length):
                        t = [i*step for i in range(round((.2+2*length)/step)+1)]
                        y = [sign*round(depth*max(0, min((x-.1)/length, (.1+2*length-x)/length, 1))
                                        +math.sin(math.tau*10*x), 1) for x in t]
                        steady = f0.contour(t, y, decoded=True)["platform"]
                        if clear:
                            self.assertIsNotNone(steady)
                        if steady:
                            a, b = steady["window"]
                            self.assertLess(b-a, .15)
                            self.assertTrue(b < .15 or a > t[-1]-.15)

    def test_ripple_cannot_add_one_more_frame_of_support_to_a_short_arrival(self):
        t = [i/100 for i in range(64)]
        for sign in (-1, 1):
            entry = [-370+390*i/49 for i in range(50)] + [25]*14
            y = [round(sign*x+math.sin(a*math.tau*10), 1) for a, x in zip(t, entry)]
            self.assertEqual(f0.contour(t, y)["platform"]["window"], [.50, .63])
            self.assertEqual(f0.contour(t, y[::-1])["platform"]["window"], [0., .13])

    def test_instrument_quantization_does_not_make_a_slow_turn_stationary(self):
        for step in (4, 5):
            for sign in (-1, 1):
                ramp = list(range(0, 33, step))
                y = [sign*k for k in ramp+ramp[-2::-1] for _ in range(7)]
                t = [i/100 for i in range(len(y))]
                shape = f0.contour(t, y)
                self.assertIsNotNone(shape["turn"])
                self.assertIsNone(shape["platform"])

    def test_jitter_does_not_bridge_a_missing_frame_or_erase_a_later_landing(self):
        t = [i/100 for i in range(100)]
        y = [105*min(.6, a)+max(0, a-.6)+2*math.sin(math.tau*10*a) for a in t]
        self.assertIsNone(f0.contour(t[:60], y[:60])["platform"])
        landed = f0.contour(t, y)["platform"]
        self.assertGreaterEqual(landed["window"][0], .59)
        self.assertAlmostEqual(landed["centerCents"], 63, delta=1)
        for jump, width, ripple, values in drifting_contacts(.01):
            if not (width and ripple):
                continue
            rows = [[a, 60+v/100, .9] for a, v in zip(t, values)]
            for gap in ([], [[.5, 60, .1]]):
                s = f0.dry(rows[:50]+gap+rows[51:], 0, .01, .35)
                report = f0.measure({}, [part(0, .5, 60), part(.5, 1, 60+jump)], s)
                self.assertFalse(report["transitions"]["dry"])
                self.assertEqual(report["notes"][1]["approach"]["dry"], "临界窗缺测")

    def test_last_small_step_is_part_of_the_glide_even_with_shallow_drift(self):
        for sign in (-1, 1):
            for drift in (0., 1.):
                with self.subTest(sign=sign, drift=drift):
                    t = [i/100 for i in range(70)]
                    y = [sign*((-395+390*x/.49 if x < .5 else 0.)+drift*x) for x in t]
                    self.assertEqual(f0.contour(t, y)["platform"]["window"], [.5, .69])
                    self.assertEqual(f0.contour(t, y[::-1])["platform"]["window"], [0., .19])

    def test_drift_before_vibrato_needs_an_independent_landing(self):
        for start in (.55, .65):
            with self.subTest(vibrato=start):
                values = [60+t*.01+3*max(0, min(1, (t-.45)/.1))
                          + .065*math.sin(math.tau*5*max(0, t-start)) for t in (i/100 for i in range(177))]
                report = f0.measure({}, [part(0, .5, 60), part(.5, 1.77, 63)], series(values))
                after = report["notes"][1]["dry"]
                self.assertAlmostEqual(after["vibrato"]["hz"], 5)
                self.assertEqual(bool(report["transitions"]["dry"]), start == .65)
                self.assertEqual(after["centerCents"] is not None, start == .65)

    def test_exact_duration_thresholds_survive_translation(self):
        for origin in (0, .01, .1, 1, 12, 112):
            with self.subTest(origin=origin):
                t = [origin+i/100 for i in range(61)]
                shape = f0.contour(t[:7], [i*.42 for i in range(7)])
                self.assertAlmostEqual(shape["driftCentsPerS"], 42)
                vibrato = f0.contour(t, [20*math.sin(math.tau*5*i/100) for i in range(61)])
                self.assertAlmostEqual(vibrato["vibrato"]["hz"], 5)
                values = [60+2*min(1, max(0, (i-6)/8)) for i in range(21)]
                fit = pitch.transition({"seconds": t[:21], "f0": values})
                self.assertAlmostEqual(fit["rise_ms"], 64)
                with self.assertRaises(ValueError):
                    pitch.transition({"seconds": t[:20]+[t[20]-.0001], "f0": values})
                with self.assertRaises(ValueError):
                    pitch.vibrato({"seconds": t[:60]+[t[60]-.0001], "f0": [60]*61})

    def test_equal_platforms_and_equal_islands_choose_the_earlier_one(self):
        for origin in (0, .01, .1, 12, 112):
            for middle in (None, 60.5):
                with self.subTest(origin=origin, middle=middle):
                    values = [60]*7+[middle]+[61]*7
                    s = f0.dry([[i/100, x, .9] for i, x in enumerate(values)], origin, .01, .35)
                    out = f0.observe(s, part(origin, origin+.15, 60))
                    self.assertEqual(out["centerCents"], 0)
                    self.assertEqual(out["entry"], "平入")
                    if middle is None:
                        self.assertIsNone(out["release"])

    def test_no_interior_sample_does_not_establish_a_glide(self):
        t = [i/100 for i in range(31)]
        for direction in (1, -1):
            with self.assertRaises(ValueError):
                pitch.transition({"seconds": t, "f0": [60]*15+[60+direction*3]*16})

    def test_valid_and_used_count_different_things_at_a_bridge(self):
        p = part(0, .25, 60)
        s = series([60]*25)
        out = f0.observe(s, p, incoming={"settled_s": .19}, outgoing={"t10_s": .23})
        self.assertEqual((out["total"], out["received"], out["valid"], out["used"]), (25, 25, 25, 4))
        self.assertEqual(sum(island["frames"] for island in out["islands"]), out["used"])
        self.assertIsNone(out["settleMs"])
        self.assertEqual(f0.observe(s, p, incoming={"settled_s": .25})["used"], 0)
        p.partial_vowel = True
        self.assertIsNone(f0.observe(s, p)["firstNearScore"])

    def test_later_island_cannot_inherit_an_earlier_bridges_settling_time(self):
        s = series([60]*15+[None]*9+[60]*36)
        out = f0.observe(s, part(0, .6, 60), incoming={"settled_s": .10})
        self.assertEqual((out["valid"], out["used"]), (51, 36))
        self.assertEqual([island["frames"] for island in out["islands"]], [5, 36])
        self.assertIsNone(out["settleMs"])

    def test_first_frame_uses_the_grid_before_a_tempo_change(self):
        # After a slowdown the new hop may hide a missing old frame.
        # After an acceleration the first correct frame can appear late.
        for bpm, new, start, values, expected in ((120, 60, .49, [0]+[60]*20, None),
                                                  (60, 120, .985, [60]*20, "平入")):
            doc = dict(quarter=1000, step=20, tempo=[dict(position=0, bpm=bpm), dict(position=1000, bpm=new)])
            s = f0.calculated(doc, dict(step=20, frame=49, count=len(values), f0=values))
            out = f0.observe(s, part(start, s.times[-1], 60))
            self.assertEqual(out["entry"], expected)

    def test_invalid_or_disconnected_direct_contours_are_rejected(self):
        for t, cents in (([0, .01, .07], [0, 0, 0]), ([0, .01], [0]), ([0, .01], [0, math.nan])):
            with self.subTest(t=t, cents=cents), self.assertRaises(ValueError):
                f0.contour(t, cents)

    def test_quantized_continuous_slide_does_not_settle_on_a_rounding_boundary(self):
        for step in (.01, .005):
            for sign in (-1, 1):
                times = [i*step for i in range(round(1.1/step))]
                cents = [sign*round(110*t) for t in times]
                self.assertIsNone(f0.contour(times, cents)["platform"])
                steady = [*cents, *[cents[-1]]*round(.25/step)]
                out = f0.contour([i*step for i in range(len(steady))], steady)
                self.assertIsNotNone(out["platform"])
                self.assertGreater(out["platform"]["window"][0], 1.)

    def test_small_ripples_do_not_split_a_sustained_vibrato_into_turns(self):
        times = [i/100 for i in range(100)]
        y = [20*math.cos(math.tau*5*t)+2*math.sin(math.tau*30*t) for t in times]
        row = f0.contour(times, y)
        self.assertIsNone(row["turn"])
        self.assertAlmostEqual(row["vibrato"]["hz"], 5, delta=.05)

    def test_slow_release_does_not_erase_a_steady_opening(self):
        y = [0.]*50+[-.85*i for i in range(1, 36)]
        result = f0.contour([i/100 for i in range(len(y))], y)
        self.assertEqual(result["platform"]["window"], [0., .49])

    def test_borderline_vibrato_is_invariant_to_translation(self):
        for hz in (4, 6):
            t = [i/100 for i in range(101)]
            for at in (0, 112):
                y = [6*math.sin(math.tau*hz*x) for x in t]
                self.assertIsNotNone(f0.oscillation([at+x for x in t], y))

    def test_straight_tone_after_vibrato_remains_observable(self):
        times = [i/100 for i in range(151)]
        y = [40*math.sin(math.tau*5*t) if t < 1 else 0 for t in times]
        result = f0.contour(times, y)
        self.assertIsNotNone(result["vibrato"])
        self.assertGreater(result["platform"]["window"][0], .9)
        self.assertEqual(result["platform"]["window"][1], 1.5)

    def test_slow_monotone_drift_cannot_grow_a_platform_by_joining_short_windows(self):
        values = [60-.009*i for i in range(49)]
        out = f0.observe(series(values), part(0, .49, 60))
        self.assertEqual(out["firstNearScore"], [0, .06])
        self.assertIsNone(out["centerCents"])
        self.assertIsNone(out["settleMs"])
        self.assertEqual(out["islands"][0]["direction"], "下行")


@unittest.skipUnless(AUDIO, "Requires the audio environment in tuning/.venv")
class AudioWindowTests(unittest.TestCase):
    def signal(self, values, offset=0):
        # The first pass is already decoded. Tests retain missing frames and their timestamps.
        v = Voice.__new__(Voice)
        v.origin, v.path, v.window = offset, None, None
        v.times = offset+np.arange(len(values))/100
        v.midi = 60+np.asarray(values, dtype=float)/100
        return v

    @staticmethod
    def note(a, b, midi=60):
        return audio.Note("a", (("a", a, b),), a, a, b, midi, a)

    def test_the_audio_entry_uses_the_same_evidence_for_continuous_motion(self):
        for jump, width, ripple, values in drifting_contacts(.01):
            with self.subTest(jump=jump, width=width, ripple=ripple):
                v = self.signal(values)
                row = audio.gesture(v, self.note(.5, 1, 60+jump), self.note(0, .5), None)
                if width is None:
                    self.assertIsNone(row["transition"])
                    self.assertIsNone(row["centerCents"])
                    self.assertIsNone(row["settleMs"])
                else:
                    self.assertAlmostEqual(row["transition"]["glideMs"], 800*width, delta=2)
                    self.assertAlmostEqual(row["centerCents"], 0, delta=1.5)

    @staticmethod
    def gather(doc, timed):
        with patch("tools.audio.common.read", side_effect=[doc, timed]):
            return audio.gather(None, None, "Solo")

    def test_pitch_edges_exclude_group_overhang_but_keep_the_prebeat_consonant(self):
        from tools.tests.test_vocal_design import capture, table

        doc = capture([(200, 1100, 60, "kai")])
        timed = table(doc["groups"][0])
        v = self.signal(np.interp(np.arange(70), [10, 14, 50, 54], [-100, 0, 0, -100]))
        for start, end in ((.1, .55), (.098, .55), (.1, .554), (.098, .554)):
            with self.subTest(start=start, end=end):
                timed["verse"][0]["phonemes"] = [
                    dict(symbol="k", start=.04, end=start), dict(symbol="a", start=start, end=.25),
                    dict(symbol="i", start=.25, end=end)]
                n, = self.gather(doc, timed)
                self.assertEqual((n.start, n.onset, n.end), (.04, .1, .55))
                self.assertEqual(n.phones[0], ("k", .04, start))
                row = audio.gesture(v, n, None, None)
                self.assertEqual(row["scoreOffsetMs"], 0 if start == .1 else None)
                self.assertEqual(row["startCents"], -75 if start == .1 else None)
                self.assertEqual(row["endCents"], -75 if end == .55 else None)
                self.assertEqual(row["f0Coverage"]["voiced"], 45)

    def test_carried_vowel_cut_stays_on_the_last_pitch(self):
        first, middle, last = self.gather(*sustained_vowel())
        self.assertEqual([(n.end, n.release_cut) for n in (first, middle, last)],
                         [(.25, False), (.4, False), (.55, True)])
        v = self.signal(np.interp(np.arange(60), [21, 29, 50, 54], [0, 300, 300, 200]))
        self.assertEqual(audio.gesture(v, middle, first, last)["transition"]["glideMs"], 64)
        self.assertIsNone(audio.gesture(v, last, middle, None)["endCents"])

    def test_score_crop_at_contact_only_blocks_that_side(self):
        v = self.signal(np.interp(np.arange(100), [45, 55], [0, 500]))
        for cut in ("left tail", "right head", "left head", "right tail", None):
            with self.subTest(cut=cut):
                before, after = self.gather(*cropped_contact(cut))
                change = audio.gesture(v, after, before, None)["transition"]
                self.assertEqual(bool(change), cut not in ("left tail", "right head"))

    def test_motion_and_late_reversal_without_a_stable_center(self):
        for sign in (-1, 1):
            with self.subTest(sign=sign):
                values = sign*np.r_[np.arange(11)*40, 390, 375]
                row = audio.gesture(self.signal(values), self.note(0, .13), None, None)
                for key in ("centerCents", "startCents", "endCents", "settleMs", "leaveMs"):
                    self.assertIsNone(row[key])
                self.assertIsNotNone(row["middleCents"])
                island, = row["islands"]
                self.assertEqual(island["direction"], "上行" if sign > 0 else "下行")
                self.assertEqual(island["trajectory"], [[0, 0], [.1, 400*sign], [.12, 375*sign]])
        short = audio.gesture(self.signal([0, -30, -60, -90]), self.note(0, .04), None, None)
        self.assertEqual(short["islands"][0]["direction"], "下行")
        self.assertIsNone(short["centerCents"])
        single = audio.gesture(self.signal([0, None, None]), self.note(0, .03), None, None)
        self.assertIsNone(single["islands"][0]["direction"])

    def test_no_inference_from_the_other_side_of_a_gap(self):
        n = self.note(0, 1)
        broken = audio.gesture(self.signal([0]*4+[None]*92+[300]*4), n, None, None)
        self.assertEqual(broken["f0Coverage"]["voiced"], 8)
        self.assertIsNone(broken["centerCents"])
        self.assertEqual([i["frames"] for i in broken["islands"]], [4, 4])
        v = self.signal([0]*20+[None]*55+[300]*25)
        for dropped in (False, True):
            if dropped:
                keep = np.isfinite(v.midi)
                v.times, v.midi = v.times[keep], v.midi[keep]
            row = audio.gesture(v, n, None, None)
            self.assertEqual(row["f0Coverage"]["frames"], 100)
            self.assertEqual(row["used"], 25)
            self.assertEqual(row["centerCents"], 300)
            self.assertIsNone(row["settleMs"])
            self.assertIsNone(row["startCents"])
            self.assertEqual(row["endCents"], 0)
            self.assertEqual(row["bends"], [])

    def test_truncated_window_preserves_edge_losses(self):
        v = self.signal([0]*100)
        v.times, v.midi = v.times[15:90], v.midi[15:90]
        row = audio.gesture(v, self.note(0, 1), None, None)
        self.assertEqual(row["f0Coverage"], {"frames": 100, "voiced": 75, "headMissing": 15, "tailMissing": 10})
        self.assertIsNone(row["startCents"])
        self.assertIsNone(row["endCents"])

    def test_glides_need_sampled_motion_and_continuity(self):
        for off in (0, .1, 12, 112):
            for sign in (-1, 1):
                a, b = self.note(off, off+.5), self.note(off+.5, off+1, 60+sign*5)
                for mode in ("continuous", "step", "one missing", "two missing", "no stamps"):
                    with self.subTest(origin=off, sign=sign, mode=mode):
                        values = sign*np.interp(np.arange(100), [45, 55], [0, 500])
                        if mode == "step":
                            values = sign*np.repeat([0, 500], 50)
                        v = self.signal(values, off)
                        if mode == "one missing":
                            v.midi[49] = np.nan
                        if mode == "two missing":
                            v.midi[48:50] = np.nan
                        if mode == "no stamps":
                            v.times, v.midi = np.delete(v.times, 49), np.delete(v.midi, 49)
                        move = audio.gesture(v, b, a, None)["transition"]
                        if mode == "continuous":
                            self.assertEqual(move["glideMs"], 80)
                            self.assertEqual(move["midpointMs"], 0)
                        else:
                            self.assertIsNone(move)

    def test_real_breaks_and_explicit_closures_override_a_continuous_estimate(self):
        v = self.signal(np.interp(np.arange(100), [45, 55], [0, 500]))
        after = self.note(.5, 1, 65)
        self.assertIsNone(audio.gesture(v, after, self.note(0, .499), None)["transition"])
        for symbol in ("cl", "k", "s"):
            closure = audio.Note("a", ((symbol, .49, .5), ("a", .5, 1)), .49, .5, 1, 65, .5)
            self.assertIsNone(audio.gesture(v, closure, self.note(0, .49), None)["transition"])
        coda = audio.Note("a", (("a", .5, .9), ("s", .9, 1)), .5, .5, 1, 65, .5)
        self.assertIsNotNone(audio.gesture(v, coda, self.note(0, .5), None)["transition"])

    def test_periodic_residue_inside_an_unvoiced_onset_cannot_supply_the_glide(self):
        # All intermediate frames are inside the consonant, both vowels are steady.
        v = self.signal(np.interp(np.arange(120), [50, 61], [0, 300]))
        before = self.note(0, .45)
        stops = ("q", "x", "c", "th", "hh", "xsampa:k", "xsampa:S", "xsampa:T", "xsampa:tS",
                 "xsampa:k_h", "xsampa:t_h", "xsampa:p_h", "xsampa:s\\", "xsampa:ts\\", "xsampa:ts\\_h",
                 "xsampa:ts_h", "xsampa:tS_h", "xsampa:ts`_h", "xsampa:t`s`_h", "xsampa:s`", "xsampa:C", "xsampa:?")
        voiced_or_ambiguous = ("m", "dh", "j", "z", "g", "xsampa:m", "xsampa:D", "xsampa:H", "xsampa:h\\",
                               "xsampa:dZ", "xsampa:dZ_h", "custom:k", "custom:ts_h")
        for symbol in stops + voiced_or_ambiguous:
            with self.subTest(symbol=symbol):
                note = audio.Note("i", ((symbol, .45, .65), ("i", .65, 1.2)), .45, .65, 1.2, 63, .65)
                row = audio.gesture(v, note, before, None)
                self.assertEqual(row["phones"], [symbol, "i"])
                self.assertEqual(row["centerCents"], 0)
                if symbol in stops:
                    self.assertIsNone(row["transition"])
                else:
                    self.assertEqual(row["transition"]["glideMs"], 88)

    def test_check_the_previous_coda_but_not_its_attack_or_zero_duration_slots(self):
        v = self.signal(np.interp(np.arange(120), [50, 61], [0, 300]))
        note = self.note(.65, 1.2, 63)
        for end in (.45, .61):
            phones = (("k", 0., .1), ("a", .1, .45), ("xsampa:k", .45, end), ("m", end, .65))
            before = audio.Note("a", phones, 0., .1, .65, 60, .1)
            transition = audio.gesture(v, note, before, None)["transition"]
            if end == .45:
                self.assertEqual(transition["glideMs"], 88)
            else:
                self.assertIsNone(transition)

    def test_the_next_vowel_cannot_supply_a_target_across_a_closure(self):
        before = self.note(0, .45)
        for prefix in ("", "xsampa:"):
            for has_tail in (False, True):
                phones = ((prefix+"a", .45, .50), (prefix+"k", .50, .61 if has_tail else 1.2))
                if has_tail:
                    phones += ((prefix+"i", .61, 1.2),)
                n = audio.Note("a", phones, .45, .45, 1.2, 63, .45)
                # Either the change is entirely in /k/, or it has reached the
                # new pitch before /k/ but has not established a plateau yet.
                for frames in ([51, 60], [42, 47]):
                    with self.subTest(prefix=prefix, tail=has_tail, frames=frames):
                        v = self.signal(np.interp(np.arange(120), frames, [0, 300]))
                        row = audio.gesture(v, n, before, None)
                        self.assertIsNone(row["transition"])
                        self.assertIsNone(row["settleMs"])
                        self.assertIsNone(row["startCents"])
                        self.assertEqual(row["f0Coverage"]["voiced"], 64 if has_tail else 5)

    def test_closures_between_samples_still_split_islands_and_are_not_refilled(self):
        n = self.note(0, .45)
        for start, end in ((.491, .492), (.50, .61)):
            v = self.signal(np.interp(np.arange(120), [42, 47], [0, 300]))
            v.midi[(v.times >= start) & (v.times < end)] = np.nan
            phones = (("a", .45, start), ("cl", start, end), ("i", end, 1.2))
            after = audio.Note("a", phones, .45, .45, 1.2, 63, .45)
            with patch.object(audio, "crepe_pitch") as decoder:
                row = audio.analyze(v, 0, 1.2, [[n, after]])["phrases"][0]["notes"][1]
                decoder.assert_not_called()
            self.assertEqual(len(row["islands"]), 2)
            self.assertIsNone(row["transition"])

    def test_complete_glide_before_a_closure_uses_only_the_first_vowel(self):
        v = self.signal(np.interp(np.arange(120), [39, 47], [0, 300]))
        phones = (("a", .45, .60), ("k", .60, .68), ("i", .68, 1.2))
        n = audio.Note("a", phones, .45, .45, 1.2, 63, .45)
        for later in (63., 67., np.nan):
            with self.subTest(later=later):
                v.midi[60:] = later
                move = audio.gesture(v, n, self.note(0, .45), None)["transition"]
                self.assertEqual((move["glideMs"], move["midpointMs"]), (64, -20))
                self.assertEqual((move["fromCents"], move["overshootCents"]), (-300, 0))

    def test_departure_uses_only_the_vowel_after_the_previous_closure(self):
        v = self.signal(np.interp(np.arange(120), [72, 80], [0, 300]))
        v.midi[:56] = 66.
        for end in (.56, .71):
            phones = (("a", 0, .48), ("k", .48, end), ("i", end, .75))
            before = audio.Note("a", phones, 0., 0., .75, 60, 0.)
            move = audio.gesture(v, self.note(.75, 1.2, 63), before, None)["transition"]
            if end == .56:
                self.assertEqual((move["glideMs"], move["fromCents"]), (64, -300))
            else:
                self.assertIsNone(move)

    @staticmethod
    def smoothed(cents):
        frequency = 2**(np.asarray(cents)/1200)
        return np.round(1200*np.log2(np.convolve(np.pad(frequency,1,mode="edge"), np.ones(3)/3, "valid")),1)

    def test_smoothing_the_frequency_of_one_step_is_not_a_measured_portamento(self):
        for direction in (1,-1):
            y = self.smoothed(np.repeat([0,500*direction],50))
            s = f0.dry([[i/100, 60+float(x)/100,.9] for i,x in enumerate(y)], 0, .01, .35)
            after = 60+5*direction
            self.assertIsNone(f0.link(s,part(0,.5,60),part(.5,1,after)))
            self.assertIsNone(audio.gesture(self.signal(y),self.note(.5,1,after),self.note(0,.5),None)["transition"])
            # Known unsmoothed SV grid: interior samples are not decoder artefacts.
            s.hop = None
            self.assertIsNotNone(f0.link(s,part(0,.5,60),part(.5,1,after)))

    def test_pitch_bin_staircase_and_a_real_landing(self):
        for direction in (1, -1):
            bins = direction*20*np.round(np.arange(100)/20)
            y = self.smoothed(bins)
            shape = audio.main_motion(self.signal(y),self.note(0,1),1)[2]
            self.assertIsNone(shape["platform"])
            y = self.smoothed(np.r_[bins, np.repeat(bins[-1],55)])
            landed = audio.main_motion(self.signal(y),self.note(0,1.55),1.55)[2]
            self.assertAlmostEqual(landed["platform"]["centerCents"], 100*direction, delta=.1)
            self.assertGreaterEqual(landed["platform"]["window"][0],.89)

    def test_a_true_short_step_with_interior_samples_is_measurable(self):
        v = self.signal(np.interp(np.arange(18), [6, 11], [0, 300]))
        after = self.note(.09, .18, 63)
        move = audio.gesture(v, after, self.note(0, .09), None)["transition"]
        self.assertEqual(move["glideMs"], 40)
        self.assertEqual(move["midpointMs"], -5)

    def test_alternate_decoder_reports_the_bend_without_rewriting_the_base_observation(self):
        v = self.signal([0]*47+[None]*7+[0]*46)
        recovered = [[i/100, 63, .91] for i in range(47, 54)]
        with patch.object(audio, "crepe_pitch", return_value=recovered):
            row, = audio.analyze(v, 0, 1, [[self.note(0, 1)]])["phrases"][0]["notes"]
        self.assertTrue(np.all(np.isnan(v.midi[47:54])))
        self.assertEqual(row["f0Coverage"]["voiced"], 100)
        self.assertEqual(row["refilledFrames"], 7)
        self.assertEqual([i["frames"] for i in row["islands"]], [47, 46])
        self.assertIsNone(row["endCents"])
        bend, = row["bends"]
        self.assertEqual((bend["cents"], bend["source"]), (300, "leaps"))

    def test_short_low_lead_in_to_sustained_vibrato_is_local_only(self):
        vibrato = 23*np.sin(math.tau*5*np.arange(101)/100)
        for level in (0, -100):
            values = np.r_[np.full(14, level), np.linspace(level, 0, 7), vibrato]
            row = audio.gesture(self.signal(values), self.note(0, len(values)/100), None, None)
            island, = row["islands"]
            self.assertIsNotNone(island["vibrato"])
            if level:
                self.assertAlmostEqual(island["edgePlateau"]["centerCents"], level)
                self.assertEqual(row["issue"], f0.EDGE_PLATEAU)
                self.assertIsNone(row["centerCents"])
                self.assertIsNone(row["startCents"])
                self.assertIsNone(row["endCents"])
            else:
                self.assertNotIn("edgePlateau", island)
                self.assertAlmostEqual(row["centerCents"], 0)

    def test_preexisting_vibrato_is_never_a_sequence_of_bends(self):
        values = 80*np.sin(math.tau*6*np.arange(101)/100)
        row = audio.gesture(self.signal(values), self.note(0, 1.01), None, None)
        self.assertEqual(row["bends"], [])
        self.assertAlmostEqual(row["islands"][0]["vibrato"]["hz"], 6, delta=.1)

    def test_short_oscillation_without_a_stable_return_is_not_six_bends(self):
        # Too brief to certify vibrato, but the crossings are not settled returns.
        values = np.r_[np.zeros(80), 80*np.sin(math.tau*6*np.arange(51)/100), np.zeros(89)]
        row = audio.gesture(self.signal(values), self.note(0, 2.2), None, None)
        self.assertIsNone(row["islands"][0]["vibrato"])
        self.assertEqual(row["bends"], [])
        self.assertEqual((row["settleMs"], row["leaveMs"]), (0, 0))
        values = np.interp(np.arange(200), [43, 50, 57, 80, 85, 90], [0, 140, 0, 0, -120, 0])
        row = audio.gesture(self.signal(values), self.note(0, 2), None, None)
        self.assertEqual([b["cents"] for b in row["bends"]], [140, -120])

    def test_a_turn_occupying_half_the_note_cannot_raise_its_own_threshold(self):
        y = np.r_[np.zeros(10), np.arange(15,121,15), np.arange(105,-1,-15), np.zeros(10)]
        row = audio.gesture(self.signal(y), self.note(0, .36), None, None)
        self.assertEqual([b["cents"] for b in row["bends"]], [120])

    def test_a_release_after_vibrato_is_measured_separately(self):
        values = np.r_[np.zeros(30), 35*np.sin(math.tau*5*np.arange(81)/100), -np.arange(1, 12)*10]
        row = audio.gesture(self.signal(values), self.note(0, 1.22), None, None)
        self.assertAlmostEqual(row["islands"][0]["vibrato"]["hz"], 5, delta=.1)
        self.assertEqual(row["endCents"], -100)
        self.assertIsNone(row["leaveMs"])
        self.assertEqual(row["bends"], [])


if __name__ == "__main__":
    unittest.main()
