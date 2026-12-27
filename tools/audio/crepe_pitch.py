"""用 CREPE 每 10 ms 测一次人声音高，输出 [[秒, MIDI 或 null, 周期性], ...]。周期性不高于阈值的帧记为 null。

用根目录的 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.crepe_pitch 音频.wav 结果.json --start 20 --end 25
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
import soundfile as sf

if TYPE_CHECKING:
    from tools.audio.common import Window

RATE, HOP = 16000, 160


def _bin_centers(probabilities):
    """保留上游 Viterbi 选格，只替换返回的带抖动频率。上游仍消耗原有的随机数。"""
    import torchcrepe

    bins, _ = torchcrepe.decode.viterbi(probabilities)
    # CREPE 格点相对 10 Hz 的音分原点，见 marl/crepe 的 core.py:to_local_average_cents。
    cents = 1997.3794084376191 + torchcrepe.CENTS_PER_BIN * bins
    return bins, torchcrepe.convert.cents_to_frequency(cents)


def crepe_pitch(path: Path, start: float = 0.0, end: float | None = None,
                threshold: float = 0.35, leaps: bool = False, *,
                window: Window | None = None, bin_centers: bool = False) -> list[list[float | None]]:
    """leaps 逐帧取最可能的音高，不限制相邻帧的变化，能跟上翻音那样的突跳，但更容易出现零星错帧。
    bin_centers 仅用于 Viterbi 复核切片差异，仍保留原有的频率平滑、周期性和门限。
    """
    if bin_centers and leaps:
        raise ValueError("bin_centers 仅限 Viterbi，不能与 leaps 同用")

    import torch
    import torchaudio
    import torchcrepe

    from tools.audio import crepe_cache

    audio = window.file_slice(path, start, end) if window is not None else None
    if audio is None:
        with sf.SoundFile(path) as stream:
            rate = stream.samplerate
            first = round(start * rate)
            stream.seek(first)
            audio = stream.read(-1 if end is None else round(end * rate) - first, always_2d=True)
    else:
        rate = window.rate
    signal = torch.tensor(audio.mean(axis=1))[None]
    signal = torchaudio.functional.resample(signal, rate, RATE)
    decoder = torchcrepe.decode.weighted_argmax if leaps else torchcrepe.decode.viterbi
    if bin_centers:
        decoder = _bin_centers
    # 与 torchcrepe.predict 相同的步骤，只把网络计算换成带缓存的版本。先用双精度重采样和归一化，
    # 否则同一段声音的末位会随读取区间变化，缓存认不出来。
    batches = [torchcrepe.postprocess(crepe_cache.infer(frames.float()).T[None], 100, 1400, decoder, return_periodicity=True)
               for frames in torchcrepe.preprocess(signal, RATE, HOP, 512, "cpu")]
    pitch, periodicity = (torch.cat(part, 1) for part in zip(*batches, strict=True))
    periodicity = torchcrepe.filter.median(periodicity, 3)[0].numpy()
    pitch = torchcrepe.filter.mean(pitch, 3)[0].numpy()
    return [[round(start + i * HOP / RATE, 3),
             round(float(69 + 12 * np.log2(hz / 440)), 3) if p > threshold else None, round(float(p), 2)]
            for i, (hz, p) in enumerate(zip(pitch, periodicity, strict=True))]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("audio", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument("--end", type=float)
    parser.add_argument("--threshold", type=float, default=0.35, help="判定有音高所需的周期性")
    parser.add_argument("--bin-centers", action="store_true",
                        help="按 Viterbi 所选格点的中心频率复核，排除随机抖动，不消除分批与上下文差异")
    args = parser.parse_args()
    np.random.seed(0)  # torchcrepe 给音高加随机抖动（幅度约 0.1 半音），固定种子让重复测量结果相同
    rows = crepe_pitch(args.audio, args.start, args.end, args.threshold, bin_centers=args.bin_centers)
    args.output.write_text(json.dumps(rows), encoding="utf-8")
