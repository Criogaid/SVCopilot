"""从录音里列出和弦、调和单声部音符，每一条都带另一种方法的核对结果。只给草稿，有谱面时以谱面为准。

在 tuning/ 里用 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.song_analysis chords 伴奏.wav -o chords.json
notes 把主唱或和声转成音符，compare 与已有的谱求时间差、移调和不一致的音。字段说明见 docs/audio-analysis.md。
"""

import argparse
import contextlib
import sys
from fractions import Fraction
from functools import cache
from itertools import groupby
from pathlib import Path

import numpy as np
from scipy.signal import correlate, resample_poly

from tools.audio.backing_features import Grid, held, steady, templates
from tools.audio.common import FLOOR, RATE, db, load, write
from tools.json_records import read
from tools.score import MAJOR, NAMES, chord
from tools.score import load as score_notes

ROOT = Path(__file__).resolve().parents[2]
GAME = ROOT / "models/game"
ENSEMBLE = ROOT / "models/m0tet"
LANGUAGES = {"english": 1, "japanese": 2, "cantonese": 3, "mandarin": 4}
STEPS = 8  # 切音模型的迭代次数
PIECE = (12.0, 28.0)  # 转音符时每段的最短与最长秒数，在其中最安静处切开
QUALITIES = {"maj": "", "min": "m", "maj7": "M7", "min7": "m7", "hdim7": "m7b5", "sus4(b7)": "7sus4", "maj9": "M9", "min9": "m9"}
BASSES = {"2": 2, "b3": 3, "3": 4, "5": 7, "b7": 10}
SWITCH = 6.0  # 换调相当于多少秒调外音，太小会把离调和弦当成转调
SAME, NEAR, SHORT = 0.5, 0.08, 0.15  # 算同一个音的半音差和起点秒差，以及不可靠的短音秒数
HEARD = 0.6  # 核对和声时允许相差的半音
MATCH = 0.1  # 与谱比较时起点允许相差的秒数


def label(text: str) -> str:
    """识别模型的和弦名改成和弦表的写法，根音一律用升号。"""
    if text == "N":
        return "N.C."
    root, _, rest = text.partition(":")
    quality, _, bass = rest.partition("/")
    root = chord(root).root
    return NAMES[root] + QUALITIES.get(quality, quality) + (f"/{NAMES[(root + BASSES[bass]) % 12]}" if bass else "")


def triad(name: str) -> tuple[int | None, bool]:
    """根音和是否小三度。比较两个和弦是否大体相同时只看这两项。"""
    found = chord(name)
    return found.root, found.root is not None and (found.root + 3) % 12 in found.tones and (found.root + 4) % 12 not in found.tones


def recognize(path: Path) -> tuple[list[tuple[float, float, str]], list[list[tuple[float, float, str]]]]:
    """五个模型平均后的和弦，以及每个模型单独的结果。秒数从文件开头算起。"""
    from importlib import import_module
    from importlib.resources import files

    # 包里有同名函数，from ... import 会拿到函数。
    library = import_module("lv_chordia.chord_recognition")
    with contextlib.redirect_stdout(sys.stderr):
        decoder = library.XHMMDecoder(template_file=str(files("lv_chordia.data") / "submission_chord_list.txt"))
        entry = library.DataEntry()
        entry.prop.set("sr", library.DEFAULT_SR)
        entry.prop.set("hop_length", library.DEFAULT_HOP_LENGTH)
        entry.append_file(str(path.resolve()), library.io.MusicIO, "music")
        entry.append_extractor(library.CQTV2, "cqt")
        votes = [library.NetworkInterface(library.ChordNet(None), name, load_checkpoint=False).inference(entry.cqt)
                 for name in library.MODEL_NAMES]
        mean = [np.mean([vote[i] for vote in votes], axis=0) for i in range(len(votes[0]))]
        whole, *each = ([(float(a), float(b), label(str(c))) for a, b, c in decoder.decode_to_chordlab(entry, part, False)]
                        for part in (mean, *votes))
    return whole, each


def overlap(rows: list[tuple[float, float, str]], start: float, end: float, wanted) -> float:
    """rows 里符合条件的部分占 start 到 end 的比例。"""
    return sum(max(0.0, min(b, end) - max(a, start)) for a, b, name in rows if wanted(name)) / (end - start)


def scales(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    """每段最贴合的自然音阶。同一音阶的大小调不作分辨。换调要付代价，短暂离调不会切开。"""
    pieces = [(row, chord(str(row["chord"]))) for row in rows]
    pieces = [(row, c) for row, c in pieces if c.root is not None]
    if not pieces:
        return []
    outside = np.array([[(row["seconds"][1] - row["seconds"][0]) * sum((t - k) % 12 not in MAJOR for t in c.tones) / len(c.tones)
                         for k in range(12)] for row, c in pieces])
    cost, back = outside[0], []
    for line in outside[1:]:
        best = int(np.argmin(cost))
        stay = cost <= cost[best] + SWITCH
        back.append(np.where(stay, np.arange(12), best))
        cost = np.where(stay, cost, cost[best] + SWITCH) + line
    path = [int(np.argmin(cost))]
    for step in reversed(back):
        path.append(int(step[path[-1]]))
    path.reverse()
    result, at = [], 0
    for k, run in groupby(path):
        size = len(list(run))
        part, lost = pieces[at:at + size], outside[at:at + size, k].sum()
        length = sum(row["seconds"][1] - row["seconds"][0] for row, _ in part)
        result.append({"seconds": [part[0][0]["seconds"][0], part[-1][0]["seconds"][1]],
                       "scale": f"{NAMES[k]} / {NAMES[(k + 9) % 12]}m", "inScale": round(1 - float(lost) / length, 3)})
        at += size
    return result


def chords(path: Path, origin: float) -> dict[str, object]:
    whole, each = recognize(path)
    clip = load(path, origin)
    mono = resample_poly(clip.samples.mean(axis=1), 1, RATE // 24000)
    level, tuning = held(mono)
    shape = templates(tuning)
    rows = []
    for start, end, name in whole:
        same = triad(name)
        row: dict[str, object] = {"seconds": [round(origin + start, 3), round(origin + end, 3)], "chord": name,
                                  "agreement": round(float(np.mean([overlap(e, start, end, lambda n: triad(n) == same) for e in each])), 2)}
        rival = {}
        for vote in each:
            for a, b, other in vote:
                if triad(other) != same and (common := min(b, end) - max(a, start)) > 0:
                    rival[other] = rival.get(other, 0.0) + common
        if rival and max(rival.values()) > 0.2 * len(each) * (end - start):
            row["alternative"] = max(rival, key=rival.get)
        tones = chord(name).tones
        cut = level[:, round(start * 50):max(round(end * 50), round(start * 50) + 1)]
        if tones and cut.size:
            from scipy.optimize import nnls

            strength = nnls(shape, np.median(cut, axis=1))[0].reshape(-1, 12)
            upper = strength[2:].sum(axis=0)
            if upper.sum() > 0:
                row["inChord"] = round(float(upper[sorted(tones)].sum() / upper.sum()), 2)
        rows.append(row)
    return {"file": str(path), "tuningCents": round(100 * tuning, 1), "keys": scales(rows), "chords": rows}


def table(rows: list[dict[str, object]], grid: Grid) -> str:
    """和弦表文本。换和弦处取最近的半拍，同一处只留时间更长的那个。第 1 小节之前就响起的和弦从第 1 小节写起。"""
    first = grid.meter.blick(1, Fraction(1))
    places: dict[int, tuple[float, dict[str, object]]] = {}
    for row in rows:
        start, end = row["seconds"]
        at = grid.clock.blick(start)
        _, beat, mark = grid.meter.place(at)
        at = max(first, round(at - (beat - Fraction(round(beat * 2), 2)) * grid.meter.unit(mark)))
        length = end - max(start, grid.seconds(first))
        if length > 0 and (at not in places or length > places[at][0]):
            places[at] = length, row
    lines, before = ["# 由 song_analysis 从录音识别，是草稿。行尾为五个模型的一致程度，低于 0.8 的先核对"], None
    for at, (_, row) in sorted(places.items()):
        bar, beat, _ = grid.meter.place(at)
        if row["chord"] == before:
            continue
        before = row["chord"]
        place = str(bar) if beat == 1 else f"{bar}:{float(Fraction(beat)):g}"
        doubt = f"，或为 {row['alternative']}" if "alternative" in row else ""
        lines.append(f"{place} {row['chord']}  # {row['agreement']:.2f}{doubt}")
    return "\n".join(lines) + "\n"


def pieces(mono: np.ndarray, rate: int) -> list[tuple[int, int]]:
    """把长录音切成适合模型的小段，切在最安静的地方。"""
    hop = rate // 100
    loud = np.sqrt(np.convolve((mono[:len(mono) // hop * hop].reshape(-1, hop) ** 2).mean(axis=1), np.ones(15) / 15, "same"))
    cuts = [0]
    while (len(mono) - cuts[-1]) / rate > PIECE[1]:
        first, last = (cuts[-1] // hop + round(s * 100) for s in PIECE)
        last = min(last, len(loud) - round(PIECE[0] * 100))  # 给最后一段留够长度
        cuts.append((first + int(np.argmin(loud[first:last]))) * hop)
    return list(zip(cuts, cuts[1:] + [len(mono)]))


@cache
def networks() -> dict[str, object]:
    import onnxruntime

    return {k: onnxruntime.InferenceSession(str(GAME / f"{k}.onnx"), providers=["CPUExecutionProvider"])
            for k in ("encoder", "dur2bd", "segmenter", "bd2dur", "estimator")}


def transcribe(samples: np.ndarray, language: str) -> list[tuple[float, float, float]]:
    """GAME 转出的单声部音符：起点、终点和 MIDI 音高，秒数从开头算起。"""
    models = networks()
    mono = resample_poly(samples, 147, 160).astype(np.float32)
    limit, rows = np.array(0.2, np.float32), []
    for first, last in pieces(mono, 44100):
        part = mono[first:last]
        if np.abs(part).max() < 1e-4:
            continue
        length = np.array([len(part) / 44100], np.float32)
        segment, estimate, mask = models["encoder"].run(None, {"waveform": part[None], "duration": length})
        known = models["dur2bd"].run(None, {"durations": length[None], "maskT": mask})[0]
        edges = known
        for step in range(STEPS):
            edges = models["segmenter"].run(None, {
                "x_seg": segment, "language": np.array([LANGUAGES[language]]), "known_boundaries": known,
                "prev_boundaries": edges, "t": np.array([step / STEPS], np.float32), "maskT": mask,
                "threshold": limit, "radius": np.array(2, np.int64)})[0]
        durations, used = models["bd2dur"].run(None, {"boundaries": edges, "maskT": mask})
        sung, pitch = models["estimator"].run(None, {"x_est": estimate, "boundaries": edges, "maskT": mask, "maskN": used, "threshold": limit})
        at = first / 44100 + np.concatenate([[0], np.cumsum(durations[0])])
        rows += [(float(at[i]), float(at[i + 1]), float(pitch[0, i])) for i in range(durations.shape[1]) if used[0, i] and sung[0, i]]
    return rows


def shared(note: tuple[float, float, float], others: list[tuple[float, float, float]]) -> float:
    """音符里有多大比例的时间，另一组音符在唱同一个音高。"""
    start, end, midi = note
    return sum(max(0.0, min(end, b) - max(start, a)) for a, b, p in others if abs(p - midi) <= SAME) / (end - start)


def repeated(note: tuple[float, float, float], others: list[tuple[float, float, float]]) -> bool:
    """另一组里有没有同音高、重叠过半的音。"""
    start, end, midi = note
    return any(min(end, b) - max(start, a) > 0.5 * min(end - start, b - a) and abs(p - midi) <= SAME for a, b, p in others)


@cache
def ensemble():
    from m0tet import M0TET

    if not (ENSEMBLE / "linear/model.safetensors").is_file():
        raise ValueError(f"缺少 {ENSEMBLE} 的权重，来源见 docs/audio-analysis.md")
    return M0TET.from_pretrained(str(ENSEMBLE), device="cpu")


class Voices:
    """M0TET 逐帧听出的音高，每帧最多五个声部。只用来核对，它自己切出的音符不够准。"""

    def __init__(self, samples: np.ndarray):
        found = ensemble().transcribe(samples.astype(np.float32), RATE)
        hz = found["f0"]
        self.step = float(found["times"][1] - found["times"][0])
        self.midi = np.where(hz > 0, 69 + 12 * np.log2(np.maximum(hz, 1e-6) / 440), np.nan)

    def share(self, note: tuple[float, float, float]) -> float:
        """音符里有多大比例的帧听到这个音高。"""
        start, end, midi = note
        part = self.midi[:, int(start / self.step):int(end / self.step) + 1]
        return float((np.abs(part - midi) <= HEARD).any(axis=0).mean()) if part.size else 0.0


def backing_match(voice: np.ndarray, backing: np.ndarray, side: bool) -> dict[str, object] | None:
    """同一时间窗内，独立伴奏乘一个常数能解释多少波形能量。只供复查，不作删音依据。"""
    radius = RATE // 100  # 在互相关的 10 ms 对齐步长内检查小偏差。
    # 裁去两端后至少留一整个 10 ms 窗。只剩两点时，任意非恒定序列都能完美拟合。
    if len(voice) != len(backing) or len(voice) < 3 * radius:
        return None
    channel = np.array([0.5, -0.5 if side else 0.5])
    x = voice[radius:-radius] @ channel
    x -= x.mean()
    y = backing @ channel
    # 所有偏移使用等长样本。去掉直流，按各自窗口的能量归一化。
    size = len(x)
    energy = float(x @ x)
    sums = np.r_[0.0, np.cumsum(y)]
    squares = np.r_[0.0, np.cumsum(y * y)]
    local = squares[size:] - squares[:-size] - (sums[size:] - sums[:-size]) ** 2 / size
    if min(energy, local[radius]) <= size * FLOOR:
        return None
    xy = correlate(y, x, mode="valid", method="fft")
    share = np.divide(xy ** 2, energy * local, out=np.zeros_like(local), where=local > size * FLOOR)
    np.clip(share, 0.0, 1.0, out=share)
    # 周期信号可能有多个等高峰。数值打平时取最靠近零的一个。
    equal = np.flatnonzero(share >= share.max() - 1e-12)
    peak = int(equal[np.argmin(abs(equal - radius))])
    return {"channel": "side" if side else "mid", "zeroShare": round(float(share[radius]), 5),
            "bestShare": round(float(share[peak]), 5), "lagMs": round((peak - radius) * 1000 / RATE, 3),
            "gain": round(float(xy[peak] / local[peak]), 5)}


def notes(path: Path, origin: float, language: str, again: Path | None, lead: Path | None,
          backing: Path | None = None) -> dict[str, object]:
    """转出的音符。again 是同一段声音的另一份录音，用来核对。lead 是主唱，给出时按和声处理。

    转谱模型每次只听一个声部。和声常左右分开录，所以把两声道的和与差各转一遍再合并，剔除漏进来的主唱音，
    再用能同时听几个声部的模型核对。
    """
    if backing and any(backing.samefile(p) for p in (path, again, lead) if p):
        raise ValueError("--backing 需要一份与人声同起点的独立伴奏")
    bed = load(backing) if backing else None
    clip, leader = load(path), load(lead) if lead else None
    middle = clip.samples.mean(axis=1)
    found = transcribe(middle, language)
    second = transcribe(load(again).samples.mean(axis=1), language) if again else None
    if leader:
        side = clip.samples @ np.array([0.5, -0.5])
        wide, voices = transcribe(side, language), [Voices(middle), Voices(side)]
        found, second = sorted(found + [n for n in wide if not repeated(n, found)]), [found, wide]
    if not found:
        raise ValueError("没有转出音符")
    turn = np.exp(2j * np.pi * np.array([p for *_, p in found]))
    tuning = float(np.angle(np.average(turn, weights=[b - a for a, b, _ in found]))) / (2 * np.pi)
    main = transcribe(leader.samples.mean(axis=1), language) if leader else []
    rows, leaked = [], 0
    for start, end, midi in found:
        if shared((start, end, midi), main) >= 0.3:
            leaked += 1
            continue
        doubts = []
        if end - start < SHORT:
            doubts.append("short")
        if leader and not all(repeated((start, end, midi), part) for part in second):
            doubts.append("oneSide")
        if leader and max(v.share((start, end, midi)) for v in voices) < 0.5:
            doubts.append("unheard")
        if again and not any(abs(start - a) <= NEAR and abs(midi - p) <= SAME for a, _, p in second):
            doubts.append("disagree")
        level = db(float(np.mean(clip.cut(start, end) ** 2)))
        row: dict[str, object] = {"seconds": [round(origin + start, 3), round(origin + end, 3)], "pitch": round(midi - tuning),
                                  "midi": round(midi, 2), "levelDb": round(level, 1)}
        if leader:
            row["overLeadDb"] = round(level - db(float(np.mean(leader.cut(start, end) ** 2))), 1)
        if bed:
            side_only = leader is not None and (start, end, midi) not in second[0]
            row["backingMatch"] = backing_match(clip.cut(start, end), bed.cut(start, end), side_only)
        rows.append(row | ({"doubts": doubts} if doubts else {}))
    result: dict[str, object] = {"file": str(path), "tuningCents": round(100 * tuning, 1), "notes": rows}
    if backing:
        result["backing"] = str(backing)
    return result | ({"leadNotesDropped": leaked} if lead else {})


def compare(found: list[dict[str, object]], wanted: list, window: float) -> dict[str, object]:
    """录音转出的音符与谱上音符的关系。偏移加到录音秒数上得到谱的秒数，移调加到录音音高上得到谱的音高。"""
    if not found or not wanted:
        raise ValueError("录音或谱里没有音符")
    ours = np.array([(row["seconds"][0], row["pitch"]) for row in found], float)
    theirs = np.array([(n.sounding[0], n.pitch) for n in wanted], float)
    # 起点相距不远的所有音对各投一票，真实的偏移和移调会聚在一起。
    gap = theirs[:, None, 0] - ours[None, :, 0]
    lift = theirs[:, None, 1] - ours[None, :, 1]
    near = (np.abs(gap) <= window) & (np.abs(lift) <= 24)
    if not near.any():
        raise ValueError("两份音符没有相近的地方，请加大 --window")
    votes, places, _ = np.histogram2d(gap[near], lift[near], bins=[np.arange(-window, window + 0.041, 0.04), np.arange(-24.5, 25)])
    votes = votes[:-1] + votes[1:]
    at, shift = np.unravel_index(int(np.argmax(votes)), votes.shape)
    shift = int(shift) - 24
    middle = places[at + 1]
    chosen = near & (lift == shift) & (np.abs(gap - middle) <= 0.06)
    offset = float(np.median(gap[chosen]))
    late = np.abs(gap - offset)
    same, other, used, met = [], [], set(), set()
    # 音高相同的先配对，免得同时起音的另一个声部占掉谱上的音。
    for pairs, fits in ((same, lift == shift), (other, lift != shift)):
        for i in range(len(ours)):
            close = [k for k in np.flatnonzero((late[:, i] <= MATCH) & fits[:, i]) if k not in used]
            if i not in met and close:
                k = min(close, key=lambda k: late[k, i])
                used.add(k)
                met.add(i)
                pairs.append((i, k))
    inside = [k for k in range(len(theirs)) if ours[0, 0] + offset - MATCH <= theirs[k, 0] <= ours[-1, 0] + offset + MATCH]
    return {"offsetSeconds": round(offset, 3), "semitones": shift, "notes": len(ours), "scoreNotes": len(inside), "matched": len(same),
            "otherPitch": [{"seconds": [round(v, 3) for v in wanted[k].sounding], "lyrics": wanted[k].lyric, "score": wanted[k].pitch,
                            "recording": int(ours[i, 1]) + shift} for i, k in other],
            "onlyInScore": [{"seconds": [round(v, 3) for v in wanted[k].sounding], "lyrics": wanted[k].lyric, "score": wanted[k].pitch}
                            for k in inside if k not in used],
            "onlyInRecording": [{"seconds": [round(s + offset, 3) for s in found[i]["seconds"]], "recording": int(ours[i, 1]) + shift}
                                for i in range(len(ours)) if i not in met]}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    sub = commands.add_parser("chords", help="识别伴奏的和弦与调")
    sub.add_argument("audio", type=Path, help="伴奏，不含人声时最准")
    sub.add_argument("--groups", type=Path, help="capture.lua 的分组表，用其中的速度图和拍号")
    sub.add_argument("--bpm", type=float, help="没有分组表时的固定速度，按 4/4 拍，须同时给出 --downbeat")
    sub.add_argument("--downbeat", type=float, metavar="SECOND", help="歌曲任一小节首的工程秒")
    sub.add_argument("--chart", type=Path, help="另写一份和弦表，需要 --groups 或 --bpm，格式见 docs/score-analysis.md")
    sub = commands.add_parser("notes", help="把主唱或和声转成音符")
    sub.add_argument("audio", type=Path, help="reference_prep split 得到的主唱或和声")
    sub.add_argument("--language", choices=LANGUAGES, default="japanese")
    sub.add_argument("--backing", type=Path, help="已对齐且同起点的独立伴奏，逐音报告波形相似程度，不据此删音")
    sub.add_argument("--seed", type=int, help="本次 GAME 转谱的随机种子，复测用，0 到 2147483647")
    other = sub.add_mutually_exclusive_group()
    other.add_argument("--again", type=Path, metavar="VOCALS", help="转主唱时给出拆分前的人声，再转一次用来核对")
    other.add_argument("--lead", type=Path, help="转和声时给出主唱，剔除漏进来的主唱音")
    for sub in commands.choices.values():
        sub.add_argument("--origin", type=float, default=0.0, help="音频开头对应的工程秒")
    sub = commands.add_parser("compare", help="与已有的谱比较")
    sub.add_argument("notes", type=Path, help="notes 的结果")
    sub.add_argument("groups", type=Path, help="谱面工程的 capture.lua 分组表")
    sub.add_argument("--track", action="append", help="谱面里参加比较的轨道，可重复，省略则取全部")
    sub.add_argument("--window", type=float, default=5.0, help="时间差的搜索范围，秒")
    for sub in commands.choices.values():
        sub.add_argument("-o", "--output", type=Path, help="新 JSON 文件，省略则写到标准输出")
    args = parser.parse_args()
    try:
        targets = [args.output] + ([args.chart] if args.command == "chords" else [])
        for target in targets:
            if target and target.exists():
                raise ValueError(f"{target} 已存在，不会覆盖")
        if args.command == "chords":
            if args.groups and args.bpm:
                parser.error("--groups 和 --bpm 只能给一个")
            if args.bpm is not None and (not 20 <= args.bpm <= 400 or args.downbeat is None):
                parser.error("--bpm 应在 20 到 400 之间，并同时给出 --downbeat")
            if args.chart and not (args.groups or args.bpm):
                parser.error("--chart 需要 --groups 或 --bpm")
            grid = Grid(read(args.groups) if args.groups else steady(args.bpm), args.downbeat) if args.groups or args.bpm else None
            result = chords(args.audio, args.origin)
            if grid:
                for row in result["chords"]:
                    bar, beat = grid.place(row["seconds"][0])
                    row.update(bar=bar, beat=round(beat, 2))
            if args.chart:
                with args.chart.open("x", encoding="utf-8") as stream:
                    stream.write(table(result["chords"], grid))
        elif args.command == "notes":
            seed_info = {}
            if args.seed is not None:
                if not 0 <= args.seed < 2**31:
                    parser.error("--seed 需要 0 到 2147483647 的整数")
                import onnxruntime

                # GAME 的随机节点在创建会话时取得种子。旧会话已经消耗的随机序列不能倒回。
                networks.cache_clear()
                onnxruntime.set_seed(args.seed)
                seed_info = {"gameSeed": args.seed, "onnxruntime": onnxruntime.__version__}
            result = notes(args.audio, args.origin, args.language, args.again, args.lead, args.backing)
            result.update(seed_info)
        else:
            tracks = score_notes(read(args.groups), args.track)
            # 几条轨叠唱同一个音时只算一个。
            wanted = sorted({(n.sounding[0], n.pitch): n for part in tracks.values() for n in part}.values(), key=lambda n: n.sounding[0])
            result = compare(read(args.notes)["notes"], wanted, args.window)
        write(result, args.output)
    except (KeyError, TypeError, ValueError, OSError, RuntimeError) as exc:
        parser.exit(2, f"输入无效：{exc}\n")


if __name__ == "__main__":
    main()
