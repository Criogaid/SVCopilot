"""Non-musical test signals and synthetic track rosters. No live SV2 or DAW."""
import json
import struct
import unittest
from importlib.util import find_spec
from typing import TYPE_CHECKING

from tools.performance import revision
from tools.production import digest
from tools.studio_post import wav
from tools.tests import test_production as p0
from tools.tests.test_render_evidence import RenderFixture

AUDIO = all(find_spec(m) for m in ("numpy", "soundfile", "scipy"))
if TYPE_CHECKING or AUDIO:
    import numpy as np
    import soundfile as sf
    from tools.audio import deliver, studio

RATE = 48000


@unittest.skipUnless(AUDIO, "requires .venv for synthetic audio tests")
class StudioChain(RenderFixture):
    def signal(self, name, value, kind="FLOAT"):
        path = self.root / (name + ".wav")
        data = value * self.tone
        sf.write(path, np.column_stack((data, data)), RATE, subtype=kind)
        return path

    def prepare(self, extra=False, locked=True):
        self.tone = np.sin(np.arange(8 * RATE) * 2 * np.pi * 440 / RATE)
        self.studio = json.loads((p0.EXAMPLE / "studio.json").read_text(encoding="utf-8"))
        levels = {"主唱": .1, "回答": .02, "钢琴": .03}
        if extra:
            for role, amp in (("harmony", .05), ("double", .01)):
                self.studio["parts"].append({"track": role, "role": role, "phrases": ["P02"],
                                             "performance": role, "task": "支撑", "sync": "跟元音", "line": "共同音"})
                self.studio["mix_plan"]["buses"][role] = "BGV"
                levels[role] = amp
        self.path = self.put("studio.json", self.studio)
        self.doc["studio"] = self.path.name
        if locked:
            self.locked()
        else:
            self.edited()
            self.check()
        self.paths = {k: self.signal(k, v) for k, v in levels.items()}
        self.paths["mix"] = self.signal("reference", sum(levels.values()))
        project = self.root / "c1.svp"
        self.export = {"project": str(project), "silencedTracks": [],
                       "binding": {"origin": 0, "project": digest(project),
                                   "files": {k: digest(v) for k, v in self.paths.items()}},
                       **deliver.survey(self.paths)}
        self.put("delivery.json", self.export)

    def analyze(self, mask=False):
        report = studio.rough(self.path, "delivery.json", mask)
        self.put("rough.json", report)
        self.studio["rough"] = {
            "report": "rough.json", "review": "测试用复核说明",
            "printing": {k: {"kind": "unknown", "basis": "未核实"} for k in self.paths if k != "mix"},
            "feedback": [],
        }
        return report

    def status(self, error=None):
        return self.cli(self.put("studio.json", self.studio), "--studio", error=error)

    def test_layers_include_only_actual_combinations_and_cues(self):
        self.prepare(extra=True)
        report = self.analyze(mask=True)
        self.assertEqual(len(report["windows"]), 3)
        row = report["windows"][1]
        self.assertEqual(set(row["levels"]), {"lead", "lead+double", "lead+harmony", "allVocals", "mix"})
        self.assertAlmostEqual(row["levels"]["lead"]["peakDb"], -20)
        self.assertGreater(row["levels"]["lead+harmony"]["peakDb"], -20)
        self.assertEqual(set(row["masking"]), {"instrumental", "withOtherVoices"})
        self.assertIn("handoff_key", self.status())
        self.studio["backing"][0]["offset"] = 2
        self.status("重新技术复核")

    def test_over_zero_and_identical_doubles_are_reported_not_adjusted(self):
        self.prepare(extra=True)
        self.paths["double"] = self.signal("double", .1)
        self.paths["mix"] = self.signal("reference", 1.1)
        self.export["binding"]["files"] = {k: digest(v) for k, v in self.paths.items()}
        self.export.update(deliver.survey(self.paths))
        self.put("delivery.json", self.export)
        warnings = " ".join(self.analyze()["warnings"])
        for hint in ("超零", "叠唱", "残差"):
            self.assertIn(hint, warnings)
        self.assertEqual(digest(self.paths["mix"]), self.export["binding"]["files"]["mix"])

    def test_locked_arrangement_cannot_be_relabelled_before_rough(self):
        self.prepare()
        self.assertEqual(self.status()["stage"], "VOCAL_LOCK")
        self.studio["mix_plan"]["space"] = "新空间计划不改动人声"
        self.assertEqual(self.status()["stage"], "VOCAL_LOCK")
        self.studio["parts"][1]["role"] = "double"
        self.status("重新技术复核")
        self.cli(self.root / "production.json", "--production", "--check-edit", error="重新技术复核")

    def test_missing_planned_voice_blocks_handoff_even_if_track_has_audio(self):
        self.prepare(extra=True)
        for name in ("harmony", "回答"):
            path = self.paths[name]
            values = sf.read(path)[0]
            values[4*RATE:] = 0
            values[5*RATE] = 1e-6
            if name == "回答":  # present only in the cue following P02
                values[7*RATE:7*RATE+12000] = .02
            sf.write(path, values, RATE, subtype="FLOAT")
            self.export["binding"]["files"][name] = digest(path)
        self.export.update(deliver.survey(self.paths))
        self.put("delivery.json", self.export)
        report = self.analyze()
        state = self.status()
        self.assertNotIn("handoff_key", state)
        self.assertEqual(len(state["missing_parts"]), 1)
        self.assertIn("P02 计划声部 harmony", state["next"])
        self.assertNotIn("回答", report["windows"][1]["active"])
        self.assertIn("回答", report["windows"][2]["active"])
        self.studio["post"] = {"mixes": []}
        self.status("计划声部缺失")

    def test_short_cue_uses_one_whole_mix_playback_reference(self):
        self.main["cues"][0]["window"] = [6.9, 7.2]
        self.prepare()
        from unittest.mock import patch
        with (patch.object(studio.masking, "measure", wraps=studio.masking.measure) as calls,
              patch.object(studio, "load", wraps=studio.load) as opened):
            report = self.analyze(mask=True)
        self.assertEqual([c.args for c in opened.call_args_list if c.args[0] == self.paths["mix"]],
                         [(self.paths["mix"],)])
        self.assertEqual(report["maskReference"]["levelDbSpl"], 75)
        self.assertEqual(calls.call_count, 6)
        self.assertEqual(len({c.args[3] for c in calls.call_args_list}), 1)
        self.assertIn("masking", report["windows"][2])
        report["windows"][2]["phrase"] = "P01"
        self.put("rough.json", report)
        self.status("乐句或接句不符")

    def test_missing_stale_and_misaligned_exports(self):
        self.prepare()
        for key, value, hint in [("origin", 1, "零点"), ("project", "stale", "同版工程")]:
            self.put("delivery.json", {**self.export, "binding": {**self.export["binding"], key: value}})
            with self.assertRaisesRegex(ValueError, hint):
                self.analyze()
        self.put("delivery.json", {**self.export, "silencedTracks": ["回答"]})
        with self.assertRaisesRegex(ValueError, "静音"):
            self.analyze()
        self.put("delivery.json", {**self.export, "files": {"mix": self.export["files"]["mix"]}})
        with self.assertRaisesRegex(ValueError, "漏轨"):
            self.analyze()
        self.put("delivery.json", self.export)
        self.signal("回答", .04)
        with self.assertRaisesRegex(ValueError, "内容变化"):
            self.analyze()
        self.tone = self.tone[:-1]
        path = self.signal("回答", .02)
        self.export["binding"]["files"]["回答"] = digest(path)
        self.export["files"]["回答"] = deliver.measure(path)[0]
        self.put("delivery.json", self.export)
        with self.assertRaisesRegex(ValueError, "帧数"):
            self.analyze()

    def test_true_peak_uses_original_clock(self):
        path = self.root / "native.wav"
        samples = np.zeros((44100, 2))
        samples[22050] = .9
        sf.write(path, samples, 44100, subtype="PCM_24")
        report = studio.meter(path)
        self.assertEqual(report["peakRate"], 44100)
        self.assertEqual(report["meterRate"], 48000)
        self.assertEqual(report["peak"]["seconds"], .5)
        self.assertAlmostEqual(report["peak"]["samplePeakDb"], -.92, places=2)

    def test_vocal_lock_and_rough_feedback_separately_gate_handoff(self):
        self.prepare(locked=False)
        self.assertNotIn("lead+double", self.analyze()["windows"][0]["levels"])
        self.assertNotIn("handoff_key", self.status())
        key = self.check()["lock_key"]
        self.doc["lock"] = {"key": key, "version": "c1", "user_confirmation": "测试确认"}
        self.check()
        pending = {"at": 4.8, "owner": "direction", "issue": "太早松开", "protect": "回答"}
        self.studio["rough"]["feedback"].append(pending)
        self.assertNotIn("handoff_key", self.status())
        pending["result"] = "复核后保留"
        self.assertIn("handoff_key", self.status())
        self.studio["rough"]["printing"]["mix"] = {"kind": "printed", "basis": "总混"}
        self.status("不能叠加")

    def first_mix(self):
        self.prepare()
        self.analyze()
        key = self.status()["handoff_key"]
        first = {"file": self.signal("mix01", .22).name, "id": "m1", "source_key": key,
                 "changes": "建立平衡", "feedback": []}
        self.studio["post"] = {"mixes": [first]}
        return self.studio["post"]

    def test_mix_revision_does_not_inherit_approval(self):
        post = self.first_mix()
        self.assertEqual(self.status()["stage"], "MIXING")
        note = {"at": 3, "owner": "mix", "issue": "回答太近", "protect": "尾字"}
        post["mixes"][0]["feedback"].append(note)
        post["approval"] = {"key": self.status()["mix_key"], "user_confirmation": "测试批复"}
        self.status("未处理")
        del post["approval"]
        note["result"] = "按新方案处理"
        key = self.status()["mix_key"]
        post["mixes"].append({"id": "m2", "file": self.signal("mix02", .24).name, "source_key": key,
                               "changes": "调整回答距离", "feedback": []})
        key2 = self.status()["mix_key"]
        post["approval"] = {"key": key, "user_confirmation": "旧确认"}
        self.status("混音批准")
        post["approval"]["key"] = key2
        self.assertEqual(self.status()["stage"], "MIX_APPROVED")
        self.signal("mix01", .28)
        self.status("前一版")

    def test_vocal_confirmation_is_part_of_handoff_not_mix_approval(self):
        post = self.first_mix()
        mixing = self.status()
        self.assertNotIn("approved_key", mixing)
        self.assertIn("approved_key", mixing["vocal"])
        post["approval"] = {"key": mixing["vocal"]["approved_key"], "user_confirmation": "测试"}
        self.status("混音批准")
        post["approval"]["key"] = mixing["mix_key"]
        confirmed = self.status()
        self.assertNotEqual(confirmed["approved_key"], confirmed["vocal"]["approved_key"])
        self.doc["lock"]["user_confirmation"] += " revised"
        self.check()
        self.status("来源或前一版")
        self.studio.pop("post")
        self.assertNotEqual(self.status()["handoff_key"], mixing["handoff_key"])

    def test_old_handoff_can_only_be_replayed_and_cannot_supply_approval_keys(self):
        post = self.first_mix()
        self.studio["post"] = None
        self.status("需要字段")
        self.studio["post"] = post
        vocal = self.check()
        rough = self.studio["rough"]
        mix = post["mixes"][0]
        mix["source_key"] = revision([vocal["lock_key"], self.studio["session"], self.studio["cards"],
                                      rough, digest(self.root / rough["report"]), self.studio["mix_plan"]])
        post["approval"] = {"key": revision([mix, wav(self.root / mix["file"])]), "user_confirmation": "旧确认"}
        self.status("--history")
        replay = self.cli(self.path, "--studio", "--history")
        self.assertEqual(replay["stage"], "MIX_APPROVED")
        self.assertTrue(replay["history"])
        self.assertFalse(any(k.endswith("_key") for row in (replay, replay["vocal"]) for k in row))
        self.signal("mix01", .26)
        self.cli(self.path, "--studio", "--history", error="混音批准")

    def test_master_target_delivery_receipt_and_replacement(self):
        post = self.first_mix()
        post["approval"] = {"key": self.status()["mix_key"], "user_confirmation": "测试确认"}
        audio = self.signal("master", .4, "PCM_24")
        approved = self.status()["approved_key"]
        self.put("meter.json", studio.meter(audio, approved_key=approved))
        target = {"sampleRate": RATE, "format": "PCM_24", "lufs": [-40, -2], "maxTruePeakDb": -30}
        post["master"] = {"source_key": approved, "file": audio.name, "report": "meter.json",
                          "target": target, "checks": {k: "测试" for k in ("tone", "dynamics", "mono", "devices", "ends", "encoding")}}
        self.status("真峰值")
        target["maxTruePeakDb"] = -1
        target["lufs"] = [-2, 0]
        self.status("响度")
        target["lufs"] = [-40, -2]
        self.put("meter.json", studio.meter(audio, approved_key="0"*64))
        self.status("未绑定当前获批混音")
        self.put("meter.json", studio.meter(audio, approved_key=approved))
        state = self.status()
        self.assertEqual(state["stage"], "MASTERED")
        expected = {"sampleRate": RATE, "format": "PCM_24", "channels": 2}
        (self.root / "archive.md").write_text("恢复说明", encoding="utf-8")
        job = {"master_key": state["master_key"], "order": {"Master": expected, "TV Mix": expected},
               "files": {"Master": audio.name}, "archive": "archive.md"}
        post["delivery"] = job
        self.status("TV Mix")
        job["order"]["TV Mix"] = {**expected, "format": "FLOAT"}
        job["files"]["TV Mix"] = self.paths["mix"].name
        self.status("参考总混")
        job["order"]["TV Mix"] = expected
        pack = self.root / "pack"
        (pack / "public").mkdir(parents=True)
        self.put("pack/key.json", {"private": True})
        self.signal("pack/public/01", .2, "PCM_24")
        job["files"]["TV Mix"] = "pack/public/01.wav"
        self.status("盲听包")
        # Change the RIFF metadata without changing the data chunk.
        clone = self.root / "clone.wav"
        raw = audio.read_bytes()
        raw = raw[:12] + b"JUNK" + struct.pack("<I", 4) + b"test" + raw[12:]
        clone.write_bytes(raw[:4] + struct.pack("<I", len(raw)-8) + raw[8:])
        self.assertNotEqual(digest(clone), digest(audio))
        job["files"]["TV Mix"] = clone.name
        self.status("内容重复")
        job["files"]["TV Mix"] = self.signal("tv", .2, "PCM_24").name
        check = self.status()
        self.assertEqual(check["stage"], "MASTERED")
        job["receipt"] = {"key": check["delivery_key"], "user_confirmation": "测试签收"}
        state = self.status()
        self.assertEqual(state["stage"], "DELIVERED")
        self.assertEqual(state["vocal"]["stage"], "VOCAL_LOCK")
        self.signal("tv", .25, "PCM_24")
        self.status("签收")
        self.signal("master", .36, "PCM_24")
        self.status("母带与实测")


class WavHeader(p0.ProductionFixture):
    def test_valid_bits_must_match_container_for_delivery(self):
        path = self.root / "extensible.wav"
        for valid in (24, 16):
            fmt = struct.pack("<HHIIHHHHI", 0xfffe, 2, RATE, RATE*6, 6, 24, 22, valid, 3)
            fmt += bytes.fromhex("0100000000001000800000aa00389b71")
            body = b"WAVEfmt " + struct.pack("<I", len(fmt)) + fmt + b"data" + struct.pack("<I", 6) + bytes(6)
            path.write_bytes(b"RIFF" + struct.pack("<I", len(body)) + body)
            if valid == 24:
                self.assertEqual(wav(path)["format"], "PCM_24")
            else:
                with self.assertRaisesRegex(ValueError, "有效位深"):
                    wav(path)


@unittest.skipUnless(AUDIO, "requires .venv for synthetic audio tests")
class CallWindows(unittest.TestCase):
    """Run the real balance and masking calculations on in-memory stereo stems."""

    def setUp(self):
        from pathlib import Path
        from unittest.mock import patch

        self.path = Path("studio.json")
        self.cue = {"phrase": "P02", "window": [7, 7.25]}
        self.main = {"scope": [{"id": "P01", "window": [1, 1.25]}, {"id": "P02", "window": [6.75, 7]}],
                     "cues": [self.cue]}
        self.parts = [{"track": "主唱", "role": "lead", "phrases": ["P01", "P02"]},
                      {"track": "回答", "role": "call", "phrases": ["P02"]}]
        tone = np.sin(np.arange(8 * RATE) * 2 * np.pi * 440 / RATE)
        self.tone = np.column_stack((tone, tone))
        self.stems = {"主唱": .1 * self.tone, "回答": .02 * self.tone, "钢琴": .03 * self.tone}
        self.enterContext(patch.object(studio, "load_plan", return_value=({}, self.path, self.main, None)))
        self.enterContext(patch.object(studio, "batch", side_effect=self.batch))
        self.opened = self.enterContext(patch.object(studio, "load", side_effect=self.load))

    def batch(self, *args, **kwargs):
        self.stems["mix"] = sum(x for name, x in self.stems.items() if name != "mix")
        files = {name: {"path": name, "frames": len(x), "overFullScale": 0} for name, x in self.stems.items()}
        return {**self.main, "parts": self.parts, "backing": [{"track": "钢琴"}],
                "files": files, "mixMinusStems": {"peakDb": -130}}

    def load(self, path, origin=0, start=None, end=None):
        clip = studio.Clip(self.stems[path.name], origin)
        return clip if start is None else studio.Clip(clip.cut(start, end), start)

    def test_cue_only_call_has_its_own_balance_and_does_not_mask_itself(self):
        self.stems["主唱"][7*RATE:] = 0
        self.stems["回答"][:7*RATE] = 0
        self.stems["回答"][7*RATE+RATE//4:] = 0
        report = studio.rough(self.path, "delivery.json", mask=True, calls=True)
        first, main, cue = report["windows"]
        self.assertEqual(first["calls"], {})
        self.assertEqual(main["calls"], {})
        self.assertEqual(cue["active"], ["回答"])
        self.assertIsNone(cue["leadVsBacking"]["differenceLu"])
        self.assertNotIn("masking", cue)
        reply = cue["calls"]["回答"]
        self.assertAlmostEqual(reply["level"]["peakDb"], -33.98, delta=.02)
        self.assertAlmostEqual(reply["level"]["rmsDb"], -36.99, delta=.02)
        self.assertEqual(set(reply["vsBacking"]), set(cue["leadVsBacking"]))
        self.assertEqual(reply["vsBacking"]["seconds"], [7, 7.25])
        self.assertAlmostEqual(reply["vsBacking"]["differenceLu"], -3.52, delta=.02)
        self.assertEqual(reply["masking"]["withOtherVoices"], reply["masking"]["instrumental"])
        self.assertEqual(studio.missing_parts(report["batch"], report["windows"]), [])

    def test_calls_require_both_assignment_and_a_real_signal(self):
        self.parts.append({"track": "旁白", "role": "adlib", "phrases": ["P02"]})
        self.stems["旁白"] = .04 * self.tone
        self.stems["回答"][7*RATE:] = 1e-6
        self.stems["回答"][7*RATE] = .9
        report = studio.rough(self.path, "delivery.json", calls=True)
        first, second, cue = report["windows"]
        self.assertIn("回答", first["active"])
        self.assertEqual(first["calls"], {})
        self.assertEqual(set(second["calls"]), {"回答"})
        self.assertIn("旁白", second["active"])
        self.assertEqual(cue["calls"], {})
        self.assertNotIn("masking", second["calls"]["回答"])
        self.assertIsNone(report["maskReference"])

    def test_masked_calls_share_one_calibration_without_changing_legacy_fields(self):
        from unittest.mock import patch

        baseline = studio.rough(self.path, "delivery.json", mask=True)
        self.assertTrue(all("calls" not in row for row in baseline["windows"]))
        self.opened.reset_mock()
        with patch.object(studio.masking, "measure", wraps=studio.masking.measure) as measured:
            report = studio.rough(self.path, "delivery.json", mask=True, calls=True)
        self.assertEqual(measured.call_count, 10)
        self.assertEqual(len({item.args[3] for item in measured.call_args_list}), 1)
        self.assertEqual(sum(item.args[0].name == "mix" for item in self.opened.call_args_list), 1)
        self.assertEqual(report["maskReference"]["levelDbSpl"], 75)
        self.assertEqual(report["maskReference"], baseline["maskReference"])
        for row, old in zip(report["windows"], baseline["windows"], strict=True):
            self.assertEqual({k: v for k, v in row.items() if k != "calls"}, old)
        self.assertEqual(set(report["windows"][1]["calls"]["回答"]["masking"]),
                         {"instrumental", "withOtherVoices"})

    def test_overlapping_calls_exclude_only_the_target_from_each_masker(self):
        from unittest.mock import patch

        self.parts.extend([{"track": "插话", "role": "call", "phrases": ["P02"]},
                           {"track": "和声", "role": "harmony", "phrases": ["P02"]}])
        self.stems["插话"] = .04 * self.tone
        self.stems["和声"] = .05 * self.tone
        with patch.object(studio.masking, "measure", wraps=studio.masking.measure) as measured:
            report = studio.rough(self.path, "delivery.json", mask=True, calls=True)
        row = report["windows"][1]
        self.assertEqual(set(row["calls"]), {"回答", "插话"})
        for name, amp, other in (("回答", .02, .04), ("插话", .04, .02)):
            with self.subTest(track=name):
                entry = row["calls"][name]
                self.assertAlmostEqual(entry["level"]["peakDb"], 20*np.log10(amp), delta=.02)
                self.assertAlmostEqual(entry["vsBacking"]["differenceLu"], 20*np.log10(amp/.03), delta=.02)
                maskers = [np.max(abs(c.args[2].samples)) for c in measured.call_args_list
                           if c.args[4] == 6.75 and np.isclose(np.max(abs(c.args[1].samples)), amp)]
                np.testing.assert_allclose(sorted(maskers), [.03, .03 + .1 + .05 + other], atol=1e-6)
                mask = entry["masking"]
                self.assertGreater(mask["withOtherVoices"]["lostPhon"], mask["instrumental"]["lostPhon"])

    def test_short_cue_only_returns_call_level(self):
        self.cue["window"] = [7, 7.03]
        row = studio.rough(self.path, "delivery.json", mask=True, calls=True)["windows"][-1]
        reply = row["calls"]["回答"]
        self.assertAlmostEqual(reply["level"]["peakDb"], -33.98, delta=.02)
        self.assertIsNone(reply["vsBacking"])
        self.assertNotIn("masking", reply)

    def test_fractional_sixteenth_keeps_the_original_window_and_first_sample(self):
        from unittest.mock import patch

        # 115 BPM. The rounded edges enclose 6260 samples, the rounded duration is 6261.
        start, stop = 45/115, 60/115
        self.cue["window"] = [start, stop]
        with patch.object(studio.masking, "measure", wraps=studio.masking.measure) as measured:
            row = studio.rough(self.path, "delivery.json", mask=True, calls=True)["windows"][-1]
        self.assertEqual(row["window"], [start, stop])
        self.assertAlmostEqual(row["leadVsBacking"]["differenceLu"], 10.46, delta=.02)
        self.assertAlmostEqual(row["calls"]["回答"]["vsBacking"]["differenceLu"], -3.52, delta=.02)
        for call in measured.call_args_list[-4:]:
            self.assertEqual(call.args[4:6], (18783/RATE, 25043/RATE))
            for clip in call.args[1:3]:
                self.assertEqual(clip.start, 18783/RATE)
                self.assertEqual(len(clip.samples), 6260)

    def test_call_cannot_replace_a_missing_lead_in_a_main_window(self):
        self.stems["主唱"][6*RATE:] = 0
        with self.assertRaisesRegex(ValueError, "P02 主唱无有效信号"):
            studio.rough(self.path, "delivery.json", calls=True)

    def test_cli_calls_and_mask_are_independent_switches(self):
        from unittest.mock import patch

        for flags in ([], ["--calls"], ["--mask"], ["--calls", "--mask"]):
            with self.subTest(flags=flags):
                argv = ["studio", "rough", str(self.path), "delivery.json", *flags]
                with patch("sys.argv", argv), patch.object(studio, "write") as written:
                    studio.main()
                row = written.call_args.args[0]["windows"][1]
                self.assertEqual("calls" in row, "--calls" in flags)
                self.assertEqual("masking" in row, "--mask" in flags)
                if "--calls" in flags:
                    self.assertEqual("masking" in row["calls"]["回答"], "--mask" in flags)

    def test_silent_bed_during_active_call_frames_has_no_relative_level(self):
        # Of five P02 frames, the call occupies the first two and the bed the last two.
        self.stems["回答"][round(6.83 * RATE):7*RATE] = 0
        self.stems["钢琴"][round(6.75 * RATE):round(6.90 * RATE)] = 0
        original = studio.rough(self.path, "delivery.json")["windows"][1]
        row = studio.rough(self.path, "delivery.json", calls=True)["windows"][1]
        self.assertNotIn("calls", original)
        self.assertEqual(row["leadVsBacking"], original["leadVsBacking"])
        self.assertIsNotNone(row["leadVsBacking"]["differenceLu"])
        comparison = row["calls"]["回答"]["vsBacking"]
        self.assertEqual(comparison["active"], .4)
        for key in ("differenceLu", "bandsDb", "backingLouderShare"):
            self.assertIsNone(comparison[key], key)
