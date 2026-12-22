"""每 10 ms 测一次响度（dB）和亮度（2.5–8 kHz 与 100–2500 Hz 的能量比，dB），输出 [[秒, 响度, 亮度], ...]。

用根目录的 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.frame_features 音频.wav 结果.json
"""

import argparse
import json
from math import gcd
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

RATE, FRAME, HOP = 44100, 2048, 441


def frame_features(path: Path, offset: float = 0.0, channel: str = "mid") -> list[list[float]]:
    audio, rate = sf.read(path, always_2d=True)
    audio = audio.mean(axis=1) if channel == "mid" else audio[:, 0]
    if rate != RATE:
        common = gcd(RATE, rate)
        audio = resample_poly(audio, RATE // common, rate // common)
    window, freq = np.hanning(FRAME), np.fft.rfftfreq(FRAME, 1 / RATE)
    low, high = (freq > 100) & (freq < 2500), (freq > 2500) & (freq < 8000)
    rows = []
    for i in range(0, len(audio) - FRAME + 1, HOP):
        frame = audio[i:i + FRAME]
        power = np.abs(np.fft.rfft(frame * window)) ** 2
        rows.append([
            round(offset + (i + FRAME / 2) / RATE, 3),
            round(float(10 * np.log10(np.mean(frame ** 2) + 1e-12)), 2),
            round(float(10 * np.log10((power[high].sum() + 1e-12) / (power[low].sum() + 1e-12))), 2),
        ])
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("audio", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--offset", type=float, default=0.0, help="音频开头对应的工程秒")
    parser.add_argument("--channel", choices=("mid", "left"), default="mid")
    args = parser.parse_args()
    args.output.write_text(json.dumps(frame_features(args.audio, args.offset, args.channel)), encoding="utf-8")
