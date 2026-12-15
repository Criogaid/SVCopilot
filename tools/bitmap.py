"""顶行在前的 32 位 BGRX 位图，编码成无透明通道的 PNG。"""

import struct
import zlib


def _chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def png(width: int, height: int, bgrx: bytes | bytearray) -> bytes:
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