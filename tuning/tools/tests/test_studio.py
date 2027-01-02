"""Studio planning and paired audition on local, non-musical test fixtures."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools import blind_pack, studio
from tools.tests.test_production import EXAMPLE, TUNING


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.doc = json.loads((EXAMPLE / "studio.json").read_text(encoding="utf-8"))
        self.plan = json.loads((EXAMPLE / "performance.json").read_text(encoding="utf-8"))

    def test_sheet_is_reproducible(self):
        result = subprocess.run([sys.executable, "-B", "-X", "utf8", TUNING / "scripts/review.py",
                                 "--studio", EXAMPLE / "studio.json", "--sheet"],
                                cwd=self.root, capture_output=True, encoding="utf-8", check=True)
        self.assertEqual(result.stdout.strip(), (EXAMPLE / "PRODUCTION.md").read_text(encoding="utf-8").strip())
        self.assertIn("P02", result.stdout)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_sheet_distinguishes_incomplete_trial_listening_from_a_heard_excerpt(self):
        state = studio.studio(EXAMPLE / "studio.json")
        state["vocal"].update(unheard=["P02"], joins=[], measured_trials={"P02": ["trial"]},
                              observations=dict(file="production.observations.json", feedback=[], issues=[],
                                                heard=[dict(version="r01", track="mix", listener="user",
                                                            window=[4.25, 4.75], question="收音", finding="只听了半秒")]))
        sheet = studio.sheet(state)
        self.assertIn("主表中尚未完整实听的动作 1 个", sheet)
        self.assertIn("只听了半秒", sheet)

    def test_init_only_creates_an_empty_new_song(self):
        for invalid in ("..", "foo/bar", ".", "foo\\bar", "C:foo"):
            with self.assertRaises(ValueError):
                studio.init_song(self.root, invalid, "标题")
        folder = studio.init_song(self.root, "新歌", "标题")
        self.assertEqual({p.name for p in folder.iterdir() if p.is_dir()}, set(studio.FOLDERS))
        self.assertTrue(all(not list((folder / name).iterdir()) for name in studio.FOLDERS))
        result = subprocess.run([sys.executable, "-B", "-X", "utf8", TUNING / "scripts/review.py",
                                 "--studio", folder / "studio.json", "--sheet"],
                                capture_output=True, encoding="utf-8", check=True)
        self.assertEqual(result.stdout, (folder / "PRODUCTION.md").read_text(encoding="utf-8"))
        self.assertIn("DRAFT", result.stdout)
        with self.assertRaises(FileExistsError):
            studio.init_song(self.root, "新歌", "不能覆盖")

    def test_participation_and_ownership(self):
        self.assertEqual(studio.arrangement(self.plan, self.doc)["回答"]["C1"], "P02")
        lead, reply = self.doc["parts"]
        for update, error in [({"phrases": ["other"]}, "越界"), ({"track": lead["track"]}, "重复"),
                              ({"role": "harmony"}, "和弦"), ({"role": "lead"}, "主线"),
                              ({"role": "double", "performance": "solo"}, "独立")]:
            with self.subTest(update=update), self.assertRaisesRegex(ValueError, error):
                studio.arrangement(self.plan, {**self.doc, "parts": [lead, {**reply, **update}]})
        lead["phrases"].pop()
        with self.assertRaisesRegex(ValueError, "P02"):
            studio.arrangement(self.plan, self.doc)

    def test_init_refuses_redirected_parent(self):
        # Exercise the junction guard without requiring Windows symlink privileges.
        from unittest.mock import patch
        parent = self.root / "output"
        original = Path.resolve
        with patch.object(Path, "resolve", lambda p: self.root / "outside" if p == parent else original(p)):
            with self.assertRaisesRegex(ValueError, "重定向"):
                studio.init_song(parent, "歌", "标题")
        self.assertFalse(parent.exists())

    def test_card_and_automation_must_address_this_production(self):
        for name in ("production.json", "performance.json"):
            (self.root / name).write_bytes((EXAMPLE / name).read_bytes())
        path = self.root / "studio.json"
        for bad, text in [({"cards": {}}, "代表句"),
                          ({"mix_plan": {**self.doc["mix_plan"], "buses": {}}}, "主去向")]:
            path.write_text(json.dumps({**self.doc, **bad}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, text):
                studio.load_plan(path)

        self.doc["mix_plan"]["moves"][0]["phrase"] = "unrelated"
        path.write_text(json.dumps(self.doc), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "自动化"):
            studio.load_plan(path)

    def test_three_packages_keep_answers_outside(self):
        files = [self.root / (s + ".wav") for s in "abcd"]
        for path, sample in zip(files, (5000, 500, 6000, 200)):
            blind_pack.write_wav(path, (1, 1, 48000, 16), sample.to_bytes(2, "little") * 1000)
        out = self.root / "packs"

        def build(stop):
            blind_pack.comparison(*files, out, 1, 1.005, stop, False)

        with self.assertRaises(ValueError):
            build(2)
        self.assertFalse(out.exists())
        build(1.015)
        with self.assertRaises(FileExistsError):
            build(1.015)
        for group in ("matched", "vocal", "mix"):
            folder = out / group
            key = json.loads((folder / "key.json").read_text())
            self.assertEqual({p.name for p in (folder / "public").iterdir()}, {"01.wav", "02.wav"})
            self.assertEqual(key["gain_db"]["A"], -20 if group == "matched" else 0)
            self.assertEqual(key["range"], [1.005, 1.015])
            self.assertEqual(Path(key["A"]), files[2 if group == "mix" else 0])
            self.assertEqual(set(key["clips"].values()), {"A", "B"})
        nested = out / "mix" / "public" / "round2"
        with self.assertRaisesRegex(ValueError, "public"):
            blind_pack.comparison(*files, nested, 1, 1.005, 1.015, False)
        with self.assertRaisesRegex(ValueError, "public"):
            blind_pack.pack(*files[:2], nested, 1, 1.005, 1.015, False, False)
        self.assertFalse(nested.exists())
