"""Generate independent audition or arrangement groups in absolute quarter beats."""

import argparse
import json
import math
import sys
from decimal import Decimal
from pathlib import Path


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, required, optional=""):
    keys = set(required.split())
    require(
        isinstance(obj, dict) and keys <= obj.keys() <= keys.union(optional.split()),
        f"需要字段 {required}，可选字段 {optional or '无'}",
    )


def items(value, label):
    require(isinstance(value, list) and value, f"{label} 需要非空数组")
    return value


def name(value):
    require(isinstance(value, str) and value.strip() and "\0" not in value, "名称或歌词需要非空文本且不能包含 NUL")
    return value


def integer(value, label, low, high):
    require(type(value) is int and low <= value <= high, f"{label} 需要 {low} 到 {high} 的整数")
    return value


def beat(value):
    require(type(value) in (int, Decimal) and math.isfinite(value) and value >= 0, "拍位需要非负有限数")
    return value


def blicks(position):
    # Match SVMCP.beats in server/lua/eval_wrapper.lua at the build boundary.
    return math.floor(float(position) * 705600000 + 0.5)


def check_bpm(value):
    require(type(value) in (int, Decimal) and 20 <= value <= 400, "bpm 必须在 20–400 之间")


def end(note):
    start = beat(note["onset"])
    stop = beat(start + beat(note["duration"]))
    require(stop > start, "duration 必须大于零且结束拍可表示")
    return stop


def check_notes(notes, label):
    previous = 0
    for note in items(notes, label):
        fields(note, "onset duration pitch lyrics", "language phonemes")
        for key in ("language", "phonemes"):
            if key in note:
                name(note[key])
        integer(note["pitch"], "pitch", 0, 127)
        name(note["lyrics"])
        end(note)
        start = float(note["onset"])
        first = blicks(start)
        last = blicks(start + float(note["duration"]))
        require(first >= previous, f"{label} 在 {start} 拍重叠或乱序")
        require(last > first, f"{label} 在 {start} 拍的音符不足一个 blick")
        previous = last


def pitch_classes(values, count=None):
    pcs = [integer(v, "音级", 0, 11) for v in items(values, "音级")]
    require(len(set(pcs)) == len(pcs), "音级重复")
    if count:
        require(len(pcs) == count, f"调式需要 {count} 个音级")
    return sorted(pcs)


def third(notes, part):
    scale = pitch_classes(part["scale"], 7)
    degrees = [p for p in range(128) if p % 12 in scale]
    chords = items(part["chords"], "chords")
    previous = 0
    for chord in chords:
        fields(chord, "onset duration pcs")
        require(beat(chord["onset"]) >= previous, "和弦重叠或乱序")
        previous = end(chord)
        pitch_classes(chord["pcs"])

    for note in notes:
        pitch = note["pitch"]
        require(pitch in degrees, f"{pitch} 不在调内，请另写声部")
        index = degrees.index(pitch) + (-2 if part["role"] == "lower" else 2)
        require(0 <= index < len(degrees), "三度超出 MIDI 范围")
        note["pitch"] = degrees[index]
        cursor = note["onset"]
        for chord in chords:
            left = max(cursor, chord["onset"])
            right = min(end(note), end(chord))
            if left >= right:
                continue
            require(left == cursor, f"{part['name']} 在 {cursor} 拍缺少和弦")
            if note["pitch"] % 12 not in chord["pcs"]:
                print(f"{part['name']} [{left}, {right}) MIDI {note['pitch']} 非和弦音，需听审", file=sys.stderr)
            cursor = right
        require(cursor == end(note), f"{part['name']} 在 {cursor} 拍缺少和弦")


def arrange(doc):
    fields(doc, "bpm phrases tracks", "tempo")
    check_bpm(doc["bpm"])
    plan = {"bpm": doc["bpm"]}
    if "tempo" in doc:
        require(isinstance(doc["tempo"], list), "tempo 需要数组")
        previous = 0
        for mark in doc["tempo"]:
            fields(mark, "beat bpm")
            check_bpm(mark["bpm"])
            position = blicks(beat(mark["beat"]))
            require(position > previous, "tempo 的 beat 换算为 blick 后必须大于零且严格递增")
            previous = position
        plan["tempo"] = doc["tempo"]
    phrases = doc["phrases"]
    require(isinstance(phrases, dict) and phrases, "phrases 需要非空对象")
    for key, notes in phrases.items():
        check_notes(notes, name(key))

    owners = set()
    tracks = []
    for spec in items(doc["tracks"], "tracks"):
        fields(spec, "name singer language parts")
        track = {key: name(spec[key]) for key in ("name", "singer", "language")}
        require(all(t["name"] != track["name"] for t in tracks), "轨名重复")
        groups = []
        for part in items(spec["parts"], "parts"):
            fields(part, "name phrase role", "octaves at scale chords")
            label = name(part["name"])
            require(all(g["name"] != label for g in groups), f"同轨组名重复 {label}")
            key = name(part["phrase"])
            require(key in phrases, f"未知乐句 {key}")
            notes = [n.copy() for n in phrases[key]]
            role = part["role"]
            if role in ("lower", "upper"):
                fields(part, "name phrase role scale chords")
                third(notes, part)
            else:
                require(role in ("line", "double", "response"), "role 需要 line/double/response/lower/upper")
                fields(part, "name phrase role" + (" at" if role == "response" else ""), "octaves")
                if role == "line":
                    require(key not in owners, f"重复分唱 {key}")
                    owners.add(key)
                origin = notes[0]["onset"]
                start = beat(part.get("at", origin))
                shift = 12 * integer(part.get("octaves", 0), "octaves", -10, 10)
                for n in notes:
                    if role == "response":
                        n["onset"] = start + (n["onset"] - origin)
                    n["pitch"] += shift
            groups.append({"name": label, "notes": notes})
        groups.sort(key=lambda g: g["notes"][0]["onset"])
        all_notes = [n for g in groups for n in g["notes"]]
        check_notes(all_notes, track["name"])
        tracks.append(dict(track, groups=groups))
    missing = phrases.keys() - owners
    require(not missing, f"未分唱 {sorted(missing)}")
    return dict(plan, tracks=tracks)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"重复 JSON 键 {key}")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("score", type=Path)
    parser.add_argument("plan", type=Path)
    args = parser.parse_args()
    try:
        doc = json.loads(args.score.read_text(encoding="utf-8-sig"), object_pairs_hook=unique, parse_float=Decimal)
        data = json.dumps(arrange(doc), ensure_ascii=False, allow_nan=False, default=float, indent=2).encode("utf-8")
        with args.plan.open("xb") as out:
            out.write(data)
    except (ValueError, OSError, OverflowError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
