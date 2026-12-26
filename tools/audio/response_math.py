"""声库响应的查表与插值，测量留出句和读取已有报告共用，不依赖音频分析。"""


def key(setting: dict) -> tuple:
    return setting["control"], setting["mode"], setting["axis"], setting["scope"]


def interpolate(points: list[tuple[float, float]], x: float) -> float | None:
    points = sorted(points)
    if len(points) < 2 or not points[0][0] <= x <= points[-1][0]:
        return None
    import numpy as np

    return float(np.interp(x, [p[0] for p in points], [p[1] for p in points]))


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
