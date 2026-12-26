"""对齐到 SV2 工程时钟的立体声片段。"""

import math
import struct
from array import array
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import BinaryIO

from tools.capture import NoteSpan

SR = 48_000
SCALE = 1 << 23
PCM, FLOAT, EXTENSIBLE = 1, 3, 0xFFFE


@dataclass(frozen=True)
class Syllable:
    onset: int
    lyric: str
    phones: tuple[tuple[str, float, float], ...]
    source: NoteSpan | None = field(default=None, compare=False, repr=False)
    original: tuple[tuple[str, float, float], ...] | None = field(default=None, compare=False, repr=False)

    @property
    def attack_cut(self):
        return self.original is not None and self.original[0][1] != self.start

    @property
    def release_cut(self):
        return self.original is not None and self.original[-1][2] != self.end

    @property
    def start(self):
        return self.phones[0][1]

    @property
    def end(self):
        return self.phones[-1][2]


def wav_layout(stream: BinaryIO, *, exact_bits: bool = False) -> tuple[tuple[int, int, int, int], int]:
    """返回（格式、声道数、采样率、位深）和 data 块的字节数，读取位置停在音频数据开头。

    标准库的 wave 不读浮点 WAV，所以这里自己找 fmt 与 data 块。
    """
    head = stream.read(12)
    if head[:4] != b"RIFF" or head[8:] != b"WAVE":
        raise ValueError("不是 RIFF WAV 文件")
    layout = None
    while len(head := stream.read(8)) == 8:
        name, size = struct.unpack("<4sI", head)
        if name == b"data":
            if layout is None:
                raise ValueError("WAV 的 data 块之前没有 fmt 块")
            return layout, size
        if name == b"fmt ":
            body = stream.read(size + size % 2)
            if size < 16 or len(body) < size:
                raise ValueError("WAV 的 fmt 块不完整")
            kind, channels, rate, byte_rate, align, bits = struct.unpack_from("<HHIIHH", body)
            if exact_bits and (align * 8 != channels * bits or byte_rate != rate * align):
                raise ValueError("WAV 帧宽或字节率与格式不符")
            if kind == EXTENSIBLE and size >= 40:
                extra, valid = struct.unpack_from("<HH", body, 16)
                if exact_bits and (extra < 22 or valid != bits):
                    raise ValueError("WAV 有效位深与容器不符")
                kind = struct.unpack_from("<I" if exact_bits else "<H", body, 24)[0]
            layout = kind, channels, rate, bits
        else:
            stream.seek(size + size % 2, 1)
    raise ValueError("WAV 没有 data 块")


def clip(path: Path, first: int, stop: int) -> array:
    """按帧截取交错的双声道采样。满刻度为 SCALE，浮点文件超过满刻度的采样原样保留。"""
    with path.open("rb") as stream:
        try:
            layout, size = wav_layout(stream)
        except ValueError as exc:
            raise ValueError(f"{path} {exc}") from exc
        if layout not in ((PCM, 2, SR, 24), (FLOAT, 2, SR, 32)):
            raise ValueError(f"{path} 需要 {SR} Hz、24 位 PCM 或 32 位浮点双声道 WAV")
        width = 2 * layout[3] // 8
        if first < 0 or stop > size // width:
            raise ValueError(f"{path} 未覆盖指定工程区间，请核对导出起点和长度")
        stream.seek(width * first, 1)
        data = stream.read(width * (stop - first))
    if len(data) != width * (stop - first):
        raise ValueError(f"{path} 音频数据不完整")
    if layout[0] == FLOAT:
        samples = array("d", (x * SCALE for (x,) in struct.iter_unpack("<f", data)))
        if not all(map(math.isfinite, samples)):
            raise ValueError(f"{path} 含有非有限的采样值")
        return samples
    # 有符号高 16 位加低字节，保留原生 24 位的最低位和左右声道次序。
    return array("i", (hi * 256 + lo for lo, hi in struct.iter_unpack("<Bh", data)))


def rms(samples: Sequence[float]) -> float:
    return math.sqrt(sum(x * x for x in samples) / len(samples)) / SCALE


def difference(a: Sequence[float], b: Sequence[float]) -> dict[str, float]:
    energy = peak = 0.0
    for x, y in zip(a, b, strict=True):
        delta = x - y
        energy += delta * delta
        peak = max(peak, abs(delta))
    return {"peak": peak / SCALE, "rms": math.sqrt(energy / len(a)) / SCALE}
