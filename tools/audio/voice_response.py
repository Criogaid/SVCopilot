"""测量声库对参数的反应：读 tools.voice_sweep 的导出目录，逐音与原样基准比较，用留出句检查插值预测，
并检查几项设置叠加后的变化是否等于各项之和。只输出数值。

用根目录的 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.voice_response output/calibration/AVER -o response.json
字段说明见 docs/audio-analysis.md。
"""

import argparse
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from tools.audio.common import RATE, core, db, load, spectrum, syllables, write
from tools.audio.reference_prep import RECOGNIZER, Recognizer, matched, plain
from tools.audio.voice_features import Voice, note
from tools.audio.voice_timbre import timbre
from tools.phrase_review import read

WORKERS = 6  # 每个进程约占 1.3 GB 内存
# 元音两端各去掉一小段，避开辅音过渡和收尾。
TRIM = (0.06, 0.04)
OCTAVES = np.linspace(math.log2(500), math.log2(6500), 600)
SEMITONES = 12 * (OCTAVES[1] - OCTAVES[0])
LIFTER = 650  # Hz，倒谱里去掉快于它的起伏，即各次谐波。基频更高时改用略高于基频的值
# 指标与测量分辨率。变化小于分辨率时不算可分辨。
METRICS = {"levelDb": 0.2, "alphaDb": 0.3, "band1k2kDb": 0.3, "band2k5kDb": 0.3, "band5k12kDb": 0.5, "hnrDb": 0.5, "cppDb": 0.5,
           "h1h2Db": 0.5, "resonanceSemitones": 0.2, "pitchCents": 5.0, "vowelStartMs": 5.0, "consonantDb": 1.0,
           "vibratoCents": 5.0}


def shape(voice: Voice, start: float, end: float, midi: float | None) -> np.ndarray:
    """500–6500 Hz 的平滑频谱形状，按音程等距取点，去掉电平与斜率。"""
    mono, size = voice.clip.samples.mean(axis=1), 4096
    pitch = 0.0 if midi is None else 440 * 2 ** ((midi - 69) / 12)
    keep = int(RATE // max(LIFTER, 1.05 * pitch))
    first, last = (round((t - voice.clip.start) * RATE) for t in (start, end))
    starts = range(first, max(first, last - size) + 1, RATE // 50)
    total = np.zeros(size // 2 + 1)
    for at in starts:
        frame = np.pad(mono[at:at + size], (0, max(0, at + size - len(mono))))
        cepstrum = np.fft.irfft(np.log(np.abs(np.fft.rfft(frame * np.hanning(size))) + 1e-7))
        cepstrum[keep:-keep] = 0
        total += np.fft.rfft(cepstrum).real
    curve = np.interp(2 ** OCTAVES, np.fft.rfftfreq(size, 1 / RATE), total / len(starts))
    return curve - np.polyval(np.polyfit(OCTAVES, curve, 1), OCTAVES)


def moved(before: np.ndarray, after: np.ndarray) -> float:
    """共鸣整体移动的半音数：把 after 沿对数频率平移，取与 before 最像的位置。上移为正。"""
    def like(k: int) -> float:
        return np.corrcoef(before[max(0, -k):len(before) - max(0, k)], after[max(0, k):len(after) - max(0, -k)])[0, 1]

    reach = round(8 / SEMITONES)
    return SEMITONES * max(range(-reach, reach + 1), key=like)


def share(voice: Voice, start: float, end: float, low: float, high: float) -> float:
    """这个频段占总能量的比例，dB。"""
    freq, energy = spectrum(voice.clip.cut(start, end))
    return db(float(energy[(freq >= low) & (freq < high)].sum()) / float(energy.sum()))


def measure(path: str, items: list, notes: list[dict]) -> list[dict[str, object]]:
    """一组里每个音的数值。音高、起点等都是绝对值，与基准相减在后面做。"""
    import torch

    torch.set_num_threads(2)
    voice = Voice(Path(path), 0.0, items[0].start, max(s.end for s in items))
    rows = []
    for item, score in zip(items, notes, strict=True):
        _, start, end = item.phones[core(item)]
        full, inner = note(voice, item), (start + TRIM[0], end - TRIM[1])
        if inner[1] - inner[0] < 0.1:
            inner = start, end
        color, vowel = timbre(voice, *inner), full["vowel"]
        rows.append({"levelDb": vowel["rmsDb"], "alphaDb": color["alphaDb"],
                     "band1k2kDb": share(voice, *inner, 1000, 2000), "band2k5kDb": vowel["bandsDb"]["2k-5k"],
                     "band5k12kDb": vowel["bandsDb"]["5k-12k"], "hnrDb": vowel["breath"]["hnrDb"], "cppDb": color["cppDb"],
                     "h1h2Db": color["h1h2Db"], "shape": shape(voice, *inner, vowel["midi"]),
                     "pitchCents": None if vowel["midi"] is None else 100 * vowel["midi"],
                     "vowelStartMs": 1000 * (start - score["startSeconds"]),
                     "consonantDb": full["consonant"]["relativeToVowelDb"] if "consonant" in full else None,
                     "vibratoCents": vowel["vibrato"]["depthCents"] if vowel["vibrato"] and vowel["vibrato"]["fit"] > 0.5 else None})
    return rows


def heard(path: str, groups: list[dict[int, list]]) -> list[list[dict[str, object]]]:
    """逐组识别音素，列出与预期不同的地方。每个音区单独识别。"""
    model, result = Recognizer(), []
    for lines in groups:
        rows = []
        for register, line in lines.items():
            wanted = plain([p[0] for s in line for p in s.phones])
            clip = load(Path(path), 0.0, line[0].start - 0.055, line[-1].end + 0.035)
            found = model.run(clip.samples, clip.start)
            rows += [{"register": register, **d} for d in matched(wanted, plain([str(h["symbol"]) for h in found]))]
        result.append(rows)
    return result


def worsened(settings: list[dict], found: list[list[dict]]) -> dict[str, list[dict]]:
    """比原样基准多出来的误认。基准组里也出现的，是识别模型或这句词本身的问题。"""
    usual = [d for s, rows in zip(settings, found, strict=True) if s["control"] is None for d in rows]
    rows = {s["id"]: [d for d in found_here if d not in usual] for s, found_here in zip(settings, found, strict=True)}
    return {k: v for k, v in rows.items() if v}


class Track:
    """一条轨的测量结果。rows[组][音] 是数值，base 是各音在原样基准组里的平均。"""

    def __init__(self, folder: Path, plan: dict, name: str, pool: ProcessPoolExecutor):
        self.plan = next(t for t in plan["tracks"] if t["name"] == name)
        self.settings, self.phrase = self.plan["settings"], self.plan["phrase"]
        self.audio = str(folder / plan["audio"][name])
        groups = {g["name"]: g for g in read(folder / "take.groups.json")["groups"] if g["track"] == name}
        items = {s.onset: s for s in syllables(folder / "take.groups.json", folder / "take.phones.json", name)}
        self.notes = [groups[s["id"]]["notes"] for s in self.settings]
        self.items = [[items[n["onset"]] for n in notes] for notes in self.notes]
        self.work = [pool.submit(measure, self.audio, i, n) for i, n in zip(self.items, self.notes, strict=True)]

    def finish(self) -> None:
        self.rows = [w.result() for w in self.work]
        bases = [row for row, s in zip(self.rows, self.settings, strict=True) if s["control"] is None]
        self.base = [{k: np.mean([b[i][k] for b in bases], axis=0) if all(b[i][k] is not None for b in bases) else None
                      for k in bases[0][i]} for i in range(len(self.phrase))]
        self.change = [[self.difference(b, r) for b, r in zip(self.base, row, strict=True)] for row in self.rows]
        # 重复波动：各基准组偏离平均的最大值，每个音一个。
        self.noise = [{m: max((abs(c[i][m]) for c, s in zip(self.change, self.settings, strict=True)
                               if s["control"] is None and c[i][m] is not None), default=0.0) for m in METRICS}
                      for i in range(len(self.phrase))]

    @staticmethod
    def difference(before: dict, after: dict) -> dict[str, float | None]:
        row = {m: after[m] - before[m] if before.get(m) is not None and after.get(m) is not None else None
               for m in METRICS if m != "resonanceSemitones"}
        row["resonanceSemitones"] = moved(before["shape"], after["shape"])
        return row

    def registers(self) -> list[int]:
        return sorted({n["register"] for n in self.phrase})

    def at(self, register: int) -> list[int]:
        return [i for i, n in enumerate(self.phrase) if n["register"] == register]

    def level(self, register: int, metric: str) -> float:
        """低于它的变化不算可分辨：重复波动与分辨率中较大者。"""
        return max(METRICS[metric], max(self.noise[i][metric] for i in self.at(register)))

    def point(self, index: int, register: int) -> dict[str, object]:
        """一项设置在一个音区的变化。各元音方向一致（最多一个例外）且中位数超过波动时才算可分辨。"""
        row = {}
        for metric in METRICS:
            values = [self.change[index][i][metric] for i in self.at(register) if self.change[index][i][metric] is not None]
            if not values:
                continue
            middle = float(np.median(values))
            same = sum(v * middle > 0 for v in values)
            row[metric] = {"range": [round(x, 2) for x in (middle, min(values), max(values))],
                           "distinct": abs(middle) > self.level(register, metric) and same >= len(values) - 1}
        return row


def key(setting: dict) -> tuple:
    return setting["control"], setting["mode"], setting["axis"], setting["scope"]


def interpolate(points: list[tuple[float, float]], x: float) -> float | None:
    points = sorted(points)
    if len(points) < 2 or not points[0][0] <= x <= points[-1][0]:
        return None
    return float(np.interp(x, [p[0] for p in points], [p[1] for p in points]))


def responses(sweep: Track) -> list[dict[str, object]]:
    rows: dict[tuple, dict[str, object]] = {}
    for index, s in enumerate(sweep.settings):
        if s["control"] is None:
            continue
        row = rows.setdefault(key(s), {**{k: s[k] for k in ("control", "mode", "axis", "scope")}, "points": []})
        row["points"].append({"value": s["value"], **{str(r): sweep.point(index, r) for r in sweep.registers()}})
    return list(rows.values())


def predict(table: dict[tuple, dict], setting: dict, pitch: float, metric: str) -> float | None:
    """先在实测档位间插值，再在音区间插值。原值处的变化为零。"""
    row = table.get(key(setting))
    if row is None:
        return None
    neutral = 1.0 if setting["control"] == "voicing" else 0.0
    places, registers = [], [k for k in row["points"][0] if k != "value"]
    for register in registers:
        known = [(p["value"], p[register][metric]["range"][0]) for p in row["points"] if metric in p[register]]
        value = interpolate([(neutral, 0.0), *known], setting["value"])
        if value is not None:
            places.append((float(register), value))
    if len(registers) == 1:  # 只扫一个音区时，留出句也在这个音区
        return places[0][1] if places else None
    return interpolate(places, pitch)


def judged(track: Track, index: int, register: int, wanted: dict[str, float | None]) -> dict[str, dict[str, object]]:
    """实测变化与预测，只列实测或预测超过波动的指标。

    容差在看实测前就定好：重复波动与分辨率的两倍、预测幅度的三成，取较大者。
    """
    actual, cells = track.point(index, register), {}
    for metric, value in wanted.items():
        if value is None or metric not in actual:
            continue
        tolerance = max(2 * track.level(register, metric), 0.3 * abs(value))
        got = actual[metric]["range"][0]
        if actual[metric]["distinct"] or abs(value) > tolerance:
            cells[metric] = {"predicted": round(value, 2), "actual": got, "tolerance": round(tolerance, 2),
                             "passed": bool(abs(got - value) <= tolerance)}
    return cells


def check(holdout: Track, table: dict[tuple, dict]) -> list[dict[str, object]]:
    """留出句的实测变化与插值预测。"""
    rows = []
    for index, s in enumerate(holdout.settings):
        if s["control"] is None:
            continue
        for register in holdout.registers():
            middle = float(np.mean([holdout.phrase[i]["pitch"] for i in holdout.at(register)]))
            rows.append({**{k: s[k] for k in ("control", "mode", "axis", "scope", "value")}, "register": register,
                         "metrics": judged(holdout, index, register, {m: predict(table, s, middle, m) for m in METRICS})})
    return rows


def stacked(combined: Track, sweep: Track) -> dict[str, object]:
    """叠加后的实测变化与预测。两条轨唱同一句，预测是逐音把各项单独的变化相加；same 则取等效的单项设置。"""
    alone = {s["id"]: change for s, change in zip(sweep.settings, sweep.change, strict=True)}
    rows = []
    for index, s in enumerate(combined.settings):
        if s["control"] is None:
            continue
        kind = "same" if s["same"] else "pair" if len(s["parts"]) == 2 else "all"
        sources = [alone[name] for name in ([s["same"]] if s["same"] else s["parts"])]
        for register in combined.registers():
            wanted: dict[str, float | None] = {}
            for metric in METRICS:
                notes = [[source[i][metric] for source in sources] for i in combined.at(register)]
                sums = [sum(values) for values in notes if None not in values]
                wanted[metric] = float(np.median(sums)) if sums else None
            rows.append({"kind": kind, "parts": s["parts"], "register": register, "metrics": judged(combined, index, register, wanted)})
    return {"score": {kind: score([r for r in rows if r["kind"] == kind]) for kind in ("pair", "all", "same")}, "rows": rows}


def score(checks: list[dict[str, object]]) -> dict[str, list[int]]:
    """每个指标在留出句上 [幅度在容差内, 方向一致, 检查次数]。"""
    result: dict[str, list[int]] = {}
    for metric, c in ((m, c) for row in checks for m, c in row["metrics"].items()):
        count = result.setdefault(metric, [0, 0, 0])
        count[0] += c["passed"]
        count[1] += bool(c["predicted"] * c["actual"] > 0)
        count[2] += 1
    return result


def lines(track: Track) -> list[dict[int, list]]:
    return [{r: [items[i] for i in track.at(r)] for r in track.registers()} for items in track.items]


def analyze(folder: Path) -> dict[str, object]:
    plan = read(folder / "plan.json")
    if plan.get("schema") != "sv2-voice-sweep/v1":
        raise ValueError("目录里的 plan.json 不是 tools.voice_sweep 写出的扫描计划")
    with ProcessPoolExecutor(WORKERS) as pool:
        tracks = {t["name"]: Track(folder, plan, t["name"], pool) for t in plan["tracks"]}
        sweep, holdout, combined = tracks["sweep"], tracks["holdout"], tracks.get("combined")
        listen = plan["language"] == "japanese" and (RECOGNIZER / "vocab.json").is_file()
        sounds = [pool.submit(heard, t.audio, lines(t)) for t in tracks.values()] if listen else None
        for track in tracks.values():
            track.finish()
        differences = [s.result() for s in sounds] if sounds else None
    rows = responses(sweep)
    checks = check(holdout, {key(r): r for r in rows})
    for row in rows:
        row["points"] = [{k: v if k == "value" else {m: c["range"] for m, c in v.items() if c["distinct"]} for k, v in p.items()}
                         for p in row["points"]]
        if found := score([c for c in checks if key(c) == key(row)]):
            row["holdout"] = found
    baseline = {str(r): {m: {"median": round(float(np.median(v)), 2), "noise": round(max(sweep.noise[i][m] for i in sweep.at(r)), 2)}
                         for m in METRICS if m != "resonanceSemitones"
                         and (v := [sweep.base[i][m] for i in sweep.at(r) if sweep.base[i][m] is not None])}
                for r in sweep.registers()}
    result = {"schema": "sv2-voice-response/v1", **{k: plan[k] for k in ("singer", "language", "host", "registers")},
              "resolution": METRICS, "baseline": baseline, "responses": rows, "holdout": checks}
    if combined:
        result["combined"] = stacked(combined, sweep)
    if differences:
        result["misheard"] = {t.plan["name"]: worsened(t.settings, found)
                              for t, found in zip(tracks.values(), differences, strict=True)}
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path, help="tools.voice_sweep 写出的目录")
    parser.add_argument("-o", "--output", type=Path, help="新 JSON 文件，省略则写到标准输出")
    args = parser.parse_args()
    try:
        write(analyze(args.folder), args.output)
    except (KeyError, TypeError, ValueError, OSError, RuntimeError) as exc:
        parser.exit(2, f"输入无效：{exc}\n")


if __name__ == "__main__":
    main()
