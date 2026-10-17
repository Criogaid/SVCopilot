"""Single-threaded loopback HTTP transport for the offline SDK DLL.

Run from any directory: python -X utf8 sdk/backend/mock/server.py --port 28766
The mock bridge is a documented subset, not a Synthesizer V replacement.
"""
from __future__ import annotations

import argparse
import ctypes
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path

SDK = Path(__file__).resolve().parents[2]
MAX_REQUEST_BYTES = 65536
MAX_RESPONSE_BYTES = 65536
CLIENT_TIMEOUT_S = 5


class MockSdk:
    def __init__(self):
        self.dll = ctypes.CDLL(str(SDK / "lib/sv_mock.dll"))
        self.dll.sv_rpc_dispatch.argtypes = [ctypes.c_char_p, ctypes.c_void_p, ctypes.c_size_t]
        self.dll.sv_rpc_dispatch.restype = ctypes.c_int
        self.dll.sv_get_current_project.restype = ctypes.c_void_p
        self.dll.sv_track_create.argtypes = [ctypes.c_char_p]
        self.dll.sv_track_create.restype = ctypes.c_void_p
        self.dll.sv_project_add_track.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        self.dll.sv_track_add_main_group_ref.argtypes = [ctypes.c_void_p]
        self.dll.sv_editor_set_current_track.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        self.dll.sv_get_main_editor.restype = ctypes.c_void_p
        self.dll.sv_track_get_main_group.argtypes = [ctypes.c_void_p]
        self.dll.sv_track_get_main_group.restype = ctypes.c_void_p
        self.dll.sv_note_create.restype = ctypes.c_void_p
        self.dll.sv_note_group_add_note.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        project = self.dll.sv_get_current_project()
        track = self.dll.sv_track_create(b"Track 1")
        if (not project or not track or self.dll.sv_project_add_track(project, track) != 0
                or self.dll.sv_track_add_main_group_ref(track) < 0
                or self.dll.sv_editor_set_current_track(self.dll.sv_get_main_editor(), track) != 0):
            raise RuntimeError("Mock fixture initialization failed")
        note = self.dll.sv_note_create()
        group = self.dll.sv_track_get_main_group(track)
        if not note or not group or self.dll.sv_note_group_add_note(group, note) != 0:
            raise RuntimeError("Mock note fixture initialization failed")

    def dispatch(self, body: bytes) -> bytes:
        if b"\0" in body:
            return b'{"jsonrpc":"2.0","id":null,"error":{"code":-32700,"message":"invalid JSON"}}'
        result = ctypes.create_string_buffer(MAX_RESPONSE_BYTES)
        if self.dll.sv_rpc_dispatch(body, result, len(result)) != 0 or not result.value:
            raise RuntimeError("Mock SDK response encoding failed")
        return result.value


class Server(HTTPServer):
    def __init__(self, port: int):
        self.sdk = MockSdk()
        super().__init__(("127.0.0.1", port), Handler)


class Handler(BaseHTTPRequestHandler):
    server: Server

    def setup(self):
        super().setup()
        self.connection.settimeout(CLIENT_TIMEOUT_S)

    def do_POST(self):
        lengths = self.headers.get_all("Content-Length", [])
        if self.headers.get("Transfer-Encoding") or len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit():
            self.send_error(400, "One decimal Content-Length is required")
            return
        if len(lengths[0]) > len(str(MAX_REQUEST_BYTES)):
            self.send_error(413, "Request size out of range")
            return
        length = int(lengths[0])
        if not 0 < length <= MAX_REQUEST_BYTES:
            # drain a bounded amount so the host does not RST the body upload
            # before the client can read the 413 response
            remaining = min(length, 1 << 20)
            while remaining > 0:
                chunk = self.rfile.read(min(remaining, 65536))
                if not chunk:
                    break
                remaining -= len(chunk)
            self.send_error(413, "Request size out of range")
            return
        try:
            body = self.rfile.read(length)
            if len(body) != length:
                self.send_error(400, "Incomplete request")
                return
            response = self.server.sdk.dispatch(body)
        except (OSError, RuntimeError) as error:
            self.log_error("%s", error)
            self.send_error(500, "SDK transport failed")
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(response)))
        self.end_headers()
        self.wfile.write(response)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, required=True, help="Loopback port; 0 asks Windows for an available port")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("--port must be in [0, 65535]")
    with Server(args.port) as server:
        print(json.dumps({"port": server.server_port}), flush=True)
        server.serve_forever()
