#!/usr/bin/env python3
"""Create notes in the empty host project via real UI interaction:
double-click on the piano roll creates a note at that position (SynthV default tool).
Zero-human: synthesized mouse input.

Usage: python -X utf8 tools/ui_create_notes.py <count> [track_selector_click]
"""
import ctypes
import ctypes.wintypes as wt
import sys
import time

user32 = ctypes.windll.user32


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long), ("dy", ctypes.c_long), ("mouseData", ctypes.c_ulong),
                ("dwFlags", ctypes.c_ulong), ("time", ctypes.c_ulong),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)

    class _U(ctypes.Union):
        _fields_ = [("mi", MOUSEINPUT)]
    _fields_ = [("type", ctypes.c_ulong), ("u", _U)]


LEFTDOWN = 0x0002
LEFTUP = 0x0004


def mouse_event_seq(x, y, events):
    old = wt.POINT()
    user32.GetCursorPos(ctypes.byref(old))
    user32.SetCursorPos(x, y)
    time.sleep(0.12)
    for flag in events:
        i = INPUT(type=0)
        i.mi = MOUSEINPUT(dwFlags=flag)
        user32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INPUT))
        time.sleep(0.07)
    time.sleep(0.15)
    user32.SetCursorPos(old.x, old.y)


def dbl_click(x, y):
    mouse_event_seq(x, y, [LEFTDOWN, LEFTUP, LEFTDOWN, LEFTUP])


def click(x, y):
    mouse_event_seq(x, y, [LEFTDOWN, LEFTUP])


def find_host():
    hwnd = 0
    rect = None

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(h, l):
        nonlocal hwnd, rect
        t = ctypes.create_unicode_buffer(128)
        user32.GetWindowTextW(h, t, 128)
        if t.value.startswith("Synthesizer V Studio 2 Pro"):
            hwnd = h
            r = wt.RECT()
            user32.GetWindowRect(h, ctypes.byref(r))
            rect = (r.left, r.top, r.right, r.bottom)
        return True
    user32.EnumWindows(cb, 0)
    return hwnd, rect


def main():
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    hwnd, rect = find_host()
    if not hwnd:
        print("[!] host window not found")
        return 1
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.8)
    l, t, r, b = rect
    # piano roll: the lower ~60% of the window, left ~70% width
    x0 = l + (r - l) // 10
    y0 = t + (b - t) // 2
    dx = (r - l) // 14
    dy = (b - t) // 22
    for i in range(count):
        dbl_click(x0 + i * dx, y0 + 6 * dy)
        time.sleep(0.25)
    print(f"[*] created ~{count} notes via UI double-click")
    return 0


if __name__ == "__main__":
    sys.exit(main())
