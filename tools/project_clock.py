"""采集时钟：谱面 blick ↔ 工程秒；WAV 则相对文件原点取样。只用标准库。"""

import math
from bisect import bisect_right
from dataclasses import dataclass
from itertools import pairwise
from numbers import Real
from typing import NamedTuple


# Numerical tolerance for comparisons on the project-second clock. This
# is not a perceptual margin, a grid hop or permission to move a note.
TIME_EPS = 1e-9


def finite(value):
    return type(value) in (int, float) and math.isfinite(value)


def finite_seconds(value: object) -> float:
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not math.isfinite(value):
        raise ValueError(f"时间或容差必须为有限数值，实际为 {value!r}")
    return value


def seconds(value: object) -> float:
    value = finite_seconds(value)
    if value < 0:
        raise ValueError(f"时间或容差必须为非负有限数值，实际为 {value!r}")
    return value


def sample_index(seconds: float, origin: float, rate: int) -> int:
    """先减文件原点再量化，两端同用最近采样，恰好半帧向后取。"""
    frames = (seconds - origin) * rate
    # 减去较大的工程原点时，恰好半帧可能落在浮点边界的前一侧。
    tolerance = (math.ulp(seconds) + math.ulp(origin)) * rate + math.ulp(frames)
    return math.floor(frames + .5 + tolerance)


def validate_seconds(times, count: int):
    if not isinstance(times, list) or len(times) != count or not all(finite(t) for t in times):
        raise ValueError("seconds must contain one finite timestamp per frame")
    if any(a >= b for a, b in pairwise(times)):
        raise ValueError("seconds must strictly increase")
    return times


class Tempo(NamedTuple):
    blick: int
    time: float
    blicks_per_second: float


@dataclass(frozen=True, slots=True)
class ProjectClock:
    marks: tuple[Tempo, ...]

    @classmethod
    def from_doc(cls, doc):
        quarter, marks = doc.get("quarter"), doc.get("tempo")
        if type(quarter) is not int or quarter <= 0 or not isinstance(marks, list) or not marks:
            raise ValueError("expected positive quarter and tempo marks or group seconds")
        changes = []
        for mark in marks:
            start, bpm = mark["position"], mark["bpm"]
            if (type(start) is not int or (start <= changes[-1].blick if changes else start != 0)
                    or not finite(bpm) or bpm <= 0):
                raise ValueError("tempo must start at 0 and increase with positive bpm")
            expected = 0.0
            if changes:
                prev = changes[-1]
                expected = prev.time + (start - prev.blick) / prev.blicks_per_second
            time = mark.get("positionSeconds", expected)
            if (not finite(time) or abs(time - expected) >= 1e-5 or changes and time <= changes[-1].time):
                raise ValueError(f"positionSeconds 与速度图不一致：{start}")
            changes.append(Tempo(start, time, quarter * bpm / 60))
        return cls(tuple(changes))

    def seconds(self, blick) -> float:
        i = bisect_right(self.marks, blick, key=lambda m: m.blick)
        mark = self.marks[max(0, i - 1)]
        return mark.time + float(blick - mark.blick) / mark.blicks_per_second

    def blick(self, seconds: float) -> int:
        if isinstance(seconds, bool) or not isinstance(seconds, Real) or not math.isfinite(seconds):
            raise ValueError("工程秒必须为有限数值")
        seconds = float(seconds)
        i = bisect_right(self.marks, seconds, key=lambda m: m.time)
        mark = self.marks[max(0, i - 1)]
        return round(mark.blick + (seconds - mark.time) * mark.blicks_per_second)

    def frame_times(self, group) -> list[float]:
        """宿主逐帧秒优先。只有旧快照没存时才从变速图推算，不插补音高。"""
        count, frame, step = group["count"], group["frame"], group["step"]
        expected = [self.seconds((frame + i) * step) for i in range(count)]
        if "seconds" not in group:
            return expected
        times = validate_seconds(group["seconds"], count)
        if any(abs(t - u) >= 1e-5 for t, u in zip(times, expected)):
            raise ValueError("SV 帧秒 seconds 与速度图不符")
        return times
