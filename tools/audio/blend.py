"""测量每个音的音高与伴奏合不合：相对伴奏调音的偏差，以及整体移动多少音分时与伴奏的泛音最不打架，可对比同窗的两版。只输出数值。

用根目录的 .venv 运行：.venv/Scripts/python.exe -X utf8 -m tools.audio.blend AVER.wav --backing INST.wav --groups G.json --phones P.json --track AVER
其余参数与 voice_features 相同，必须给出音符。字段说明见 docs/audio-analysis.md。
"""

import numpy as np
from scipy.signal import find_peaks, resample_poly

from tools.audio.common import RATE, Clip
from tools.audio.pitch_gesture import Note, contour, gather, middle
from tools.audio.voice_features import Voice, command, compare, demodulate
from tools.audio.voice_timbre import harmonics, tracked

SIZE = 8192  # 171 ms，能分开相距约 12 Hz 的泛音
TOP = 5000.0
SHIFTS = np.arange(-50, 51)
LEAST = 0.15  # 短于它的音听不出合不合


def partials(clip: Clip, start: float, end: float) -> tuple[np.ndarray, np.ndarray] | None:
    """伴奏在这段时间里持续的泛音：频率与幅度。"""
    mono = clip.cut(start, end).mean(axis=1)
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


def match(voice: Voice, note: Note, limit: float, tuning: float) -> dict[str, object]:
    row: dict[str, object] = {"lyric": note.lyric, "phones": [p[0] for p in note.phones],
                              "seconds": [round(note.onset, 3), round(limit, 3)]}
    empty = {**row, "tuningCents": None, "bestShiftCents": None, "relief": None}
    curve = contour(voice, note, limit) if limit - note.onset >= LEAST else None
    if curve is None:
        return empty
    center = middle(curve[1])[0]
    row["tuningCents"] = round((center - tuning + 50) % 100 - 50, 1)
    tone = demodulate(voice, note.onset, limit)
    blocks = tracked(voice, tone, note.onset, limit) if tone else None
    theirs = partials(voice.backing, note.onset, limit)
    if blocks is None or theirs is None:
        return {**row, "bestShiftCents": None, "relief": None}
    level = np.sqrt(2 * np.median(harmonics(*blocks, TOP), axis=0))
    base = 440 * 2 ** ((center / 100 - 69) / 12)
    curve = dissonance((base * np.arange(1, len(level) + 1), level), theirs)
    best = int(np.argmin(curve))
    if best in (0, len(SHIFTS) - 1):  # 半音以内没有合拍的位置
        return {**row, "bestShiftCents": None, "relief": None}
    return {**row, "bestShiftCents": int(SHIFTS[best]), "relief": round(1 - float(curve[best] / curve[50]), 2)}


def analyze(voice: Voice, start: float, end: float, lines) -> dict[str, object]:
    import librosa

    low = resample_poly(voice.backing.samples.mean(axis=1), 1, 2)
    tuning = 100 * float(librosa.estimate_tuning(y=low, sr=RATE // 2))
    items = [n for line in lines for n in line]
    after = dict(zip(items, [*items[1:], None]))
    return {"backingTuningCents": round(tuning, 1),
            "phrases": [{"text": "".join(n.lyric for n in line), "seconds": [round(line[0].start, 3), round(max(n.end for n in line), 3)],
                         "notes": [match(voice, n, min(n.end, after[n].start) if after[n] else n.end, tuning)
                                   for n in line if n.phones[0][0] != "br"]} for line in lines]}


if __name__ == "__main__":
    command(__doc__, analyze, compare, gather, whole=False, backing=True)
