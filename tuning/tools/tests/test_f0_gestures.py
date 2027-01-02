"""Independent signal fixtures. All values are synthetic MIDI, never an audio audition."""

import math
import unittest
from pathlib import Path

from tools import f0_gestures as f0, score
from tools.phrase_review import read
from tools.vocal_events import Part, active_phones, locate


def part(a, b, midi, lyric="a"):
    return Part({}, 1, {"pitch": midi, "type": "sing"},
                score.Note("Lead", round(1000*a), round(1000*b), (a, b), lyric, midi),
                [("a", a, b)], line=0, event=0)


def series(values, step=.01):
    return f0.dry([[round(i*step, 6), x, .9] for i, x in enumerate(values)], 0, step, .35)


def fixture(name):
    doc = read(Path(__file__).parent / "fixtures" / "pitch" / (name + ".json"))
    return f0.calculated(doc, doc["groups"][0])


def cropped_contact(cut):
    from tools.tests.test_vocal_design import capture, table

    doc = capture([(0, 1100 if cut == "left tail" else 1000, 60, "a")])
    left = doc["groups"][0]
    right = capture([(900 if cut == "right head" else 1000, 2000, 65, "i")])["groups"][0]
    left.update(first=200 if cut == "left head" else 0, last=1000)
    right.update(first=1000, last=1800 if cut == "right tail" else 2000, id="B", name="next")
    doc["groups"].append(right)
    timed = {**table(left), **table(right)}
    # Even when the supplied phones already end exactly at the visible
    # boundary, the original score may extend beyond it.
    timed["verse"][0]["phonemes"][0]["end"] = .5
    timed["next"][0]["phonemes"][0]["start"] = .5
    return doc, timed


def sustained_vowel():
    from tools.tests.test_vocal_design import capture, table

    doc = capture([(200, 500, 60, "a"), (500, 800, 63, "-"), (800, 1100, 63, "+")])
    timed = table(doc["groups"][0])
    first, middle, last = timed["verse"]
    first["phonemes"][0].update(start=.098, end=.554)
    middle["phonemes"], last["phonemes"] = [], []
    return doc, timed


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

    def test_a_uniform_slide_never_has_two_landing_points_by_changing_the_boundary(self):
        for sign in (1, -1):
            for boundary in (.48, .50, .52):
                with self.subTest(sign=sign, boundary=boundary):
                    old, new = part(0, boundary, 60), part(boundary, 1, 60+sign)
                    s = series([60+sign*(i*.02-.5) for i in range(100)])
                    result = f0.measure({}, [old, new], s)
                    self.assertFalse(result["transitions"]["dry"])
                    for row in result["notes"]:
                        self.assertIsNone(row["dry"]["centerCents"])
                        self.assertIsNotNone(row["dry"]["vowelThirds"])
                        self.assertNotIn("nearbyPlateaus", row)
                    # Keep a real glide across the same pitches with two steady ends.
                    landed = series([60+sign*max(0, min(1, (i-38)/24)) for i in range(100)])
                    self.assertAlmostEqual(f0.link(landed, old, new)["rise_ms"], 192)

    def test_contact_fit_cannot_use_a_vibrato_phase_as_the_landing(self):
        # The end of the ordinary 560 ms bridge lies inside the vibrato.
        for start in (60, 72):
            for reverse in (False, True):
                with self.subTest(start=start, reverse=reverse):
                    values = [60+3*max(0, min(1, (i-40)/20)) for i in range(202)]
                    for i in range(start, len(values)):
                        values[i] += .065*math.sin(math.tau*5*(i-start)/100)
                    old, new = part(0, .495, 60), part(.495, 2.02, 63)
                    if reverse:
                        values.reverse()
                        old, new = part(0, 1.515, 63), part(1.515, 2.02, 60)
                    s = series(values)
                    result = f0.measure({}, [old, new], s)
                    before, after = result["notes"]
                    side = (before if reverse else after)["dry"]
                    self.assertAlmostEqual(side["vibrato"]["hz"], 5)
                    if start == 60:
                        self.assertFalse(result["transitions"]["dry"])
                        self.assertNotIn("nearbyPlateaus", after)
                        self.assertIsNone(side["centerCents"])
                    else:
                        change, = result["transitions"]["dry"]
                        self.assertAlmostEqual(change["rise_ms"], 160)
                        self.assertAlmostEqual(change["start_midi"], old.midi)
                        self.assertAlmostEqual(change["end_midi"], new.midi)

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

    def test_nearby_plateaus_use_only_steady_support_outside_vibrato(self):
        for start in (75, 95):
            for reverse in (False, True):
                with self.subTest(vibrato_start=start, reverse=reverse):
                    values = [60+3*max(0, min(1, (i-46.5)/28)) for i in range(202)]
                    for i in range(start, len(values)):
                        values[i] += .065*math.sin(math.tau*5*(i-75)/100)
                    if reverse:
                        values.reverse()
                        old, new = part(0, 1.515, 63), part(1.515, 2.02, 60)
                    else:
                        old, new = part(0, .495, 60), part(.495, 2.02, 63)
                    s = series(values)
                    before, after = f0.measure({}, [old, new], s)["notes"]
                    dry = (before if reverse else after)["dry"]
                    self.assertAlmostEqual(dry["vibrato"]["hz"], 5)
                    if start == 75:
                        self.assertIsNone(dry["centerCents"])
                        self.assertNotIn("nearbyPlateaus", after)
                    else:
                        self.assertAlmostEqual(after["nearbyPlateaus"]["rise_ms"], 224)
                    old.event = None
                    self.assertEqual(f0.measure({}, [old, new], s)["notes"], [after])

    def test_contact_vibrato_on_a_shorter_island_still_excludes_a_plateau(self):
        values = [60+3*max(0, min(1, (i-46.5)/28)) for i in range(202)]
        for i in range(75, len(values)):
            values[i] += .065*math.sin(math.tau*5*(i-75)/100)
        s = series(values + [None]+[63]*180)
        after = f0.measure({}, [part(0, .495, 60), part(.495, 3.83, 63)], s)["notes"][1]
        self.assertIsNone(after["dry"]["vibrato"])
        self.assertIsNotNone(after["dry"]["islands"][0]["vibrato"])
        self.assertNotIn("nearbyPlateaus", after)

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

    def test_out_of_group_vowel_edges_do_not_hide_the_opposite_intact_side(self):
        from tools.tests.test_vocal_design import capture, table

        doc = capture([(200, 1100, 60, "a")])
        timed = table(doc["groups"][0])
        s = series([60]*10+[59, 59.25, 59.5, 59.75]+[60]*37+[59.75, 59.5, 59.25, 59]+[59]*50)
        for attack, release in ((True, True), (True, False), (False, True), (False, False)):
            with self.subTest(attack=attack, release=release):
                timed["verse"][0]["phonemes"][0].update(start=.0997934 if attack else .1,
                                                        end=.554 if release else .55)
                p, = locate(doc, "Solo", active_phones(doc, timed, "Solo"), ["a"])
                row = f0.observe(s, p)
                self.assertEqual(row["valid"], 45)
                self.assertAlmostEqual(row["centerCents"], 0.)
                self.assertEqual(row["startCents"], None if attack else -100.)
                self.assertEqual(row["endCents"], None if release else -100.)
                self.assertEqual(row["entry"], None if attack else "しゃくり候选")
                self.assertEqual(row["release"], None if release else "フォール候选")
                self.assertEqual(row["settleMs"] is None, attack)
                if attack or release:
                    self.assertIn("引用", "".join(row["issues"]))
                    self.assertIsNone(row["vowelThirds"])

    def test_diphthong_edges_belong_to_the_whole_syllable(self):
        from tools.tests.test_vocal_design import capture, table

        doc = capture([(200, 1100, 60, "ai")])
        timed = table(doc["groups"][0])
        s = series([60]*10+[59, 59.5]+[60]*41+[59.5, 59])
        for middle, field in ((.15, "endCents"), (.5, "startCents")):
            for cut in (True, False):
                with self.subTest(middle=middle, cut=cut):
                    timed["verse"][0]["phonemes"] = [
                        dict(symbol="a", start=.098 if cut else .1, end=middle),
                        dict(symbol="i", start=middle, end=.554 if cut else .55)]
                    p, = locate(doc, "Solo", active_phones(doc, timed, "Solo"), ["a", "i"])
                    self.assertEqual((p.attack_cut, p.release_cut), (cut, cut))
                    self.assertEqual(f0.observe(s, p)[field], None if cut else -100.)

    def test_shared_vowel_loses_only_the_outer_edges_of_the_pitch_sequence(self):
        doc, timed = sustained_vowel()
        parts = locate(doc, "Solo", active_phones(doc, timed, "Solo"), ["a"])
        self.assertEqual([(p.attack_cut, p.release_cut) for p in parts],
                         [(True, False), (False, False), (False, True)])
        s = series([60+3*max(0, min(1, (i-21)/8)) for i in range(51)]+[62.75, 62.5, 62.25, 62])
        self.assertAlmostEqual(f0.link(s, parts[0], parts[1])["rise_ms"], 64.)
        self.assertIsNone(f0.observe(s, parts[-1])["release"])

    def test_cropped_score_edge_cannot_anchor_a_bridge(self):
        s = series([60+5*max(0, min(1, (i-45)/10)) for i in range(100)])
        for cut in ("left tail", "right head", "left head", "right tail", None):
            with self.subTest(cut=cut):
                doc, timed = cropped_contact(cut)
                parts = locate(doc, "Solo", active_phones(doc, timed, "Solo"), ["a"])
                for p in parts:
                    p.line = p.event = 0
                report = f0.measure(doc, parts, s)
                contact = cut not in ("left tail", "right head")
                self.assertEqual(bool(report["transitions"]["dry"]), contact)
                after = report["notes"][1]
                self.assertEqual(after["approach"]["gapMs"], 0 if contact else None)
                self.assertEqual(after["approach"]["dry"], "跨元音" if contact else "临界窗缺测")
                self.assertNotIn("nearbyPlateaus", after)

    def test_computed_contact_cannot_be_inferred_from_a_group_cut(self):
        s = fixture("transition")
        for side, trims, allowed in (("old", (.002, 0.), True), ("old", (0., .002), False),
                                     ("new", (.002, 0.), False), ("new", (0., .002), True)):
            with self.subTest(side=side, trims=trims):
                old, new = part(0, .12, 60), part(.12, .34, 62)
                clipped = old if side == "old" else new
                clipped.group_trim, clipped.partial_vowel = trims, True
                self.assertEqual(bool(f0.link(s, old, new)), allowed)
                if not allowed:
                    info = f0.approach(s, old, new, None)
                    self.assertIsNone(info["gapMs"])
                    self.assertEqual(info["dry"], "临界窗缺测")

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

    def test_displaced_entry_or_release_does_not_recenter_the_vibrato(self):
        # A dip and the subsequent rise fall in time with the true cycles.
        dip = [-120]*9+[-120-6*k for k in range(1, 7)]
        for sign in (-1, 1):
            for order in (-1, 1):
                for length, amp in ((44, 30), (90, 18), (90, 30), (90, 50)):
                    with self.subTest(direction=sign, order=order, length=length, amplitude=amp):
                        edge = dip+[-156+(156+amp)*k/10 for k in range(1, 11)]
                        y = edge+[amp*math.cos(math.tau*5*k/100) for k in range(1, length+1)]
                        row = f0.observe(series([60+sign*v/100 for v in y[::order]]), part(0, len(y)/100, 60))
                        shape, = row["islands"]
                        if length == 44:
                            self.assertIsNone(shape["vibrato"])
                            self.assertNotIn("edgePlateau", shape)
                            continue
                        self.assertAlmostEqual(row["vibrato"]["hz"], 5, delta=.15)
                        self.assertAlmostEqual(shape["edgePlateau"]["centerCents"], -120*sign)
                        self.assertIn(f0.EDGE_PLATEAU, row["issues"])
                        for name in ("centerCents", "entry", "release", "settleMs"):
                            self.assertIsNone(row[name])

    def test_partial_cycle_next_to_a_slide_cannot_recenter_the_sustained_vowel(self):
        # The approach is quicker than a half-cycle and has no separate dip.
        for rate, depth, phase in ((5, 25, .40), (5, 45, .475), (5, 45, .55), (6, 55, .50)):
            for order in (1, -1):
                with self.subTest(hz=rate, amplitude=depth, phase=phase, order=order):
                    body = [depth*math.sin(math.tau*(phase+rate*i/100)) for i in range(101)]
                    slide = [-120]*13+[-120+(120+body[0])*k/10 for k in range(1, 10)]
                    y = (slide+body)[::order]
                    result = f0.contour([i/100 for i in range(len(y))], y)
                    self.assertIsNone(result["platform"])
                    self.assertEqual(result["edgePlateau"]["centerCents"], -120)
                    self.assertAlmostEqual(result["vibrato"]["hz"], rate, delta=.11)

    def test_held_pitch_is_not_erased_by_a_shorter_vibrato(self):
        values = [61.3]*105+[60+.22*math.sin(math.tau*5*k/100) for k in range(91)]
        row = f0.observe(series(values), part(0, len(values)/100, 60))
        self.assertIsNotNone(row["vibrato"])
        self.assertAlmostEqual(row["centerCents"], 130)
        self.assertNotIn("edgePlateau", row["islands"][0])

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
