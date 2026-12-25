"""用临时分轨验证乐句测量和命令行输入，不连接宿主。"""

import json
import math
import struct
import subprocess
import sys
import tempfile
import unittest
import wave
from functools import cached_property
from pathlib import Path
from xml.etree import ElementTree

from tools.phrase_audio import SCALE, clip
from tools.phrase_plot import N, analyze, spectrum
from tools.phrase_review import review


def chunk(name: bytes, body: bytes) -> bytes:
    return struct.pack("<4sI", name, len(body)) + body + bytes(len(body) % 2)


def wav(*chunks: bytes) -> bytes:
    return chunk(b"RIFF", b"WAVE" + b"".join(chunks))


def fmt_chunk(kind: int, bits: int, *, extensible: bool = False, channels: int = 2, rate: int = 48000) -> bytes:
    width = channels * bits // 8
    body = struct.pack("<HHIIHH", 0xFFFE if extensible else kind, channels, rate, rate * width, width, bits)
    if extensible:
        # 扩展长度、有效位数、左右声道掩码和子格式 GUID。
        body += struct.pack("<HHII", 22, bits, 3, kind) + bytes.fromhex("0000 1000 8000 00aa00389b71")
    return chunk(b"fmt ", body)


class PhraseTests(unittest.TestCase):
    @cached_property
    def root(self) -> Path:
        return Path(self.enterContext(tempfile.TemporaryDirectory()))

    @cached_property
    def sound(self) -> dict[str, object]:
        return {"before": "a.json", "after": "b.json", "repeat": "aa.json", "tracks": ["主唱"]}

    @cached_property
    def job(self) -> dict[str, object]:
        return {"range": [1, 1.1], "audio": self.sound}

    def save(self, name: str, doc: object) -> Path:
        path = self.root / name
        path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        return path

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
        path = self.save("job.json", self.job)
        proc = subprocess.run([sys.executable, "-X", "utf8", "-m", "tools.phrase_review", str(path), *opts],
                              text=True, encoding="utf-8", capture_output=True,
                              cwd=Path(__file__).resolve().parents[2], timeout=15)
        self.assertEqual(proc.returncode, code, proc.stderr or proc.stdout)
        if code == 2:
            self.assertTrue(proc.stderr.strip())
        return proc.stdout

    def run_job(self):
        return json.loads(self.invoke(0))

    def captured(self, delta: float = .065, lead_lyric: str = "よ"):
        groups, phones = [], {}
        for title, shift, lyric in [("主唱", 0, lead_lyric), ("叠唱", delta, "よ")]:
            groups.append({"track": title, "name": title, "offset": 123,
                           "notes": [{"onset": 150, "pitch": 60, "duration": 60, "lyrics": lyric}]})
            phones[title] = [{"onset": 27, "duration": 60, "phonemes": [
                {"symbol": "y", "start": 1 + shift, "end": 1.03 + shift},
                {"symbol": "o", "start": 1.03 + shift, "end": 1.12 + shift}]}]
        self.save("groups.json", {"groups": groups})
        self.save("phones.json", phones)
        self.job.update(groups="groups.json", phones="phones.json")

    def test_clip_reads_the_same_stereo_frames_from_pcm_and_float(self):
        samples = (11, -22, -SCALE, SCALE - 1, -257, 1, 33, -44)
        pcm = chunk(b"data", b"".join(x.to_bytes(3, "little", signed=True) for x in samples))
        floats = chunk(b"data", struct.pack("<8f", *(x / SCALE for x in samples)))
        path = self.root / "clip.wav"
        for layout, contents, code in (
            ("PCM", wav(fmt_chunk(1, 24), pcm), "i"),
            ("host float", wav(chunk(b"JUNK", bytes(52)), fmt_chunk(3, 32), floats), "d"),
            ("extensible PCM", wav(fmt_chunk(1, 24, extensible=True), pcm), "i"),
            ("extensible float", wav(fmt_chunk(3, 32, extensible=True), chunk(b"odd ", b"abc"), floats), "d"),
        ):
            with self.subTest(layout=layout):
                path.write_bytes(contents)
                actual = clip(path, 1, 3)
                self.assertEqual(actual.typecode, code)
                self.assertEqual(tuple(actual), samples[2:6])

    def test_clip_rejects_invalid_wav(self):
        path = self.root / "bad.wav"
        fmt = fmt_chunk(3, 32)
        extended = fmt_chunk(3, 32, extensible=True)
        frame = chunk(b"data", bytes(8))
        valid = wav(fmt, frame)
        for problem, contents in (
            ("not RIFF", b"FORM" + valid[4:]),
            ("not WAVE", valid.replace(b"WAVE", b"AVI ")),
            ("missing fmt", wav(frame)),
            ("missing data", wav(fmt)),
            ("short fmt", wav(chunk(b"fmt ", bytes(14)), frame)),
            ("short extensible fmt", wav(chunk(b"fmt ", extended[8:-1]), frame)),
            ("16-bit PCM", wav(fmt_chunk(1, 16), chunk(b"data", bytes(4)))),
            ("mono", wav(fmt_chunk(3, 32, channels=1), frame)),
            ("wrong rate", wav(fmt_chunk(3, 32, rate=44100), frame)),
            ("truncated data", valid[:-1]),
            ("NaN", wav(fmt, chunk(b"data", struct.pack("<ff", 0, math.nan)))),
            ("infinity", wav(fmt, chunk(b"data", struct.pack("<ff", math.inf, 0)))),
        ):
            with self.subTest(problem=problem):
                path.write_bytes(contents)
                with self.assertRaises(ValueError):
                    clip(path, 0, 1)

    def test_cli_preserves_float_levels_above_full_scale_and_below_one_pcm_step(self):
        del self.sound["repeat"]
        self.job["range"] = [0, 1 / 48000]
        quiet = .5 / SCALE
        for name, level in [("a", 1.5), ("b", -quiet)]:
            path = self.root / f"{name}.wav"
            path.write_bytes(wav(fmt_chunk(3, 32), chunk(b"data", struct.pack("<ff", level, -level))))
            self.save(f"{name}.json", {"主唱": path.name})
        track = self.run_job()["audio"]["主唱"]
        self.assertEqual(track["rms"], {"before": 1.5, "after": quiet, "repeat": None})
        self.assertEqual(track["difference"], {"peak": 1.5 + quiet, "rms": 1.5 + quiet})

        (self.root / "b.wav").write_bytes(b"not a WAV file")
        self.invoke(2)

    def test_panned_part_and_untouched_lead(self):
        self.sound["tracks"] = ["主唱", "叠唱"]
        for name, side in [("a", (75, -80)), ("aa", (74, -81)), ("b", (-80, 75))]:
            self.render(name, {"主唱": (101, -101), "叠唱": side})
        audio = self.run_job()["audio"]
        self.assertEqual(set(audio), {"主唱", "叠唱"})
        lead, part = audio["主唱"], audio["叠唱"]
        self.assertEqual(lead["rms"], dict.fromkeys(("before", "after", "repeat"), 101 / SCALE))
        self.assertEqual(lead["difference"], {"peak": 0, "rms": 0})
        self.assertEqual(part["rms"]["before"], part["rms"]["after"])
        self.assertEqual(part["difference"], {"peak": 155 / SCALE, "rms": 155 / SCALE})

    def test_repeat_reports_all_three_pairwise_differences(self):
        for name, x in [("a", 2000), ("aa", -2100), ("b", -2099)]:
            self.render(name, {"主唱": (x, -x)})
        self.assertEqual(self.run_job()["audio"]["主唱"], {
            "active": None,
            "rms": {"before": 2000 / SCALE, "after": 2099 / SCALE, "repeat": 2100 / SCALE},
            "difference": {"peak": 4099 / SCALE, "rms": 4099 / SCALE},
            "repeatDifference": {"peak": 4100 / SCALE, "rms": 4100 / SCALE},
            "fromRepeat": {"peak": 1 / SCALE, "rms": 1 / SCALE},
        })

    def test_levels_and_differences_without_a_repeat(self):
        del self.sound["repeat"]
        self.render("a", {"主唱": (100, -700)})
        self.render("b", {"主唱": (0, 0)})
        self.assertEqual(self.run_job(), {
            "range": [1, 1.1],
            "activeTracks": None,
            "audio": {"主唱": {
                "active": None,
                "rms": {"before": 500 / SCALE, "after": 0, "repeat": None},
                "difference": {"peak": 700 / SCALE, "rms": 500 / SCALE},
                "repeatDifference": None,
                "fromRepeat": None,
            }},
            "timing": [],
        })

    def test_silent_tracks_report_activity_from_phonemes(self):
        self.captured()
        del self.sound["repeat"]
        self.sound["tracks"] = ["主唱", "叠唱"]
        for name in ("a", "b"):
            self.render(name, {"主唱": (0, 0), "叠唱": (0, 0)})
        for bounds, active in [([1, 1.05], ["主唱"]), ([0.2, 0.8], [])]:
            with self.subTest(bounds=bounds):
                self.job["range"] = bounds
                report = self.run_job()
                self.assertEqual(report["activeTracks"], active)
                for name in ("主唱", "叠唱"):
                    track = report["audio"][name]
                    self.assertIs(track["active"], name in active)
                    self.assertEqual(track["rms"], {"before": 0, "after": 0, "repeat": None})
                    self.assertEqual(track["difference"], {"peak": 0, "rms": 0})

    def test_timing_reports_signed_offsets_and_absolute_maximum(self):
        del self.job["audio"]
        rule = {"lead": "主唱", "part": "叠唱"}
        self.job["timing"] = [rule]
        for delta_ms in (65, -25):
            with self.subTest(delta_ms=delta_ms):
                self.captured(delta=delta_ms / 1000)
                self.assertEqual(self.run_job(), {
                    "range": [1, 1.1],
                    "activeTracks": ["主唱", "叠唱"],
                    "audio": {},
                    "timing": [{
                        **rule, "maxAbsMs": abs(delta_ms), "unmatchedOnsets": [],
                        "attacks": [{"at": 1, "lyric": "よ", "symbol": "y", "deltaMs": delta_ms}],
                    }],
                })

    def test_different_lyrics_report_the_unmatched_project_onset(self):
        del self.job["audio"]
        self.captured(lead_lyric="は")
        rule = {"lead": "主唱", "part": "叠唱"}
        self.job["timing"] = [rule]
        self.assertEqual(self.run_job()["timing"], [
            {**rule, "maxAbsMs": None, "unmatchedOnsets": [150], "attacks": []},
        ])

    def test_range_origin_is_applied_to_all_stems(self):
        self.sound["tracks"] = ["主唱", "叠唱"]
        for name, x in [("a", 600), ("aa", 700), ("b", 1200)]:
            self.render(name, {"主唱": (x, -x), "叠唱": (2 * x, -2 * x)})
        self.job["range"] = [100.5, 100.6]
        self.sound["origin"] = 99.5
        report = self.run_job()
        self.assertEqual(report["range"], [100.5, 100.6])
        self.assertEqual(report["audio"]["主唱"]["rms"], {
            "before": 600 / SCALE, "after": 1200 / SCALE, "repeat": 700 / SCALE,
        })
        self.assertEqual(report["audio"]["叠唱"]["rms"], {
            "before": 1200 / SCALE, "after": 2400 / SCALE, "repeat": 1400 / SCALE,
        })

    def test_before_and_after_cannot_reuse_one_render(self):
        self.render("a", {"主唱": (25, 25)})
        self.sound["after"] = "a.json"
        del self.sound["repeat"]
        self.invoke(2)

    def test_rejects_obsolete_job_fields(self):
        self.captured()
        del self.job["audio"]
        rule = {"lead": "主唱", "part": "叠唱"}
        self.job["timing"] = [rule]
        for extra in ({"intent": "检查叠唱"}, {"timing": [{**rule, "maxMs": 15}]}):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                review(self.save("job.json", {**self.job, **extra}))

    def test_rejects_invalid_audio_tracks(self):
        for name in ("a", "aa", "b"):
            self.render(name, {"主唱": (100, -100)})
        for tracks in ({"主唱": "change"}, "主唱", [], [""], ["主唱", 1], ["主唱", "主唱"]):
            with self.subTest(tracks=tracks), self.assertRaisesRegex(ValueError, r"audio\.tracks"):
                self.sound["tracks"] = tracks
                review(self.save("job.json", self.job))

    def test_requires_audio_or_at_least_one_timing_pair(self):
        for job in ({"range": [1, 1.1]}, {"range": [1, 1.1], "timing": []}):
            with self.subTest(job=job), self.assertRaises(ValueError):
                review(self.save("job.json", job))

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

    def test_audio_difference_is_measured_even_when_no_attacks_are_in_range(self):
        self.captured()
        self.job["range"] = [1.07, 1.1]
        rule = {"lead": "主唱", "part": "叠唱"}
        self.job["timing"] = [rule]
        for name, x in [("a", 200), ("aa", 200), ("b", 500)]:
            self.render(name, {"主唱": (x, -x)})
        report = self.run_job()
        self.assertEqual(report["timing"], [{**rule, "maxAbsMs": None, "unmatchedOnsets": [], "attacks": []}])
        self.assertEqual(report["audio"]["主唱"]["difference"], {"peak": 300 / SCALE, "rms": 300 / SCALE})

    def test_missing_stem_cannot_borrow_lyrics_from_another_track(self):
        self.captured()
        self.job["timing"] = [{"lead": "主唱", "part": "叠唱"}]
        self.sound["tracks"] = ["和声"]
        for name, x in [("a", 200), ("aa", 200), ("b", 500)]:
            self.render(name, {"和声": (x, x)})
        self.assertIsNone(self.run_job()["audio"]["和声"]["active"])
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
        lyric = "よ < り & そ"
        self.captured(lead_lyric=lyric)
        for name, x in [("a", 2000000), ("aa", 2000000), ("b", 4000000)]:
            self.render(name, {"主唱": (x, -x)})
        path = self.root / "words.svg"
        self.invoke(0, "--plot", "主唱", str(path))
        root = ElementTree.parse(path).getroot()
        labels = list(root.itertext())
        self.assertIn(lyric, labels)
        self.assertIn("y", labels)
        self.assertNotIn("请结合清晰度与演唱意图判断", "".join(labels))
        self.assertEqual(len(root.findall(".//{*}image")), 2)
        self.invoke(2, "--plot", "主唱", str(path))
        self.invoke(2, "--plot", "叠唱", str(self.root / "other.svg"))
