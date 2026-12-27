"""准备参考录音：分离人声、拆出主唱与和声、对齐到工程时钟、识别日语音素。只读输入，只写新文件。

用根目录的 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.reference_prep separate 原曲.flac 输出目录
split 把人声再拆成主唱与其余声部，align 求参考录音与工程的时间关系，phonemes 列出听到的音素并与音素表比较。字段说明见 docs/audio-analysis.md。
"""

import argparse
import difflib
import json
from itertools import zip_longest
from math import gcd
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import correlate, resample_poly

from tools.audio.common import RATE, db, load, phrases, syllables, write

ROOT = Path(__file__).resolve().parents[2]
CHECKPOINTS = ROOT / "models/torch/hub/checkpoints"
RECOGNIZER = ROOT / "models/phoneme-ctc"
SEPARATOR = "955717e8"  # htdemucs
KARAOKE = ROOT / "models/karaoke/mel_band_roformer_karaoke_becruily.ckpt"
KARAOKE_SHAPE = {"dim": 384, "depth": 6, "stereo": True, "num_stems": 2, "time_transformer_depth": 1,
                 "freq_transformer_depth": 1, "num_bands": 60, "dim_head": 64, "heads": 8, "dim_freqs_in": 1025,
                 "sample_rate": 44100, "stft_n_fft": 2048, "stft_hop_length": 441, "stft_win_length": 2048,
                 "mask_estimator_depth": 2}
CHUNK = 485100  # 模型训练时每段 11 秒
FRAME = 0.01
MATCH_TOLERANCE = 0.05  # 同一时间映射的最大偏差，单位为秒。
LOW, HIGH = 16000, 0.02  # 识别模型的采样率与每帧秒数
LEAD = 0.0125 - 0.2  # 识别前在两端各补了 0.2 秒静音


def weak_lead(vocals: np.ndarray, lead: np.ndarray, rate: int, first: int) -> list[dict[str, object]]:
    """Flag windows to recheck in both stems. Low lead energy does not identify the singer."""
    width = max(1, round(.02 * rate))
    edges = np.append(np.arange(0, len(vocals), width), len(vocals))
    sizes = np.diff(edges)

    def energy(samples):
        # Average channel powers, not the waveform. Side-only material matters here.
        power = np.einsum("ij,ij->i", samples, samples, dtype=np.float64) / samples.shape[1]
        return np.add.reduceat(power, edges[:-1])

    full, solo = energy(vocals), energy(lead)
    low = (full >= sizes * 1e-5) & (solo <= full * 10**(-18/10))
    bounds = np.flatnonzero(np.diff(low, prepend=False, append=False))
    spans = []
    for i, j in bounds.reshape(-1, 2):
        count = int(edges[j] - edges[i])
        if count < .06 * rate:
            continue
        interval = [round((first + int(k)) / rate, 6) for k in (edges[i], edges[j])]
        part = float(solo[i:j].sum()) / count
        spans.append({"range": interval, "inputDb": db(float(full[i:j].sum()) / count),
                      "leadDb": db(part) if part else None})
    return spans


class Source:
    """要拆开的录音，44.1 kHz 双声道供模型使用，写出时回到原采样率并与读取的部分等长。"""

    def __init__(self, path: Path, folder: Path, names: tuple[str, str], start: float | None, end: float | None):
        self.folder = folder
        self.targets = {k: folder / f"{path.stem}_{k}.wav" for k in names}
        for target in self.targets.values():
            if target.exists():
                raise ValueError(f"{target} 已存在，不会覆盖")
        with sf.SoundFile(path) as stream:
            self.rate = stream.samplerate
            self.first = round((start or 0) * self.rate)
            last = stream.frames if end is None else min(stream.frames, round(end * self.rate))
            if last <= self.first:
                raise ValueError("--range 不在文件范围内")
            stream.seek(self.first)
            samples = stream.read(last - self.first, dtype="float32", always_2d=True)
        if samples.shape[1] > 2:
            raise ValueError("需要单声道或双声道音频")
        self.samples = np.repeat(samples, 2, axis=1) if samples.shape[1] == 1 else samples
        common = gcd(self.rate, 44100)
        self.up, self.down = 44100 // common, self.rate // common
        self.signal = resample_poly(self.samples, self.up, self.down, axis=0).T.astype(np.float32)
        if float(self.signal.std()) < 1e-6:
            raise ValueError("输入是静音")

    def save(self, part: np.ndarray) -> dict[str, object]:
        """第一份是模型输出，第二份取原录音减去它，两份相加恰好还原原录音。"""
        part = resample_poly(part.T, self.down, self.up, axis=0)[:len(self.samples)]
        self.folder.mkdir(parents=True, exist_ok=True)
        for target, data in zip(self.targets.values(), (part, self.samples - part), strict=True):
            with target.open("xb") as stream:
                sf.write(stream, data, self.rate, format="WAV", subtype="FLOAT")
        result: dict[str, object] = {"origin": round(self.first / self.rate, 6), "sampleRate": self.rate,
                                     "files": {k: str(v) for k, v in self.targets.items()}}
        if "lead" in self.targets:
            result["weakLead"] = weak_lead(self.samples, part, self.rate, self.first)
        return result


def separate(path: Path, folder: Path, start: float | None, end: float | None) -> dict[str, object]:
    """分成人声和伴奏两份 32 位浮点 WAV，与输入等长、同采样率。"""
    import torch
    from demucs.apply import apply_model
    from demucs.pretrained import get_model

    source = Source(path, folder, ("vocals", "backing"), start, end)
    model = get_model(SEPARATOR, repo=CHECKPOINTS)
    signal = torch.tensor(source.signal)
    center, scale = signal.mean(), signal.std()
    with torch.inference_mode():
        parts = apply_model(model, ((signal - center) / scale)[None], device="cpu", shifts=0, split=True,
                            overlap=0.25, progress=False)[0]
    return source.save((parts[model.sources.index("vocals")] * scale + center).numpy())


def split(path: Path, folder: Path, start: float | None, end: float | None) -> dict[str, object]:
    """把人声分成主唱和其余声部两份 32 位浮点 WAV。输入用 separate 得到的人声。"""
    import torch
    from bs_roformer import MelBandRoformer

    source = Source(path, folder, ("lead", "harmony"), start, end)
    model = MelBandRoformer(**KARAOKE_SHAPE)
    model.load_state_dict(torch.load(KARAOKE, map_location="cpu", weights_only=True, mmap=True))
    model.eval()
    # 相邻两段重叠两成，线性过渡。
    signal, step = source.signal, CHUNK * 4 // 5
    fade = np.linspace(0.01, 1, CHUNK - step, dtype=np.float32)
    window = np.concatenate([fade, np.ones(2 * step - CHUNK, np.float32), fade[::-1]])
    total, weights = np.zeros((2, signal.shape[1] + CHUNK), np.float32), np.zeros(signal.shape[1] + CHUNK, np.float32)
    with torch.inference_mode():
        for at in range(0, signal.shape[1], step):
            part = signal[:, at:at + CHUNK]
            weights[at:at + CHUNK] += window
            if np.sqrt(np.mean(part ** 2)) < 1e-3:  # 间奏里没有人声，不必计算
                continue
            padded = np.pad(part, ((0, 0), (0, CHUNK - part.shape[1])))
            total[:, at:at + CHUNK] += model(torch.from_numpy(padded)[None])[0, 0].numpy() * window
    size = signal.shape[1]
    return source.save(total[:, :size] / weights[:size])


def features(path: Path) -> tuple[np.ndarray, float]:
    """每 10 ms 的 40 段对数梅尔能量上升量，各段归一化。返回（特征，首帧中心秒）。"""
    import librosa

    clip = load(path)
    mono = resample_poly(clip.samples.mean(axis=1), 1, RATE // 16000)
    energy = librosa.feature.melspectrogram(y=mono, sr=16000, n_fft=1024, hop_length=160, n_mels=40, fmin=60, fmax=7600)
    level = np.log10(energy + 1e-6 * max(float(energy.max()), 1e-12))
    rise = np.maximum(np.diff(level, axis=1), 0)
    rise -= rise.mean(axis=1, keepdims=True)
    return rise / (rise.std(axis=1, keepdims=True) + 1e-9), FRAME


def search(part: np.ndarray, whole: np.ndarray, count: int = 3) -> list[tuple[float, float]]:
    """归一化互相关最高的几个位置，返回（帧位置，相关系数）。"""
    size = part.shape[1]
    score = correlate(whole, part, mode="valid", method="fft")[0] if part.shape[0] == whole.shape[0] else None
    energy = np.concatenate([[0.0], np.cumsum((whole ** 2).sum(axis=0))])
    local = energy[size:] - energy[:-size]
    score = score / np.sqrt(np.maximum(local * float((part ** 2).sum()), 1e-9))
    found = []
    work = score.copy()
    for _ in range(count):
        at = int(np.argmax(work))
        if work[at] <= 0:
            break
        shift = 0.0
        if 0 < at < len(score) - 1:
            a, b, c = score[at - 1:at + 2]
            if a - 2 * b + c < 0:
                shift = float((a - c) / (2 * (a - 2 * b + c)))
        found.append((at + shift, float(score[at])))
        work[max(0, at - 30):at + 31] = 0
    return found


def _refine(used: np.ndarray, window: float) -> tuple[float, float, str]:
    if len(used) >= 3 and np.ptp(used[:, 0]) >= 2 * window:
        rate, offset = (float(x) for x in np.polyfit(used[:, 0], used[:, 1], 1, w=used[:, 2]))
        return offset, rate, "affine"
    return float(np.median(used[:, 1] - used[:, 0])), 1.0, "offset"


def _alternative(points, kept, lines, window: float) -> dict[str, object] | None:
    """同一批窗口，全部改用不同的峰。只重复一小段不能说明整次对齐有歧义。"""
    other = [[c for c in p if c != hit] for p, hit in zip(points, kept, strict=True) if hit is not None]
    if len(other) < 2 or not all(other):
        return None
    primary = sum(hit[2] for hit in kept if hit is not None)
    best, result = 0.0, None
    for offset, rate in lines:
        matches = []
        for candidates in other:
            # search 的峰间距超过两个容差带，每窗至多一个峰落在线上。
            match = next((c for c in candidates if abs(offset + rate * c[0] - c[1]) <= MATCH_TOLERANCE), None)
            if match is None:
                break
            matches.append(match)
        if len(matches) != len(other):
            continue
        support = sum(c[2] for c in matches)
        if support <= best:
            continue
        used = np.array(matches)
        offset, rate, _ = _refine(used, window)
        error = float(np.max(np.abs(used[:, 1] - offset - rate * used[:, 0])))
        if error <= MATCH_TOLERANCE:
            best = support
            result = {"offset": round(offset, 4), "rate": round(rate, 6), "used": len(used),
                      "maxResidualMs": round(1000 * error, 1), "relativeSupport": round(support / primary, 4)}
    return result


def align(reference: Path, project: Path, origin: float, window: float) -> dict[str, object]:
    """求 参考秒 = offset + rate × 工程秒。

    由多窗支持度选主映射。若同一批窗口能全部对上另一遍，另列第二个候选。
    """
    ours, _ = features(project)
    theirs, _ = features(reference)
    size = round(window / FRAME)
    if ours.shape[1] < size or theirs.shape[1] < size:
        raise ValueError("音频比一个对齐窗口还短，请减小 --window")
    step = max(1, min(size // 2, max(1, (ours.shape[1] - size) // 5)))
    points = []
    for first in range(0, ours.shape[1] - size + 1, step):
        part = ours[:, first:first + size]
        if float(np.mean(part ** 2)) < 0.05:
            continue
        middle = origin + (first + size / 2) * FRAME
        points.append([(middle, (at + size / 2) * FRAME, score) for at, score in search(part, theirs)])
    points = [p for p in points if p]
    if not points:
        raise ValueError("工程音频没有可用于对齐的内容")
    everything = [c for p in points for c in p]
    best: tuple[float, float, float] = (-1.0, 0.0, 1.0)
    lines = [(b - a, 1.0) for a, b, _ in everything]
    for i, one in enumerate(everything):
        for two in everything[i + 1:]:
            if two[0] - one[0] >= 2 * window:
                rate = (two[1] - one[1]) / (two[0] - one[0])
                if 0.9 <= rate <= 1.1:
                    lines.append((one[1] - rate * one[0], rate))
    for offset, rate in lines:
        support = sum(max((s for a, b, s in p if abs(offset + rate * a - b) <= MATCH_TOLERANCE), default=0.0) for p in points)
        if support > best[0] + 1e-9:
            best = support, offset, rate
    _, offset, rate = best
    kept = [min((c for c in p if abs(offset + rate * c[0] - c[1]) <= MATCH_TOLERANCE),
                key=lambda c: abs(offset + rate * c[0] - c[1]), default=None) for p in points]
    used = np.array([c for c in kept if c is not None])
    offset, rate, mode = _refine(used, window)
    # 拟合所用的点未必在最终直线附近。尤其只有两窗时会退回固定速度。
    within = np.abs(used[:, 1] - offset - rate * used[:, 0]) <= MATCH_TOLERANCE
    rows = []
    for candidates, chosen in zip(points, kept, strict=True):
        a, b, score = chosen or candidates[0]
        rows.append({"projectSeconds": round(a, 3), "referenceSeconds": round(b, 3), "correlation": round(score, 3),
                     "residualMs": round(1000 * (b - offset - rate * a), 1), "used": chosen is not None})
    errors = [abs(r["residualMs"]) for r in rows if r["used"]]
    return {"offset": round(offset, 4), "rate": round(rate, 6), "windows": len(rows), "used": len(errors),
            "maxResidualMs": max(errors), "medianCorrelation": round(float(np.median(used[:, 2])), 3), "matches": rows,
            "fitMode": mode, "withinTolerance": int(within.sum()),
            "alternative": _alternative(points, kept, lines, window)}


# 识别模型与宿主的音素写法不同：清化元音按原元音算，i 前的拗音辅音按直音算。
VOICELESS = {"I": "i", "U": "u", "-i": "i", "-u": "u"}
PALATAL = {"ky", "ny", "hy", "my", "gy", "by", "ry", "py"}


def plain(symbols: list[str]) -> list[str]:
    # SV2 同音符内「ん」的韵尾 -N 对应模型的 N，后续的辅音 n 仍是另一个位置。
    symbols = ["N" if s == "-N" else VOICELESS.get(s, s) for s in symbols]
    return [s[0] if s in PALATAL and following == "i" else s
            for s, following in zip_longest(symbols, symbols[1:])]


class Recognizer:
    def __init__(self) -> None:
        import onnxruntime

        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = 6
        options.log_severity_level = 3
        self.model = onnxruntime.InferenceSession(str(RECOGNIZER / "model_q4.onnx"), options,
                                                  providers=["CPUExecutionProvider"])
        vocabulary = json.loads((RECOGNIZER / "vocab.json").read_text(encoding="utf-8"))
        self.names = {i: s for s, i in vocabulary.items() if s not in ("PAD", "UNK", "SOS", "EOS", "pau", "sil")}

    def odds(self, samples: np.ndarray) -> np.ndarray:
        """每 20 ms 各符号的概率。第 i 帧的中心在片段开头后 i × HIGH + LEAD 秒。"""
        pad = round(0.2 * LOW)
        signal = np.pad(resample_poly(samples.mean(axis=1), 1, RATE // LOW), pad).astype("float32")
        logits = self.model.run(None, {"input_values": signal[None]})[0][0]
        odds = np.exp(logits - logits.max(axis=1, keepdims=True))
        return odds / odds.sum(axis=1, keepdims=True)

    def run(self, samples: np.ndarray, start: float) -> list[dict[str, object]]:
        odds = self.odds(samples)
        return self._decode(odds, start, np.arange(len(odds)))

    def recording(self, samples: np.ndarray, start: float) -> list[dict[str, object]]:
        """无谱录音。保留接缝两侧的上下文，先拼有效帧再统一折叠 CTC。"""
        block, context, hop = 20 * RATE, RATE, round(HIGH * RATE)
        # 尾块向前借完整上下文。所有块从同一个 20 ms 网格开始。
        last = max(0, (len(samples) - block + hop - 1) // hop * hop)
        starts = [*range(0, last, block - 2 * context), last]
        # 即使尾窗额外向前取了上下文，先前窗口的有效区间也不随文件长度改变。
        cuts = [0, *(at + block - context for at in starts[:-1]), len(samples)]
        probs, frames = [], []
        for at, left, right in zip(starts, cuts[:-1], cuts[1:], strict=True):
            odds = self.odds(samples[at:at + block])
            indices = at // hop + np.arange(len(odds))
            centres = indices * hop + round(LEAD * RATE)
            keep = (left <= centres) & (centres < right)
            probs.append(odds[keep])
            frames.append(indices[keep])
        return self._decode(np.concatenate(probs), start, np.concatenate(frames), start + len(samples) / RATE)

    def _decode(self, odds: np.ndarray, start: float, frames: np.ndarray,
                end: float | None = None) -> list[dict[str, object]]:
        def seconds(i: int) -> float:
            t = start + LEAD + int(frames[i]) * HIGH
            # 最后一个检测点有时距右端不足 0.5 ms，不把它舍入选区外。
            return round(t, 6) if end is not None and round(t, 3) >= end else round(t, 3)

        best = odds.argmax(axis=1)
        return [{"symbol": self.names[int(k)], "seconds": seconds(i),
                 "confidence": round(float(odds[i, k]), 3)}
                for i, k in enumerate(best) if int(k) in self.names and (i == 0 or best[i - 1] != k)]


def matched(wanted: list[str], heard: list[str]) -> list[dict[str, object]]:
    """逐处列出与预期不同的音素，at 是预期音素的下标。"""
    changes = difflib.SequenceMatcher(None, wanted, heard, autojunk=False).get_opcodes()
    return [{"at": a, "expected": " ".join(wanted[a:b]), "heard": " ".join(heard[c:d])}
            for kind, a, b, c, d in changes if kind != "equal"]


def weight(difference: dict[str, object]) -> int:
    return max(len(str(difference[k]).split()) for k in ("expected", "heard"))


def cuts(line, start: float, end: float) -> list[list[tuple[float, float]]]:
    """整句、两段和三段的切法，切点取离等分处最近的音符起点。"""
    starts = [s.start for s in line if s.start > start + 0.3 and s.start < end - 0.3]
    result = [[(start - 0.055, end)]]
    for count in (2, 3):
        if len(starts) >= count:
            marks = sorted({min(starts, key=lambda t: abs(t - start - (end - start) * k / count)) for k in range(1, count)})
            edges = [start - 0.055, *marks, end]
            result.append(list(zip(edges, edges[1:])))
    return result


def listen(model: Recognizer, clip, pieces, wanted: list[str]) -> tuple[list, list]:
    heard = []
    for first, last in pieces:
        first = max(first, clip.start)
        heard += model.run(clip.cut(first, last), first)
    return heard, matched(wanted, plain([str(h["symbol"]) for h in heard]))


def phonemes(audio: Path, origin: float, limits: tuple[float, float] | None, lines) -> dict[str, object]:
    model = Recognizer()
    if lines is None:
        clip = load(audio, origin, *(limits or (None, None)))
        return {"heard": model.recording(clip.samples, clip.start)}
    result = []
    for line in lines:
        items = [(p, s) for s in line for p in s.phones if p[0] != "br"]
        if not items:
            continue
        start, end = items[0][0][1], max(p[2] for p, _ in items)
        clip = load(audio, origin, max(origin, start - 0.055), end + 0.035)
        wanted = plain([p[0] for p, _ in items])
        # 模型偶尔漏掉长句里的一整段，换个切法又能听到。因此整句、两段、三段各听一遍，取差异最少的一遍。
        heard, differences = min((listen(model, clip, pieces, wanted) for pieces in cuts(line, start, clip.end)),
                                 key=lambda r: sum(weight(d) for d in r[1]))
        for row in differences:
            phone, syllable = items[min(int(row["at"]), len(items) - 1)]
            row.update(seconds=round(phone[1], 3), lyric=syllable.lyric)
            del row["at"]
        missed = sum(len(str(d["expected"]).split()) for d in differences)
        result.append({"text": "".join(s.lyric for s in line), "seconds": [round(start, 3), round(end, 3)],
                       "expected": len(wanted), "matched": len(wanted) - missed, "differences": differences,
                       "heard": heard})
    return {"phrases": result}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (("separate", "用 Demucs 分离人声与伴奏"), ("split", "把人声分成主唱与和声等其余声部")):
        sub = commands.add_parser(name, help=text)
        sub.add_argument("source", type=Path)
        sub.add_argument("folder", type=Path)
        sub.add_argument("--range", type=float, nargs=2, metavar=("START", "END"), help="输入文件内的秒数")
    sub = commands.add_parser("align", help="求参考录音与工程音频的时间关系")
    sub.add_argument("reference", type=Path)
    sub.add_argument("project", type=Path, help="工程的总混或伴奏")
    sub.add_argument("--origin", type=float, default=0.0, help="工程音频开头对应的工程秒")
    sub.add_argument("--window", type=float, default=10.0, help="每个对齐窗口的秒数")
    sub = commands.add_parser("phonemes", help="识别日语音素")
    sub.add_argument("audio", type=Path, help="干声")
    sub.add_argument("--origin", type=float, default=0.0, help="音频开头对应的工程秒")
    sub.add_argument("--range", type=float, nargs=2, metavar=("START", "END"), help="工程秒")
    sub.add_argument("--groups", type=Path)
    sub.add_argument("--phones", type=Path)
    sub.add_argument("--track")
    for sub in commands.choices.values():
        sub.add_argument("-o", "--output", type=Path, help="新 JSON 文件，省略则写到标准输出")
    args = parser.parse_args()
    limits = tuple(args.range) if getattr(args, "range", None) else None
    if limits and not 0 <= limits[0] < limits[1] and args.command in ("separate", "split") or limits and limits[0] >= limits[1]:
        parser.error("--range 的终点必须晚于起点")
    try:
        if args.command in ("separate", "split"):
            result = (separate if args.command == "separate" else split)(args.source, args.folder, *(limits or (None, None)))
        elif args.command == "align":
            if args.window < 2:
                raise ValueError("--window 至少 2 秒")
            result = align(args.reference, args.project, args.origin, args.window)
        else:
            timed = (args.groups, args.phones, args.track)
            if any(timed) and not all(timed):
                parser.error("--groups、--phones 和 --track 需要一起给出")
            lines = None
            if all(timed):
                items = syllables(args.groups, args.phones, args.track)
                if limits:
                    items = [s for s in items if s.start >= limits[0] and s.end <= limits[1]]
                if not items:
                    raise ValueError("区间内没有完整的音符")
                lines = phrases(items)
            result = phonemes(args.audio, args.origin, limits, lines)
        write(result, args.output)
    except (KeyError, TypeError, ValueError, OSError, RuntimeError) as exc:
        parser.exit(2, f"输入无效：{exc}\n")


if __name__ == "__main__":
    main()
