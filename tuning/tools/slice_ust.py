"""Slice explicit inclusive UST event ranges into Japanese arrangement phrases."""

import argparse
import json
import re
from pathlib import Path


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"重复字段 {key}")
        result[key] = value
    return result


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(score):
    require(
        isinstance(score, dict) and type(score.get("ppq")) is int and score["ppq"] == 480,
        "需要 480 PPQ 的 UST 提取结果",
    )
    require(
        isinstance(score.get("source"), str)
        and score["source"].strip()
        and isinstance(score.get("sha256"), str)
        and re.fullmatch("[0-9a-f]{64}", score["sha256"]),
        "需要源文件名和 SHA-256",
    )
    if "clock" in score:
        require(
            isinstance(score["clock"], dict) and score["clock"].get("passed") is True,
            "参考对齐未通过，请核对后重新提取",
        )
    notes = score.get("notes")
    if not isinstance(notes, list) or not notes:
        raise ValueError("notes 需要非空数组")
    tick = 0
    starts = set()
    for index, note in enumerate(notes):
        require(
            isinstance(note, dict)
            and type(note.get("id")) is int
            and note["id"] == index
            and type(note.get("tick")) is int
            and note["tick"] == tick
            and type(note.get("length")) is int
            and note["length"] > 0,
            f"事件 {index} 的编号、起点或时长不连续，请检查休止与重叠",
        )
        lyric = note.get("lyric")
        require(
            isinstance(lyric, str) and lyric and lyric == lyric.strip() and "\0" not in lyric,
            f"事件 {index} 的 lyric 无效",
        )
        pitch = note.get("pitch")
        require(
            "pitch" in note and (pitch is None if lyric == "R" else type(pitch) is int and 0 <= pitch <= 127),
            f"事件 {index} 的 pitch 与歌词不匹配",
        )
        starts.add(tick)
        tick += note["length"]
    marks = score.get("tempos")
    if not isinstance(marks, list) or not marks:
        raise ValueError("tempos 需要非空数组")
    previous = -1
    for mark in marks:
        require(
            isinstance(mark, dict)
            and type(mark.get("tick")) is int
            and mark["tick"] in starts
            and mark["tick"] > previous
            and (previous >= 0 or mark["tick"] == 0)
            and type(mark.get("bpm")) in (int, float)
            and 20 <= mark["bpm"] <= 400,
            "速度表必须从零开始，按事件起点递增，编排 BPM 须在 20–400 之间",
        )
        previous = mark["tick"]


# Round shared boundaries once so adjacent triplets also meet in decimal JSON.
SCALE = 10**9


def boundary(tick, ppq):
    return (tick * SCALE + ppq // 2) // ppq


def slice_phrases(score, ranges):
    validate(score)
    ppq = score["ppq"]
    marks = score["tempos"]
    tempo = [{"beat": boundary(m["tick"], ppq) / SCALE, "bpm": m["bpm"]} for m in marks[1:]]
    phrases = {}
    mapping = {}
    pending = []
    used = set()
    for name, first, last in ranges:
        require(
            name and name == name.strip() and "\0" not in name and name not in phrases, "句名不能为空、带首尾空白或重复"
        )
        require(0 <= first <= last < len(score["notes"]), f"{name} 的首尾 id 越界或逆序")
        notes = []
        events = []
        for index in range(first, last + 1):
            require(index not in used, f"源事件 {index} 重复分配，请在编排时显式复用乐句")
            used.add(index)
            event = score["notes"][index]
            tick, length, lyric = event["tick"], event["length"], event["lyric"]
            events.append(
                {"id": index, "tick": tick, "length": length, "noteIndex": None if lyric == "R" else len(notes)}
            )
            if lyric == "R":
                continue
            start = boundary(tick, ppq)
            end = boundary(tick + length, ppq)
            notes.append(
                {"onset": start / SCALE, "duration": (end - start) / SCALE, "pitch": event["pitch"], "lyrics": lyric}
            )
            if lyric == "-" and (index == first or score["notes"][index - 1]["lyric"] == "R"):
                reason = "延音缺少句内相邻前音"
            elif lyric in ("っ", "ッ", "cl"):
                reason = "核对促音或闭塞的实际读法与时值"
            elif lyric != "-" and not re.fullmatch("[ぁ-ゖァ-ヺ][ゃゅょぁぃぅぇぉゎャュョァィゥェォヮ]?", lyric):
                reason = "核对連続音别名、读音或特殊标记"
            else:
                continue
            pending.append({"phrase": name, "id": index, "lyric": lyric, "reason": reason})
        require(notes, f"{name} 只有休止，不能生成空句")
        phrases[name] = notes
        mapping[name] = events
    return {
        "bpm": marks[0]["bpm"],
        "tempo": tempo,
        "phrases": phrases,
        "pending": pending,
        "source": {"file": score["source"], "sha256": score["sha256"], "ppq": ppq, "events": mapping},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--phrase", action="append", nargs=3, required=True, metavar=("NAME", "FIRST", "LAST"))
    args = parser.parse_args()
    if args.output.suffix.lower() != ".json" or ":" in args.output.name:
        parser.error("输出必须是新的 .json 文件")
    try:
        score = json.loads(args.score.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
        ranges = [(name, int(first), int(last)) for name, first, last in args.phrase]
        result = slice_phrases(score, ranges)
        data = json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2)
        with args.output.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(data + "\n")
    except (OSError, ValueError, ArithmeticError) as error:
        parser.error(str(error))
    if result["pending"]:
        parser.exit(1, "已输出待核对草稿，请先处理 pending 再编排\n")


if __name__ == "__main__":
    main()
