"""Exercise the blind pack CLI with synthetic PCM only."""

import json
import subprocess
import sys
import tempfile
import unittest
import wave
from functools import cached_property
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / ".agents/skills/sv2-render-review/scripts/blind_pack.py"


class BlindPackTests(unittest.TestCase):
    @cached_property
    def root(self) -> Path:
        return Path(self.enterContext(tempfile.TemporaryDirectory()))

    @property
    def output(self) -> Path:
        return self.root / "pack"

    @property
    def a(self) -> Path:
        return self.root / "first.wav"

    @property
    def b(self) -> Path:
        return self.root / "second.wav"

    def write(self, path: Path, value: int, channels: int = 2, width: int = 3, rate: int = 48000) -> bytes:
        data = bytes(range(value, value + 20 * channels * width))
        with wave.open(str(path), "wb") as dest:
            dest.setparams((channels, width, rate, 0, "NONE", "not compressed"))
            dest.writeframes(data)
        return data

    def invoke(
        self, *extra: str, second: Path | None = None, start: str = "10.0001", end: str = "10.0003", code: int = 0
    ):
        result = subprocess.run(
            [
                sys.executable,
                "-X",
                "utf8",
                SCRIPT,
                self.a,
                second or self.b,
                self.output,
                "--origin",
                "10",
                "--range",
                start,
                end,
                *extra,
            ],
            check=False,
            capture_output=True,
            encoding="utf-8",
        )
        self.assertEqual(result.returncode, code, result.stderr)
        if code:
            self.assertIn("error:", result.stderr)

    def test_repeat_is_identical_and_key_stays_private(self):
        data = {"A": self.write(self.a, 1), "B": self.write(self.b, 42)}
        self.invoke("--repeat")
        key = json.loads((self.output / "key.json").read_text(encoding="utf-8"))
        public = self.output / "public"
        names = {"01.wav", "02.wav", "03.wav"}
        self.assertEqual(set(key["clips"]), names)
        self.assertEqual({p.name for p in public.iterdir()}, names)
        self.assertEqual(set(key["clips"].values()), {"A", "B"})
        for name, label in key["clips"].items():
            with wave.open(str(public / name), "rb") as src:
                self.assertEqual(src.getparams()[:4], (2, 3, 48000, 9))
                self.assertEqual(src.readframes(9), data[label][5 * 6 : 14 * 6])

    def test_mono_pair_and_no_overwrite(self):
        for path in (self.a, self.b):
            self.write(path, 1, channels=1, width=2)
        self.invoke()
        self.assertEqual(len(list((self.output / "public").iterdir())), 2)
        key = self.output / "key.json"
        previous = key.read_bytes()
        self.invoke("--repeat", code=2)
        self.assertEqual(key.read_bytes(), previous)

    def write_frames(self, path: Path, width: int, frame: tuple[int, ...]) -> bytes:
        raw = b"".join(x.to_bytes(width, "little", signed=True) for x in frame)
        with wave.open(str(path), "wb") as dest:
            dest.setparams((len(frame), width, 48000, 0, "NONE", "not compressed"))
            dest.writeframes(bytes(len(raw) * 5) + raw * 9 + bytes(len(raw) * 6))
        return raw * 9

    def test_matched_stereo_keeps_balance_and_sources(self):
        self.write_frames(self.a, 3, (-8000000, 4000000))
        quiet = self.write_frames(self.b, 3, (-4000000, 2000000))
        originals = [p.read_bytes() for p in (self.a, self.b)]
        self.invoke("--match-rms", "--repeat")
        key = json.loads((self.output / "key.json").read_text(encoding="utf-8"))
        self.assertTrue(key["match_rms"])
        self.assertAlmostEqual(key["gain_db"]["A"], -6.0206, places=4)
        self.assertEqual(key["gain_db"]["B"], 0)
        self.assertEqual([p.read_bytes() for p in (self.a, self.b)], originals)
        self.assertEqual(len(key["clips"]), 3)
        for name in key["clips"]:
            with wave.open(str(self.output / "public" / name), "rb") as src:
                self.assertEqual(src.readframes(9), quiet)

    def test_mono_match_uses_window_energy_not_peak(self):
        self.write_frames(self.a, 2, (-1000,))
        with wave.open(str(self.b), "wb") as dest:
            dest.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
            dest.writeframes(bytes(10) + (6000).to_bytes(2, "little") + bytes(16))
        self.invoke("--match-rms")
        key = json.loads((self.output / "key.json").read_text(encoding="utf-8"))
        name = next(name for name, label in key["clips"].items() if label == "B")
        with wave.open(str(self.output / "public" / name), "rb") as src:
            self.assertEqual(src.readframes(9), (3000).to_bytes(2, "little") + bytes(16))

    def test_matching_rejects_silence_after_rounding_before_publication(self):
        for path, data in ((self.a, b"\x64\x00" * 100), (self.b, b"\x01" + bytes(199))):
            with wave.open(str(path), "wb") as dest:
                dest.setparams((1, 2, 48000, 0, "NONE", "not compressed"))
                dest.writeframes(data)
        end = str(10 + 100 / 48000)
        self.invoke("--match-rms", start="10", end=end, code=2)
        self.assertFalse(self.output.exists())
        self.invoke(start="10", end=end)

    def test_silent_window_only_rejected_for_matching(self):
        self.write_frames(self.a, 3, (0, 0))
        self.write(self.b, 42)
        self.invoke("--match-rms", code=2)
        self.assertFalse(self.output.exists())
        self.invoke()

    def test_bad_windows_leave_no_pack(self):
        self.write(self.a, 1)
        self.write(self.b, 42)
        for start, end in [
            ("9", "10"),
            ("nan", "11"),
            ("10", "inf"),
            ("10", "10.000001"),
            ("10", "11"),
            ("10.0003", "10.0002"),
        ]:
            with self.subTest(start=start, end=end):
                self.invoke(start=start, end=end, code=2)
                self.assertFalse(self.output.exists())

    def test_mismatched_or_truncated_input(self):
        self.write(self.a, 1)
        for options in ({"rate": 44100}, {"width": 2}, {"channels": 1}):
            with self.subTest(options=options):
                self.write(self.b, 1, **options)
                self.invoke(code=2)
                self.assertFalse(self.output.exists())
        self.write(self.b, 1)
        self.b.write_bytes(self.b.read_bytes()[:-60])
        self.invoke(code=2)
        self.assertFalse(self.output.exists())

    def test_same_input(self):
        self.write(self.a, 1)
        self.invoke(second=self.a, code=2)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
