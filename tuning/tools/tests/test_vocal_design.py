"""One original pickup, plus independently labelled counterexamples. No host, audio or shared bank."""

import json
import math
import subprocess
import sys
import tempfile
import unittest
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

from tools import vocal_design
from tools.performance import review
from tools.phrase_review import read


def capture(rows, offset=0):
    notes = [dict(onset=a, duration=b-a, lyrics=word, pitch=midi, detune=0, delta0=0, auto=True, type="sing",
                  startSeconds=a/2000, endSeconds=b/2000) for a, b, midi, word in rows]
    g = dict(track="Solo", id="A", name="verse", offset=offset, first=rows[0][0], last=rows[-1][1],
             pitchOffset=3, vocalModeInherited=False, voice={}, notes=notes, controls=0, points=[], muted=False)
    return dict(quarter=1000, groups=[g], tempo=[dict(position=0, bpm=120)],
                meter=[dict(position=0, positionBlick=0, numerator=4, denominator=4)])


def table(g):
    return {g["name"]: [dict(onset=n["onset"]-g["offset"], duration=n["duration"], scoreStart=n["startSeconds"],
                             scoreEnd=n["endSeconds"], phonemes=[dict(symbol="a", start=n["startSeconds"],
                                                                      end=n["endSeconds"])]) for n in g["notes"]]}


class Fixture(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.doc = capture([(3000, 3500, 60, "と"), (3500, 5500, 65, "あ")], 2400)
        self.g = self.doc["groups"][0]
        self.job = dict(capture="score.json", window=[1.5, 2.75], answer=2.85, track="Solo", version="v3",
                        style="试探", chart="chart.txt", intent="请对方先回答")
        self.chart("1 key C\n1 C\n2 F")
        self.put("score.json", self.doc)

    def chart(self, body):
        (self.root / "chart.txt").write_text(body, encoding="utf-8")

    def put(self, name, data):
        target = self.root / name
        target.parent.mkdir(exist_ok=True)
        target.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return target

    def analyze(self, **changes):
        return vocal_design.analyze(self.put("job.json", dict(self.job, **changes)))

    def signal(self, drop=0):
        self.put("phones.json", table(self.g))
        self.job["phones"] = dict(version="v3", track="Solo", file="phones.json")
        self.job["audio"] = dict(source="dry", version="v3", track="Solo", file="dry.json", origin=1.5)
        self.doc["step"] = 20
        self.g.update(frame=150, count=125, step=20, f0=[60]*25+[65]*100)
        self.put("score.json", self.doc)
        self.rows = [[i/100, (60 if i < 25 else 65) - drop*max(0, i-114)/10, .92] for i in range(125)]
        self.put("dry.json", self.rows)

    def response(self):
        self.doc["version"] = "v3"
        self.signal()
        self.job.update(goal=dict(metric="endCents", range=[-60, -40]), locked=False, exclusive=True,
                        reference={k: self.g[k] for k in ("track", "id", "offset", "first", "last")})
        bank = dict(name="虚构", version="3", backendType="test")
        conditions = dict(host="2.3.1.0", language="japanese", modes=[], preset=None, inherited=False,
                          pitchAuto=True, voiceGeneration="v2", musicalType="sing", expressionPad="default",
                          unison="off", tuning="none", retake="original", vowel="a",
                          context="上行：长元音", background="无局部编辑")
        ctrl = dict(field="pitchDelta", axis="pitch", scope="local", unit="cents")
        self.pin = self.job["voice"] = dict(profile="B0001/profile-000003.json", revision=3, bankId="B0001",
                                            bank=bank, conditions=conditions, control=ctrl, baseline=0, response="R1")
        effects = dict(pitchDeltaCents=1, nextVowelDeltaMs=-2)
        self.row = dict(id="R1", status="validated", conditions=dict(conditions, midiRange=[64, 66]),
                        control=dict(ctrl, readback=[0, -100]),
                        metric=dict(name="endCents", unit="cents", method="sv2-f0/v1", resolution=2),
                        trial=dict(window=[0, 1], validFrames=100, totalFrames=100, A=-1, A2=1, B=-80,
                                   noise=2, delta=-80, slope=.8, sideEffects=effects,
                                   report=str(self.root / "trial.json")),
                        limits=dict(maxAbsPitchDeltaCents=5, maxAbsNextVowelDeltaMs=4),
                        holdout=dict(window=[3, 4], readback=[0, -50], predictedDelta=-40, actualDelta=-42,
                                     noise=2, tolerance=5, sideEffects=effects,
                                     report=str(self.root / "hold.json")),
                        limitsOfUse="同一虚构条件")
        self.profile = dict(schema="sv2-voice-calibration/v2", example=False, bank=bank, revision=3,
                            bankId="B0001", responses=[self.row], listening={"state": "locked"})
        self.write_reports()

    def write_reports(self):
        self.put("trial.json", dict(self.row["trial"], readback=self.row["control"]["readback"]))
        self.put("hold.json", self.row["holdout"])
        self.put(self.pin["profile"], self.profile)


class Salience(Fixture):
    def test_crop_before_onset_matching_keeps_source_indices(self):
        a = capture([(0, 1000, 60, "あ"), (1000, 2000, 62, "い")])["groups"][0]
        b = capture([(1000, 2000, 60, "あ"), (2000, 3000, 62, "い")], 1000)["groups"][0]
        a["last"] = 1000
        self.doc["groups"] = [a, b]
        self.put("score.json", self.doc)
        options = dict(window=[0, 1.5])
        self.assertEqual(len(self.analyze(**options)["events"]), 3)
        timings = {"A:0": table(a)["verse"], "A:1000": table(b)["verse"]}
        timings["A:0"][1]["phonemes"] = None  # never rendered
        self.put("phones.json", timings)
        options["phones"] = dict(file="phones.json", version="v3", track="Solo")
        r = self.analyze(**options)
        self.assertEqual([(n["onset"], n["index"]) for e in r["events"] for n in e["music"]],
                         [(0, 1), (1000, 1), (2000, 2)])
        self.assertIn("共享引用", r["decision"]["reason"])
        timings["A:1000"][0]["onset"] += 1
        self.put("phones.json", timings)
        with self.assertRaisesRegex(ValueError, "不匹配"):
            self.analyze(**options)
        a["last"] = 2000
        self.put("score.json", self.doc)
        with self.assertRaisesRegex(ValueError, "重叠"):
            self.analyze(window=[0, 1.5])

    def test_partial_crop_masks_audio_but_retains_written_edges(self):
        self.signal()
        self.g.update(first=3900, last=4500)
        self.put("score.json", self.doc)
        self.put("dry.json", [[i/100, 65 if 45 <= i < 75 else 60, .95] for i in range(125)])
        r = self.analyze()
        note = r["events"][0]["music"][0]
        self.assertEqual((note["index"], note["seconds"], note["sounding"]), (2, (1.75, 2.75), (1.95, 2.25)))
        x = r["observed"]["notes"][0]["dry"]
        self.assertEqual((x["scoreWindowMedianMidi"], x["valid"]), (65, 30))
        self.assertEqual(r["decision"]["status"], "受限")

    def test_actual_phone_boundary_beats_written_plus(self):
        self.signal()
        self.g["notes"][1]["lyrics"] = "+"
        self.put("score.json", self.doc)
        for boundary in (1.71, 1.83):
            ph = table(self.g)
            ph["verse"][0]["phonemes"][0]["end"] = boundary
            ph["verse"][1]["phonemes"] = [dict(symbol="i", start=boundary, end=2.75)]
            self.put("phones.json", ph)
            first, last = self.analyze()["observed"]["notes"]
            self.assertEqual(first["vowels"], [("a", 1.5, boundary)])
            self.assertEqual(last["vowels"], [("i", boundary, 2.75)])
            self.assertEqual(first["dry"]["valid"]+last["dry"]["valid"], 125)
        ph["verse"][0]["phonemes"][0]["end"] = 2.75
        ph["verse"][1]["phonemes"] = []
        self.put("phones.json", ph)
        first, last = self.analyze()["observed"]["notes"]
        self.assertEqual(first["vowels"], [("a", 1.5, 1.75)])
        self.assertEqual(last["vowels"], [("a", 1.75, 2.75)])
        self.assertIsNone(first["dry"]["vowelThirds"])
        self.assertIsNone(last["dry"]["vowelThirds"])

    def test_an_ordinary_unlabelled_neighbour_cannot_donate_its_pitch_to_a_vowel(self):
        self.signal()
        for missing in (0, 1):
            ph = table(self.g)
            ph["verse"][missing]["phonemes"] = []
            ph["verse"][1-missing]["phonemes"] = [dict(symbol="a", start=1.5, end=2.75)]
            self.put("phones.json", ph)
            active = self.analyze()["observed"]["notes"][1-missing]
            self.assertEqual(active["vowels"], [("a", 1.5, 2.75)])
            self.assertIsNone(active["dry"]["vowelThirds"])
            self.assertIsNone(active["sv"]["vowelThirds"])

    def test_plus_with_its_own_vowel_after_closure_has_a_measured_entry(self):
        self.signal()
        self.g["notes"][1]["lyrics"] = "+"
        self.put("score.json", self.doc)
        ph = table(self.g)
        ph["verse"][1]["phonemes"] = [dict(symbol="i", start=1.78, end=2.75)]
        self.put("phones.json", ph)
        self.put("dry.json", [[i/100, 60 if i < 28 else 64+min(1, (i-28)/10), .9] for i in range(125)])
        r = self.analyze()
        self.assertEqual(len(r["events"]), 1)
        self.assertFalse(r["observed"]["transitions"]["dry"])
        self.assertAlmostEqual(r["observed"]["notes"][1]["dry"]["startCents"], -100)
        self.assertIsNotNone(r["observed"]["notes"][1]["dry"]["vowelThirds"])

    def test_motion_in_a_short_vowel_is_only_an_observation(self):
        self.signal()
        ph = table(self.g)
        ph["verse"][1]["phonemes"] = [dict(symbol="a", start=1.78, end=1.96)]
        self.put("phones.json", ph)
        for i in range(18):
            self.rows[i+28][1] = 64 + i*.07
        self.put("dry.json", self.rows)
        r = self.analyze()
        m = r["observed"]["notes"][1]["dry"]
        self.assertEqual([w["frames"] for w in m["vowelThirds"]], [6, 6, 6])
        self.assertIsNone(m["centerCents"])
        self.assertIsNone(r["decision"]["prediction"])
        self.assertIn("干声元音三等分", vocal_design.show(r))
        with self.assertRaises(ValueError):
            self.analyze(goal=dict(metric="vowelThirds", range=[-25, 25]))

    def test_tied_appoggiatura_retains_accent_and_support(self):
        self.chart("1 C")
        lead, release = (3000, 4000, 60, "あ"), (4500, 5000, 64, "え")
        for middle in ([(4000, 4500, 65, "い")], [(4000, 4250, 65, "い"), (4250, 4500, 65, "-")]):
            self.put("score.json", capture([lead, *middle, release]))
            r = self.analyze(window=[1.5, 2.5])
            self.assertEqual(r["main"], 4000)
            self.assertEqual(r["events"][1]["anchor"], 4000)
            self.assertEqual(r["events"][2]["role"], "解决")
            self.assertEqual(r["target"]["support"], [2, 2.125])
            self.assertEqual(r["target"]["deadline"], 2.25)
            self.assertFalse(r["target"]["short"])

    def test_anticipation_meter_and_chord_change(self):
        self.doc["meter"].append(dict(position=1, positionBlick=4000, numerator=3, denominator=4))
        self.put("score.json", self.doc)
        report = self.analyze()
        self.assertEqual(report["main"], 3500)
        self.assertEqual([e["role"] for e in report["events"]], ["准备", "主事件"])
        n = report["events"][1]["music"][0]
        self.assertEqual((n["weightAt"], n["chord"], n["function"], n["role"]), (4000, "F", "下属倾向", "1"))
        self.assertEqual(n["ref"]["offset"], 2400)
        self.assertEqual(n["midi"], 65)  # pitchOffset already included
        self.assertEqual(report["target"]["anchor"], 2)
        self.assertEqual(report["decision"]["status"], "待测")

    def test_multiple_pitches_and_same_note_over_different_chords(self):
        self.put("score.json", capture([(0, 500, 60, "あ"), (500, 1000, 62, "-"), (1000, 2000, 64, "+"),
                                        (2000, 4000, 64, "え"), (4000, 4500, 64, "br")]))
        self.chart("1 C\n1:3 Am\n1:4 Fmaj7")
        report = self.analyze(window=[0, 2.25])
        head, repeat, breath = report["events"]
        self.assertEqual([n["index"] for n in head["music"]], [1, 2, 3])
        self.assertEqual(head["music"][1]["kind"], "经过")
        self.assertNotEqual(head["music"][2]["role"], repeat["music"][0]["role"])
        self.assertIn("Fmaj7 7", repeat["music"][0]["later"])
        self.assertEqual(breath["role"], "留白")

    def test_resolution_beats_contour_and_particle_can_win(self):
        self.chart("1 C")
        self.put("score.json", capture([(3000, 4000, 60, "あ"), (4000, 4500, 65, "え"), (4500, 5000, 64, "お"),
                                        (5000, 5500, 67, "き"), (5500, 6000, 69, "に"), (6000, 8000, 71, "は")]))
        r = self.analyze(window=[1.5, 4], answer=4.4)
        self.assertEqual(r["main"], 4000)
        self.assertEqual(r["events"][2]["role"], "解决")
        self.assertEqual(r["events"][4]["music"][0]["kind"], "经过")
        self.assertEqual(r["events"][5]["baseline"]["weak"], 0)
        w = [dict(onset=6000, weak=True, contrast="正是这一回")]
        other = self.analyze(window=[1.5, 4], words=w, answer=4.4)
        self.assertEqual(other["main"], 6000)
        self.assertNotEqual(other["baseline"][0]["id"], other["main"])
        self.assertIn("正是这一回", other["why"])
        self.assertIn("标注为轻读", other["events"][-1]["against"])

    def test_conflicting_grid_and_abstention(self):
        r = self.analyze(conflicts=["低音估计与谱面不符"])
        self.assertTrue(all(n["chord"] is None and n["level"] is None for e in r["events"] for n in e["music"]))
        self.assertIn("冲突", r["warnings"][-1])
        for rows in ([(0, 4000, 60, "br"), (4000, 4300, 62, "-"), (4300, 4550, 62, "っ")],
                     [(0, 4000, 60, "は"), (4000, 8000, 60, "は")]):
            self.put("score.json", capture(rows))
            self.assertIsNone(self.analyze(window=[0, 4])["main"])

    def test_two_references_not_a_single_word(self):
        second = capture([(7000, 7500, 60, "と"), (7500, 9500, 65, "あ")], 6400)["groups"][0]
        self.doc["groups"].append(second)
        self.put("score.json", self.doc)
        a, b = self.analyze(), self.analyze(window=[3.5, 4.75], answer=5, style="坚定")
        for r, ref in ((a, 2400), (b, 6400)):
            self.assertEqual(r["events"][-1]["music"][0]["ref"]["offset"], ref)
            self.assertEqual(r["decision"]["status"], "受限")
            self.assertIn(str(8800-ref), r["decision"]["reason"])
        self.assertNotEqual(a["target"]["hold"], b["target"]["hold"])
        self.assertEqual(self.analyze()["target"], a["target"])

    def test_context_is_not_in_scope(self):
        r = self.analyze(window=[1.65, 2.75])
        self.assertEqual(r["events"][0]["role"], "保护")
        self.assertEqual(r["decision"]["status"], "受限")
        with self.assertRaises(ValueError):
            self.analyze(words=[dict(onset=0, stress="不在句中")])


class Acceptance(Fixture):
    def test_same_observation_two_deliveries_and_existing_goal(self):
        self.signal(.5)
        a = self.analyze()
        b = self.analyze(style="坚定")
        self.assertEqual(a["observed"], b["observed"])
        self.assertNotEqual(a["fingerprint"], b["fingerprint"])
        for r in a, b:
            self.assertEqual(r["main"], 3500)
            self.assertEqual(r["target"]["deadline"], 2.75)
            self.assertEqual(r["target"]["anchor"], 2)
            self.assertFalse(r["heard"])
        self.assertIn("松开", a["target"]["hold"])
        self.assertIn("保持支撑", b["target"]["hold"])
        d = self.analyze(goal=dict(metric="endCents", range=[-60, -40]))["decision"]
        self.assertEqual(d["status"], "保留")
        self.assertEqual(d["gap"], 0)
        self.assertIsNone(d["prediction"])
        self.assertIn("フォール", vocal_design.show(a))

    def test_no_signal_substitution(self):
        self.signal()
        audio = self.job.pop("audio")
        for patch in ({}, {"audio": dict(audio, source="mix")}, {"audio": dict(audio, version="v4")},
                      {"audio": dict(audio, track="Other")}):
            r = self.analyze(**patch)
            self.assertEqual(r["decision"]["status"], "待测")
            self.assertIsNone(r["observed"]["notes"][-1]["dry"])
            self.assertEqual(r["observed"]["notes"][-1]["sv"]["centerCents"], 0)
        self.job.pop("phones")
        self.assertIsNone(self.analyze(audio=audio)["decision"]["current"]["centerCents"])

    def test_speed_change_mid_reference_and_trimmed_vowel(self):
        self.signal()
        self.doc["tempo"].append(dict(position=4000, bpm=60))
        n = self.g["notes"][-1]
        n.update(endSeconds=3.5, detune=15)
        self.g["f0"] = [60]*25+[65.15]*100
        self.put("score.json", self.doc)
        ph = table(self.g)
        ph["verse"][-1]["phonemes"][0]["end"] = 3.45
        self.put("phones.json", ph)
        self.put("dry.json", [[i/100, 60 if i < 25 else 65.25, .95] for i in range(200)])
        r = self.analyze(window=[1.5, 3.5], answer=3.6)
        note = r["observed"]["notes"][-1]
        self.assertAlmostEqual(note["midi"], 65.15)
        self.assertAlmostEqual(note["comparison"]["dryMinusSvCents"], 10)
        self.assertAlmostEqual(note["dry"]["centerCents"], 10)
        self.assertAlmostEqual(note["sv"]["islands"][0]["seconds"][25], 2)
        self.assertEqual(note["dry"]["islands"][0]["seconds"][25], 2)
        self.assertEqual(r["target"]["deadline"], 3.45)
        self.assertEqual(r["decision"]["status"], "保留")

    def test_devoiced_or_closed_is_not_a_stressed_vowel(self):
        self.signal()
        r = self.analyze(words=[dict(onset=3500, unvoiced=True, stress="不应强唱")])
        self.assertNotEqual(r["main"], 3500)
        self.assertFalse(r["observed"]["notes"][-1]["sv"]["islands"])
        ph = table(self.g)
        ph["verse"][-1]["phonemes"] = [
            dict(symbol="a", start=1.75, end=2.15), dict(symbol="cl", start=2.15, end=2.25),
            dict(symbol="a", start=2.25, end=2.75)]
        self.put("phones.json", ph)
        x = self.analyze()["observed"]["notes"][-1]["dry"]
        self.assertEqual(x["valid"], 90)
        self.assertEqual(len(x["islands"]), 2)

    def test_existing_bridge_not_counted_twice(self):
        self.signal()
        self.put("dry.json", [[i/100, 60+min(5, max(0, (i-20)/2)), .9] for i in range(125)])
        r = self.analyze(goal=dict(metric="settleMs", range=[40, 60]))
        self.assertEqual(r["decision"]["status"], "保留")
        self.assertIsNone(r["decision"]["current"]["entry"])
        self.assertEqual([x["owner"] for x in r["observed"]["transitions"]["dry"]], ["旧元音准备"])

    def test_separated_vowels_keep_new_attack_not_a_bridge(self):
        self.signal()
        ph = table(self.g)
        ph["verse"][0]["phonemes"][0]["end"] = 1.66
        ph["verse"][0]["phonemes"].append(dict(symbol="n", start=1.66, end=1.70))
        ph["verse"][1]["phonemes"].insert(0, dict(symbol="d", start=1.70, end=1.75))
        self.put("phones.json", ph)
        # Even a smooth, high-confidence F0 track cannot bridge the closure.
        self.put("dry.json", [[i/100, 60+min(5, max(0, (i-20)/2)), .9] for i in range(125)])
        r = self.analyze()
        self.assertNotIn("从前一元音", r["target"]["entry"])
        self.assertEqual(r["decision"]["status"], "保留")
        self.assertEqual(r["decision"]["current"]["entry"], "しゃくり候选")
        self.assertFalse(r["observed"]["transitions"]["dry"])
        self.assertAlmostEqual(r["observed"]["notes"][-1]["approach"]["gapMs"], 90)
        self.assertIn("90.0 ms", vocal_design.show(r))

    def test_missing_old_tail_does_not_certify_new_vowel_entry(self):
        self.signal()
        for drop in (False, True):
            with self.subTest(drop=drop):
                rows = deepcopy(self.rows)
                rows[25][1] = 63
                rows[24][2] = .35
                if drop:
                    del rows[24]
                self.put("dry.json", rows)
                r = self.analyze(window=[1.75, 2.75])
                self.assertEqual(r["decision"]["status"], "待测")
                self.assertEqual(r["decision"]["current"]["valid"], 100)
                self.assertEqual(r["decision"]["current"]["startCents"], -200)
                self.assertEqual(r["observed"]["notes"][0]["approach"]["dry"], "临界窗缺测")
                self.assertIsNone(r["decision"]["prediction"])

    def test_preparation_is_not_the_same_as_finishing_on_the_old_vowel(self):
        self.signal()
        for start, span, status in ((9, "旧元音内", "保留"), (20, "跨元音", "保留"),
                                    (24, "边界未定", "待测"), (28, "新元音内", "待测")):
            with self.subTest(start=start):
                rows = [[i/100, 60+min(5, max(0, (i-start)/2)), .9] for i in range(125)]
                self.put("dry.json", rows)
                r = self.analyze(entryVowel="旧元音")
                self.assertEqual(r["decision"]["status"], status)
                self.assertEqual(r["observed"]["notes"][-1]["approach"]["dry"], span)
                self.assertIsNone(r["decision"]["current"]["entry"])
                self.assertIn(span, vocal_design.show(r))
                self.assertIsNone(r["decision"]["prediction"])
                new = self.analyze(entryVowel="新元音")
                self.assertEqual(new["observed"], r["observed"])
                self.assertEqual(new["decision"]["status"], "保留" if start == 28 else "待测")
                self.assertIsNone(new["decision"]["prediction"])
        for options in ({}, {"entryVowel": "旧元音"}):
            self.assertEqual(self.analyze(locked=True, **options)["decision"]["status"], "受限")
            self.assertEqual(self.analyze(dimension="咬字", **options)["decision"]["transfer"]["dimension"], "咬字")
            result = self.analyze(goal=dict(metric="settleMs", range=[0, 200]), **options)
            self.assertEqual(result["decision"]["status"], "保留")

    def test_leap_and_free_text_never_imply_an_entry_choice(self):
        self.signal()
        self.job.pop("style")
        self.put("dry.json", [[i/100, 60+min(5, max(0, (i-28)/2)), .9] for i in range(125)])
        for intent in ("希望上一字带起", "不要在前一字滑音，新元音才起势", "坚定", "试探"):
            with self.subTest(intent=intent):
                r = self.analyze(intent=intent)
                self.assertIsNone(r["emotion"]["style"])
                self.assertNotIn("从前一元音", r["target"]["entry"])
                self.assertEqual(r["decision"]["status"], "保留")
                self.assertNotIn("设计不同", r["decision"]["reason"])
                self.assertIn("新元音内", vocal_design.show(r))
                self.assertIsNone(r["decision"]["prediction"])
        for invalid in ("随便", False, ["旧元音"], ""):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                self.analyze(entryVowel=invalid)

    def test_confirmed_preparation_is_independent_of_a_borderline_arrival(self):
        self.signal()
        for start in (15, 16):
            with self.subTest(start=start):
                self.put("dry.json", [[i/100, 60+min(5, max(0, (i-start)/2)), .9] for i in range(125)])
                old = self.analyze(entryVowel="旧元音")
                new = self.analyze(entryVowel="新元音")
                self.assertEqual(old["observed"], new["observed"])
                bridge, = old["observed"]["transitions"]["dry"]
                self.assertEqual(bridge["owner"], "旧元音准备")
                self.assertLess(bridge["t10_s"], 1.75)
                self.assertGreaterEqual(bridge["settled_s"], 1.75)
                self.assertEqual(old["observed"]["notes"][-1]["approach"]["dry"], "边界未定")
                self.assertEqual(old["decision"]["status"], "保留")
                self.assertEqual(new["decision"]["status"], "待测")
                self.assertIn("新元音", new["decision"]["reason"])
                for result in (self.analyze(), old, new):
                    d = result["decision"]
                    self.assertIn("旧元音", d["reason"])
                    self.assertIn("回稳", d["reason"])
                    self.assertNotIn("哪一个元音", d["question"])
                    self.assertIsNone(d["prediction"])

    def test_phrase_start_cannot_ask_for_a_slide_on_a_missing_previous_vowel(self):
        self.signal()
        r = self.analyze(entryVowel="旧元音", words=[dict(onset=3000, stress="一开口就要问")])
        self.assertEqual(r["main"], 3000)
        self.assertIsNone(r["observed"]["notes"][0]["approach"])
        self.assertIn("句首", r["target"]["entry"])
        self.assertNotIn("从前一元音准备换音", vocal_design.show(r))
        self.assertEqual(r["decision"]["status"], "待测")
        self.assertNotIn("哪一个元音", r["decision"]["question"])

    def test_explicit_entry_needs_evidence_even_for_a_small_step(self):
        self.signal()
        self.g["notes"][1]["pitch"] = 62
        self.put("score.json", self.doc)
        self.put("dry.json", [[i/100, 60+min(2, max(0, (i-28)/5)), .9] for i in range(125)])
        self.assertEqual(self.analyze(entryVowel="旧元音")["decision"]["status"], "待测")
        self.assertEqual(self.analyze(entryVowel="新元音")["decision"]["status"], "保留")
        ph = table(self.g)
        ph["verse"][0]["phonemes"][0]["end"] = 1.68
        self.put("phones.json", ph)
        for entry in ("旧元音", "新元音"):
            r = self.analyze(entryVowel=entry)
            self.assertIn("间隔", r["target"]["entry"])
            self.assertEqual(r["decision"]["status"], "待测")
            self.assertFalse(r["observed"]["transitions"]["dry"])
            self.assertIsNone(r["decision"]["prediction"])

    def test_early_ninety_percent_spike_is_not_an_old_vowel_arrival(self):
        self.signal()
        rows = [[i/100, 60+min(5, max(0, (i-20)/2)), .9] for i in range(125)]
        rows[23][1] = 64.7
        self.put("dry.json", rows)
        r = self.analyze()
        movement, = r["observed"]["transitions"]["dry"]
        self.assertEqual(movement["owner"], "旧元音准备")
        self.assertLess(movement["t90_s"], 1.75)
        self.assertGreater(movement["settled_s"], 1.75)
        self.assertEqual(r["observed"]["notes"][-1]["approach"]["dry"], "边界未定")
        self.assertEqual(r["decision"]["status"], "待测")

    def test_spike_then_return_is_not_a_preparation(self):
        self.signal()
        for start, spike in ((28, [60.5]), (20, [61, 64.6])):
            with self.subTest(start=start):
                rows = [[i/100, 60+min(5, max(0, (i-start)/2)), .9] for i in range(125)]
                for i, pitch in enumerate(spike, start=11):
                    rows[i][1] = pitch
                self.put("dry.json", rows)
                r = self.analyze()
                self.assertFalse(r["observed"]["transitions"]["dry"])
                self.assertEqual(r["decision"]["status"], "待测")
                self.assertEqual(r["decision"]["current"]["entry"], "しゃくり候选")

    def test_full_single_step_does_not_prove_slide_or_require_repair(self):
        self.signal()
        r = self.analyze()
        self.assertEqual(r["decision"]["status"], "保留")
        self.assertEqual(r["observed"]["notes"][-1]["approach"]["dry"], "未确认滑动")
        self.assertFalse(r["observed"]["transitions"]["dry"])
        self.job.pop("audio")
        self.assertIsNone(self.analyze()["observed"]["notes"][-1]["approach"]["dry"])

    def test_example_with_new_syllable_glide(self):
        path = Path(__file__).resolve().parents[2] / "docs/examples/vocal-design/entry.json"
        report = vocal_design.analyze(path)
        self.assertEqual(report["decision"]["status"], "待测")
        self.assertFalse(report["heard"])
        self.assertIn("入口见过渡", vocal_design.show(report))
        self.assertIn("新元音内", report["decision"]["reason"])

    def test_report_first_window_relative_to_accent_without_changing_goal(self):
        self.signal()
        ph = table(self.g)
        ph["verse"][0]["phonemes"][0]["end"] = 1.66
        self.put("phones.json", ph)
        for delay, first, last in ((18, 1.93, 1.99), (20, 1.95, 2.01)):
            with self.subTest(delay=delay):
                values = [60]*25 + [63]*delay + [65]*8 + [64]*6 + [65]*(86-delay)
                self.put("dry.json", [[i/100, x, .9] for i, x in enumerate(values)])
                r = self.analyze(goal=dict(metric="settleMs", range=[0, 250]))
                dry = r["observed"]["notes"][-1]["dry"]
                self.assertEqual(dry["firstNearScore"], [first, last])
                self.assertAlmostEqual(r["decision"]["measured"], 10*(delay+14))
                self.assertEqual(r["decision"]["status"], "待测")
                self.assertIsNone(r["decision"]["prediction"])
                text = vocal_design.show(r)
                self.assertIn(f"{first:.3f}–{last:.3f}", text)
                self.assertIn("末帧距承重点", text)
                self.assertIn("最长", text)
        with self.assertRaises(ValueError):
            self.analyze(goal=dict(metric="firstNearScore", range=[0, 250]))

    def test_first_window_survives_no_center_but_not_a_cropped_tail(self):
        self.signal()
        values = [60]*25 + [64]*10 + [65]*8 + [64]*4 + [65+.009*i for i in range(78)]
        self.put("dry.json", [[i/100, x, .9] for i, x in enumerate(values)])
        r = self.analyze()
        self.assertIn("1.850–1.910", vocal_design.show(r))
        self.assertIsNone(r["decision"]["current"]["settleMs"])
        self.g["last"] = 5100
        self.put("score.json", self.doc)
        self.put("dry.json", self.rows)
        note = self.analyze()["observed"]["notes"][-1]
        self.assertIsNone(note["dry"]["firstNearScore"])
        self.assertIsNone(note["sv"]["firstNearScore"])
        self.assertIsNone(note["dry"]["vowelThirds"])
        self.assertIsNone(note["sv"]["vowelThirds"])

    def test_unreliable_center_offset_and_transfer(self):
        self.signal()
        self.put("dry.json", [[t, x+.4, q] for t, x, q in self.rows])
        self.assertIn("调音", self.analyze()["decision"]["reason"])
        self.put("dry.json", [[t, x, .2] for t, x, q in self.rows])
        self.assertEqual(self.analyze()["decision"]["status"], "待测")
        self.signal()
        d = self.analyze(dimension="咬字", intent="字头犹豫")["decision"]
        self.assertEqual((d["status"], d["transfer"]["cue"]), ("保留", "字头犹豫"))
        self.assertIsNone(d["prediction"])

    def test_short_and_answer_guard(self):
        self.put("score.json", capture([(3000, 3200, 60, "あ")]))
        self.assertIn("省去", self.analyze(window=[1.5, 1.6], words=[dict(onset=3000, stress="短")])["target"]["hold"])
        self.put("score.json", self.doc)
        self.assertEqual(self.analyze(answer=2.1)["decision"]["status"], "受限")

    def test_frozen_dimensions_do_not_create_repair_handoffs(self):
        self.response()
        for axis, freeze in (("咬字", "phonemes"), ("力度", "dB"), ("声线", "tone"), ("气息", "tone")):
            with self.subTest(axis=axis):
                decision = self.analyze(dimension=axis, frozen=[freeze])["decision"]
                self.assertEqual(decision["status"], "受限")
                self.assertNotIn("transfer", decision)
                self.assertIsNone(decision["prediction"])
        self.assertEqual(self.analyze(frozen=["score"])["decision"]["status"], "建议")

    def test_producer_rejection_blocks_an_otherwise_calibrated_prediction(self):
        self.response()
        folder = Path(__file__).resolve().parents[1] / "examples/production"
        plan, doc = read(folder / "performance.json"), read(folder / "production.json")
        doc.pop("studio")
        plan.update(initial_version="v3", scope=[dict(id="P02", window=self.job["window"])], cues=[])
        plan["sections"][0]["phrases"] = ["P02"]
        self.put(doc["main"], plan)
        self.put("production.json", doc)
        self.job.update(production="production.json", phrase="P02")
        self.assertEqual(self.analyze()["decision"]["status"], "建议")
        doc["comp"] = [dict(phrases=["P02"], take="BASE", key="stale", why="test")]
        self.put("production.json", doc)
        result = self.analyze()
        self.assertEqual(result["decision"]["status"], "受限")
        self.assertIsNone(result["decision"]["prediction"])
        self.assertFalse(result["heard"])
        self.assertTrue(result["observed"]["notes"])

    def test_production_read_only_and_cli(self):
        self.signal()
        self.put("performance.json", dict(scope=[dict(id="p2", window=self.job["window"])],
                                         sections=[dict(id="A2", phrases=["p2"], intent="再次试问")],
                                         arc="先轻", peak="p2", reserve="留力", frozen=["score"],
                                         phrases={"p2": dict(intent="试探", decisions={"stress": "あ"})}, version="v3"))
        self.put("production.json", dict(main="performance.json", lock=dict(version="v3")))
        self.put("studio.json", dict(production="production.json", cards={"p2": {"subtext": "你会答吗"}}))
        self.job.update(phrase="p2", studio="studio.json")
        self.job.pop("window")
        path = self.put("job.json", self.job)

        def snapshot():
            return {p: p.read_bytes() for p in self.root.iterdir()}

        before = snapshot()
        r = vocal_design.analyze(path)
        self.assertIn("已锁", r["decision"]["reason"])
        self.assertEqual(r["emotion"]["section"]["id"], "A2")
        self.assertEqual(r["emotion"]["card"]["subtext"], "你会答吗")
        cmd = [sys.executable, "-B", "-X", "utf8", "-m", "tools.vocal_design", str(path)]
        for flag in ([], ["--text"]):
            result = subprocess.check_output(cmd+flag, encoding="utf-8")
            if flag:
                for word in ("提前", "干声", "站稳", "受限", "撤回", "未听审"):
                    self.assertIn(word, result)
            else:
                self.assertEqual(json.loads(result)["fingerprint"], r["fingerprint"])
        self.assertEqual(before, snapshot())

    def test_conditioned_single_factor_and_guards(self):
        self.response()
        old = (self.root / self.pin["profile"]).read_bytes()
        result = self.analyze(frozen=["score"])
        self.assertEqual(result["decision"]["status"], "建议", result["decision"])
        pred = result["decision"]["prediction"]
        self.assertAlmostEqual(pred["change"], -50)
        self.assertEqual(pred["factor"], "pitchDelta")
        self.assertNotIn("points", json.dumps(result))
        self.assertEqual(old, (self.root / self.pin["profile"]).read_bytes())
        for patch in (dict(locked=True), dict(exclusive=False), dict(reference=dict(self.job["reference"], id="other")),
                      dict(frozen=["all"]), dict(frozen=["pitchDelta"]), dict(frozen=["pitch"])):
            r = self.analyze(**patch)
            self.assertEqual(r["decision"]["status"], "受限")
            self.assertIsNone(r["decision"]["prediction"])
        self.g["controls"] = 1
        self.put("score.json", self.doc)
        self.assertEqual(self.analyze()["decision"]["status"], "受限")

    def test_current_version_replays_real_choices_without_final_version(self):
        self.response()
        example = Path(__file__).resolve().parents[2] / ".agents/skills/sv-vocal-tuning/references/example.json"
        plan = read(example)
        plan.update(initial_version="v3", scope=[dict(id="P01", window=self.job["window"])],
                    peak="P01", sections=plan["sections"][:1], cues=[])
        first, second = plan["phrases"]["P01"]["gestures"]
        for trial, base, candidate, choice in ((first, "v3", "v4", "B"), (second, "v4", "v5", "A")):
            trial.update(baseline=base, candidate=candidate)
            key = review(plan)["trials"]["P01"]
            trial.update(choice=choice, evidence=dict(trial=key, measured=dict(report="trial.json", summary="虚构")))
        self.assertEqual(review(plan)["current_version"], "v4")
        self.put("performance.json", plan)
        self.job.update(performance="performance.json", phrase="P01")
        for v in ("v3", "v5", "v4"):
            self.job["version"] = self.doc["version"] = self.job["audio"]["version"] = self.job["phones"]["version"] = v
            self.put("score.json", self.doc)
            r = self.analyze()
            self.assertEqual(r["emotion"]["currentVersion"], "v4")
            self.assertEqual(r["decision"]["status"], "建议" if v == "v4" else "受限")
        r = self.analyze(frozen=["pitch"])
        self.assertEqual(r["emotion"]["currentVersion"], "v4")
        self.assertEqual(r["decision"]["status"], "受限")
        self.assertEqual(read(self.root / "performance.json"), plan)
        first["evidence"]["trial"] = "stale"
        self.put("performance.json", plan)
        self.assertIn("未通过校验", self.analyze()["decision"]["reason"])

    def test_unversioned_snapshot_needs_independent_pin_for_prediction(self):
        self.response()
        del self.doc["version"]
        snapshot = self.put("score.json", self.doc)
        self.assertEqual(self.analyze()["decision"]["status"], "待测")
        digest = sha256(snapshot.read_bytes()).hexdigest()
        self.assertEqual(self.analyze(captureSha256=digest.upper())["decision"]["status"], "建议")
        self.g["notes"][0]["lyrics"] = "変"
        self.put("score.json", self.doc)
        self.assertEqual(self.analyze(captureSha256=digest)["decision"]["status"], "受限")

    def test_invalid_freeze_cannot_turn_into_unlocked_letters(self):
        self.response()
        for value in ("pitch", "all", "pitchDelta", "", ["typo"], ["all", "all"], [None], None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.analyze(frozen=value)

    def test_incomplete_vowel_is_never_a_control_baseline(self):
        self.response()
        for subset in (self.rows[-8:], self.rows[:-1], self.rows[:65]+self.rows[66:]):
            self.put("dry.json", subset)
            r = self.analyze()
            self.assertEqual(r["decision"]["current"]["total"], 100)
            self.assertLess(r["decision"]["current"]["valid"], 100)
            self.assertEqual(r["decision"]["status"], "待测")
            self.assertIsNone(r["decision"]["prediction"])

    def test_active_modes_checked_against_actual_source_and_curves(self):
        self.response()
        axes = {"Powerful": {"pitch": 50}}
        self.g["voice"] = dict(vocalModeParams=axes)
        self.put("score.json", self.doc)
        self.assertEqual(self.analyze()["decision"]["status"], "待测")
        self.pin["conditions"].update(modes=["Powerful"], modeParams=axes)
        self.row["conditions"].update(self.pin["conditions"])
        self.write_reports()
        self.assertEqual(self.analyze()["decision"]["status"], "待测")
        lane = dict(points=[], samples=[0]*125)
        self.g["curves"] = {"vocalMode_Powerful": lane}
        self.put("score.json", self.doc)
        self.assertEqual(self.analyze(frozen=["vocalMode_Powerful"])["decision"]["status"], "建议")
        lane["samples"][69] = .1
        self.put("score.json", self.doc)
        self.assertEqual(self.analyze()["decision"]["status"], "待测")
        lane["samples"][69] = 0
        self.g["vocalModeInherited"] = True
        self.pin["conditions"]["inherited"] = self.row["conditions"]["inherited"] = True
        self.write_reports()
        self.put("score.json", self.doc)
        self.assertEqual(self.analyze()["decision"]["status"], "待测")
        track = dict(name="Solo", mainVoice=dict(vocalModeParams={"Powerful": {"pitch": 70}}))
        self.doc["tracks"] = [track]
        self.put("score.json", self.doc)
        self.assertEqual(self.analyze()["decision"]["status"], "待测")
        track["mainVoice"]["vocalModeParams"] = axes
        self.g["voice"] = {}
        self.put("score.json", self.doc)
        self.assertEqual(self.analyze()["decision"]["status"], "建议")
        track["muted"] = True
        self.put("score.json", self.doc)
        self.assertEqual(self.analyze()["decision"]["status"], "受限")

    def test_vibrato_envelope_requires_current_vowel_readback(self):
        self.response()
        self.put("dry.json", [[i/100, 60 if i < 25 else 65+.2*math.sin(math.tau*5*max(0, i-45)/100), .96]
                              for i in range(125)])
        self.pin.update(baseline=.5, control=dict(field="vibratoEnv", unit="ratio", axis="pitch", scope="local"))
        self.job["goal"] = dict(metric="peakToPeakCents", range=[60, 70])
        self.row["control"] = dict(self.pin["control"], readback=[.5, 1.5])
        self.row["trial"].update(A=39, A2=41, B=80, delta=40, slope=40)
        self.row["holdout"].update(readback=[.5, 1], predictedDelta=20, actualDelta=20)
        self.row["metric"]["name"] = "peakToPeakCents"
        self.write_reports()
        for samples in ([], [1]*125, [.5]*124, [.5]*124+[1]):
            self.g["curves"] = {"vibratoEnv": dict(points=[], samples=samples)}
            self.put("score.json", self.doc)
            self.assertEqual(self.analyze()["decision"]["status"], "待测")
        self.g["curves"]["vibratoEnv"]["samples"] = [1]*25+[.5]*100
        self.put("score.json", self.doc)
        self.assertEqual(self.analyze()["decision"]["status"], "建议")
        self.assertEqual(self.analyze(frozen=["vibratoEnv"])["decision"]["status"], "受限")

    def test_broken_or_misbound_reports_do_not_validate_a_summary(self):
        self.response()
        for name, data in (("trial.json", {}), ("hold.json", self.row["trial"]),
                           ("hold.json", dict(self.row["holdout"], actualDelta=42)),
                           ("hold.json", dict(self.row["holdout"], window=[0, 1])),
                           ("trial.json", dict(self.row["trial"], readback=[0, 100]))):
            self.write_reports()
            self.put(name, data)
            d = self.analyze()["decision"]
            self.assertEqual(d["status"], "待测")
            self.assertIsNone(d["prediction"])

    def test_bad_evidence_is_not_a_backdoor(self):
        self.response()
        digest = self.analyze()["fingerprint"]
        for key, value in (("example", True), ("revision", 2), ("bank", dict(self.pin["bank"], name="别人"))):
            self.put(self.pin["profile"], dict(self.profile, **{key: value}))
            r = self.analyze()
            self.assertNotEqual(digest, r["fingerprint"])
            self.assertEqual(r["decision"]["status"], "待测")
        for field, patch in (("conditions", {"vowel": "i"}), ("conditions", {"midiRange": [66, 70]}),
                             ("conditions", {"pitchAuto": False}), ("conditions", {"language": "english"}),
                             ("conditions", {"context": "下行：长元音"}), ("control", {"axis": "timbre"}),
                             ("trial", {"noise": 92}), ("trial", {"slope": -.8}), ("metric", {"name": "brightness"}),
                             ("holdout", {"actualDelta": 41}), ("limits", {"maxAbsNextVowelDeltaMs": 1}),
                             ("trial", {"A2": -85}), ("holdout", {"window": [.25, .75]})):
            profile = deepcopy(self.profile)
            profile["responses"][0][field].update(patch)
            self.put(self.pin["profile"], profile)
            self.assertEqual(self.analyze()["decision"]["status"], "待测", patch)
        self.put(self.pin["profile"], self.profile)
        for change in (dict(voice=dict(self.pin, revision=4)), dict(goal=dict(metric="endCents", range=[-110, -90])),
                       dict(goal=dict(metric="endCents", range=[-2, -1]))):
            self.assertEqual(self.analyze(**change)["decision"]["status"], "待测")


    def test_no_interpolated_attack_at_one_frame_jump(self):
        # Regression: the old interpolator invented a 4 ms slide on a 5 ms grid.
        self.signal()
        for sign, expected in ((1, "上扬"), (-1, "フォール候选")):
            self.put("dry.json", [[i/200, (60 if i < 50 else 65)+sign*.64*(max(0, i-217)/32)**2, .91]
                                  for i in range(250)])
            r = self.analyze(audio=dict(self.job["audio"], step=.005), frozen=["pitch"])
            self.assertEqual(r["decision"]["current"]["release"], expected)
            self.assertEqual(r["decision"]["status"], "受限")
            self.assertIsNone(r["decision"]["prediction"])
            self.assertFalse(r["observed"]["transitions"]["dry"])


class Holdout(Fixture):
    def test_two_downward_connections_not_release_or_repeated_scoop(self):
        self.doc = capture([(3000, 3500, 70, "ta"), (3500, 5500, 67, "o")])
        self.g = self.doc["groups"][0]
        self.signal()
        for start, owner in ((17, "旧元音准备"), (28, "新音下滑")):
            self.put("dry.json", [[i/100, 70-3*min(1, max(0, (i-start)/13)), .82] for i in range(125)])
            words = [dict(onset=3500, stress="回应")]
            r = self.analyze(locked=True, words=words)
            self.assertEqual(r["main"], 3500)
            self.assertEqual(r["decision"]["status"], "受限")
            self.assertIsNone(r["decision"]["prediction"])
            links = r["observed"]["transitions"]["dry"]
            self.assertEqual([(x["owner"], x["direction"]) for x in links], [(owner, "下行")])
            first, second = r["observed"]["notes"]
            self.assertIsNone(first["dry"]["release"])
            self.assertIsNone(second["dry"]["entry"])
            for desired in ("旧元音", "新元音"):
                other = self.analyze(words=words, entryVowel=desired)
                self.assertEqual(other["observed"], r["observed"])
                self.assertNotIn("上行", other["target"]["entry"])
                self.assertNotIn("上行", other["decision"]["reason"])
                matches = (start == 17) == (desired == "旧元音")
                self.assertEqual(other["decision"]["status"], "保留" if matches else "待测")

    def test_prelabelled_phrases(self):
        # Frozen labels: strong arrival, explicit exception, no re-attack, tied motives.
        examples = [
            ([(1000, 2000, 62, "e"), (2000, 2600, 64, "i")], [], 2000),
            ([(0, 2500, 60, "u"), (2500, 2800, 62, "ka")], [dict(onset=2500, contrast="纠正")], 2500),
            ([(0, 800, 62, "-"), (800, 1400, 60, "br")], [], None),
            ([(0, 1000, 60, "o"), (4000, 5000, 60, "o")], [], None),
        ]
        self.chart("1 C")
        hits = false = misses = abstain = 0
        for rows, words, expected in examples:
            self.put("score.json", capture(rows))
            r = self.analyze(window=[0, 3], words=words)
            chosen = [e["id"] for e in r["events"] if e["role"] == "主事件"]
            self.assertLessEqual(len(chosen), 1)
            actual = r["main"]
            hits += actual == expected and expected is not None
            false += actual is not None and expected != actual
            misses += expected is not None and expected != actual
            abstain += expected is None and actual is None and r["decision"]["status"] == "保留"
            self.assertIsNone(r["decision"]["prediction"])
        self.assertEqual((hits, false, misses, abstain), (2, 0, 0, 2))


if __name__ == "__main__":
    unittest.main()
