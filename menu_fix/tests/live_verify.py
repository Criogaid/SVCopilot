"""Live host verification for the menu_fix.dll plugin mounted by server/dwmapi.dll.

Confirms no leftover dxgi.dll proxy exists in the host directory, installs
server/dwmapi.dll and menu_fix/menu_fix.dll (under plugins/menu_fix.dll),
starts a dedicated Synthesizer V Studio 1.11.0b1 instance, verifies
sv_host_info reports menu_fix.dll ok=True and otherWindows==0, reads
g_sv_menu_fix_diag and both shadow vtables via ReadProcessMemory (confirming
RTTI COL preservation, hook pointers inside menu_fix.dll, and untouched host
.rdata vtables), and stops the host cleanly.
"""

import argparse
import ctypes
import struct
import sys
from ctypes import wintypes
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.host_session import _host_exe, call_tool, host_processes, install_dll, start_host, stop_host  # noqa: E402
from menu_fix.tests.menu_trace import format_trace, read_trace  # noqa: E402

TH32CS_SNAPMODULE = 0x00000008
TH32CS_SNAPMODULE32 = 0x00000010
PROCESS_VM_READ = 0x0010
PROCESS_QUERY_INFORMATION = 0x0400
DONT_RESOLVE_DLL_REFERENCES = 0x00000001

RVA_MENU_WINDOW_VT = 0x00B456C0
RVA_MOUSE_STATE_VT = 0x00B3BB00
RVA_MENU_WINDOW_DTOR = 0x0015E190
RVA_MENU_MOUSE_THUNK = 0x0015AC40
RVA_MOUSE_STATE_DTOR = 0x0015E1D0
RVA_MOUSE_STATE_TIMER = 0x0015D0A0


class MODULEENTRY32W(ctypes.Structure):
    _fields_ = [
        ("dwSize", wintypes.DWORD),
        ("th32ModuleID", wintypes.DWORD),
        ("th32ProcessID", wintypes.DWORD),
        ("GlblcntUsage", wintypes.DWORD),
        ("ProccntUsage", wintypes.DWORD),
        ("modBaseAddr", ctypes.c_void_p),
        ("modBaseSize", wintypes.DWORD),
        ("hModule", wintypes.HMODULE),
        ("szModule", wintypes.WCHAR * 256),
        ("szExePath", wintypes.WCHAR * 260),
    ]


def find_modules(pid: int) -> list[tuple[str, int, int, str]]:
    k32 = ctypes.windll.kernel32
    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    k32.Module32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MODULEENTRY32W)]
    k32.Module32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(MODULEENTRY32W)]
    k32.CloseHandle.argtypes = [wintypes.HANDLE]

    snap = k32.CreateToolhelp32Snapshot(TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32, pid)
    if snap in (None, ctypes.c_void_p(-1).value, 0xFFFFFFFFFFFFFFFF):
        raise OSError(f"CreateToolhelp32Snapshot failed for PID {pid}")
    modules: list[tuple[str, int, int, str]] = []
    try:
        entry = MODULEENTRY32W()
        entry.dwSize = ctypes.sizeof(entry)
        ok = k32.Module32FirstW(snap, ctypes.byref(entry))
        while ok:
            modules.append((
                entry.szModule.lower(),
                int(entry.modBaseAddr or 0),
                int(entry.modBaseSize),
                str(entry.szExePath),
            ))
            ok = k32.Module32NextW(snap, ctypes.byref(entry))
    finally:
        k32.CloseHandle(snap)
    return modules


def read_bytes(proc_handle: int, address: int, size: int) -> bytes:
    k32 = ctypes.windll.kernel32
    k32.ReadProcessMemory.argtypes = [
        wintypes.HANDLE,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_size_t,
        ctypes.POINTER(ctypes.c_size_t),
    ]
    k32.ReadProcessMemory.restype = wintypes.BOOL
    buf = (ctypes.c_ubyte * size)()
    read = ctypes.c_size_t(0)
    if not k32.ReadProcessMemory(proc_handle, ctypes.c_void_p(address), buf, size, ctypes.byref(read)):
        raise OSError(f"ReadProcessMemory failed at {hex(address)}")
    if read.value != size:
        raise OSError(f"Short ReadProcessMemory at {hex(address)}: {read.value}/{size}")
    return bytes(buf)


def read_ptrs(proc_handle: int, address: int, count: int) -> list[int]:
    raw = read_bytes(proc_handle, address, count * 8)
    return list(struct.unpack(f"<{count}Q", raw))


def export_rva(dll_path: Path, symbol: bytes) -> int:
    k32 = ctypes.windll.kernel32
    k32.LoadLibraryExW.restype = wintypes.HMODULE
    k32.LoadLibraryExW.argtypes = [wintypes.LPCWSTR, wintypes.HANDLE, wintypes.DWORD]
    k32.GetProcAddress.restype = ctypes.c_void_p
    k32.GetProcAddress.argtypes = [wintypes.HMODULE, wintypes.LPCSTR]
    k32.FreeLibrary.argtypes = [wintypes.HMODULE]

    mod = k32.LoadLibraryExW(str(dll_path), None, DONT_RESOLVE_DLL_REFERENCES)
    if not mod:
        raise OSError(f"LoadLibraryExW failed for {dll_path}")
    try:
        addr = k32.GetProcAddress(mod, symbol)
        if not addr:
            raise AssertionError(f"Export {symbol!r} not found in {dll_path}")
        return int(addr) - int(mod)
    finally:
        k32.FreeLibrary(mod)


def parse_base(value) -> int:
    if isinstance(value, int):
        return value
    return int(str(value), 0)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    _ = parser.add_argument("--manual", action="store_true", help="Trace real menu interactions until Enter.")
    manual = parser.parse_args().manual
    stray_dxgi = Path(_host_exe()).with_name("dxgi.dll")
    if stray_dxgi.exists():
        raise AssertionError(f"Stray proxy dxgi.dll must not exist: {stray_dxgi}")

    dwm_sha = install_dll(ROOT / "server" / "dwmapi.dll", target_name="dwmapi.dll")
    local_plugin = ROOT / "menu_fix" / "menu_fix.dll"
    plugin_sha = install_dll(local_plugin, target_name="plugins/menu_fix.dll")
    print(f"installed dwmapi.dll           sha256 {dwm_sha}")
    print(f"installed plugins/menu_fix.dll sha256 {plugin_sha}")

    diag_rva = export_rva(local_plugin, b"g_sv_menu_fix_diag")
    expected_plugin = (Path(_host_exe()).parent / "plugins" / "menu_fix.dll").resolve()
    host = None
    try:
        host, info = start_host(extra_env={"SV_MENU_FIX_TRACE": "1" if manual else "0"})
        engine_pid = int(info["pid"])
        print(f"started host launcher={host.pid} engine={engine_pid} imageBase={info.get('imageBase')}")
        print("sv_host_info plugins:", info.get("plugins"))
        print("sv_host_info window: ", info.get("window"))

        plugins = info.get("plugins", [])
        if {"name": "menu_fix.dll", "ok": True} not in plugins:
            raise AssertionError(f"menu_fix.dll plugin not ok: {plugins}")
        if info.get("window", {}).get("otherWindows", -1) != 0:
            raise AssertionError(f"Expected otherWindows == 0, got {info.get('window')}")

        modules = find_modules(engine_pid)
        matches = [m for m in modules if Path(m[3]).resolve() == expected_plugin]
        if not matches:
            raise AssertionError(f"Expected plugin {expected_plugin} not loaded in synthv-studio.mz")
        _mod_name, plugin_base, plugin_size, plugin_path = matches[0]
        print(f"plugin loaded: {plugin_path} [{hex(plugin_base)}, {hex(plugin_base + plugin_size)})")

        host_base = parse_base(info["imageBase"])
        exe_matches = [m for m in modules if m[0] == "synthv-studio.mz"]
        if not exe_matches:
            raise AssertionError(f"engine module not found in snapshot: {[m[0] for m in modules[:10]]}")
        _exe_name, exe_base, exe_size, _exe_path = exe_matches[0]
        if exe_base != host_base:
            raise AssertionError(f"imageBase mismatch: info={hex(host_base)} toolhelp={hex(exe_base)}")

        k32 = ctypes.windll.kernel32
        k32.OpenProcess.restype = wintypes.HANDLE
        k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        proc = k32.OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION, False, engine_pid)
        if not proc:
            raise OSError(f"OpenProcess failed for PID {engine_pid}")
        try:
            diag_raw = read_bytes(proc, plugin_base + diag_rva, 48)
            initialized, ui_tid, diag_host_base, hooked_menu_vt, hooked_mss_vt, cwp_hook, msg_hook = (
                struct.unpack("<IIQQQQQ", diag_raw)
            )
            orig_menu_vt = read_ptrs(proc, host_base + RVA_MENU_WINDOW_VT - 8, 46)
            orig_mss_vt = read_ptrs(proc, host_base + RVA_MOUSE_STATE_VT - 8, 3)
            shadow_menu_vt = read_ptrs(proc, hooked_menu_vt - 8, 46)
            shadow_mss_vt = read_ptrs(proc, hooked_mss_vt - 8, 3)
            desktop = read_ptrs(proc, host_base + 0xD494B0, 1)[0]
            theme_ref = read_ptrs(proc, desktop + 0xC0, 1)[0]
            theme = read_ptrs(proc, theme_ref + 0x10, 1)[0]
            popup_vt = read_ptrs(proc, theme + 0x40, 1)[0]
            orig_popup = read_ptrs(proc, host_base + 0xB08378 - 8, 26)
            shadow_popup = read_ptrs(proc, popup_vt - 8, 26)
            if manual:
                trace = read_trace(lambda addr, size: read_bytes(proc, addr, size), plugin_base + diag_rva)
                if not trace or trace[0].name != "ready" or trace[0].detail != ui_tid:
                    raise AssertionError("Missing UI-thread trace startup record")
        finally:
            k32.CloseHandle(proc)

        print(f"diag: init={initialized} ui_tid={ui_tid} host_base={hex(diag_host_base)} cwp={hex(cwp_hook)} msg={hex(msg_hook)}")
        print("shadow MenuWindow VT [-1..6]:      ", [hex(x) for x in shadow_menu_vt[:8]])
        print("shadow MouseSourceState VT [-1..1]:", [hex(x) for x in shadow_mss_vt])
        print(f"plugin range:                       [{hex(plugin_base)}, {hex(plugin_base + plugin_size)})")
        print(f"exe    range:                       [{hex(exe_base)}, {hex(exe_base + exe_size)})")

        def in_plugin(addr: int) -> bool:
            return plugin_base <= addr < plugin_base + plugin_size

        def in_exe(addr: int) -> bool:
            return exe_base <= addr < exe_base + exe_size

        if initialized != 1 or ui_tid != int(info["uiThreadId"]) or diag_host_base != host_base:
            raise AssertionError(f"Unexpected diag state: {(initialized, ui_tid, hex(diag_host_base))}")
        if cwp_hook == 0 or msg_hook == 0:
            raise AssertionError(f"Expected non-zero UI-thread hooks: cwp={hex(cwp_hook)} msg={hex(msg_hook)}")

        if not in_plugin(popup_vt) or shadow_popup[0] != orig_popup[0]:
            raise AssertionError("Expected the active popup theme to preserve the host RTTI")
        if orig_popup[19:21] != [host_base + 0x906F40, host_base + 0x906FF0]:
            raise AssertionError("Unexpected original popup parent/preparation slots")
        for slot in range(25):
            if slot in (18, 19):
                if not in_plugin(shadow_popup[slot + 1]):
                    raise AssertionError(f"Missing popup theme hook at slot {slot}")
            elif shadow_popup[slot + 1] != orig_popup[slot + 1]:
                raise AssertionError(f"Unexpected change to popup theme slot {slot}")

        # Shadow MenuWindow vtable: index 0 is RTTI COL (-1), indices 1..7 are slots 0..6.
        if shadow_menu_vt[0] != orig_menu_vt[0]:
            raise AssertionError(f"Shadow MenuWindow RTTI COL mismatch: {hex(shadow_menu_vt[0])} != {hex(orig_menu_vt[0])}")
        hooked = {0, 1, 4, 5, 6}
        if manual:
            hooked.update({11, 39, 40, 41})
        for slot in hooked:
            if not in_plugin(shadow_menu_vt[slot + 1]):
                raise AssertionError(f"Shadow MenuWindow vt[{slot}] = {hex(shadow_menu_vt[slot + 1])} not inside menu_fix.dll")
        for slot in set(range(45)) - hooked:
            if shadow_menu_vt[slot + 1] != orig_menu_vt[slot + 1]:
                raise AssertionError(f"Unexpected change to MenuWindow slot {slot}")
            if not in_exe(shadow_menu_vt[slot + 1]):
                raise AssertionError(f"Shadow MenuWindow vt[{slot}] = {hex(shadow_menu_vt[slot + 1])} not inside host exe")

        # Shadow MouseSourceState vtable: index 0 is RTTI COL (-1), indices 1..2 are slots 0..1.
        if shadow_mss_vt[0] != orig_mss_vt[0]:
            raise AssertionError(f"Shadow MouseSourceState RTTI COL mismatch: {hex(shadow_mss_vt[0])} != {hex(orig_mss_vt[0])}")
        if shadow_mss_vt[1] != host_base + RVA_MOUSE_STATE_DTOR:
            raise AssertionError(
                f"Shadow MouseSourceState vt[0] = {hex(shadow_mss_vt[1])} != {hex(host_base + RVA_MOUSE_STATE_DTOR)}"
            )
        if not in_plugin(shadow_mss_vt[2]):
            raise AssertionError(f"Shadow MouseSourceState vt[1] = {hex(shadow_mss_vt[2])} not inside menu_fix.dll")

        # Original .rdata vtables must remain completely untouched.
        if (orig_menu_vt[1] != host_base + RVA_MENU_WINDOW_DTOR
                or orig_menu_vt[2] != host_base + RVA_MENU_MOUSE_THUNK
                or orig_menu_vt[12] != host_base + 0x90E480
                or orig_menu_vt[40] != host_base + 0x15AC30
                or orig_menu_vt[41] != host_base + 0x90D550
                or orig_menu_vt[42] != host_base + 0x15AA60
                or orig_mss_vt[1] != host_base + RVA_MOUSE_STATE_DTOR
                or orig_mss_vt[2] != host_base + RVA_MOUSE_STATE_TIMER):
            raise AssertionError("Original .rdata vtable was unexpectedly modified")

        overview = call_tool("sv_project_overview")
        print("sv_project_overview keys:", sorted(overview.keys()))
        if manual:
            _ = input("Try the track-header voicebank and File > Edit hover in this test host, then press Enter. ")
            proc = k32.OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION, False, engine_pid)
            if not proc:
                raise OSError(f"Cannot read menu trace for PID {engine_pid}")
            try:
                trace = read_trace(lambda addr, size: read_bytes(proc, addr, size), plugin_base + diag_rva)
                for line in format_trace(trace):
                    print(line)
            finally:
                k32.CloseHandle(proc)
            end_info = call_tool("sv_host_info")
            if end_info["pid"] != engine_pid or end_info["window"]["otherWindows"] != 0:
                raise AssertionError("Unexpected host or extra window after manual menu test")
            if not any(e.name == "open" for e in trace):
                raise AssertionError("No menu was observed in the dedicated Flat window")
    finally:
        if host is not None:
            stop_host(host)

    remaining = host_processes()
    if remaining:
        raise AssertionError(f"Host processes still running after shutdown: {remaining}")
    print("PASS: menu_fix/tests/live_verify.py")


if __name__ == "__main__":
    main()
