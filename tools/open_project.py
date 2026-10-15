#!/usr/bin/env python3
"""Open a project in the running host with zero human interaction:
post WM_DROPFILES with a global DROPFILES block to the host JUCE window
(native file-open path, same as Explorer drag-drop).

Usage: python -X utf8 tools/open_project.py <svp>
"""
import ctypes
import ctypes.wintypes as wt
import sys
import time

user32 = ctypes.windll.user32
shell32 = ctypes.windll.shell32
kernel32 = ctypes.windll.kernel32

WM_DROPFILES = 0x0233
GMEM_MOVEABLE = 0x0002


def main():
    path = sys.argv[1]
    hwnd = 0

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(h, l):
        nonlocal hwnd
        title = ctypes.create_unicode_buffer(128)
        user32.GetWindowTextW(h, title, 128)
        cls = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(h, cls, 64)
        if title.value.startswith("Synthesizer V Studio 2 Pro") and "JUCE" in cls.value:
            hwnd = h
        return True
    user32.EnumWindows(cb, 0)
    if not hwnd:
        print("[!] host window not found")
        return 1

    chars = len(path) + 2  # path + NUL + final list NUL
    blob_size = 20 + chars * 2
    kernel32.GlobalAlloc.restype = ctypes.c_void_p
    kernel32.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
    kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalLock.restype = ctypes.c_void_p
    hglob = kernel32.GlobalAlloc(GMEM_MOVEABLE, blob_size)
    ptr = kernel32.GlobalLock(hglob) or 0
    # DROPFILES: DWORD pFiles; BOOL pt.xy; BOOL fNC; BOOL fWide  (20 bytes on x64: 4+8+4+4)
    ctypes.memset(ptr, 0, 20)
    ctypes.c_uint32.from_address(ptr).value = 20          # pFiles = offset of paths
    ctypes.c_uint32.from_address(ptr + 16).value = 1      # fWide = TRUE
    src = ctypes.create_unicode_buffer(path + "\0")
    ctypes.memmove(ptr + 20, src, chars * 2)
    kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalUnlock(hglob)

    shell32.DragAcceptFiles(hwnd, True)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.3)
    user32.SendMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p]
    res = user32.SendMessageW(hwnd, WM_DROPFILES, hglob, None)
    print("[*] WM_DROPFILES sent, result", res)
    time.sleep(1.5)
    kernel32.GlobalFree.argtypes = [ctypes.c_void_p]
    kernel32.GlobalFree(hglob)
    return 0


if __name__ == "__main__":
    sys.exit(main())
