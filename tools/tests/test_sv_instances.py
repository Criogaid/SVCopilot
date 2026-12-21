"""Read a temporary instance directory without querying real processes."""

import importlib
import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from tools import sv_instances


class InstanceTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        # INSTANCE_DIR is computed at import time. Restore it after the environment is restored.
        self.addCleanup(importlib.reload, sv_instances)
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": str(root)}))
        importlib.reload(sv_instances)
        self.directory = root / "sv2-mcp" / "instances"
        self.assertEqual(sv_instances.INSTANCE_DIR, self.directory)
        self.directory.mkdir(parents=True)
        self.alive = self.enterContext(patch.object(sv_instances, "host_alive", return_value=True))

    def register(self, pid, port, started, owner="user"):
        path = self.directory / f"{pid}.json"
        path.write_text(json.dumps({"pid": pid, "port": port, "owner": owner, "startedAt": started}), encoding="utf-8")
        return path

    def test_live_instances_sort_by_start_time_then_pid_and_find_by_pid(self):
        self.register(11, 28768, 200)
        # 101.json sorts before 22.json by filename, opposite to the numeric pid order.
        self.register(101, 28767, 100, "agent")
        self.register(22, 28765, 100)
        expected = [
            {"pid": 22, "port": 28765, "owner": "user", "startedAt": 100, "url": "http://127.0.0.1:28765/mcp"},
            {"pid": 101, "port": 28767, "owner": "agent", "startedAt": 100, "url": "http://127.0.0.1:28767/mcp"},
            {"pid": 11, "port": 28768, "owner": "user", "startedAt": 200, "url": "http://127.0.0.1:28768/mcp"},
        ]
        self.assertEqual(sv_instances.live_instances(), expected)
        self.assertEqual(sv_instances.find(101), expected[1])
        self.assertIsNone(sv_instances.find(99))

    def test_non_numeric_start_times_sort_as_missing_alongside_integers_and_floats(self):
        self.register(11, 28765, 101)
        self.register(22, 28766, 100.5)
        for started in ("100", True, False, [], {}, None):
            with self.subTest(startedAt=started):
                self.register(33, 28767, started)
                live = sv_instances.live_instances()
                self.assertEqual([(item["pid"], item["startedAt"]) for item in live],
                                 [(33, None), (22, 100.5), (11, 101)])

    def test_stale_registration_is_removed_without_touching_live_or_malformed_files(self):
        self.alive.side_effect = lambda pid: pid == 22
        stale = self.register(11, 28766, 100)
        live = self.register(22, 28767, 200)
        malformed = [b"{", b"\xff", b"{}", b"null", b'{"pid": 22, "port": "bad"}']
        for index, content in enumerate(malformed):
            (self.directory / f"bad-{index}.json").write_bytes(content)
        (self.directory / "33.tmp").write_text('{"pid":33,"port":28768}', encoding="utf-8")
        self.assertEqual([entry["pid"] for entry in sv_instances.live_instances()], [22])
        self.assertFalse(stale.exists())
        self.assertTrue(live.exists())
        self.assertTrue((self.directory / "33.tmp").exists())
        for index, content in enumerate(malformed):
            self.assertEqual((self.directory / f"bad-{index}.json").read_bytes(), content)
