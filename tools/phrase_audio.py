"""对齐到 SynthV 工程时钟的立体声 PCM 片段。"""

import math
import struct
import wave
from array import array
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

SR = 48_000
SCALE = 1 << 23


@dataclass(frozen=True)
class Syllable:
    onset: int
    lyric: str
    phones: tuple[tuple[str, float, float], ...]

    @property
    def start(self):
        return self.phones[0][1]

    @property
    def end(self):
        return self.phones[-1][2]


def clip(path: Path, first: int, stop: int):
    with wave.open(str(path), "rb") as wav:
        if (wav.getframerate(), wav.getsampwidth(), wav.getnchannels()) != (SR, 3, 2):
            raise ValueError(f"{path} 需要 {SR} Hz、24 位 PCM 双声道 WAV")
        if first < 0 or stop > wav.getnframes():
            raise ValueError(f"{path} 未覆盖指定工程区间，请核对导出起点和长度")
        wav.setpos(first)
        data = wav.readframes(stop - first)
    if len(data) != 6 * (stop - first):
        raise ValueError(f"{path} 音频数据不完整")
    return decode_pcm(data)


def decode_pcm(data: bytes):
    # 有符号高 16 位加低字节，保留原生 24 位的最低位和左右声道次序。
    return array("i", (hi * 256 + lo for lo, hi in struct.iter_unpack("<Bh", data)))


def rms(samples: Sequence[int]) -> float:
    return math.sqrt(sum(x * x for x in samples) / len(samples)) / SCALE


def difference(a: Sequence[int], b: Sequence[int]) -> dict[str, float]:
    energy = peak = 0
    for x, y in zip(a, b, strict=True):
        delta = x - y
        energy += delta * delta
        peak = max(peak, abs(delta))
    return {"peak": peak / SCALE, "rms": math.sqrt(energy / len(a)) / SCALE}
