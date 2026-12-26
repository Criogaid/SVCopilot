"""旧导入路径与共享模块必须提供同一个实现。"""

import tempfile
import unittest
from pathlib import Path

from tools import json_records, performance, phrase_audio, phrase_captions, phrase_review, production
from tools import production_files, project_clock, studio, studio_plan, studio_post


class SharedApiTests(unittest.TestCase):
    def test_legacy_names_are_the_implementations_not_parallel_rules(self):
        for old, owner, names in (
            (phrase_review, json_records, "read unique fields"),
            (phrase_review, project_clock, "finite_seconds seconds"),
            (phrase_review, phrase_audio, "frame"),
            (phrase_review, phrase_captions, "Note Group Phone TimedNote Syllable group_keys captions"),
            (phrase_audio, phrase_captions, "Syllable"),
            (performance, json_records, "require text revision"),
            (production, json_records, "read fields require revision"),
            (production, production_files, "RoundFiles local check_blind_asset report_path digest identity"),
            (studio, studio_plan, "ROLES texts roster arrangement load_plan"),
            (studio_post, studio_plan, "texts roster"),
        ):
            for name in names.split():
                with self.subTest(module=old.__name__, name=name):
                    self.assertIs(getattr(old, name), getattr(owner, name))
        self.assertIs(production.label, json_records.text)

    def test_record_reader_accepts_bom_but_rejects_nested_duplicates_and_unknown_fields(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "example.json"
            path.write_text('{"a": {"b": 1}}', encoding="utf-8-sig")
            row = json_records.read(path)
            self.assertEqual(json_records.fields(row, ("a",)), {"a": {"b": 1}})
            with self.assertRaises(ValueError):
                json_records.fields(row, ())
            path.write_text('{"a": {"b": 1, "b": 2}}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "JSON 重复字段 b"):
                phrase_review.read(path)

    def test_preroll_is_signed_but_duration_cannot_be_negative(self):
        self.assertEqual(project_clock.finite_seconds(-.125), -.125)
        self.assertEqual(phrase_review.frame(-.125), -6000)
        with self.assertRaises(ValueError):
            project_clock.seconds(-.125)
        for value in (True, float("inf"), float("nan")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                project_clock.finite_seconds(value)
