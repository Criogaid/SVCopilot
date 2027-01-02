"""在干净的 Python 子进程中检查音频入口，避免测试套件预加载依赖。"""

import json
import subprocess
import sys
import unittest
from importlib.util import find_spec
from pathlib import Path
from tempfile import TemporaryDirectory

PROBE = """\
import runpy, sys
blocked = set(sys.argv[1].split())
sys.argv = sys.argv[2:]
try:
    runpy.run_module(sys.argv[0], run_name="__main__")
finally:
    if loaded := blocked.intersection(sys.modules):
        raise AssertionError(f"额外加载了 {sorted(loaded)}")
"""


class AudioImportTests(unittest.TestCase):
    def command(self, module, *args, flags=()):
        blocked = ("scipy soundfile torch torchaudio torchcrepe onnxruntime tools.audio.common "
                   "tools.audio.voice_response tools.audio.voice_features tools.audio.diction tools.audio.reference_prep")
        if "--help" in args:
            blocked += " numpy"
        run = subprocess.run([sys.executable, "-X", "utf8", *flags, "-c", PROBE, blocked, f"tools.audio.{module}", *args],
                             cwd=Path(__file__).resolve().parents[2], capture_output=True, encoding="utf-8", timeout=30)
        self.assertEqual(run.returncode, 0, run.stderr)
        return run.stdout

    def test_help_needs_only_the_standard_library(self):
        for module, option in (("voice_estimate", "--midi"), ("words", "--old")):
            for flags in ((), ("-S",)):
                with self.subTest(module=module, flags=flags):
                    self.assertIn(option, self.command(module, "--help", flags=flags))

    @unittest.skipUnless(find_spec("numpy"), "插值需要 NumPy")
    def test_estimate_uses_no_audio_or_recognizer(self):
        from tools.tests.test_voice_estimate import REPORT

        with TemporaryDirectory() as folder:
            path = Path(folder) / "响应.json"
            path.write_text(json.dumps(REPORT), encoding="utf-8")
            report = self.command("voice_estimate", path, "loudness=4", "--midi", "72", "63", "60")
        self.assertEqual([row["change"]["levelDb"] for row in json.loads(report)["estimates"]], [8, 5.75, 5])
        self.assertIn('"levelDb": [2, 4]', report)

    @unittest.skipUnless(find_spec("onnxruntime"), "假识别器需要 onnxruntime")
    def test_words_loads_the_recognizer_once_for_both_takes(self):
        from tools.tests.audio_fixtures import AUDIO, RATE, cli, harmonic, phoneme_network, timing

        if not AUDIO:
            self.skipTest("需要 tuning/.venv 音频环境")
        import soundfile as sf

        from tools.audio import diction, words

        diction.recognizer.cache_clear()
        self.addCleanup(diction.recognizer.cache_clear)
        with TemporaryDirectory() as folder:
            root = Path(folder)
            audio = root / "主唱.wav"
            sf.write(audio, harmonic(440), RATE, subtype="FLOAT")
            _, groups, _, phones, *_ = timing(root, 0.79)
            with phoneme_network(root):
                report = cli(words, audio, *timing(root), "--old", audio, groups, phones)
        self.assertEqual(diction.recognizer.cache_info().misses, 1)
        self.assertEqual(report["clarity"]["phones"], 2)
        self.assertEqual(report["versusOld"]["comparedWords"], 1)
        self.assertEqual(report["versusOld"]["worse"], [])
        self.assertIs(words.BAND, words.BAND)
