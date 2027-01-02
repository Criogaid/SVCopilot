"""核对 SV2 的合成音素、逐槽属性和相邻元音。只读同版 groups / phones。"""

import argparse
import json
import math
from itertools import pairwise
from pathlib import Path

from tools.capture import visible_bounds
from tools.json_records import read
from tools.phrase_captions import Group, TimedNote, captions, group_keys
from tools.project_clock import finite


def left_offset_hypotheses(rows: list[dict], index: int, slot: int, seconds: float) -> dict:
    """只预演一个替换值。原点未定，不挪模型边界，不判断编辑是否可用。"""
    note = next(row for row in rows if row["index"] == index)
    if type(slot) is not int or not 1 <= slot <= len(note["phones"]) or not finite(seconds):
        raise ValueError("请指定当前音符的音素槽（从 1 起）和有限偏移秒数")
    for row in rows:
        start, end = row["noteStart"], row["noteEnd"]
        if start >= end or (row["scoreStart"] is not None and
                            (end <= row["scoreStart"] or start >= row["scoreEnd"])):
            raise ValueError("合成音符区间无效或与谱面不相交，请核对工程秒")
    chain = [p for row in rows for p in row["phones"]]
    if any(a["start"] > b["start"] for a, b in pairwise(chain)):
        raise ValueError("相邻音素起点逆序，请核对工程秒")
    i = sum(len(row["phones"]) for row in rows if row["index"] < index) + slot - 1
    phone = chain[i]

    def project(origin):
        if origin is None:
            return None
        at = origin + seconds
        return {
            "at": round(at, 6),
            "shiftMs": round((at - phone["start"]) * 1000, 3),
            "afterPreviousStartMs": round((at - chain[i - 1]["start"]) * 1000, 3) if i else None,
            "untilPhoneEndMs": round((phone["end"] - at) * 1000, 3),
            "untilNextStartMs": round((chain[i + 1]["start"] - at) * 1000, 3) if i + 1 < len(chain) else None,
        }

    return {
        "slot": slot, "symbol": phone["symbol"], "seconds": seconds,
        "fromModelNote": project(note["noteStart"]),
        "fromScore": project(note["scoreStart"]),
        "fromPhone": project(phone["start"]),
    }


def window(
    data: dict[str, list[Group]],
    phones: dict[str, list[TimedNote]],
    track: str,
    group: str,
    index: int,
    offset: int | None = None,
    uuid: str | None = None,
    try_left: tuple[int, float] | None = None,
) -> dict[str, object]:
    captions(data, phones)
    groups = data["groups"]
    matched = [
        (g, k)
        for g, k in zip(groups, group_keys(groups), strict=True)
        if g["track"] == track
        and g["name"] == group
        and (offset is None or g["offset"] == offset)
        and (uuid is None or g["id"] == uuid)
    ]
    if len(matched) != 1:
        raise ValueError("轨名和组名应唯一匹配，请核对 --id 和 --offset")
    g, key = matched[0]
    if key not in phones or not 1 <= index <= len(g["notes"]):
        raise ValueError("缺少该组音素，或音符序号超出范围")
    rows = []
    for i in range(max(1, index - 1), min(len(g["notes"]), index + 1) + 1):
        note, timing = g["notes"][i - 1], phones[key][i - 1]
        if try_left is not None and visible_bounds(g, note) != (note["onset"], note["onset"] + note["duration"]):
            raise ValueError("音符或相邻音符被静音或裁切，不能预演原始槽的左界")
        attr = note.get("attr") or {}
        if not isinstance(attr, dict) or "start" not in timing or "end" not in timing or timing["phonemes"] is None:
            raise ValueError("需要完整的音符起止秒、合成音素和音素属性对象")
        if {"dur", "strength", "alt"} & attr.keys():
            raise ValueError("检测到旧版音素数组，请从 SV2 重新采集；倍率不能换算为 leftOffset")
        slots = attr.get("phonemes", [])
        if not isinstance(slots, list) or len(slots) > len(timing["phonemes"]):
            raise ValueError("逐槽属性与合成音素不符，请确认语言、延音与音节后重新采集")
        for slot in slots:
            if slot == []:  # The host may serialize an empty Lua table as [].
                continue
            if not isinstance(slot, dict) or any(
                type(slot[k]) not in (int, float) or not math.isfinite(slot[k])
                for k in ("strength", "leftOffset") if k in slot
            ):
                raise ValueError("phonemes 槽应为对象，strength 和 leftOffset 应为有限数")
        if not all(type(timing[k]) in (int, float) and math.isfinite(timing[k]) for k in ("start", "end")):
            raise ValueError("合成音符起止应为有限工程秒")
        symbols = []
        for j, ph in enumerate(timing["phonemes"], 1):
            slot_edit = slots[j - 1] if j <= len(slots) else None
            symbols.append(
                {
                    "slot": j,
                    "symbol": ph["symbol"],
                    "start": ph["start"],
                    "end": ph["end"],
                    "durationMs": round(1000 * (ph["end"] - ph["start"]), 3),
                    "relativeStartMs": round(1000 * (ph["start"] - timing["start"]), 3),
                    "relativeScoreMs": (round(1000 * (ph["start"] - note["startSeconds"]), 3)
                                        if "startSeconds" in note else None),
                    "edited": slot_edit or None,
                }
            )
        rows.append(
            {
                "index": i,
                "lyric": note["lyrics"],
                "noteStart": timing["start"],
                "noteEnd": timing["end"],
                "scoreStart": note.get("startSeconds"),
                "scoreEnd": note.get("endSeconds"),
                "onset": note["onset"],
                "phones": symbols,
            }
        )
    return {
        "track": track,
        "group": group,
        "offset": g["offset"],
        "id": g["id"],
        "index": index,
        "basis": "synthesis-model",
        "clockChecked": all("startSeconds" in n for n in g["notes"]),
        "notes": rows,
        **({"leftOffsetHypotheses": left_offset_hypotheses(rows, index, *try_left)} if try_left is not None else {}),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("groups", type=Path)
    parser.add_argument("phones", type=Path)
    parser.add_argument("--track", required=True)
    parser.add_argument("--group", required=True)
    parser.add_argument("--note", type=int, required=True)
    parser.add_argument("--id")
    parser.add_argument("--offset", type=int)
    parser.add_argument("--try-left-offset", nargs=2, metavar=("SLOT", "SECONDS"),
                        help="只读预演一个槽（从 1 起）的替换秒数，分列可能的时间原点，不预测实唱边界")
    args = parser.parse_args()
    try:
        trial = args.try_left_offset
        report = window(read(args.groups), read(args.phones), args.track, args.group, args.note, args.offset, args.id,
                        (int(trial[0]), float(trial[1])) if trial else None)
        print(json.dumps(report, ensure_ascii=False, allow_nan=False))
    except (KeyError, OSError, ValueError, TypeError, IndexError, OverflowError) as error:
        parser.exit(2, f"音素核对失败。{error}\n")


if __name__ == "__main__":
    main()
