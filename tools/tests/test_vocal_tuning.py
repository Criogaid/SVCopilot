"""Offline checks for performance decisions, listening coverage and aligned vocal frames."""

import importlib.util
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
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / ".agents/skills/sv-vocal-tuning"


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, SKILL / "scripts" / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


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

    def audition(self, pid, position, baseline, candidate, choice, heard):
        gesture = self.plan["phrases"][pid]["gestures"][position]
        gesture.update(baseline=baseline, candidate=candidate)
        key = self.review()["trials"][pid]
        gesture.update(choice=choice, evidence={"trial": key, "heard": heard})

    def test_preflight_covers_tools_and_trial_controls(self):
        review = load_script("review")
        from tools.sv_mcp_proxy import PROXY_TOOLS

        entry = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertLess(entry.index("references/controls.md"), entry.index("references/performance.md"))
        guide = (SKILL / "references/controls.md").read_text(encoding="utf-8")
        snapshot = json.loads((ROOT / "tools/sv_mcp_snapshot.json").read_text(encoding="utf-8"))
        tools = {item["name"] for item in snapshot["tools"] + PROXY_TOOLS}
        for name in tools | review.CONTROLS | {"lyrics", "phonemes", "vocalMode_<Mode>"}:
            self.assertIn(f"`{name}`", guide, name)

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
        self.review("trial, heard")
        del first["gestures"][0]["candidate"]
        self.review("非空文本")
        first["gestures"].clear()
        for key in ("voice", "dur"):
            first["decisions"][key]["action"] = "keep"
        self.review("缺少声线试唱")

    def test_rejected_mode_and_actual_joins(self):
        rows = self.plan["phrases"]
        first = rows["P01"]
        rows["P03"] = deepcopy(first)
        rows["P03"]["gestures"][0]["control"] = "vocalMode_Powerful"
        self.audition("P01", 0, "r00", "r01", "A", "首字太虚")
        self.audition("P01", 1, "r00", "r02", "B", "元音落拍")
        first["result"] = "保留原声线，缩短辅音"
        rows["P02"] = deepcopy(first)
        rows["P02"]["gestures"].clear()
        for key in ("voice", "dur"):
            rows["P02"]["decisions"][key]["action"] = "keep"
        rows["P02"]["result"] = "保留当前低音入口"
        self.audition("P03", 0, "r02", "r03", "B", "重音更集中")
        self.audition("P03", 1, "r03", "r04", "A", "原来更连贯")
        rows["P03"]["result"] = "长音中段推进"
        self.plan["version"] = "r03"
        key = self.review()["mix_key"]
        clips = [{"window": [2, 4], "heard": "轻收", "key": key},
                 {"window": [4, 9], "heard": "后段重音靠后", "key": key}]
        self.plan["reopened"] = {"version": "r03", "mix": clips}
        result = self.review()
        self.assertEqual(result["accepted"]["P01"], ["dur"])
        self.assertEqual(result["unheard"], [])
        self.assertEqual(len(result["joins"]), 2)
        self.assertFalse(result["complete"])
        clips.append({"window": [3, 5], "heard": "余气接住低音", "key": key})
        clips.append({"window": [8, 10], "heard": "另一轨答句清楚", "key": key})
        self.assertTrue(self.review()["complete"])
        rows["P03"]["gestures"][1]["choice"] = "B"
        self.review("请复听重开版")
        rows["P03"]["gestures"][1]["choice"] = "A"
        self.plan["version"] = "r05"
        self.review("选定版本不符")
        self.plan["reopened"]["version"] = "r05"
        self.review("请复听重开版")

    def test_stale_auditions(self):
        item = self.plan["phrases"]["P01"]["gestures"][0]
        self.audition("P01", 0, "r00", "r01", "A", "原句更自然")
        self.assertEqual(self.review()["pending"]["P01"], ["dur"])
        for field, value in (("control", "tension"), ("aim", "轻收"), ("candidate", "r02"), ("baseline", "r03")):
            original = item[field]
            item[field] = value
            self.review("重新试听")
            item[field] = original
        item["evidence"]["heard"] = "  "
        self.review("非空文本")

    def test_unknown_freezes_and_group_controls(self):
        actions = self.plan["phrases"]["P01"]["gestures"]
        for typo in ("strenght", "vocalMode_soft", "paramToneshift", "loudness "):
            self.plan["frozen"] = [typo]
            self.review("未知冻结项")
        self.plan["frozen"] = []
        actions[0].update(control="vocalMode", mode="Soft")
        self.review("缺少 group")
        actions[0]["group"] = "Lead/A@0"
        actions[0]["mode"] = "Ghost"
        self.review("规划声线")
        actions[0]["mode"] = "Soft"
        for name in ("paramLoudness", "paramTension", "paramToneShift", "paramBreathiness", "paramGender"):
            actions.append({"control": name, "aim": "整组检验", "group": "Lead/A@0"})
        self.assertEqual(self.review()["pending"]["P01"], [g["control"] for g in actions])
        self.audition("P01", 0, "r00", "r01", "B", "整组更合适")
        self.assertEqual(self.review()["accepted"]["P01"], ["vocalMode"])
        actions[0]["group"] = "Lead/B@0"
        self.review("重新试听")
        actions[0]["group"] = "Lead/A@0"
        for selector in ("vocalMode_Soft", "modes", "voice", "vocalMode", "all"):
            self.plan["frozen"] = [selector]
            self.review("冻结的声线")
        for selector in ("dB", "loudness", "paramLoudness"):
            self.plan["frozen"] = [selector]
            self.review("冻结项 paramLoudness")
        actions[2] = {"control": "loudness", "aim": "只调句尾"}
        self.review("冻结项 loudness")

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

    def audio(self, name, frequency, gain=.3, start=0., end=.4, changes=()):
        path = self.root / name
        data = bytearray()
        events = list(changes)
        for index in range(round(48000 * end)):
            t = index / 48000
            if events and t >= events[0][0]:
                _, frequency, gain = events.pop(0)
            value = gain * math.sin(2 * math.pi * frequency * t) if start <= t < end else 0.
            data.extend(round(value * (1 << 23)).to_bytes(3, "little", signed=True) * 2)
        with wave.open(str(path), "wb") as wav:
            wav.setparams((2, 3, 48000, 0, "NONE", ""))
            wav.writeframes(data)
        return path

    def test_snapshot_rejects_replacement_and_keeps_captured_samples(self):
        reference = load_script("reference")
        a, b = self.audio("A.wav", 440), self.audio("B.wav", 440)
        args = SimpleNamespace(baseline=a, candidate=b, reference=None, repeat=None, frames=False,
                               range=(0, .3), offset=0, rate=1, transpose=0)
        clip = reference.clip

        def replace_during_read(path, first, stop):
            data = clip(path, first, stop)
            if path == a:
                self.audio("other.wav", 550).replace(b)
            return data

        with patch.object(reference, "clip", replace_during_read), self.assertRaisesRegex(ValueError, "音频已变化"):
            reference.compare(args)
        self.audio("B.wav", 440)
        contour = reference.contour

        def replace_during_analysis(*args):
            self.audio("B.wav", 550)
            return contour(*args)

        with patch.object(reference, "contour", replace_during_analysis):
            result = reference.compare(args)
        self.assertEqual(result["differences"]["B-A"]["mean_abs_cents"], 0)

    def test_offset_transpose_repeat_and_dynamics(self):
        # Two independent landmarks, shifted in time without changing the local pitch.
        a = self.audio("A.wav", 440, .08, end=.8, changes=[(.18, 600, .32), (.5, 400, .16)])
        ref = self.audio("ref.wav", 220, .04, end=1.1, changes=[(.325, 300, .16), (.725, 200, .08)])
        cmd = ("reference.py", a, "--reference", ref, "--range", 0, .8, "--transpose", 1200, "--frames")
        result = self.invoke(*cmd, "--offset", .1, "--rate", 1.25)
        times = result["time_s"]
        aligned = result["contours"]["reference"]
        for t, hz, db in ((.12, 440, -6), (.23, 600, 6), (.45, 600, 6), (.55, 400, 0)):
            i = min(range(len(times)), key=lambda j: abs(times[j] - t))
            self.assertAlmostEqual(aligned["midi_cents"][i], 6900 + 1200 * math.log2(hz / 440), delta=3)
            self.assertAlmostEqual(aligned["relative_db"][i], db, delta=.4)
        delta = result["differences"]["A-reference"]
        self.assertLess(delta["mean_abs_cents"], 15)
        self.assertLess(delta["mean_abs_relative_db"], .4)
        for wrong in (("--offset", .1), ("--rate", 1.25)):
            error = self.invoke(*cmd, *wrong)["differences"]["A-reference"]
            self.assertGreater(error["mean_abs_cents"], 60)
            self.assertGreater(error["mean_abs_relative_db"], 1)

    def test_constant_pitch_transpose_repeat_and_absolute_level(self):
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
