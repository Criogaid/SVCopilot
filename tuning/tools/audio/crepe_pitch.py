"""用 CREPE 每 10 ms 测一次人声音高，输出 [[文件秒, MIDI 或 null, 周期性], ...]。周期性不高于阈值的帧记为 null。

截窗从实际读取的首个采样起算。转换到工程秒时只加一次文件原点。
--bound 保留包括解码尾帧的原表，另存整份音源的路径、SHA-256 和实际取样区间。
两种 Viterbi 读数都保留未加抖动、未平滑的 viterbiBins，仅用于排除单次跳变和量化台阶。

在 tuning/ 里用 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.crepe_pitch 音频.wav 结果.json --start 20 --end 25
"""

from __future__ import annotations

import argparse
from math import isfinite
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
import soundfile as sf

from tools.audio.report import write
from tools.pitch_frames import ViterbiFrames
from tools.production_files import check_states, digest, file_states

if TYPE_CHECKING:
    from tools.audio.common import Window

RATE, HOP = 16000, 160
DEFAULT_THRESHOLD = 0.35


def crepe_pitch(path: Path, start: float = 0.0, end: float | None = None,
                threshold: float = DEFAULT_THRESHOLD, leaps: bool = False, *,
                window: Window | None = None, bin_centers: bool = False,
                coverage: dict | None = None) -> list[list[float | None]]:
    """leaps 逐帧取最可能的音高，不限制相邻帧的变化，能跟上翻音那样的突跳，但更容易出现零星错帧。
    bin_centers 仅用于 Viterbi 复核切片差异，仍保留原有的频率平滑、周期性和门限。
    coverage 如提供，记录音源采样率、总采样帧数及实际读到的原采样区间 [first, last)。
    """
    if bin_centers and leaps:
        raise ValueError("bin_centers 仅限 Viterbi，不能与 leaps 同用")
    if not isfinite(start) or start < 0 or end is not None and (not isfinite(end) or end <= start):
        raise ValueError("需要非负且递增的文件秒")
    if not 0 <= threshold <= 1:
        raise ValueError("周期性阈值须在 0 到 1 之间")

    import torch
    import torchaudio
    import torchcrepe

    from tools.audio import crepe_cache

    audio = window.file_slice(path, start, end) if window is not None else None
    if audio is None:
        with sf.SoundFile(path) as stream:
            rate, total = stream.samplerate, stream.frames
            first = round(start * rate)
            last = total if end is None else min(total, round(end * rate))
            if last <= first:
                raise ValueError("所选区间内没有音频采样")
            stream.seek(first)
            audio = stream.read(last - first, always_2d=True)
    else:
        rate, total = window.rate, window.frames
        first = round(start * rate)  # Same native sample index as Window.file_slice.
    # A shared window may hold extra tail samples specifically for this
    # decoder. Only its primary samples have been checked by read_window.
    if not len(audio) or not np.isfinite(audio).all():
        raise ValueError(f"{path} 的音高测量区间为空或含有非有限的采样值")
    # One centre alone cannot support the decoder's three-frame median.
    if len(audio)*RATE < HOP*rate:
        raise ValueError("音高测量区间不足 10 ms，无法估计周期性")
    signal = torch.tensor(audio.mean(axis=1))[None]
    signal = torchaudio.functional.resample(signal, rate, RATE)
    selected = []

    def viterbi(probabilities):
        # Keep the original decode, including its random draw and periodicity.
        bins, hz = torchcrepe.decode.viterbi(probabilities)
        selected.extend(bins[0].tolist())
        if bin_centers:
            # CREPE 格点相对 10 Hz 的音分原点，见 marl/crepe 的 core.py:to_local_average_cents。
            cents = 1997.3794084376191 + torchcrepe.CENTS_PER_BIN * bins
            hz = torchcrepe.convert.cents_to_frequency(cents)
        return bins, hz

    decoder = torchcrepe.decode.weighted_argmax if leaps else viterbi
    # 与 torchcrepe.predict 相同的步骤，只把网络计算换成带缓存的版本。先用双精度重采样和归一化，
    # 否则同一段声音的末位会随读取区间变化，缓存认不出来。
    batches = [torchcrepe.postprocess(crepe_cache.infer(frames.float()).T[None], 100, 1400, decoder, return_periodicity=True)
               for frames in torchcrepe.preprocess(signal, RATE, HOP, 512, "cpu")]
    pitch, periodicity = (torch.cat(part, 1) for part in zip(*batches, strict=True))
    periodicity = torchcrepe.filter.median(periodicity, 3)[0].numpy()
    pitch = torchcrepe.filter.mean(pitch, 3)[0].numpy()
    rows = []
    for i, (hz, p) in enumerate(zip(pitch, periodicity, strict=True)):
        # Combine native sample time and CREPE's hop before the single division.
        seconds = (first * RATE + i * HOP * rate) / (rate * RATE)
        # Compare and serialize the very same float, including values just
        # above a threshold that would otherwise round back down onto it.
        confidence = float(p)
        midi = round(float(69 + 12 * np.log2(hz / 440)), 3) if confidence > threshold else None
        rows.append([seconds, midi, confidence])
    if coverage is not None:
        coverage.update(sampleRate=rate, sourceFrames=total, first=first, last=first+len(audio))
    return ViterbiFrames(rows, selected) if selected else rows


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("audio", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--start", type=float, default=0.0)
    parser.add_argument("--end", type=float)
    parser.add_argument("--threshold", type=float, default=DEFAULT_THRESHOLD, help="周期性严格高于此值才记音高")
    parser.add_argument("--bound", action="store_true", help="核对音源及覆盖范围，另存有声帧的 Viterbi 选格")
    parser.add_argument("--bin-centers", action="store_true",
                        help="按 Viterbi 所选格点的中心频率复核，排除随机抖动，不消除分批与上下文差异")
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"{args.output} 已存在，请指定新文件")
    try:
        if args.bound:
            before = file_states([args.audio])
            source = str(args.audio.resolve())
            sha = digest(args.audio)
        np.random.seed(0)  # torchcrepe 给音高加随机抖动，固定种子让重复测量结果相同
        coverage = {} if args.bound else None
        rows = crepe_pitch(args.audio, args.start, args.end, args.threshold, bin_centers=args.bin_centers,
                           coverage=coverage)
        if args.bound:
            check_states(before)
            table = dict(source=source, sha256=sha, coverage=coverage, frames=rows)
            if isinstance(rows, ViterbiFrames):
                table["viterbiBins"] = rows.viterbi_bins
            write(table, args.output)
        else:
            write(rows, args.output)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(2, f"测量失败：{exc}\n")


if __name__ == "__main__":
    main()
