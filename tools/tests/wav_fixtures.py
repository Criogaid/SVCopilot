"""Build small RIFF fixtures independently of the production WAV reader and writer."""

import struct


def chunk(name: bytes, body: bytes) -> bytes:
    return struct.pack("<4sI", name, len(body)) + body + bytes(len(body) % 2)


def wav(*chunks: bytes) -> bytes:
    return chunk(b"RIFF", b"WAVE" + b"".join(chunks))


def fmt_chunk(kind: int, bits: int, *, extensible: bool = False, channels: int = 2, rate: int = 48000) -> bytes:
    width = channels * bits // 8
    body = struct.pack("<HHIIHH", 0xFFFE if extensible else kind, channels, rate, rate * width, width, bits)
    if extensible:
        # 扩展长度、有效位数、左右声道掩码和子格式 GUID。
        body += struct.pack("<HHII", 22, bits, 3, kind) + bytes.fromhex("0000 1000 8000 00aa00389b71")
    return chunk(b"fmt ", body)
