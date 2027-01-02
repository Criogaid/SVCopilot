"""共享 JSON 读取和字段校验。"""

import tempfile
import unittest
from pathlib import Path

from tools import json_records


class JsonRecordTests(unittest.TestCase):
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
                json_records.read(path)
