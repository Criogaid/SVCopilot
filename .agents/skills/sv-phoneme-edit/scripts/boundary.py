"""按工程引用取日语字头及相邻元音的模型时间，只读两份同版采集结果。"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from tools.phrase_review import Group, TimedNote, captions, group_keys, read


def window(
    data: dict[str, list[Group]],
    phones: dict[str, list[TimedNote]],
    track: str,
    group: str,
    index: int,
    offset: int | None = None,
    uuid: str | None = None,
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
        attr = note.get("attr") or {}
        if not isinstance(attr, dict) or "start" not in timing or "end" not in timing or timing["phonemes"] is None:
            raise ValueError("需要完整的音符起止秒、合成音素和音素属性对象")
        dur = attr.get("dur") or []
        strength = attr.get("strength") or []
        alt = attr.get("alt") or []
        if not all(isinstance(values, list) for values in (dur, strength, alt)):
            raise ValueError("音素属性 dur/strength/alt 必须为数组")
        symbols = []
        for j, ph in enumerate(timing["phonemes"], 1):
            slot_edit = {}
            for attr_name, values in (("dur", dur), ("strength", strength), ("alt", alt)):
                if j <= len(values):
                    slot_edit[attr_name] = values[j - 1]
            symbols.append(
                {
                    "slot": j,
                    "symbol": ph["symbol"],
                    "start": ph["start"],
                    "end": ph["end"],
                    "durationMs": round(1000 * (ph["end"] - ph["start"]), 3),
                    "relativeStartMs": round(1000 * (ph["start"] - timing["start"]), 3),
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
    args = parser.parse_args()
    try:
        report = window(read(args.groups), read(args.phones), args.track, args.group, args.note, args.offset, args.id)
        print(json.dumps(report, ensure_ascii=False, allow_nan=False))
    except (KeyError, OSError, ValueError, TypeError) as error:
        parser.exit(2, f"音素核对失败。{error}\n")


if __name__ == "__main__":
    main()
