"""只读比较 .svp 参数曲线。坐标为组内整数 blick，不换算工程秒。"""

import math
import sys
from bisect import bisect_left


def _finite(value):
    return type(value) in (int, float) and abs(value) <= sys.float_info.max


def _points(curve):
    if not isinstance(curve, dict):
        return None
    points = curve.get("points", [])
    if not isinstance(points, list) or len(points) % 2:
        return None
    xs, ys = points[::2], points[1::2]
    if any(type(x) is not int or not -(1 << 63) <= x < (1 << 63) for x in xs):
        return None
    if any(a >= b for a, b in zip(xs, xs[1:])) or not all(map(_finite, ys)):
        return None
    return xs, ys


def _matches(points, x, value, default):
    xs, ys = points
    if not xs:
        return value == default
    i = bisect_left(xs, x)
    if i == len(xs):
        return value == ys[-1]
    if not i or xs[i] == x or ys[i - 1] == ys[i]:
        return value == ys[i]
    # 非平斜坡的内点必须落在两端值之间。否则可能把平台边缘移动一 blick 误当成舍入。
    left, right = ys[i - 1], ys[i]
    if not min(left, right) < value < max(left, right):
        return False
    weight = (x - xs[i - 1]) / (xs[i] - xs[i - 1])
    # 宿主在斜坡上取值插点时实测有约 3e-5 音分的偏差，见 docs/sv-lua-api.md。
    # 仅对插值用 5e-5 参数单位的绝对容差。已有锚点、常值和位置都精确核对。
    return abs((1 - weight) * left + weight * right - value) <= 5e-5


def changed_spans(old: dict, new: dict, *, default: float = 0.0) -> list[tuple[float, float]] | None:
    """返回曲线有变化的连续区段，首末值延伸到 ±inf。等价返回 []，无法证明返回 None。

    空曲线取该参数的 default。相同的非线性曲线无需重建，改过的仅能证明常量。
    两条直线在相邻锚点处都相等才整段相等，孤立交点不形成不变段。
    """
    a, b = _points(old), _points(new)
    if a is None or b is None or not _finite(default):
        return None
    if old == new:
        return []
    for curve, (_, ys) in ((old, a), (new, b)):
        mode = curve.get("mode")
        if curve.keys() - {"mode", "points"} or mode not in (None, "linear", "cubic", "cosine"):
            return None
        if mode != "linear" and len(set(ys)) > 1:
            return None

    different = {x for source, other in ((a, b), (b, a))
                 for x, value in zip(*source) if not _matches(other, x, value, default)}
    knots = sorted(set(a[0]).union(b[0]))
    result = []
    for i, x in enumerate(knots):
        if x not in different:
            continue
        # 此点不同，左右两段都受影响，最外侧还要计入常值外延。
        start = knots[i - 1] if i else -math.inf
        end = knots[i + 1] if i + 1 < len(knots) else math.inf
        if result and start <= result[-1][1]:
            start = result.pop()[0]
        result.append((start, end))
    return result
