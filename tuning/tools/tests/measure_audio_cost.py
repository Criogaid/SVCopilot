"""手动复测 F：独立进程的 --help 冷启动；加 --model 才跑 tuning/.venv 自带的 CREPE。本地合成信号。"""

import ctypes
import io
import os
import runpy
import sys
import time
from contextlib import redirect_stdout


def peak_mib():
    """Windows x64 进程累计峰值工作集，不是单个函数的内存用量。"""
    if sys.platform == "win32" and ctypes.sizeof(ctypes.c_void_p) == 8:
        counters = (ctypes.c_size_t * 12)()  # cb, PageFaultCount, PeakWorkingSetSize, ...
        if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1), ctypes.byref(counters), ctypes.sizeof(counters)):
            return round(counters[1] / 1048576, 1)


def startup(name):
    sys.argv = [name, "--help"]  # Called only in a fresh child process.
    with redirect_stdout(io.StringIO()):
        start = time.perf_counter()
        try:
            runpy.run_module("tools.audio." + name, run_name="__main__")
        except SystemExit as exc:
            if exc.code:
                raise
        return time.perf_counter() - start, peak_mib()


def measure(root):
    from unittest.mock import patch

    import numpy as np
    import soundfile as sf
    import torch
    from tools.audio import crepe_cache, crepe_pitch, voice_features

    torch.set_num_threads(1)
    for rate, channels in ((48000, 2), (44100, 1), (44100, 2), (96000, 2)):
        path = root / "test.wav"
        t = np.arange(2 * rate + 3) / rate
        x = .14 * np.sin(2*np.pi*262*t) + .03 * np.sin(2*np.pi*524*t)
        x += np.random.default_rng(129).normal(0, .002, len(t))
        x[(t > .75) & (t < 1.2)] = 0
        sf.write(path, np.column_stack((x, .83*x)) if channels == 2 else x, rate, subtype="FLOAT")
        # 每个样本单独从空库开始。只把第二次调用称为热运行。
        with patch.object(crepe_cache, "CACHE", root / f"{rate}-{channels}.sqlite"):
            for phase in ("cold", "warm"):
                start = time.perf_counter()
                with patch.object(sf.SoundFile, "read", autospec=True, side_effect=sf.SoundFile.read) as reads:
                    voice = voice_features.Voice(path, 3.9375, 4.30894, 5.67215)
                    np.random.seed(0)
                    sub = crepe_pitch.crepe_pitch(path, .66, 1.15, leaps=True, window=voice.window)
                    report = voice_features.analyze(voice, 4.30894, 5.67215, None)
                elapsed = time.perf_counter() - start
                if phase == "cold":
                    first = voice.times, voice.midi, sub, report
                else:
                    np.testing.assert_array_equal(voice.times, first[0])
                    np.testing.assert_array_equal(voice.midi, first[1])
                    if (sub, report) != first[2:]:
                        raise ValueError("补测或干声报告在热运行中发生变化")
                print(rate, channels, phase, f"{elapsed:.4f}s", peak_mib(), "MiB",
                      reads.call_count, "reads", np.isfinite(voice.midi).sum(), "/", len(voice.midi), "voiced")
                del voice


def main():
    import argparse
    import json
    import statistics
    import subprocess
    from pathlib import Path
    from tempfile import TemporaryDirectory

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", action="store_true", help="用 tuning/.venv 的 torchcrepe 实测，不读歌、不联网")
    args = parser.parse_args()
    for name in ("voice_estimate", "words"):
        command = [sys.executable, "-B", "-X", "utf8", "-c",
                   "import json,sys; from tools.tests.measure_audio_cost import startup; print(json.dumps(startup(sys.argv[1])))",
                   name]
        times, peaks = zip(*(json.loads(subprocess.check_output(command, timeout=45)) for _ in range(3)))
        print(name, f"{statistics.median(times):.4f}s", statistics.median(peaks) if all(peaks) else None, "MiB")
    if args.model:
        with TemporaryDirectory(prefix="sv2-cost-") as folder:
            measure(Path(folder))


if __name__ == "__main__":
    os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", HF_HUB_OFFLINE="1")
    main()
