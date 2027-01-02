"""比较持续稳定的人声与同窗伴奏，估计调音偏差和泛音粗糙度最低的位移。只输出数值，不建议整音移调。

在 tuning/ 里用 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.blend AVER.wav --backing INST.wav --groups G.json --phones P.json --track AVER
其余参数与 voice_features 相同，必须给出音符。字段说明见 docs/audio-analysis.md。
platformPeriodicity 只数本次稳音窗内的原测帧。above055、above060 使用未舍入的周期性严格比较，做敏感性复核。
"""

import numpy as np
from scipy.signal import find_peaks, resample_poly

from tools.f0_gestures import platform_issue
from tools.audio.common import RATE, Clip, power
from tools.audio.pitch_gesture import NO_VOWEL, Note, gather, main_motion, periodicity_summary
from tools.audio.voice_features import Voice, command, compare as compare_notes, demodulate
from tools.audio.voice_timbre import harmonics, tracked
from tools.project_clock import TIME_EPS, sample_index

SIZE = 8192  # 171 ms，能分开相距约 12 Hz 的泛音
TOP = 5000.0
SHIFTS = np.arange(-50, 51)
LEAST = 0.15  # 同一段连续平台至少 150 ms


def _mono(samples: np.ndarray) -> np.ndarray | None:
    """单侧发声或不相关的两声道合并约损失 3 dB。损失超过 10 dB 时不采信残留。"""
    mono = samples.mean(axis=1)
    return None if power(mono) < 0.1 * power(samples) else mono


def partials(clip: Clip, start: float, end: float) -> tuple[np.ndarray, np.ndarray] | None:
    """伴奏在这段时间里持续的泛音：频率与幅度。"""
    mono = _mono(clip.cut(start, end))
    if mono is None:
        return None
    if len(mono) < SIZE:
        mono = np.pad(mono, (0, SIZE - len(mono)))
    frames = np.lib.stride_tricks.sliding_window_view(mono, SIZE)[::SIZE // 8] * np.hanning(SIZE)
    # 取中位数，鼓点等短促的声音因此不算。
    level = np.median(np.abs(np.fft.rfft(frames, axis=1)), axis=0) / (SIZE / 4)
    last = int(TOP * SIZE / RATE)
    if level[:last].max() < 1e-5:
        return None
    log = np.log(np.maximum(level, 1e-9))
    at = find_peaks(level[:last], height=level[:last].max() * 0.003)[0]
    at = at[(at > 60 * SIZE / RATE) & (level[at] > 2 * np.array([np.median(level[max(0, i - 12):i + 13]) for i in at]))]
    if not len(at):
        return None
    bend = log[at - 1] - 2 * log[at] + log[at + 1]
    return (at + 0.5 * (log[at - 1] - log[at + 1]) / np.minimum(bend, -1e-9)) * RATE / SIZE, level[at]


def dissonance(ours: tuple[np.ndarray, np.ndarray], theirs: tuple[np.ndarray, np.ndarray]) -> np.ndarray:
    """人声移动各音分后，与伴奏各对泛音的粗糙度之和。曲线取自 Sethares 对 Plomp 与 Levelt 实验的拟合。"""
    hz = ours[0][None] * 2 ** (SHIFTS[:, None] / 1200)
    gap = np.abs(hz[:, :, None] - theirs[0]) * 0.24 / (0.0207 * np.minimum(hz[:, :, None], theirs[0]) + 18.96)
    # 幅度的 0.6 次方大致与响度成正比，两者中较弱的决定拍音的深浅。
    weight = np.minimum(ours[1][:, None], theirs[1]) ** 0.6
    return ((np.exp(-3.5 * gap) - np.exp(-5.75 * gap)) * weight).sum(axis=(1, 2))


def match(voice: Voice, note: Note, limit: float, tuning: float | None) -> dict[str, object]:
    limit = min(note.end, limit)
    row: dict[str, object] = {"lyric": note.lyric, "phones": [p[0] for p in note.phones],
                              "seconds": [round(note.onset, 3), round(limit, 3)], "platformSeconds": None,
                              "tuningCents": None, "bestShiftCents": None, "relief": None}
    if note.score_only:
        return {**row, "issue": NO_VOWEL}
    if limit - note.onset < LEAST - TIME_EPS:
        return {**row, "issue": "可测区间不足 150 ms"}
    # 与音高动作使用同一次解码的主连续段。不能拼接缺测两侧或用中段中位数替代平台。
    main = main_motion(voice, note, limit)
    if main is None:
        return {**row, "issue": "无有效帧"}
    times, _, shape = main
    if len(times) < 8:
        return {**row, "issue": "连续有效帧不足 8 帧"}
    platform = shape["platform"]
    if not platform:
        reason = "颤音以外未确认稳定平台" if shape["vibrato"] else "未确认稳定平台"
        return {**row, "issue": platform_issue(shape, reason)}
    # 音高、干声与伴奏都止于同一处闭塞或截断，不能把末格补足到 10 ms。
    start, end = platform["audioWindow"]
    if end - start < LEAST - TIME_EPS:
        return {**row, "issue": "主段的连续平台不足 150 ms"}
    if any(sample_index(start, clip.start, RATE) < 0 or sample_index(end, clip.start, RATE) > len(clip.samples)
           for clip in (voice.clip, voice.backing)):
        return {**row, "issue": "干声或伴奏未覆盖平台"}
    row["platformSeconds"] = [round(start, 9), round(end, 9)]
    first, last = platform["window"]
    row["platformPeriodicity"] = periodicity_summary(voice, times[(times >= first) & (times <= last)])
    if _mono(voice.clip.cut(start, end)) is None:
        return {**row, "issue": "同窗人声左右声道抵消，合并后损失超过 10 dB"}
    theirs = partials(voice.backing, start, end) if tuning is not None else None
    if theirs is None:
        if _mono(voice.backing.cut(start, end)) is None:
            return {**row, "issue": "同窗伴奏左右声道抵消，合并后损失超过 10 dB"}
        return {**row, "issue": "伴奏缺少整体调音参照" if tuning is None else "同窗伴奏缺少持续泛音"}
    tone = demodulate(voice, start, end)
    blocks = tracked(voice, tone, start, end) if tone else None
    if blocks is None:
        return {**row, "issue": "同窗人声缺少可跟踪的谐波"}
    level = np.sqrt(2 * np.median(harmonics(*blocks, TOP), axis=0))
    if not np.any(level):
        return {**row, "issue": "同窗人声谐波无能量"}
    center = 100 * note.pitch + platform["centerCents"]
    nearest = int((center - tuning + 50) // 100)
    row["nearestMidi"] = nearest
    row["tuningCents"] = round(center - tuning - 100 * nearest, 1)
    base = 440 * 2 ** ((center / 100 - 69) / 12)
    curve = dissonance((base * np.arange(1, len(level) + 1), level), theirs)
    best = int(np.argmin(curve))
    if best in (0, len(SHIFTS) - 1):
        return {**row, "issue": "粗糙度最低点落在 ±50 音分的搜索边界"}
    relief = 1 - float(curve[best] / curve[50]) if curve[50] else 0.0
    return {**row, "bestShiftCents": int(SHIFTS[best]), "relief": round(relief, 2)}


def analyze(voice: Voice, start: float, end: float, lines) -> dict[str, object]:
    import librosa

    mono = _mono(voice.backing.samples)
    tuning = None
    if mono is not None and np.any(mono):
        low = resample_poly(mono, 1, 2)
        tuning = 100 * float(librosa.estimate_tuning(y=low, sr=RATE // 2))
    items = [n for line in lines for n in line]
    after = dict(zip(items, [*items[1:], None]))
    report = {"backingTuningCents": round(tuning, 1) if tuning is not None else None,
            "phrases": [{"text": "".join(n.lyric for n in line), "seconds": [round(line[0].start, 3), round(max(n.end for n in line), 3)],
                         "notes": [match(voice, n, min(n.end, after[n].start) if after[n] else n.end, tuning)
                                   for n in line if n.phones[0][0] != "br"]} for line in lines]}
    if mono is None:
        report["issue"] = "整段伴奏左右声道抵消，合并后损失超过 10 dB"
    return report


def compare(before: dict, after: dict) -> dict:
    """两版各自保留实际取窗。所对的伴奏时间不同，不能把差值归因于人声。"""
    report = compare_notes(before, after)
    if before.get("issue") and before["issue"] == after.get("issue"):
        report["issue"] = before["issue"]
    for phrase in report["phrases"]:
        for note in phrase["notes"]:
            if note["A"]["platformSeconds"] != note["B"]["platformSeconds"]:
                note.update(delta=None, issue="两版的稳定平台不同窗，保留各自测量")
            # 两版共用伴奏调音。最近半音变化时，先还原实际音心差，不能直接相减两个余量。
            delta = note["delta"]
            if delta:
                delta.pop("platformPeriodicity", None)  # 各版原测依据随 A、B 保留，不作音准差。
                note["delta"] = delta or None
            if delta and "nearestMidi" in delta:
                semitones = delta.pop("nearestMidi")
                if semitones:
                    delta["centerCents"] = round(100 * semitones + delta.pop("tuningCents"), 1)
                    note["issue"] = "两版所对的最近半音不同，音心变化见 centerCents"
    return report


if __name__ == "__main__":
    command(__doc__, analyze, compare, gather, whole=False, backing=True)
