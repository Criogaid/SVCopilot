"""Offline tests for the dwmapi.dll plugin loader and menu_fix/menu_fix.dll."""

import ctypes
import json
import shutil
import subprocess
import tempfile
import time
import unittest
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MENU_FIX_DIR = ROOT / "menu_fix"
PLUGIN_DLL = MENU_FIX_DIR / "menu_fix.dll"
SERVER_DLL = ROOT / "server" / "dwmapi.dll"
FAKE_HOST_EXE = ROOT / "server" / "build" / "synthv-flat.exe"
MCP_URL = "http://127.0.0.1:28761/mcp"

FORBIDDEN_INPUT_APIS = (
    "SetCursorPos",
    "mouse_event",
    "SendInput",
    "keybd_event",
    "SetForegroundWindow",
)


class SvPluginContext(ctypes.Structure):
    _fields_ = [
        ("abi_version", ctypes.c_uint32),
        ("struct_size", ctypes.c_uint32),
        ("host_base", ctypes.c_size_t),
        ("ui_thread_id", ctypes.c_uint32),
        ("is_verified_flat_111", ctypes.c_bool),
    ]


def rpc(method: str, params=None):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params or {}}).encode()
    req = urllib.request.Request(
        MCP_URL, data=body, method="POST", headers={"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(req, timeout=5) as resp:
        return json.loads(resp.read())


class MenuFixPluginTests(unittest.TestCase):
    def test_sv_plugin_init_rejects_bad_abi_and_unverified_host(self):
        self.assertTrue(PLUGIN_DLL.is_file(), f"Build missing: {PLUGIN_DLL}")
        dll = ctypes.CDLL(str(PLUGIN_DLL))
        init_fn = dll.sv_plugin_init
        init_fn.argtypes = [ctypes.POINTER(SvPluginContext)]
        init_fn.restype = ctypes.c_char_p

        bad_abi = SvPluginContext(99, ctypes.sizeof(SvPluginContext), 0, 0, False)
        self.assertEqual(init_fn(ctypes.byref(bad_abi)), b"Incompatible plugin host ABI version.")

        unverified = SvPluginContext(1, ctypes.sizeof(SvPluginContext), 0x1000, 1, False)
        self.assertEqual(
            init_fn(ctypes.byref(unverified)),
            b"Host is not the verified Synthesizer V Studio Pro 1.11.0b1 build.",
        )

    def test_plugin_starts_on_ui_thread_without_dwm_or_mcp(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dwm_copy = root / "dwmapi.dll"
            _ = shutil.copyfile(SERVER_DLL, dwm_copy)
            plugins_dir = root / "plugins"
            plugins_dir.mkdir()
            # PostQuitMessage only reaches the calling thread's message loop.
            probe = """#include "sv_plugin.h"
__declspec(dllexport) const char* __cdecl sv_plugin_init(const SvPluginContext* ctx) {
    PostQuitMessage(ctx && ctx->ui_thread_id == GetCurrentThreadId() ? 0 : 1);
    return NULL;
}
"""
            _ = subprocess.run(
                ["gcc", "-shared", "-o", plugins_dir / "probe.dll", "-I", ROOT / "server" / "src", "-x", "c", "-"],
                input=probe, text=True, check=True,
            )
            try:
                _ = subprocess.run([FAKE_HOST_EXE, dwm_copy, "--no-dwm"], cwd=root, check=True, timeout=5)
            except subprocess.TimeoutExpired:
                self.fail("No plugin initialization on the fake host UI thread before any MCP request")

    def test_dwmapi_plugin_loader_discovers_and_reports_plugins(self):
        try:
            rpc("ping")
        except OSError:
            pass
        else:
            self.skipTest("MCP port 28761 is currently in use by a running Synthesizer V host")

        self.assertTrue(PLUGIN_DLL.is_file(), f"Build missing: {PLUGIN_DLL}")
        self.assertTrue(SERVER_DLL.is_file(), f"Build missing: {SERVER_DLL}")
        self.assertTrue(FAKE_HOST_EXE.is_file(), f"Build missing: {FAKE_HOST_EXE}")

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            plugins_dir = root / "plugins"
            plugins_dir.mkdir()
            dwm_copy = root / "dwmapi.dll"
            shutil.copyfile(SERVER_DLL, dwm_copy)
            shutil.copyfile(PLUGIN_DLL, plugins_dir / "menu_fix.dll")

            ok_c = root / "ok_plugin.c"
            ok_dll = plugins_dir / "00_ok.dll"
            ok_c.write_text(
                '#include "sv_plugin.h"\n'
                '__declspec(dllexport) const char* __cdecl sv_plugin_init(const SvPluginContext* ctx) {\n'
                '    return (ctx && ctx->abi_version == SV_PLUGIN_ABI_VERSION) ? 0 : "bad ctx";\n'
                '}\n',
                encoding="utf-8",
            )
            subprocess.run(
                ["gcc", "-shared", "-o", str(ok_dll), str(ok_c), "-I", str(ROOT / "server" / "src"), "-O2"],
                check=True,
            )

            proc = subprocess.Popen([str(FAKE_HOST_EXE), str(dwm_copy)], cwd=str(root))
            try:
                for _ in range(50):
                    try:
                        rpc("ping")
                        break
                    except OSError:
                        self.assertIsNone(proc.poll(), f"fake host exited with {proc.returncode}")
                        time.sleep(0.1)
                else:
                    self.fail("fake host MCP server did not start")

                reply = rpc("tools/call", {"name": "sv_host_info", "arguments": {}})
                result = reply["result"]
                self.assertFalse(result["isError"])
                info = json.loads(result["content"][0]["text"])
                self.assertEqual(
                    info["plugins"],
                    [
                        {"name": "00_ok.dll", "ok": True},
                        {
                            "name": "menu_fix.dll",
                            "ok": False,
                            "error": "Host is not the verified Synthesizer V Studio Pro 1.11.0b1 build.",
                        },
                    ],
                )
            finally:
                proc.terminate()
                proc.wait(timeout=5)

    def test_no_forbidden_input_simulation_apis_in_sources(self):
        sources = list(MENU_FIX_DIR.rglob("*.c")) + list(MENU_FIX_DIR.rglob("*.h"))
        self.assertTrue(sources)
        for src in sources:
            text = src.read_text(encoding="utf-8")
            for api in FORBIDDEN_INPUT_APIS:
                self.assertNotIn(api, text, f"Forbidden API {api} found in {src}")


if __name__ == "__main__":
    unittest.main()
