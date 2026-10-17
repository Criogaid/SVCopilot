"""Bounded live bridge test using detached clones, never recovery file edits.

Start/deploy the host separately, then pass its exact PID. Business calls are
never retried. An empty single-main-group project gets a temporary note via the
existing SDK RPC, removed after success; its undo records remain. On failure,
stop without further mutation. The report retains requests and process state.
"""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
import hashlib
import http.client
import json
import os
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parents[2]
RPC_PORT = 28765
RPC_TIMEOUT_S = 15
READINESS_TIMEOUT_S = 40
OBSERVATION_S = 10
MAX_RESPONSE_BYTES = 65536


@dataclass
class Observation:
    utc: str
    request: str
    response: str = ""
    failure: str | None = None


@dataclass
class Report:
    pid: int
    host_path: str
    adapter_sha256: str
    calls: list[Observation] = field(default_factory=list)
    status: str = "incomplete"
    failure: str | None = None
    alive: bool = False
    exit_code: int | None = None
    fixture_creation_requested: bool = False
    fixture_cleanup_verified: bool = False


class Process:
    def __init__(self, pid: int):
        self.kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        self.kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        self.kernel.OpenProcess.restype = wintypes.HANDLE
        self.kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        self.kernel.WaitForSingleObject.restype = wintypes.DWORD
        self.kernel.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        self.kernel.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD,
                                                         wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
        self.kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        # SYNCHRONIZE | PROCESS_QUERY_LIMITED_INFORMATION; never request write access.
        self.handle = self.kernel.OpenProcess(0x00101000, False, pid)
        if not self.handle:
            raise ctypes.WinError(ctypes.get_last_error())
        size = wintypes.DWORD(32768)
        path = ctypes.create_unicode_buffer(size.value)
        if not self.kernel.QueryFullProcessImageNameW(self.handle, 0, path, ctypes.byref(size)):
            self.close()
            raise ctypes.WinError(ctypes.get_last_error())
        self.path = Path(path.value)
        if self.path.name.lower() != "synthv-studio.exe":
            self.close()
            raise ValueError(f"PID is not Synthesizer V: {self.path}")

    def state(self, timeout_ms: int = 0) -> tuple[bool, int | None]:
        wait = self.kernel.WaitForSingleObject(self.handle, timeout_ms)
        if wait == 258:  # WAIT_TIMEOUT: this process handle is not signaled.
            return True, None
        if wait != 0:
            raise ctypes.WinError(ctypes.get_last_error())
        code = wintypes.DWORD()
        if not self.kernel.GetExitCodeProcess(self.handle, ctypes.byref(code)):
            raise ctypes.WinError(ctypes.get_last_error())
        return False, code.value

    def close(self):
        self.kernel.CloseHandle(self.handle)


def object_value(value: object) -> dict[str, object]:
    if not isinstance(value, dict) or not all(isinstance(key, str) for key in value):
        raise AssertionError(f"Expected JSON object, received {value!r}")
    return value


def handle_value(value: object) -> int:
    handle = object_value(value).get("__handle__")
    if type(handle) is not int or handle < 1:
        raise AssertionError(f"Expected a positive handle, received {value!r}")
    return handle


class BridgeTest:
    def __init__(self, process: Process, report: Report):
        self.process = process
        self.report = report

    def request(self, method: str, params: dict[str, object], *, invalid_number: bool = False) -> dict[str, object]:
        if not self.process.state()[0]:
            raise RuntimeError("Exact host process exited before request")
        request = json.dumps({"jsonrpc": "2.0", "id": len(self.report.calls) + 1,
                              "method": method, "params": params}, ensure_ascii=True, allow_nan=False)
        if invalid_number:
            request = request.replace('"invalid-number-fixture"', "60oops")
        observation = Observation(datetime.now(timezone.utc).isoformat(), request)
        self.report.calls.append(observation)
        print(f"[{len(self.report.calls)}] {method} {params.get('method', '')!r}", flush=True)
        connection = http.client.HTTPConnection("127.0.0.1", RPC_PORT, timeout=RPC_TIMEOUT_S)
        try:
            connection.request("POST", "/", request.encode("utf-8"), {"Content-Type": "application/json"})
            response = connection.getresponse()
            body = response.read(MAX_RESPONSE_BYTES + 1)
            observation.response = body.decode("utf-8")
            if response.status != 200 or len(body) > MAX_RESPONSE_BYTES:
                raise AssertionError(f"Invalid HTTP response: status={response.status}, bytes={len(body)}")
            return object_value(json.loads(observation.response))
        except Exception as error:
            observation.failure = repr(error)
            raise
        finally:
            connection.close()

    def result(self, method: str, params: dict[str, object]) -> object:
        response = self.request(method, params)
        if "error" in response or "result" not in response:
            self.report.calls[-1].failure = repr(response)
            raise AssertionError(response)
        return response["result"]

    def call(self, method: str, args: list[object], handle: int | None = None) -> object:
        params: dict[str, object] = {"method": method, "args": args}
        if handle is not None:
            params["handle"] = handle
        return self.result("bridge.call", params)

    def reject(self, params: dict[str, object], *, invalid_number: bool = False):
        frame = self.request("bridge.call", params, invalid_number=invalid_number)
        if not isinstance(frame.get("error"), dict):
            raise AssertionError(f"Invalid input was accepted: {frame}")

    def run(self):
        deadline = time.monotonic() + READINESS_TIMEOUT_S
        while True:
            try:
                self.result("session.status", {})
                break
            except (OSError, http.client.HTTPException):
                if time.monotonic() >= deadline or not self.process.state()[0]:
                    raise
                # Startup connection failures remain in the report; no business call is retried.
                time.sleep(1)
        assert object_value(self.result("bridge.ping", {}))["pong"] is True
        assert self.result("bridge.index", {"field": "QUARTER"}) == 705600000
        self.reject({"method": "missing\nmethod", "args": []})
        self.reject({"method": "getLyrics\0ignored", "args": []})
        self.reject({"method": "Note.setLyrics", "args": ["x" * 300]})
        self.reject({"method": "Note.setPitch", "args": ["invalid-number-fixture"]}, invalid_number=True)

        project = handle_value(self.call("getProject", []))
        tracks = self.call("getNumTracks", [], project)
        if type(tracks) is not int or tracks < 1:
            raise AssertionError(f"No existing track fixture: {tracks!r}")
        track = handle_value(self.call("getTrack", [1], project))
        groups = self.call("getNumGroups", [], track)
        if type(groups) is not int or groups < 1:
            raise AssertionError(f"No existing group fixture: {groups!r}")
        reference = handle_value(self.call("getGroupReference", [1], track))
        group = handle_value(self.call("getTarget", [], reference))
        notes = self.call("getNumNotes", [], group)
        if type(notes) is not int or notes < 0:
            raise AssertionError(f"Invalid note count: {notes!r}")
        created_fixture = notes == 0
        if created_fixture:
            if tracks != 1 or groups != 1 or not self.call("isMain", [], reference):
                raise AssertionError("An empty fixture can only be added to the single main group")
            self.report.fixture_creation_requested = True
            self.result("sv_add_notes", {"trackIndex": 0, "notes": [{
                "pitch": 60, "onset": 0, "duration": 705600000, "lyrics": "JSON-check",
            }]})
            notes = self.call("getNumNotes", [], group)
        if type(notes) is not int or notes < 1:
            raise AssertionError(f"No existing note fixture; getNote was not called: {notes!r}")
        note = handle_value(self.call("getNote", [1], group))
        if created_fixture:
            # The SDK setup RPC's success does not establish lyrics; use the bridge setter.
            self.call("setLyrics", ["JSON-check"], note)
            assert self.call("getLyrics", [], note) == "JSON-check"
        clone = handle_value(self.call("clone", [], note))
        # A detached official clone keeps project content and undo history untouched.
        for text in ('He said "hi" \\ ok', "你好", "🎵", "line\nnext\tend"):
            self.call("setLyrics", [text], clone)
            assert self.call("getLyrics", [], clone) == text, f"Lyrics did not round-trip: {text!r}"
        self.reject({"handle": clone, "method": "setLyrics", "args": ["a\0b"]})
        self.reject({"handle": clone, "method": "setTimeRange", "args": [{}, {"__handle__": group}]})
        self.result("bridge.free", {"handle": clone})
        if created_fixture:
            assert self.call("getNumNotes", [], group) == 1
            assert self.call("getLyrics", [], note) == "JSON-check"
            self.result("sv_remove_note", {"track": 0, "ref": -1, "note": 0})
            assert self.call("getNumNotes", [], group) == 0
            self.report.fixture_cleanup_verified = True


def main(suite_type: type[BridgeTest] = BridgeTest, report_prefix: str = "bridge-live") -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pid", type=int, required=True)
    args = parser.parse_args()
    process = Process(args.pid)
    installed = process.path.with_name("dwmapi.dll")
    digest = hashlib.sha256(installed.read_bytes()).hexdigest()
    built_digest = hashlib.sha256((ROOT / "adapter/dwmapi.dll").read_bytes()).hexdigest()
    report = Report(args.pid, str(process.path), digest)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    output = ROOT / "captures" / f"{report_prefix}-{args.pid}-{stamp}.json"
    crash_log = Path(os.environ["LOCALAPPDATA"]) / "SVCopilot/runtime/crash.log"
    crash_offset = crash_log.stat().st_size if crash_log.exists() else 0
    try:
        if digest != built_digest:
            raise AssertionError("Installed DLL differs from the tested local build")
        suite_type(process, report).run()
        report.status = "passed"
    except Exception as error:
        report.status = "failed"
        report.failure = repr(error)
        print(f"FAIL: {error!r}", flush=True)
    finally:
        # Keep the exact process handle while asynchronous termination settles.
        report.alive, report.exit_code = process.state(OBSERVATION_S * 1000)
        if report.status == "passed" and not report.alive:
            report.status = "failed"
            report.failure = "Host exited during the bounded post-test observation"
        process.close()
        output.write_text(json.dumps(asdict(report), ensure_ascii=False, indent=2), encoding="utf-8")
        if crash_log.exists():
            with crash_log.open("rb") as source:
                source.seek(crash_offset)
                output.with_suffix(".veh.log").write_bytes(source.read())
        print(f"Report: {output}; alive={report.alive}; exit_code={report.exit_code}")
    return 0 if report.status == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
