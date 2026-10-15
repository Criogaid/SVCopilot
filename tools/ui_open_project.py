#!/usr/bin/env python3
"""Zero-human project open via native UI automation:
focus host, open File menu (Alt+F is JUCE menubar? SynthV has no menubar - it's a custom UI).
Synthesizer V Studio 2 uses a hamburger/sidebar. Fallback that ALWAYS works with JUCE:
the host installs a JUCE FileBrowser for drag-drop of PROJECT FILES onto the ARRANGEMENT area
(WM_DROPFILES failed on main window; JUCE's PerformDragDrop uses OleDropTarget on the HWND,
which IGNORES synthetic WM_DROPFILES). => Use real OLE drop via DoDragDrop? Cannot without a source.
=> Use UIA: Invoke 'Open' through the app's command system? JUCE exposes nothing.
=> FINAL RELIABLE OPTION: keyboard: host supports shortcuts: Ctrl+Shift+O? Check the host's shortcut
list from docs: SynthV shortcuts: Ctrl+O = Open Project (works in main window).
We must ensure keyboard focus is on the JUCE peer (child). Click the arrangement first, then Ctrl+O.
"""
import ctypes
import ctypes.wintypes as wt
import sys
import time

user32 = ctypes.windll.user32

INPUT_KEYBOARD = 1
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
VK_CONTROL = 0x11
VK_O = 0x4F
VK_RETURN = 0x0D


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


def key(vk, up=False):
    i = INPUT(type=INPUT_KEYBOARD)
    i.ki = KEYBDINPUT(wVk=vk, dwFlags=KEYEVENTF_KEYUP if up else 0)
    user32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INPUT))


def click(x, y):
    old = wt.POINT()
    user32.GetCursorPos(ctypes.byref(old))
    user32.SetCursorPos(x, y)
    time.sleep(0.15)
    for flag in (0x0002, 0x0004):  # LEFTDOWN, LEFTUP
        i = INPUT(type=0)
        i.mi = MOUSEINPUT(dwFlags=flag)
        user32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INPUT))
        time.sleep(0.06)
    time.sleep(0.2)
    user32.SetCursorPos(old.x, old.y)


def type_text(text):
    for ch in text:
        for flags in (KEYEVENTF_UNICODE, KEYEVENTF_UNICODE | KEYEVENTF_KEYUP):
            i = INPUT(type=INPUT_KEYBOARD)
            i.ki = KEYBDINPUT(wVk=0, wScan=ord(ch), dwFlags=flags)
            user32.SendInput(1, ctypes.byref(i), ctypes.sizeof(INPUT))
            time.sleep(0.015)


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
    import sys
    path = sys.argv[1]
    hwnd, rect = find_host()
    if not hwnd:
        print("[!] host window not found")
        return 1
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.8)
    # click into the arrangement/editor area (center) to give JUCE keyboard focus
    l, t, r, b = rect
    click((l + r) // 2, t + (b - t) // 2)
    time.sleep(0.4)
    # Ctrl+O
    key(VK_CONTROL)
    time.sleep(0.05)
    key(VK_O)
    time.sleep(0.08)
    key(VK_O, True)
    key(VK_CONTROL, True)
    time.sleep(1.5)
    # find the file dialog (native: class '#32770')
    dlg = user32.FindWindowW("#32770", None)
    tries = 0
    while not dlg and tries < 10:
        time.sleep(0.5)
        dlg = user32.FindWindowW("#32770", None)
        tries += 1
    print("[*] dialog:", hex(dlg) if dlg else None)
    if not dlg:
        return 2
    user32.SetForegroundWindow(dlg)
    time.sleep(0.4)
    type_text(path)
    time.sleep(0.4)
    key(VK_RETURN)
    time.sleep(0.1)
    key(VK_RETURN, True)
    time.sleep(2.0)
    print("[*] open attempted")
    return 0


if __name__ == "__main__":
    sys.exit(main())
