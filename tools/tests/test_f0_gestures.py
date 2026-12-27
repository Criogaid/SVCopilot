"""Independent signal fixtures. All values are synthetic MIDI, never an audio audition."""

import math
import unittest
from pathlib import Path

from tools import f0_gestures as f0, score
from tools.phrase_review import read
from tools.vocal_events import Part


def part(a, b, midi, lyric="a"):
    return Part({}, 1, {"pitch": midi, "type": "sing"},
                score.Note("Lead", round(1000*a), round(1000*b), (a, b), lyric, midi),
                [("a", a, b)], line=0, event=0)


def series(values, step=.01):
    return f0.dry([[round(i*step, 6), x, .9] for i, x in enumerate(values)], 0, step, .35)


def fixture(name):
    doc = read(Path(__file__).parent / "fixtures" / "pitch" / (name + ".json"))
    return f0.calculated(doc, doc["groups"][0])


class GestureTests(unittest.TestCase):
    def test_legacy_transition_and_downward(self):
        s = fixture("transition")
        for sign in (1, -1):
            old, new = part(0, .12, 60), part(.12, .34, 60+2*sign, "-")
            if sign < 0:
                s.midi = [120-x for x in s.midi]
            fit = f0.link(s, old, new)
            self.assertEqual(fit["owner"], "同元音换音")
            self.assertEqual(fit["direction"], "上行" if sign == 1 else "下行")
            for field, answer in (("rise_ms", 64), ("overshoot_cents", 30), ("return_after_90_ms", 68)):
                self.assertAlmostEqual(fit[field], answer)
            self.assertIsNone(f0.observe(s, new, incoming=fit)["entry"])
            self.assertIsNone(f0.observe(s, old, outgoing=fit, joined=True)["release"])

    def test_boundary_changes_attribution_only(self):
        s = fixture("transition")
        for boundary, owner in ((.12, "旧元音准备"), (.06, "新音しゃくり"), (.08, "边界未定")):
            fit = f0.link(s, part(0, boundary, 60), part(boundary, .34, 62))
            self.assertEqual(fit["owner"], owner)

    def test_gap_closure_and_missing_frame(self):
        old, new = part(0, .12, 60), part(.12, .34, 62)
        s = fixture("transition")
        old.vowels = [("a", 0, .119)]  # even a sub-frame closure must split it
        self.assertIsNone(f0.link(s, old, new))
        old.vowels = [("a", 0, .12)]
        s.midi[4] = None
        self.assertIsNone(f0.link(s, old, new))
        self.assertIsNone(f0.link(series([60+i*.1 for i in range(34)]), old, new))
        z = f0.dry([[0, 60, .8], [.01, 60, .35], [.02, 61, .9], [.04, 61, .9]], 0, .01, .35)
        self.assertEqual(f0.islands(z, range(4)), [[0], [2], [3]])

    def test_return_across_start_in_either_direction(self):
        for sign in (1, -1):
            old, new = part(0, .25, 60), part(.25, 1, 60+sign*5)
            values = [60+sign*min(5, max(0, (i-27)/2)) for i in range(100)]
            self.assertIsNotNone(f0.link(series(values), old, new))
            for retreat in (-.25, .125):
                with self.subTest(sign=sign, retreat=retreat):
                    values[13:28] = [60+sign*3]+[60+sign*retreat]*14
                    self.assertIsNone(f0.link(series(values), old, new))

    def test_settling_on_the_first_new_frame_is_not_before_contact(self):
        old, new = part(0, .25, 60), part(.25, 1, 65)
        s = series([60+min(5, max(0, (i-15)/2)) for i in range(100)])
        fit = f0.link(s, old, new)
        self.assertAlmostEqual(fit["settled_s"], .25)
        self.assertEqual(f0.approach(s, old, new, fit)["dry"], "边界未定")

    def test_nearby_plateaus_describe_a_slow_move_without_assigning_or_trimming_it(self):
        for origin in (0, 112.003):
            for sign in (1, -1):
                # Either the old or the new 60 ms support extends beyond the normal search.
                for first in (24.5, 46.5):
                    with self.subTest(origin=origin, sign=sign, first=first):
                        old = part(origin, origin+.495, 60)
                        new = part(origin+.495, origin+1.25, 60+3*sign)
                        rows = [[i/100, 60+3*sign*max(0, min(1, (i-first)/28)), .9] for i in range(125)]
                        s = f0.dry(rows, origin, .01, .35)
                        result = f0.measure({}, [old, new], s)
                        self.assertEqual(result["transitions"], dict(sv=[], dry=[]))
                        before, after = result["notes"]
                        self.assertEqual(before["dry"], f0.observe(s, old, joined=True))
                        self.assertEqual(after["dry"], f0.observe(s, new))
                        self.assertEqual(after["approach"], f0.approach(s, old, new, None))
                        self.assertEqual(after["approach"]["dry"], "未确认滑动")
                        evidence = after["nearbyPlateaus"]
                        self.assertNotIn("owner", evidence)
                        self.assertAlmostEqual(evidence["rise_ms"], 224)
                        self.assertAlmostEqual(evidence["t10_s"], origin+(first+2.8)/100)
                        self.assertAlmostEqual(evidence["t90_s"], origin+(first+25.2)/100)
                        self.assertEqual(evidence["direction"], "上行" if sign > 0 else "下行")
                        left, right = evidence["windows"]
                        self.assertAlmostEqual(left[1]-left[0], .06)
                        self.assertAlmostEqual(right[1]-right[0], .06)
                        self.assertTrue(left[0] < origin+.215 or right[1] >= origin+.775)

    def test_nearby_plateaus_cannot_replace_a_bridge_or_borrow_support(self):
        for case in ("confirmed", "third vowel", "closure", "low", "dropped", "outer gap",
                     "flick", "retreat", "step", "smoothed step", "late", "wrong pitch"):
            with self.subTest(case=case):
                old, new = part(0, .495, 60), part(.495, 1.25, 63)
                start, width = {"confirmed": (44, 10), "late": (79, 8)}.get(case, (46.5, 28))
                values = [60+3*max(0, min(1, (i-start)/width)) for i in range(125)]
                if case == "third vowel":
                    new.vowels = [("a", .495, .77), ("i", .77, 1.25)]
                if case == "closure":
                    old.vowels = [("a", 0, .494)]
                if case in ("low", "outer gap"):
                    values[49 if case == "low" else 78] = None
                if case == "flick":
                    values[30] = 62  # Before the nearest left plateau, still inside the original window.
                if case == "retreat":
                    values[55] = 60
                if case in ("step", "smoothed step"):
                    values = [60]*50+[63]*75
                    if case == "smoothed step":
                        values[49:51] = [60+12*math.log2(1+j*(2**.25-1)/3) for j in (1, 2)]
                    values[53:80] = [63+(-1)**i*.15 for i in range(27)]
                if case == "wrong pitch":
                    new.raw["pitch"] = 65
                s = f0.dry([[i/100, x, .9] for i, x in enumerate(values) if case != "dropped" or i != 78],
                           0, .01, .35)
                report = f0.measure({}, [old, new], s)
                self.assertNotIn("nearbyPlateaus", report["notes"][1])
                self.assertEqual(bool(report["transitions"]["dry"]), case == "confirmed")

    def test_first_near_score_is_not_longest_or_first_touch(self):
        note = part(0, .8, 65)
        # A low plateau, two frames on the note, then a short and a long stable window.
        values = [63]*10 + [65]*2 + [64]*8 + [65]*8 + [64]*5 + [65]*47
        observed = f0.observe(series(values), note)
        self.assertEqual(observed["firstNearScore"], [.20, .26])
        self.assertEqual(observed["centerCents"], 0)
        self.assertAlmostEqual(observed["settleMs"], 330)
        self.assertEqual(observed["islands"][0]["platform"]["window"], [.33, .79])
        values[20:28] = [65.4]*8
        self.assertEqual(f0.observe(series(values), note)["firstNearScore"], [.33, .39])

    def test_near_score_needs_a_continuous_independent_vowel(self):
        note = part(0, .8, 65)
        s = series([64]*20 + [65]*60)
        self.assertEqual(f0.observe(s, note)["firstNearScore"], [.2, .26])
        bridge = dict(settled_s=.20)
        self.assertIsNone(f0.observe(s, note, incoming=bridge)["firstNearScore"])
        s.midi[24] = None
        self.assertIsNone(f0.observe(s, note)["firstNearScore"])
        self.assertIsNone(f0.observe(series([65]*70), note)["firstNearScore"])
        note.vowels = [("u", 0, .45), ("a", .55, .8)]
        self.assertIsNone(f0.observe(series([65]*80), note)["firstNearScore"])

    def test_moving_vowel_thirds_use_project_seconds_and_score_not_a_platform(self):
        p = part(0, .18, 65)
        p.raw["detune"] = 25
        # The SV clock changes at 60 ms. A frame split would give 4/4/4.
        values = [64.25]*6 + [65.75]*3 + [65.25]*3
        clock = dict(step=20, quarter=1000, tempo=[dict(position=0, bpm=120), dict(position=120, bpm=60)])
        s = f0.calculated(clock, dict(frame=0, step=20, count=12, f0=values))
        obs = f0.observe(s, p)
        bins = obs["vowelThirds"]
        self.assertEqual([b["frames"] for b in bins], [6, 3, 3])
        self.assertEqual([b["medianCents"] for b in bins], [-100, 50, 0])
        self.assertAlmostEqual(bins[1]["window"][0], .06)
        self.assertAlmostEqual(bins[1]["window"][1], .12)
        for key in ("centerCents", "startCents", "firstNearScore", "settleMs"):
            self.assertIsNone(obs[key])
        self.assertIsNone(f0.observe(s, p, outgoing=dict(t10_s=.16))["vowelThirds"])
        self.assertIsNone(f0.observe(s, p, incoming=dict(settled_s=.02))["vowelThirds"])
        truncated = f0.calculated(clock, dict(frame=0, step=20, count=11, f0=values[:-1]))
        self.assertIsNone(f0.observe(truncated, p)["vowelThirds"])

    def test_moving_vowel_thirds_require_three_frames_per_third_and_no_gaps(self):
        p = part(0, .12, 64)
        rows = [[i/100, 64 + .1*i, .9] for i in range(12)]
        for data in (rows[1:], rows[:-1], rows[:6]+rows[7:], rows[:6]+[[.06, 64, .35]]+rows[7:]):
            self.assertIsNone(f0.observe(f0.dry(data, 0, .01, .35), p)["vowelThirds"])
        self.assertIsNone(f0.observe(series([64]*8), part(0, .08, 64))["vowelThirds"])
        p.vowels = [("a", 0, .04), ("i", .04, .12)]
        self.assertIsNone(f0.observe(series([64]*12), p)["vowelThirds"])

    def test_first_near_score_is_independent_of_a_later_drift(self):
        values = [64]*10 + [65]*8 + [64]*4 + [65+.009*i for i in range(68)]
        observed = f0.observe(series(values), part(0, .9, 65))
        self.assertEqual(observed["firstNearScore"], [.10, .16])
        self.assertIsNone(observed["settleMs"])
        self.assertIsNone(observed["centerCents"])
        # Decimal MIDI values at the nominal 14-cent limit have a floating remainder.
        for value, valid in ((65.14, True), (65.1401, False)):
            s = series([65, value, 65, 65, 65, 65, 65])
            self.assertEqual(f0.observe(s, part(0, .07, 65))["firstNearScore"] is not None, valid)

    def test_one_vowel_two_steps(self):
        shared = {}
        a, b, c = part(0, .24, 60), part(.24, .62, 62, "-"), part(.62, .86, 64, "+")
        a.group = b.group = c.group = shared
        s = series([60]*19 + [60+i*.2 for i in range(10)] + [62]*28
                   + [62+i*.2 for i in range(10)] + [64]*19)
        report = f0.measure({}, [a, b, c], s)
        self.assertEqual([(x["left"], x["right"]) for x in report["transitions"]["dry"]], [(0, 240), (240, 620)])
        self.assertTrue(all(not r["dry"]["entry"] for r in report["notes"][1:]))
        self.assertTrue(all(not r["dry"]["release"] for r in report["notes"][:-1]))

    def test_single_glide_in_two_overlapping_pair_windows(self):
        # Both boundaries have the same written interval. There is no second glide.
        for sign in (1, -1):
            notes = [part(0, .2, 60), part(.2, .45, 60+sign*2), part(.45, .80, 60+sign*4)]
            values = [60+sign*max(0, min(2, (i-28)*.25)) for i in range(80)]
            doc = dict(step=10, quarter=1000, tempo=[dict(position=0, bpm=60)])
            g = dict(frame=0, step=10, count=len(values), f0=values)
            for p in notes:
                p.group = g
            result = f0.measure(doc, notes, series(values))
            for name in ("sv", "dry"):
                changes = result["transitions"][name]
                self.assertEqual([(c["left"], c["right"]) for c in changes], [(0, 200)])
                self.assertAlmostEqual(changes[0]["t10_s"], .288)
                self.assertAlmostEqual(changes[0]["t90_s"], .352)
                self.assertEqual(result["notes"][1][name]["centerCents"], 0)

    def test_selection_edges_do_not_reassign_transition(self):
        notes = [part(0, .24, 60), part(.24, .62, 62), part(.62, .86, 64)]
        s = series([60]*19 + [60+i*.2 for i in range(10)] + [62]*28
                   + [62+i*.2 for i in range(10)] + [64]*19)
        full = f0.measure({}, notes, s)
        notes[0].event = notes[2].event = None
        selected = f0.measure({}, notes, s)
        self.assertEqual(selected["notes"], full["notes"][1:2])
        self.assertEqual(selected["transitions"], full["transitions"])
        self.assertEqual([v["owner"] for v in selected["transitions"]["dry"]], ["旧元音准备"]*2)

    def test_match_nearest_even_when_earlier_frames_are_in_tolerance(self):
        for sv_hop, dry_hop in ((.002, .01), (.01, .002)):
            def ramp(hop):
                return series([60+50*i*hop for i in range(round(.02/hop)+1)], hop)
            c = f0.compare(ramp(sv_hop), ramp(dry_hop), [("a", 0, .021)])
            self.assertEqual(c["pairs"], 3)
            self.assertAlmostEqual(c["dryMinusSvCents"], 0)
        shifted = f0.dry([[0, 60, .9], [.01, 61, .9]], .005, .01, .35)
        target = f0.dry([[0, 60, .9], [.01, 61, .9]], .010, .01, .35)
        ties = f0.compare(shifted, target, [("a", 0, .025)])
        self.assertEqual((ties["pairs"], ties["dryMinusSvCents"]), (2, 0))

    def test_truncated_sv_grid_across_tempo_change(self):
        doc = dict(step=20, quarter=1000, tempo=[dict(position=0, bpm=120), dict(position=1000, bpm=60)])
        s = f0.calculated(doc, dict(frame=45, step=20, count=10, f0=[60]*10))
        x = f0.observe(s, part(.4, .7, 60))
        self.assertEqual((x["valid"], x["received"], x["total"]), (10, 10, 20))
        self.assertIn("SV未覆盖完整元音", x["issues"])

    def test_expected_grid_includes_dropped_and_truncated_frames(self):
        p = part(0, 1, 60)
        for omitted in (range(80), range(20, 60), range(10, 100), [0], [99], range(100)):
            s = f0.dry([[i/100, 60, .91] for i in range(100) if i not in omitted], 0, .01, .35)
            x = f0.observe(s, p)
            self.assertEqual((x["total"], x["received"], x["valid"]), (100, 100-len(omitted), 100-len(omitted)))
            self.assertEqual(sum(x["excluded"].values()), len(omitted))
            if 0 in omitted:
                self.assertIsNone(x["entry"])
            if 99 in omitted:
                self.assertIsNone(x["release"])
        # A shifted grid covers a non-grid-aligned vowel without a phantom edge frame.
        s = f0.dry([[i/100, 60, .91] for i in range(100)], .003, .01, .35)
        x = f0.observe(s, part(.002, .994, 60))
        self.assertEqual((x["total"], x["valid"]), (100, 100))
        with self.assertRaisesRegex(ValueError, "步长"):
            f0.dry([[0, 60, .9], [.006, 60, .9]], 0, .01, .35)

    def test_project_clock_detune_gaps_and_two_hop_sizes(self):
        doc = dict(step=20, quarter=1000, tempo=[dict(position=0, bpm=120), dict(position=1000, bpm=60)])
        sv = f0.calculated(doc, dict(frame=48, step=20, count=6, f0=[64.15, 0, 64.15, 64.15, 64.15, 64.15]))
        self.assertAlmostEqual(sv.times[4], .54)
        dry = f0.dry([[i*.01, 64.25 if i != 4 else None, .8] for i in range(10)], .48, .01, .35)
        counts = f0.compare(sv, dry, [("a", .48, .56)])
        self.assertEqual((counts["pairs"], counts["dryOnly"], counts["svOnly"]), (3, 4, 1))
        self.assertAlmostEqual(counts["dryMinusSvCents"], 10)
        p = part(.48, .56, 64)
        p.raw["detune"] = 15
        self.assertEqual(f0.observe(sv, p)["total"], 5)
        self.assertEqual(f0.observe(sv, p)["valid"], 4)
        self.assertIsNone(f0.observe(sv, p)["centerCents"])
        with self.assertRaises(ValueError):
            f0.calculated(doc, dict(frame=0, step=20, count=2, f0=[60, 60], seconds=[.1, .12]))

    def test_stable_center_not_score_and_terminal_fall(self):
        s = series([59.2+i*.1 for i in range(10)] + [60.2]*30 + [60.2-i*.1 for i in range(10)])
        p = part(0, .5, 60)
        reading = f0.observe(s, p)
        self.assertAlmostEqual(reading["centerCents"], 20)
        self.assertAlmostEqual(reading["startCents"], -100)
        self.assertAlmostEqual(reading["endCents"], -90)
        self.assertEqual(reading["release"], "フォール候选")
        self.assertIsNone(f0.observe(s, p, joined=True)["release"])
        self.assertEqual(reading["entry"], "しゃくり候选")

    def test_vowel_fixture_and_delayed_vibrato(self):
        s = fixture("vowel")
        fit = f0.contour(s.times, [(v-64)*100 for v in s.midi])["vibrato"]
        self.assertAlmostEqual(fit["hz"], 5, delta=.1)
        self.assertAlmostEqual(fit["peak_to_peak_cents"], 40, delta=.1)
        self.assertAlmostEqual(fit["drift_cents_s"], 10, delta=.1)
        t = [i/100 for i in range(161)]
        y = [0 if x < .6 else 27*math.sin(2*math.pi*5.5*(x-.6)) for x in t]
        fit = f0.contour(t, y)
        self.assertAlmostEqual(fit["platform"]["window"][1], .6, delta=.02)
        v = fit["vibrato"]
        self.assertAlmostEqual(v["window"][0], .6, delta=.02)
        self.assertAlmostEqual(v["hz"], 5.5, delta=.1)
        self.assertAlmostEqual(v["peak_to_peak_cents"], 54, delta=1)
        self.assertGreater(len(v["envelope"]), 6)

    def test_negative_controls(self):
        t = [i/100 for i in range(101)]
        sag = [-92*math.exp(-((x-.4)/.06)**2) for x in t]
        amplitude = [1+.4*math.sin(2*math.pi*5*x) for x in t]
        for y in ([0]*len(t), [0 for _ in amplitude], sag, [x*60 for x in t],
                  [18*math.sin(2*math.pi*5*x) if x < .35 else 0 for x in t]):
            self.assertIsNone(f0.contour(t, y)["vibrato"])
        self.assertEqual(f0.contour(t, sag)["turn"]["direction"], "下行")
        masked = series([60+.3*math.sin(2*math.pi*5*x) if x != .5 else None for x in t])
        data = f0.observe(masked, part(0, 1.01, 60))
        self.assertEqual(len(data["islands"]), 2)
        self.assertIsNone(data["vibrato"])
        short = f0.observe(series([60, 60.4, 60.8]), part(0, .03, 60))
        self.assertEqual(short["islands"][0]["direction"], "上行")
        self.assertIsNone(short["settleMs"])
        self.assertIsNone(short["centerCents"])


if __name__ == "__main__":
    unittest.main()
