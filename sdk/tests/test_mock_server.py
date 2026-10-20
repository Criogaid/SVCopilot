"""Socket-level offline bridge tests; the child is detached and always reaped."""
from __future__ import annotations

import http.client
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[2]


class MockServerProcess:
    def __enter__(self):
        self.directory = tempfile.TemporaryDirectory(prefix="sv2-mock-server-")
        self.log = Path(self.directory.name) / "server.log"
        with self.log.open("wb") as log:
            self.process = subprocess.Popen(
                [sys.executable, "-X", "utf8", str(ROOT / "sdk/backend/mock/server.py"), "--port", "0"],
                cwd=self.directory.name, stdout=log, stderr=log,
                creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP,
                close_fds=True)
        deadline = time.monotonic() + 15
        try:
            while time.monotonic() < deadline:
                text = self.log.read_text(encoding="utf-8")
                if text.startswith('{"port":'):
                    self.port = json.loads(text.splitlines()[0])["port"]
                    return self
                if self.process.poll() is not None:
                    raise RuntimeError(text)
                time.sleep(0.05)
            raise TimeoutError(self.log.read_text(encoding="utf-8"))
        except BaseException:
            self.__exit__(None, None, None)
            raise

    def __exit__(self, *_):
        if self.process.poll() is None:
            self.process.terminate()
        self.process.wait(timeout=10)
        self.directory.cleanup()

    def request(self, body: bytes) -> tuple[int, bytes]:
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            connection.request("POST", "/", body, {"Content-Type": "application/json"})
            response = connection.getresponse()
            return response.status, response.read()
        finally:
            connection.close()

    def rpc(self, method: str, params: dict[str, object], request_id: object = 1) -> dict[str, object]:
        status, body = self.request(json.dumps({"jsonrpc": "2.0", "id": request_id,
                                              "method": method, "params": params}).encode())
        assert status == 200, (status, body)
        response = json.loads(body)
        assert isinstance(response, dict), response
        return response

    def call(self, method, args, handle=None):
        params = {"method": method, "args": args}
        if handle is not None:
            params["handle"] = handle
        response = self.rpc("bridge.call", params)
        assert "result" in response, response
        return response["result"]


class MockServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.child = MockServerProcess()
        cls.server = cls.child.__enter__()

    @classmethod
    def tearDownClass(cls):
        cls.child.__exit__(None, None, None)

    def test_common_contract(self):
        from test_conformance import Conformance
        inventory = Conformance(self.server.rpc).run()
        self.assertEqual(inventory[0]["notesPerRef"], [1])

    def test_restart_isolation(self):
        with MockServerProcess() as fresh:
            self.assertTrue(fresh.rpc("bridge.ping", {})["result"]["pong"])
            self.assertEqual(fresh.call("getNumTracks", [], fresh.call("getProject", [])["__handle__"]), 1)

    def test_roots_handles_and_explicit_unsupported(self):
        root = self.server.rpc("bridge.root", {})["result"]
        project = root["project"]["__handle__"]
        self.assertEqual(self.server.call("getNumTracks", [], project), 1)
        self.assertEqual(self.server.call("getProject", [])["__handle__"], project)
        self.assertIsNone(root["arrangement"])
        response = self.server.rpc("bridge.call", {"handle": project, "method": "Note.getPitch", "args": []})
        self.assertEqual(response["error"]["code"], -32601)
        self.assertTrue(self.server.rpc("bridge.free", {"handle": project})["result"]["freed"])
        self.assertEqual(self.server.rpc("bridge.call", {"handle": project, "method": "getNumTracks"})["error"]["code"], -32004)

    def test_strings_and_numeric_values(self):
        note = self.server.call("create", ["Note"])["__handle__"]
        for text in ('你好 🎵 "quoted" \\ line\nnext', "x" * 255):
            self.server.call("setLyrics", [text], note)
            self.assertEqual(self.server.call("getLyrics", [], note), text)
        # note-numeric-setters-v1 live-v2 verifies official integer-semitone
        # conversion; a floating wire value need not round-trip unchanged.
        for pitch, expected in ((-0.5, 0), (0, 0), (60.5, 60), (127.5, 127)):
            self.server.call("setPitch", [pitch], note)
            self.assertEqual(self.server.call("getPitch", [], note), expected)
        self.assertEqual(self.server.rpc("bridge.call", {"handle": note, "method": "setPitch", "args": [-1]})["error"]["code"], -32005)
        self.assertEqual(self.server.call("getPitch", [], note), 127)
        for value, expected in ((-16, -16), (-16.5, -16), (0, 0)):
            self.server.call("setOnset", [value], note)
            self.assertEqual(self.server.call("getOnset", [], note), expected)
        self.server.call("setDuration", [1.5], note)
        self.assertEqual(self.server.call("getDuration", [], note), 1)
        self.assertEqual(self.server.rpc("bridge.call", {"handle": note, "method": "setDuration", "args": [0.5]})["error"]["code"], -32005)
        for value in ("bad\0tail", "x" * 256):
            self.assertEqual(self.server.rpc("bridge.call", {"handle": note, "method": "setLyrics", "args": [value]})["error"]["code"], -32602)
        self.server.rpc("bridge.free", {"handle": note})

    def test_shared_scalar_rpc_and_envelope(self):
        project = self.server.call("getProject", [])["__handle__"]
        track = self.server.call("getTrack", [1], project)["__handle__"]
        mixer = self.server.call("getMixer", [], track)["__handle__"]
        response = self.server.rpc("sv_set_mixer_pan", {"trackIndex": 0, "value": 0.75}, 'id"\n🎵')
        self.assertEqual(response["id"], 'id"\n🎵')
        self.assertEqual(response["result"]["value"], 0.75)
        self.assertEqual(self.server.call("getPan", [], mixer), 0.75)
        self.assertEqual(self.server.rpc("sv_set_mixer_pan", {"trackIndex": 0, "value": 2})["error"]["code"], -32602)
        self.assertEqual(self.server.call("getPan", [], mixer), 0.75)
        self.assertEqual(self.server.rpc("session.eval", {"code": "1+1"})["error"]["code"], -32601)
        self.assertEqual(self.server.rpc("bridge.ping", {}, [1])["error"]["code"], -32600)
        for raw in (b'{"method":', b'{"method":"bridge.ping","params":{}}\0trailer',
                    b'{"method":"bridge.call","params":{"args":[NaN]}}',
                    b'{"method":"bridge.call","params":{"args":["\xff"]}}'):
            status, body = self.server.request(raw)
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body)["error"]["code"], -32700)

    def test_transport_bounds_and_survival(self):
        self.assertEqual(self.server.request(b"x" * 65537)[0], 413)
        for header, expected in ((b"Content-Length: -1", 400),
                                 (b"Content-Length: 1\r\nContent-Length: 1", 400),
                                 (b"Content-Length: " + b"9" * 5000, 413),
                                 (b"Transfer-Encoding: chunked", 400)):
            with socket.create_connection(("127.0.0.1", self.server.port), timeout=10) as connection:
                connection.sendall(b"POST / HTTP/1.0\r\n" + header + b"\r\n\r\nx")
                self.assertIn(f" {expected} ".encode(), connection.recv(4096))
        self.assertTrue(self.server.rpc("bridge.ping", {})["result"]["pong"])
        self.assertIsNone(self.server.process.poll())


if __name__ == "__main__":
    unittest.main()
