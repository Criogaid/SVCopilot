"""采集快照的不可变坐标投影。原始组和音符的次序不变，不复制 F0、曲线和声库数据。"""

from dataclasses import dataclass
from typing import NamedTuple

from tools.project_clock import ProjectClock, finite


class NoteId(NamedTuple):
    track: str
    group: str | int  # UUID；旧快照没有 UUID 时只在本快照内使用组序号
    offset: int
    index: int  # 源组内 1-based，不随裁剪或静音重排


@dataclass(frozen=True, slots=True)
class NoteSpan:
    key: NoteId
    onset: int
    end: int
    seconds: tuple[float, float] | None
    visible: tuple[int, int] | None
    sounding: tuple[float, float] | None

    def require_seconds(self):
        if self.seconds is None or self.sounding is None:
            raise ValueError(f"缺少谱面或裁剪边界的工程秒，请核对速度图：{self.key}")
        return self.seconds, self.sounding

    def frames(self, step: int) -> range:
        if self.visible is None:
            return range(0)
        a, b = self.visible
        return range(-(-a // step), -(-b // step))


def visible_bounds(group, note):
    """输入已是工程坐标。只看引用和音符，轨道的 mute/solo 是单独的渲染条件。"""
    if group.get("muted") or note.get("muted") or (note.get("attr") or {}).get("muted"):
        return None
    onset = note["onset"]
    end = onset + note["duration"]
    start = max(onset, group.get("first", onset))
    stop = min(end, group.get("last", end))
    return (start, stop) if start < stop else None


def _span(clock, key, group, note):
    onset, length = note["onset"], note["duration"]
    if type(onset) is not int or type(length) is not int or length <= 0:
        raise ValueError(f"expected integer onset and positive integer duration: {key}")
    end = onset + length
    visible = visible_bounds(group, note)
    expected = (clock.seconds(onset), clock.seconds(end)) if clock else None
    seconds = expected
    if "startSeconds" in note or "endSeconds" in note:
        seconds = note.get("startSeconds"), note.get("endSeconds")
        if not all(finite(t) for t in seconds) or seconds[1] <= seconds[0]:
            raise ValueError(f"音符工程秒缺失或无效：{key}")
        if expected and any(abs(t - u) >= 1e-5 for t, u in zip(seconds, expected)):
            # 没有引用身份的旧低分辨率谱表可能先记秒、再把位置量化到最近的 blick。
            if "id" in group or tuple(map(clock.blick, seconds)) != (onset, end):
                raise ValueError(f"音符与速度图不一致：{key}")
    sounding = None
    if visible == (onset, end):
        sounding = seconds
    elif visible and clock:
        a, b = visible
        sounding = (seconds[0] if a == onset else clock.seconds(a),
                    seconds[1] if b == end else clock.seconds(b))
        if sounding[0] >= sounding[1]:
            raise ValueError(f"裁剪后的工程秒无效：{key}")
    return NoteSpan(key, onset, end, seconds, visible, sounding)


@dataclass(frozen=True, slots=True)
class Capture:
    clock: ProjectClock | None
    groups: tuple[tuple[NoteSpan, ...], ...]

    @classmethod
    def from_doc(cls, doc):
        clock = ProjectClock.from_doc(doc) if "tempo" in doc else None
        groups = []
        for number, group in enumerate(doc["groups"], 1):
            if (not isinstance(group["track"], str) or type(group.get("offset", 0)) is not int
                    or "id" in group and not isinstance(group["id"], str)):
                raise ValueError("引用身份需要轨名、字符串 UUID 和整数偏移")
            for edge in ("first", "last"):
                if edge in group and type(group[edge]) is not int:
                    raise ValueError(f"引用 {edge} 必须为整数 blick")
            if "first" in group and "last" in group and group["first"] > group["last"]:
                raise ValueError("引用范围首尾颠倒")
            ref = group["track"], group.get("id", number), group.get("offset", 0)
            groups.append(tuple(_span(clock, NoteId(*ref, i), group, note)
                                for i, note in enumerate(group["notes"], 1)))
        return cls(clock, tuple(groups))

    def visible(self, group_index: int):
        """按采集数组的零基下标选组，按原序号返回可见音符。"""
        return (span for span in self.groups[group_index] if span.visible is not None)
