#!/usr/bin/env python3
"""Create notes in the host piano roll via synthesized double-clicks at explicit coordinates.

Usage: python -X utf8 tools/ui_click_notes.py x1,y1 x2,y2 ...
"""
import ctypes
import ctypes.wintypes as wt
import sys
import time

u = ctypes.windll.user32


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", ctypes.c_ulong),
                ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]


class INPUT(ctypes.Structure):
    class _U(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT)]
    _anonymous_ = ("u",)
    _fields_ = [("type", ctypes.c_ulong), ("u", _U)]


def click_at(x, y, double=False):
    old = wt.POINT()
    u.GetCursorPos(ctypes.byref(old))
    u.SetCursorPos(x, y)
    time.sleep(0.12)
    evs = [0x0002, 0x0004] * (2 if double else 1)
    for f in evs:
        i = INPUT(type=0)
        i.mi = MOUSEINPUT(dwFlags=f)
        u.SendInput(1, ctypes.byref(i), ctypes.sizeof(INPUT))
        time.sleep(0.07)
    time.sleep(0.15)
    u.SetCursorPos(old.x, old.y)


def find_host():
    hwnd = 0

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(h, l):
        nonlocal hwnd
        t = ctypes.create_unicode_buffer(128)
        u.GetWindowTextW(h, t, 128)
        if t.value.startswith("Synthesizer V Studio 2 Pro"):
            hwnd = h
        return True
    u.EnumWindows(cb, 0)
    return hwnd


def main():
    hwnd = find_host()
    if not hwnd:
        print("[!] host not found")
        return 1
    u.SetForegroundWindow(hwnd)
    time.sleep(0.8)
    for arg in sys.argv[1:]:
        x, y = (int(v) for v in arg.split(","))
        click_at(x, y, double=True)
        time.sleep(0.25)
    print("[*] clicks done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
