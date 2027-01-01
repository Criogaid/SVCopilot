"""用临时轨验证乐句核验的实际命令入口，不连接宿主。"""

import json
import math
import subprocess
import sys
import tempfile
import unittest
import wave
from functools import cached_property
from pathlib import Path
from xml.etree import ElementTree

from tools.phrase_audio import SCALE
from tools.phrase_plot import N, analyze, spectrum


class PhraseTests(unittest.TestCase):
    @cached_property
    def root(self) -> Path:
        return Path(self.enterContext(tempfile.TemporaryDirectory()))

    @cached_property
    def sound(self) -> dict[str, object]:
        return {"before": "a.json", "after": "b.json", "repeat": "aa.json", "tracks": {"主唱": "change"}}

    @cached_property
    def job(self) -> dict[str, object]:
        return {"intent": "保留歌词，检查左右叠唱", "range": [1, 1.1], "audio": self.sound}

    def save(self, name: str, doc: object):
        (self.root / name).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")

    def render(self, name: str, tracks: dict[str, tuple[int, int]]):
        files = {}
        for key, sample in tracks.items():
            filename = name + key + ".wav"
            files[key] = filename
            with wave.open(str(self.root / filename), "wb") as stream:
                stream.setparams((2, 3, 48000, 0, "NONE", "not compressed"))
                frame = b"".join(x.to_bytes(3, "little", signed=True) for x in sample)
                stream.writeframes(bytes(6 * 48000) + frame * 4800)
        self.save(name + ".json", files)

    def invoke(self, code: int, *opts: str):
        self.save("job.json", self.job)
        proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "tools.phrase_review",
                               str(self.root / "job.json"), *opts], text=True, encoding="utf-8",
                              capture_output=True, cwd=Path(__file__).resolve().parents[2], timeout=15)
        self.assertEqual(proc.returncode, code, proc.stderr or proc.stdout)
        return proc.stdout

    def run_job(self, code: int):
        return json.loads(self.invoke(code))

    def captured(self, delta: float = .065):
        groups, phones = [], {}
        for title, shift in [("主唱", 0), ("叠唱", delta)]:
            groups.append({"track": title, "name": title, "offset": 123,
                           "notes": [{"onset": 150, "pitch": 60, "duration": 60, "lyrics": "よ"}]})
            phones[title] = [{"onset": 27, "duration": 60, "phonemes": [
                {"symbol": "y", "start": 1 + shift, "end": 1.03 + shift},
                {"symbol": "o", "start": 1.03 + shift, "end": 1.12 + shift}]}]
        self.save("groups.json", {"groups": groups})
        self.save("phones.json", phones)
        self.job.update(groups="groups.json", phones="phones.json")

    def guard_fixture(self):
        self.sound["tracks"] = {"主唱": "change", "叠唱": "keep"}
        for name in ("a", "aa", "b"):
            self.render(name, {"主唱": (100, -100), "叠唱": (80, 80)})
            # A distant phrase outside the listening window.
            self.patch_frames(name, "主唱", 0.1, 480, 40)
        self.patch_frames("b", "主唱", 1.02, 1920, 900)

    def patch_frames(self, name, track, when, count, sample):
        value = sample.to_bytes(3, "little", signed=True)
        with (self.root / (name + track + ".wav")).open("r+b") as f:
            # The test writer uses a 44-byte PCM header. Only change the right channel.
            f.seek(44 + round(when * 48000) * 6 + 3)
            for _ in range(count):
                f.write(value)
                f.seek(3, 1)

    def protected(self, code):
        return json.loads(self.invoke(code, "--protect-outside", "1.02", "1.06"))

    def test_guard_checks_full_keep_and_both_sides_of_local_edit(self):
        self.guard_fixture()
        data = self.protected(0)["outside"]
        self.assertEqual(data["主唱"]["checkedFrames"], 52800 - 1920)
        self.assertEqual(data["叠唱"]["checkedFrames"], 52800)
        self.assertEqual(data["主唱"]["windows"], [])
        self.patch_frames("b", "主唱", .1, 480, 0)
        self.patch_frames("b", "主唱", 1.06, 10, 500)
        self.assertNotIn("outside", self.run_job(0))  # The phrase-only call cannot see the lost earlier sound.
        self.patch_frames("b", "叠唱", 1.03, 10, -80)
        data = self.protected(1)
        self.assertEqual(data["status"], "block")
        self.assertEqual([w["range"] for w in data["outside"]["主唱"]["windows"]],
                         [[.1, .12], [1.06, 1.08]])
        self.assertEqual(data["outside"]["叠唱"]["windows"][0]["range"], [1.02, 1.04])

    def test_guard_flags_unstable_baseline_and_keeps_repeat_tolerance(self):
        self.guard_fixture()
        self.patch_frames("aa", "主唱", 1, 960, 120)
        self.assertEqual(self.protected(1)["outside"]["主唱"]["status"], "review")
        self.patch_frames("aa", "主唱", 1, 960, -80)
        self.patch_frames("b", "主唱", 1, 960, -95)
        item = self.protected(0)["outside"]["主唱"]
        self.assertEqual(item["repeatDiffBlocks"], 1)
        self.assertFalse(item["windows"])

    def test_guard_rejects_aliased_files_incomplete_or_unaligned_exports(self):
        self.guard_fixture()
        self.invoke(2, "--protect-outside", "0.98", "1.06")
        self.invoke(2, "--protect-outside", "1.06", "1.06")
        self.sound["origin"] = 0.01
        self.invoke(2, "--protect-outside", "1.02", "1.06")
        del self.sound["origin"]
        self.sound["repeat"] = "a.json"
        self.invoke(2, "--protect-outside", "1.02", "1.06")
        del self.sound["repeat"]
        self.invoke(2, "--protect-outside", "1.02", "1.06")
        self.sound["repeat"] = "aa.json"
        self.job["range"] = [1, 1.06]
        path = self.root / "b主唱.wav"
        path.write_bytes(path.read_bytes()[:-6])
        self.invoke(2, "--protect-outside", "1.02", "1.06")
        with wave.open(str(path), "wb") as f:
            f.setparams((2, 3, 48000, 0, "NONE", ""))
            f.writeframes(bytes(6 * 54000))
        self.invoke(2, "--protect-outside", "1.02", "1.06")

    def test_guard_cannot_approve_an_inactive_target(self):
        self.captured()
        self.job["range"] = [.2, .8]
        for name in ("a", "aa", "b"):
            self.render(name, {"主唱": (0, 0)})
        result = json.loads(self.invoke(1, "--protect-outside", ".3", ".6"))
        self.assertEqual(result["outside"]["主唱"]["status"], "pass")
        self.assertEqual(result["status"], "not_applicable")

    def test_guard_rejects_change_during_scan(self):
        from unittest.mock import patch
        from tools import phrase_review

        self.guard_fixture()
        self.save("job.json", self.job)
        original = phrase_review.protected_audio

        def scan(*args):
            result = original(*args)
            with (self.root / "a主唱.wav").open("ab") as f:
                f.write(b"changed")
            return result

        with patch.object(phrase_review, "protected_audio", side_effect=scan):
            with self.assertRaisesRegex(ValueError, "发生变化"):
                phrase_review.review(self.root / "job.json", protect_outside=(1.02, 1.06))

    def test_panned_part_and_untouched_lead(self):
        self.sound["tracks"] = {"主唱": "keep", "叠唱": "change"}
        for name, side in [("a", (75, -80)), ("aa", (74, -81)), ("b", (-80, 75))]:
            self.render(name, {"主唱": (101, -101), "叠唱": side})
        self.assertEqual(self.run_job(0)["status"], "pass")

    def test_repeat_jitter_is_not_evidence_of_a_change(self):
        for name, x in [("a", 30000), ("aa", 30020), ("b", 30007)]:
            self.render(name, {"主唱": (x, -x)})
        self.assertEqual(self.run_job(1)["status"], "review")
        self.sound["tracks"] = {"主唱": "keep"}
        self.assertEqual(self.run_job(0)["status"], "pass")

    def test_conflicting_control_renders_do_not_clear_a_changed_protected_stem(self):
        for name, x in [("a", 2000), ("aa", -2000), ("b", 600)]:
            self.render(name, {"主唱": (x, x)})
        self.sound["tracks"] = {"主唱": "keep"}
        self.assertEqual(self.run_job(1)["status"], "review")

    def test_lost_vocal_blocks_even_without_a_repeat(self):
        del self.sound["repeat"]
        self.render("a", {"主唱": (2000, 2000)})
        self.render("b", {"主唱": (0, 0)})
        self.assertEqual(self.run_job(1)["status"], "block")


    def test_unintended_change_blocks(self):
        for name, x in [("a", 100), ("aa", 100), ("b", 900)]:
            self.render(name, {"主唱": (x, x)})
        self.sound["tracks"] = {"主唱": "keep"}
        self.assertEqual(self.run_job(1)["status"], "block")

    def test_unverified_repeat_and_silent_track_never_pass(self):
        del self.sound["repeat"]
        self.render("a", {"主唱": (100, 75)})
        self.render("b", {"主唱": (500, 100)})
        self.assertEqual(self.run_job(1)["status"], "review")
        self.render("a", {"主唱": (0, 0)})
        self.render("b", {"主唱": (0, 0)})
        self.captured()
        self.assertEqual(self.run_job(1)["status"], "block")
        self.job["range"] = [0.2, 0.8]
        self.assertEqual(self.run_job(1)["status"], "not_applicable")

    def test_intentional_offsets_are_not_held_to_a_global_limit(self):
        del self.job["audio"]
        self.captured()
        rule = {"lead": "主唱", "part": "叠唱", "maxMs": 15}
        self.job["timing"] = [rule]
        report = self.run_job(1)
        self.assertEqual(report["timing"][0]["maxAbsMs"], 65)
        self.assertEqual(report["status"], "block")
        del rule["maxMs"]
        self.assertEqual(self.run_job(0)["timing"][0]["status"], "observed")

    def test_second_render_can_be_the_closer_reference(self):
        for name, x in [("a", 30000), ("aa", 30200), ("b", 30201)]:
            self.render(name, {"主唱": (x, -x)})
        self.sound["tracks"] = {"主唱": "keep"}
        self.assertEqual(self.run_job(0)["status"], "pass")
        self.sound["tracks"] = {"主唱": "change"}
        self.assertEqual(self.run_job(1)["status"], "review")

    def test_range_origin_is_applied_to_all_stems(self):
        for name, x in [("a", 600), ("aa", 600), ("b", 1200)]:
            self.render(name, {"主唱": (x, -x)})
        self.job["range"] = [100.5, 100.6]
        self.sound["origin"] = 99.5
        self.assertEqual(self.run_job(0)["status"], "pass")

    def test_before_and_after_cannot_reuse_one_render(self):
        self.render("a", {"主唱": (25, 25)})
        self.sound["after"] = "a.json"
        del self.sound["repeat"]
        self.invoke(2)

    def test_rejects_wrong_capture_and_typo(self):
        del self.job["audio"]
        self.captured()
        self.job["timing"] = [{"lead": "主唱", "part": "叠唱", "mxMs": 10}]
        self.invoke(2)
        self.job["timing"] = [{"lead": "主唱", "part": "叠唱"}]
        notes = json.loads((self.root / "phones.json").read_text(encoding="utf-8"))
        notes["叠唱"][0]["onset"] += 1
        self.save("phones.json", notes)
        self.invoke(2)

    def test_missing_groups_on_a_sampled_track_cannot_look_like_a_rest(self):
        self.captured()
        del self.job["audio"]
        self.job["timing"] = [{"lead": "主唱", "part": "叠唱"}]
        groups = json.loads((self.root / "groups.json").read_text(encoding="utf-8"))
        groups["groups"].append(dict(groups["groups"][0], name="下句"))
        self.save("groups.json", groups)
        self.invoke(2)


    def test_short_range_and_duplicate_baseline_fail(self):
        for name in ("a", "aa", "b"):
            self.render(name, {"主唱": (-100, 150)})
        self.job["range"] = [1, 2]
        self.invoke(2)
        self.job["range"] = [1, 1.1]
        self.sound["repeat"] = "a.json"
        self.invoke(2)

    def test_one_bit_does_not_prove_a_change(self):
        for name, x in [("a", 30000), ("aa", 30000), ("b", 30001)]:
            self.render(name, {"主唱": (x, -x)})
        self.assertEqual(self.run_job(1)["status"], "review")

    def test_strict_alignment_without_attacks_cannot_pass_with_an_audio_change(self):
        self.captured()
        self.job["range"] = [1.07, 1.1]
        self.job["timing"] = [{"lead": "主唱", "part": "叠唱", "maxMs": 15}]
        for name, x in [("a", 200), ("aa", 200), ("b", 500)]:
            self.render(name, {"主唱": (x, -x)})
        result = self.run_job(1)
        self.assertEqual(result["timing"][0]["status"], "not_applicable")
        self.assertEqual(result["status"], "review")

    def test_missing_stem_cannot_borrow_lyrics_from_another_track(self):
        self.captured()
        self.job["timing"] = [{"lead": "主唱", "part": "叠唱"}]
        self.sound["tracks"] = {"和声": "change"}
        for name, x in [("a", 200), ("aa", 200), ("b", 500)]:
            self.render(name, {"和声": (x, x)})
        self.invoke(2, "--plot", "和声", str(self.root / "wrong.svg"))

    def test_opposite_stereo_channels_retain_tone_and_level(self):
        tone = [round(SCALE * .5 * math.sin(2 * math.pi * 32 * i / N)) for i in range(N)]
        stereo = [x for sample in tone for x in (sample, -sample)]
        power = spectrum(stereo, 0)
        self.assertEqual(power.index(max(power)) + 1, 32)
        self.assertAlmostEqual(max(power), .25)
        levels, widths, _ = analyze(stereo * 3)
        self.assertAlmostEqual(levels[len(levels) // 2], 10 * math.log10(.125), places=5)
        center = widths[len(widths) // 2]
        self.assertTrue(center is not None and center > 0)

    def test_svg_uses_the_declared_track_and_escapes_lyrics(self):
        self.captured()
        self.job["intent"] = "a < b & c"
        for name, x in [("a", 2000000), ("aa", 2000000), ("b", 4000000)]:
            self.render(name, {"主唱": (x, -x)})
        path = self.root / "words.svg"
        self.invoke(0, "--plot", "主唱", str(path))
        root = ElementTree.parse(path).getroot()
        self.assertIn("よ", list(root.itertext()))
        self.assertIn("y", list(root.itertext()))
        self.assertIn(self.job["intent"], list(root.itertext()))
        self.assertEqual(len(root.findall(".//{*}image")), 2)
        self.invoke(2, "--plot", "主唱", str(path))
        self.invoke(2, "--plot", "叠唱", str(self.root / "other.svg"))
