"""Small synthetic MPEG-1 Layer III frames and their expected mono float WAV format."""

import struct

SAMPLE_RATE = 48000
SAMPLES_PER_FRAME = 1152

# 32 kb/s, 48 kHz, mono. Each 96-byte frame is independent (no bit reservoir).
_HEADER = bytes.fromhex("ff fb 14 c0")
SILENT_FRAME = _HEADER.ljust(96, b"\0")
# One Huffman table 1 pair (+1, 0) in the first granule, global gain 194.
# The second granule is silent. The three data bits 010 follow 17 bytes of side information.
_SIDE_INFO = bytes.fromhex("00 00 00 0c 03 84 00 80") + bytes(9)
PULSE_FRAME = (_HEADER + _SIDE_INFO + b"\x40").ljust(96, b"\0")


def lame_info_frame(frames: int) -> bytes:
    # Info's frame count excludes the tag itself. The two 12-bit LAME fields
    # specify 576 samples of encoder delay and 576 samples of padding.
    info = b"Info" + struct.pack(">II", 1, frames)
    lame = b"LAME3.100" + bytes(12) + bytes.fromhex("24 02 40")
    return (_HEADER + bytes(17) + info + lame).ljust(len(SILENT_FRAME), b"\0")


def wav_header(samples: int) -> bytes:
    size = samples * 4
    return (
        struct.pack("<4sI4s", b"RIFF", 50 + size, b"WAVE")
        + struct.pack("<4sIHHIIHHH", b"fmt ", 18, 3, 1, SAMPLE_RATE, SAMPLE_RATE * 4, 4, 32, 0)
        + struct.pack("<4sII4sI", b"fact", 4, samples, b"data", size)
    )
