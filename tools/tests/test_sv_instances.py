"""Exercise SV1's registry and process checks without starting a host."""

# Cases adapted from SV2 commits 9143d790 and 472c995d (master at 69e78730).
import importlib
import json
import os
import unittest
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from typing import Protocol
from unittest.mock import MagicMock, Mock, patch

from tools import sv_instances


@dataclass
class RegistryFixture:
    directory: Path
    status: MagicMock


class RegistryTests(unittest.TestCase):
    _fixture: RegistryFixture | None = None

    @property
    def fixture(self) -> RegistryFixture:
        assert self._fixture is not None
        return self._fixture

    def setUp(self) -> None:
        root = Path(self.enterContext(TemporaryDirectory()))
        self.addCleanup(importlib.reload, sv_instances)
        self.enterContext(patch.dict(os.environ, {"LOCALAPPDATA": str(root)}))
        importlib.reload(sv_instances)
        directory = root / "sv1-mcp" / "instances"
        self.assertEqual(sv_instances.INSTANCE_DIR, directory)
        directory.mkdir(parents=True)
        status = self.enterContext(patch.object(sv_instances, "_host_status", return_value=True))
        self._fixture = RegistryFixture(directory, status)

    def register(self, pid: int, port: int, started: object, owner: str = "user", **fields: object) -> Path:
        path = self.fixture.directory / f"{pid}.json"
        entry = {"pid": pid, "port": port, "owner": owner, "startedAt": started, **fields}
        path.write_text(json.dumps(entry), encoding="utf-8")
        return path

    def test_sort_and_find_with_and_without_session_id(self):
        token = "0123456789abcdef" * 2
        self.register(11, 28763, 200)
        self.register(101, 28762, 100, "agent", sessionId=token)
        self.register(22, 28761, 100)
        expected = [
            {"pid": 22, "port": 28761, "owner": "user", "startedAt": 100, "url": "http://127.0.0.1:28761/mcp"},
            {"pid": 101, "port": 28762, "owner": "agent", "startedAt": 100, "url": "http://127.0.0.1:28762/mcp",
             "sessionId": token},
            {"pid": 11, "port": 28763, "owner": "user", "startedAt": 200, "url": "http://127.0.0.1:28763/mcp"},
        ]
        self.assertEqual(sv_instances.live_instances(), expected)
        self.assertEqual(sv_instances.find(101), expected[1])
        self.assertIsNone(sv_instances.find(99))

    def test_non_numeric_and_non_finite_start_times_sort_as_missing(self):
        self.register(11, 28761, 101)
        self.register(22, 28762, 100.5)
        for started in ("100", True, None, [], {}, float("nan"), float("inf")):
            with self.subTest(startedAt=started):
                self.register(33, 28763, started)
                live = sv_instances.live_instances()
                self.assertEqual([(item["pid"], item["startedAt"]) for item in live],
                                 [(33, None), (22, 100.5), (11, 101)])

    def test_invalid_records_never_probe_processes_or_get_deleted(self):
        documents = {
            "11.json": b"{",
            "12.json": b"\xff",
            "13.json": b"null",
            "14.json": b'{"pid":44,"port":28761}',
            "15.json": b'{"pid":15,"port":65536}',
            "16.json": b'{"pid":16,"port":true}',
            "17.json": b'{"pid":17,"port":28761,"owner":"tester"}',
            "44.tmp": b'{"pid":44,"port":28761}',
        }
        for name, content in documents.items():
            (self.fixture.directory / name).write_bytes(content)
        for value in (None, 15, "", "a" * 31, "a" * 32 + "\n", "A" * 32):
            with self.subTest(sessionId=value):
                self.register(22, 28761, 100, sessionId=value)
                self.assertEqual(sv_instances.live_instances(), [])
                self.fixture.status.assert_not_called()
        for name, content in documents.items():
            self.assertEqual((self.fixture.directory / name).read_bytes(), content)

    def test_only_definitely_stale_registration_is_removed(self):
        stale = self.register(11, 28761, 100)
        live = self.register(22, 28762, 200)
        starting = self.register(33, 28763, 300)
        self.fixture.status.side_effect = {11: False, 22: True, 33: None}.__getitem__
        self.assertEqual([entry["pid"] for entry in sv_instances.live_instances()], [22])
        self.assertFalse(stale.exists())
        self.assertTrue(live.exists())
        self.assertTrue(starting.exists())
        self.fixture.status.side_effect = None
        entry = sv_instances.find(33)
        assert entry is not None
        self.assertEqual(entry["port"], 28763)

    def test_stale_scan_does_not_remove_a_replacement_registration(self):
        self.register(11, 28761, 100)

        def replace(pid: int) -> bool:
            self.assertEqual(pid, 11)
            self.register(11, 28762, 200, "agent", sessionId="a" * 32)
            return False

        self.fixture.status.side_effect = replace
        self.assertEqual(sv_instances.live_instances(), [])
        self.fixture.status.side_effect = None
        entry = sv_instances.find(11)
        assert entry is not None
        self.assertEqual(entry["port"], 28762)


class _ExitCodePointer(Protocol):
    _obj: wintypes.DWORD


class _ImageBuffer(Protocol):
    value: str


class ProcessTests(unittest.TestCase):
    def mock_kernel(self) -> tuple[Mock, MagicMock]:
        kernel = Mock()
        kernel.OpenProcess.return_value = 123
        kernel.GetExitCodeProcess.side_effect = self.active
        last_error = self.enterContext(patch.object(sv_instances.ctypes, "get_last_error", create=True))
        self.enterContext(patch.object(sv_instances.ctypes, "WinDLL", return_value=kernel, create=True))
        self.enterContext(patch.object(sv_instances, "os", SimpleNamespace(name="nt")))
        return kernel, last_error

    def active(self, _handle: int, code: _ExitCodePointer) -> bool:
        code._obj.value = 259
        return True

    def test_host_alive_recognizes_both_flat_images_and_closes_the_process_handle(self):
        kernel, _ = self.mock_kernel()
        for filename, alive in (("SYNTHV-STUDIO.MZ", True), ("synthv-flat.exe", True), ("synthv-studio.exe", False)):
            def image_name(_handle: int, _flags: int, path: _ImageBuffer, _size: object) -> bool:
                path.value = "C:\\Program Files\\Synthesizer V Studio Flat\\" + filename
                return True

            with self.subTest(filename=filename):
                kernel.QueryFullProcessImageNameW.side_effect = image_name
                kernel.CloseHandle.reset_mock()
                self.assertIs(sv_instances.host_alive(1234), alive)
                kernel.CloseHandle.assert_called_once_with(123)

    def test_process_query_failures_are_unknown_except_for_a_missing_pid(self):
        kernel, last_error = self.mock_kernel()
        kernel.QueryFullProcessImageNameW.return_value = False
        self.assertIsNone(sv_instances._host_status(1234))
        kernel.CloseHandle.assert_called_once_with(123)
        kernel.OpenProcess.return_value = 0
        last_error.return_value = 5  # ERROR_ACCESS_DENIED
        self.assertIsNone(sv_instances._host_status(1234))
        last_error.return_value = 87  # ERROR_INVALID_PARAMETER for a missing, nonzero PID
        self.assertIs(sv_instances._host_status(1234), False)


if __name__ == "__main__":
    unittest.main()
