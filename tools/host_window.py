"""只截取 MCP 对应的 SV2 窗口，列出宿主的其他可见窗口。"""

import argparse
import ctypes as ct
import json
import struct
import zlib
from ctypes import wintypes as wt
from pathlib import Path

from tools import host_session as host


def _chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def _png(width: int, height: int, bgrx: bytes) -> bytes:
    # DIB 自顶向下，每个像素的第四字节未定义。PNG 各行使用无过滤器的 RGB。
    row = width * 3
    rgb = bytearray((row + 1) * height)
    for y in range(height):
        source = bgrx[4 * width * y:4 * width * (y + 1)]
        start = y * (row + 1) + 1
        for i in range(3):
            rgb[start + i:start + row:3] = source[2 - i::4]
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", header)
            + _chunk(b"IDAT", zlib.compress(rgb)) + _chunk(b"IEND", b""))


def _capture(user, hwnd: wt.HWND, pid: int) -> bytes:
    gdi = ct.WinDLL("gdi32", use_last_error=True)
    user.GetWindowDC.restype = wt.HDC
    gdi.CreateCompatibleDC.restype = wt.HDC
    gdi.CreateCompatibleBitmap.restype = wt.HBITMAP
    gdi.SelectObject.restype = wt.HGDIOBJ
    owner = wt.DWORD()
    user.GetWindowThreadProcessId(hwnd, ct.byref(owner))
    if owner.value != pid or user.IsIconic(hwnd) or user.IsHungAppWindow(hwnd):
        raise RuntimeError("窗口已更换、最小化或无响应，未截图")
    rect = wt.RECT()
    if not user.GetWindowRect(hwnd, ct.byref(rect)):
        raise ct.WinError(ct.get_last_error())
    w, h = rect.right - rect.left, rect.bottom - rect.top
    dc = wt.HDC(user.GetWindowDC(hwnd))
    if not dc:
        raise ct.WinError(ct.get_last_error())
    target, bitmap = wt.HDC(), wt.HBITMAP()
    try:
        target = wt.HDC(gdi.CreateCompatibleDC(dc))
        bitmap = wt.HBITMAP(gdi.CreateCompatibleBitmap(dc, w, h))
        if not target or not bitmap:
            raise ct.WinError(ct.get_last_error())
        old = wt.HGDIOBJ(gdi.SelectObject(target, bitmap))
        if not old:
            raise ct.WinError(ct.get_last_error())
        try:
            # PW_RENDERFULLCONTENT 只请求这个窗口绘制，不激活窗口，也不读取桌面。
            if not user.PrintWindow(hwnd, target, 2):
                raise RuntimeError("SV2 未能绘制窗口")
        finally:
            gdi.SelectObject(target, old)
        header = ct.create_string_buffer(40)
        struct.pack_into("<IiiHH", header, 0, 40, w, -h, 1, 32)
        buf = ct.create_string_buffer(w * h * 4)
        if gdi.GetDIBits(target, bitmap, 0, h, buf, header, 0) != h:
            raise RuntimeError("窗口图像不完整")
        return _png(w, h, buf.raw)
    finally:
        if bitmap:
            gdi.DeleteObject(bitmap)
        if target:
            gdi.DeleteDC(target)
        user.ReleaseDC(hwnd, dc)


def snapshot(path: Path):
    user = ct.WinDLL("user32", use_last_error=True)
    user.SetProcessDPIAware()
    pid = host.call_tool("sv_host_info")["pid"]
    if pid not in host.host_processes():
        raise RuntimeError("MCP 进程不是本机的 SynthV 宿主")
    windows = host.titled_windows(pid)
    if not windows:
        raise RuntimeError("宿主没有可见的带标题窗口")
    main = wt.HWND(windows[0])
    titles = []
    for handle in windows:
        hwnd = wt.HWND(handle)
        title = ct.create_unicode_buffer(user.GetWindowTextLengthW(hwnd) + 1)
        user.GetWindowTextW(hwnd, title, len(title))
        titles.append(title.value)
    enabled = bool(user.IsWindowEnabled(main))
    image = _capture(user, main, pid)
    if host.call_tool("sv_host_info")["pid"] != pid or host.titled_windows(pid) != windows:
        raise RuntimeError("截图期间宿主或窗口列表发生变化，请重新观察")
    with path.open("xb") as stream:
        stream.write(image)
    return {"pid": pid, "main": titles[0], "enabled": enabled, "otherWindows": titles[1:],
            "image": str(path.resolve()), "check": "inspect_windows" if not enabled or titles[1:] else "inspect_image"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("png", type=Path, help="新 PNG 文件，已有文件不会被覆盖")
    try:
        result = snapshot(parser.parse_args().png)
    except (OSError, RuntimeError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(result, ensure_ascii=False))
