"""核对日语读音和落音位置。输入假名或工程采集快照，不推断汉字读音。"""

import argparse
import difflib
import json
import sys
import unicodedata
from pathlib import Path
from typing import NotRequired, TypedDict

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from tools.phrase_review import read

SMALL = frozenset("ゃゅょぁぃぅぇぉゎ")
PARTICLES = {("は", "w a"): "わ", ("へ", "e"): "え", ("を", "o"): "お"}
PUNCTUATION = frozenset("、。！？!?,.「」『』・…／/")


def moras(text: str) -> list[str]:
    """Group a base and small kana, keeping っ, ん and ー as separate morae."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("请提供非空假名读音")
    result = []
    attach = False
    for ch in unicodedata.normalize("NFKC", text):
        if ch.isspace() or ch in PUNCTUATION:
            attach = False
            continue
        if "ァ" <= ch <= "ヴ":
            ch = chr(ord(ch) - 0x60)
        if ch in SMALL:
            if not attach:
                raise ValueError(f"小假名 {ch} 需要对应的前置音")
            result[-1] += ch
            attach = False
        elif "ぁ" <= ch <= "ゔ" or ch == "ー":
            result.append(ch)
            attach = ch not in "っんー"
        else:
            raise ValueError(f"请为 {ch} 提供本句的假名读音")
    if not result:
        raise ValueError("读音中没有假名")
    return result


class Occurrence(TypedDict):
    track: str
    id: str
    offset: int


class LyricNote(TypedDict):
    onset: int
    lyrics: str
    phonemes: NotRequired[str]
    override: NotRequired[str]


class Phrase(Occurrence):
    name: str
    notes: list[LyricNote]


class Target(Occurrence):
    reading: str
    readings: NotRequired[dict[str, str]]
    underlay: NotRequired[list[int]]


def occurrence(group: Occurrence) -> tuple[str, str, int]:
    key = (group["track"], group["id"], group["offset"])
    if not all(isinstance(x, str) and x for x in key[:2]) or type(key[2]) is not int:
        raise ValueError("每个引用需要轨名、组 UUID 和整数 offset")
    return key


def inspect_group(group: Phrase, target: Target | None) -> dict[str, object]:
    edits = target.get("readings", {}) if target else {}
    notes = group["notes"]
    if not notes or not isinstance(edits, dict) or edits.keys() - {str(i) for i in range(1, len(notes) + 1)}:
        raise ValueError("readings 只能按组内已有的音符序号指定读音，从 1 开始")
    events, actual, owners = [], [], []
    unresolved = []
    can_extend = False
    for i, note in enumerate(notes, 1):
        raw = note["lyrics"]
        phones = note.get("phonemes", "")
        label: dict[str, object] = {"index": i, "onset": note["onset"], "lyric": raw, "phones": phones}
        tokens = []
        if str(i) in edits:
            tokens = moras(edits[str(i)])
            label["source"] = "provided"
        elif raw in ("-", "br"):
            label["source"] = "extension" if raw == "-" else "breath"
            if raw == "-" and not can_extend:
                unresolved.append(i)
        elif (raw, phones) in PARTICLES:
            tokens = [PARTICLES[raw, phones]]
            label["source"] = "particle"
        else:
            try:
                tokens = moras(raw)
            except ValueError:
                unresolved.append(i)
            else:
                # A manual override can sound different even when the written kana match.
                if note.get("override") or raw in ("は", "へ", "を") and not phones:
                    unresolved.append(i)
            label["source"] = "review" if i in unresolved else "kana"
        if raw != "-":
            can_extend = bool(tokens) and raw != "br" and i not in unresolved
        label["moras"] = tokens
        events.append(label)
        actual.extend(tokens)
        owners.extend([i] * len(tokens))
    result: dict[str, object] = {
        "track": group["track"],
        "id": group["id"],
        "offset": group["offset"],
        "name": group["name"],
    }
    result.update(events=events, reading="".join(actual), count=len(actual), unresolved=unresolved)
    if target:
        expected = moras(target["reading"])
        differences = []
        for op, a, b, c, d in difflib.SequenceMatcher(None, actual, expected, autojunk=False).get_opcodes():
            if op != "equal":
                differences.append(
                    {
                        "observed": actual[a:b],
                        "expected": expected[c:d],
                        "notes": sorted(set(owners[a:b])),
                        "after": owners[a - 1] if a else None,
                    }
                )
        result["differences"] = differences
        result["status"] = "review" if unresolved else "mismatch" if differences else "match"
        if "underlay" in target:
            assignment = target["underlay"]
            if (
                not isinstance(assignment, list)
                or len(assignment) != len(expected)
                or any(type(i) is not int or i < 1 or i > len(notes) for i in assignment)
                or assignment != sorted(assignment)
            ):
                raise ValueError("underlay 需要按每一拍假名给出从 1 开始、不倒退的音符序号")
            result["actualUnderlay"] = owners
            if not differences and not unresolved and owners != assignment:
                result["status"] = "shifted"
    return result


def audit(groups: list[Phrase], targets: list[Target] | None) -> list[dict[str, object]]:
    if not groups or targets == []:
        raise ValueError("采集和对照至少需要一个乐句")
    by_key = {occurrence(g): g for g in groups}
    if len(by_key) != len(groups):
        raise ValueError("相同轨道的组与偏移不唯一，请按引用范围另行核对")
    if targets is None:
        return [inspect_group(g, None) for g in groups]
    if len({occurrence(t) for t in targets}) != len(targets):
        raise ValueError("对照中含重复的引用")
    return [inspect_group(by_key[occurrence(t)], t) for t in targets]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("groups", nargs="?", type=Path)
    parser.add_argument("--text", help="数假名拍数，保留促音、拨音和长音")
    parser.add_argument("--expect", type=Path, help="按轨名、UUID 和偏移指定对照读音")
    parser.add_argument("--out", type=Path, help="新建 JSON 报告，省略时打印")
    args = parser.parse_args()
    if (args.text is None) == (args.groups is None) or (args.text is not None and args.expect):
        parser.error("请选择 --text 假名 或 分组文件 [--expect 对照文件]")
    try:
        status = 0
        if args.text is not None:
            tokens = moras(args.text)
            result = {"moras": tokens, "count": len(tokens)}
        else:
            targets = read(args.expect) if args.expect else None
            if args.expect and not isinstance(targets, list):
                raise ValueError("对照文件需要乐句数组")
            rows = audit(read(args.groups)["groups"], targets)
            status = int(bool(args.expect and any(row["status"] != "match" for row in rows)))
            result = {"groups": rows}
        encoded = json.dumps(result, ensure_ascii=False, allow_nan=False)
        if args.out:
            with args.out.open("x", encoding="utf-8") as stream:
                stream.write(encoded + "\n")
        else:
            print(encoded)
        return status
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"假名核对失败，请检查输入。{exc}\n")


if __name__ == "__main__":
    sys.exit(main())
