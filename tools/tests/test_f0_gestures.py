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
