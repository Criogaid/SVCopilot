#!/usr/bin/env python3
"""Trace engine calls on the UI thread while nudging note pitch via the host's
own keyboard path. Requires a note selection: we synthesize
  1. click on the piano roll area to focus it
  2. Ctrl+A (select all notes)
  3. Ctrl+Up (pitch nudge = genuine engine setPitch w/ undo)

Usage: python -X utf8 tools/ui_trace_setpitch.py
"""
import ctypes
import json
import sys
import time

import frida

user32 = ctypes.windll.user32
INPUT_KEYBOARD = 1
INPUT_MOUSE = 0
KEYEVENTF_KEYUP = 0x0002
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
VK_CONTROL = 0x11
VK_UP = 0x26
VK_A = 0x41


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", ctypes.c_ushort), ("wScan", ctypes.c_ushort),
                ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", ctypes.c_ulong),
                ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]


class INPUT(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]
    _anonymous_ = ("u",)
    _fields_ = [("type", ctypes.c_ulong), ("u", _U)]


def send_key(vk, up=False):
    inp = INPUT(type=INPUT_KEYBOARD)
    inp.ki = KEYBDINPUT(wVk=vk, dwFlags=KEYEVENTF_KEYUP if up else 0)
    user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))


def click(x, y):
    old = ctypes.wintypes.POINT()
    user32.GetCursorPos(ctypes.byref(old))
    user32.SetCursorPos(x, y)
    time.sleep(0.1)
    for flag in (MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP):
        inp = INPUT(type=INPUT_MOUSE)
        inp.mi = MOUSEINPUT(dwFlags=flag)
        user32.SendInput(1, ctypes.byref(inp), ctypes.sizeof(INPUT))
        time.sleep(0.05)
    time.sleep(0.2)


def combo(*vks, hold=0.06):
    for vk in vks:
        send_key(vk)
        time.sleep(0.03)
    time.sleep(hold)
    for vk in reversed(vks):
        send_key(vk, up=True)
        time.sleep(0.03)
    time.sleep(0.1)


JS = r"""
var seen = {};
var traced = 0;
var uiTid = null;
const ENGINE_LO = ptr('0x140700000'), ENGINE_HI = ptr('0x141200000');
rpc.exports = {
  start: function (hwndVal) {
    const GetTid = new NativeFunction(Process.getModuleByName('user32.dll').getExportByName('GetWindowThreadProcessId'), 'uint32', ['pointer','pointer']);
    uiTid = GetTid(ptr(hwndVal), ptr(0));
    send({uiThread: uiTid});
    Stalker.follow(uiTid, {
      events: { call: true },
      onReceive: function (events) {
        const parsed = Stalker.parse(events, {annotate: false, stringify: false});
        for (let i = 0; i < parsed.length; i++) {
          const ev = parsed[i];
          if (ev[0] === 'call') {
            const to = ev[2];
            if (to.compare(ENGINE_LO) >= 0 && to.compare(ENGINE_HI) < 0) {
              const k = to.toString(16);
              seen[k] = (seen[k] || 0) + 1;
              traced++;
            }
          }
        }
      }
    });
  },
  stop: function () {
    if (uiTid !== null) { Stalker.unfollow(uiTid); Stalker.flush(); }
    return { total: traced, hist: seen, tid: uiTid };
  }
};
"""


def main():
    import ctypes.wintypes
    pid = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes()
           if p.name == "synthv-studio.exe"][0]
    session = frida.attach(pid)
    sc = session.create_script(JS)
    sc.on("message", lambda m, d: print("[*]", m.get("payload")))
    sc.load()

    hwnd = 0
    rect = None

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(h, l):
        nonlocal hwnd, rect
        title = ctypes.create_unicode_buffer(128)
        user32.GetWindowTextW(h, title, 128)
        if title.value.startswith("Synthesizer V Studio 2 Pro"):
            hwnd = h
            r = ctypes.wintypes.RECT()
            user32.GetWindowRect(h, ctypes.byref(r))
            rect = (r.left, r.top, r.right, r.bottom)
        return True
    user32.EnumWindows(cb, 0)
    if not hwnd:
        print("[!] host window not found")
        return 1

    user32.SetForegroundWindow(hwnd)
    time.sleep(0.8)
    sc.exports_sync.start(hex(hwnd))
    time.sleep(0.3)

    # click into the piano-roll (center-lower area of the main window)
    l, t, r, b = rect
    click((l + r) // 2, (t + b) // 2 + (b - t) // 8)
    time.sleep(0.3)
    print("[*] Ctrl+A select all")
    combo(VK_CONTROL, VK_A)
    time.sleep(0.3)
    print("[*] Ctrl+Up nudge")
    combo(VK_CONTROL, VK_UP)
    time.sleep(0.6)

    res = sc.exports_sync.stop()
    session.detach()
    print("[*] traced", res["total"], "engine calls")
    for va, cnt in sorted(res["hist"].items(), key=lambda kv: -kv[1])[:50]:
        print(va, cnt)
    json.dump(res, open("captures/ui-nudge-trace.json", "w"))


if __name__ == "__main__":
    main()
