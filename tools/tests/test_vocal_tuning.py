"""Offline checks for performance decisions, listening coverage and aligned vocal frames."""

import json
import math
import subprocess
import sys
import tempfile
import unittest
import wave
from copy import deepcopy
from functools import cached_property
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / ".agents/skills/sv-vocal-tuning"


class VocalTuningTests(unittest.TestCase):
    @cached_property
    def root(self):
        return Path(self.enterContext(tempfile.TemporaryDirectory()))

    @cached_property
    def plan(self):
        return json.loads((SKILL / "references/example.json").read_text(encoding="utf-8"))

    def invoke(self, script, *args, error=None):
        result = subprocess.run(
            [sys.executable, "-I", "-B", "-X", "utf8", SKILL / "scripts" / script, *map(str, args)],
            cwd=self.root, check=False, capture_output=True, encoding="utf-8",
        )
        if error:
            self.assertEqual(result.returncode, 2, result.stderr)
            self.assertIn(error, result.stderr)
        else:
            self.assertEqual(result.returncode, 0, result.stderr)
            return json.loads(result.stdout)

    def review(self, error=None):
        path = self.root / "演唱.json"
        data = json.dumps(self.plan, ensure_ascii=False).encode()
        path.write_bytes(data)
        result = self.invoke("review.py", path, error=error)
        self.assertEqual(path.read_bytes(), data)
        return result

    def test_repeated_lyrics_and_pilot(self):
        self.plan["sections"][0]["role"] = "副歌"
        result = self.review()
        self.assertEqual(result["next"], "P01")
        self.assertEqual(result["pending"]["P01"], ["vocalMode_Soft", "dur"])
        self.assertEqual(result["pending"]["P03"], ["design"])
        self.assertFalse(result["complete"])
        self.plan["sections"][2]["pilot"] = "P01"
        self.review("代表句")

    def test_scope_and_identity(self):
        part = self.plan["sections"][1]
        part["phrases"] = ["P01"]
        self.review("按时间顺序覆盖")
        part["phrases"] = ["P02"]
        part["id"] = "A1"
        self.review("区分遍次")
        part["id"] = "B1"
        self.plan["phrases"]["P04"] = {}
        self.review("超出授权范围")

    def test_freezes_and_decisions(self):
        first = self.plan["phrases"]["P01"]
        first["gestures"].append({"control": "strength", "aim": "字头轻些"})
        self.review("strength 判断")
        first["decisions"]["strength"]["action"] = "test"
        self.plan["frozen"] = ["dB"]
        self.review("冻结项 strength")
        self.plan["frozen"] = ["tone"]
        self.review("冻结的声线")
        self.plan["frozen"] = ["pitch"]
        first["gestures"].append({"control": "vibratoEnv", "aim": "晚些进颤音"})
        self.review("冻结项 vibratoEnv")
        first["gestures"][-1]["control"] = "timing"
        self.review("冻结项 timing")
        self.plan["score_edits"] = ["timing"]
        self.assertEqual(self.review()["pending"]["P01"][-1], "timing")

    def test_unheard_pilot_and_missing_evidence(self):
        first = self.plan["phrases"]["P01"]
        first["result"] = "原版"
        self.review("待试动作")
        first["gestures"][0]["choice"] = "A"
        self.review("非空文本")
        first["gestures"].clear()
        for key in ("voice", "dur"):
            first["decisions"][key]["action"] = "keep"
        self.review("缺少声线试唱")

    def test_rejected_mode_and_actual_joins(self):
        rows = self.plan["phrases"]
        first = rows["P01"]
        first["gestures"][0].update(choice="A", evidence="首字太虚")
        first["gestures"][1].update(choice="B", evidence="元音落拍")
        first["result"] = "保留原声线，缩短辅音"
        rows["P02"] = deepcopy(first)
        rows["P02"]["gestures"].clear()
        for key in ("voice", "dur"):
            rows["P02"]["decisions"][key]["action"] = "keep"
        rows["P02"]["result"] = "保留当前低音入口"
        rows["P03"] = deepcopy(first)
        rows["P03"]["gestures"][0].update(control="vocalMode_Powerful", choice="B", evidence="重音更集中")
        rows["P03"]["result"] = "长音中段推进"
        clips = [{"window": [2, 4], "heard": "轻收"}, {"window": [4, 9], "heard": "后段重音靠后"}]
        self.plan["reopened"] = {"version": "r03", "mix": clips}
        result = self.review()
        self.assertEqual(result["accepted"]["P01"], ["dur"])
        self.assertEqual(result["unheard"], [])
        self.assertEqual(len(result["joins"]), 2)
        self.assertFalse(result["complete"])
        clips.append({"window": [3, 5], "heard": "余气接住低音"})
        clips.append({"window": [8, 10], "heard": "另一轨答句清楚"})
        self.assertTrue(self.review()["complete"])

    def test_separate_ranges_and_long_gap(self):
        self.plan["scope"][1]["separate"] = True
        self.plan["scope"][2]["window"] = [16, 19]
        self.plan["cues"][0]["window"] = [18, 20]
        self.review("补齐两端")
        self.plan["cues"].extend([
            {"phrase": "P01", "window": [3.5, 4.1], "listen_for": "收尾"},
            {"phrase": "P02", "window": [4.1, 4.5], "listen_for": "下一遍的入口"},
        ])
        joins = self.review()["joins"]
        self.assertEqual(joins[:2], [["P02", "P03", 5.5, 6.5], ["P02", "P03", 15.5, 16.5]])
        self.plan["cues"][0]["window"] = [9, 10]
        self.review("入口或出口")

    def audio(self, name, frequency, gain=.3, start=0., end=.4):
        path = self.root / name
        data = bytearray()
        for index in range(19200):
            t = index / 48000
            value = gain * math.sin(2 * math.pi * frequency * t) if start <= t < end else 0.
            data.extend(round(value * (1 << 23)).to_bytes(3, "little", signed=True) * 2)
        with wave.open(str(path), "wb") as wav:
            wav.setparams((2, 3, 48000, 0, "NONE", ""))
            wav.writeframes(data)
        return path

    def test_offset_transpose_repeat_and_dynamics(self):
        a = self.audio("A.wav", 440)
        repeat = self.audio("A2.wav", 440)
        ref = self.audio("参考.wav", 220, .08)
        b = self.audio("B.wav", 440 * 2 ** (1 / 12))
        result = self.invoke("reference.py", a, "--reference", ref, "--range", 0, .3,
                             "--offset", .03, "--rate", 1.1, "--transpose", 1200,
                             "--repeat", repeat, "--candidate", b, "--frames")
        self.assertEqual(result["paired"], result["frames"])
        delta = result["differences"]
        self.assertEqual(delta["A2-A"]["mean_abs_cents"], 0)
        self.assertLess(delta["A-reference"]["mean_abs_cents"], 3)
        self.assertLess(delta["A-reference"]["mean_abs_relative_db"], .3)
        levels = result["summary"]
        self.assertAlmostEqual(levels["A"]["rms_dbfs"] - levels["reference"]["rms_dbfs"],
                               20 * math.log10(.3 / .08), delta=.1)
        self.assertAlmostEqual(delta["B-reference"]["bias_cents"], 100, delta=3)
        self.assertAlmostEqual(result["reference_s"][2], .03 + 1.1 * result["time_s"][2], places=5)

    def test_silence_and_lost_coverage(self):
        a = self.audio("A.wav", 330)
        ref = self.audio("ref.wav", 330, start=.12)
        silent = self.audio("B.wav", 0)
        result = self.invoke("reference.py", a, "--reference", ref, "--range", 0, .4)
        self.assertGreater(result["paired"], 0)
        self.assertLess(result["paired"], result["frames"])
        result = self.invoke("reference.py", a, "--reference", ref, "--range", 0, .4, "--candidate", silent)
        self.assertEqual(result["paired"], 0)
        self.assertIsNone(result["differences"]["B-reference"])
        self.assertEqual(result["summary"]["B"]["voiced_frames"], 0)

    def test_invalid_audio_or_clock(self):
        a = self.audio("A.wav", 330)
        self.invoke("reference.py", a, "--range", 0, .3, "--repeat", a, error="独立文件")
        self.invoke("reference.py", a, "--range", 0, 1, error="未覆盖")
        self.invoke("reference.py", a, "--range", 0, .3, "--rate", 1.1, error="参考音频")
        self.invoke("reference.py", a, "--range", 0, "nan", error="有限")


if __name__ == "__main__":
    unittest.main()
