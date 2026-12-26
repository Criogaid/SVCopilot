"""工作室视图。只有显式 init 才在仓库 output 下新建歌曲目录。"""
import argparse
import json
from pathlib import Path

from tools.phrase_review import fields, finite_seconds
from tools.production import RoundFiles, draft, history_view, label, local, require, review_round

ROLES = {"lead", "double", "harmony", "octave", "whisper", "call", "adlib", "fx"}
FOLDERS = ("01_Source", "02_PreProduction", "03_Recording", "04_VocalEditing",
           "05_VocalLock", "06_Mixing", "07_Mastering", "08_Delivery")


def texts(row, *keys):
    for key in keys:
        label(row[key])


def roster(rows):
    require(isinstance(rows, list) and rows, "请列出有内容的轨道")
    tracks = {}
    for row in rows:
        track = label(row["track"])
        require(track not in tracks and track != "mix", f"重复或保留轨名 {track}")
        tracks[track] = row
    return tracks


def arrangement(main, doc):
    ordered = [p["id"] for p in main["scope"]]
    singers, backing = roster(doc["parts"]), roster(doc["backing"])
    require(singers.keys().isdisjoint(backing), "人声与伴奏不能重名")
    for row in backing.values():
        fields(row, ("track", "source", "offset"))
        label(row["source"])
        finite_seconds(row["offset"])
    leads, identities, matrix = [], set(), {}
    for track, row in singers.items():
        fields(row, ("track", "role", "phrases", "performance", "task", "sync"), ("line",))
        texts(row, "task", "sync", "performance")
        role = label(row["role"])
        require(role in ROLES, f"{track} 声部职责不明")
        if role == "harmony":
            require("line" in row, f"{track} 需要和弦依据与声部走向 line")
        if "line" in row:
            label(row["line"])
        require(row["performance"] not in identities, f"{track} 需要独立演唱标识，不能复制另一条人声")
        identities.add(row["performance"])
        ids = row["phrases"]
        require(isinstance(ids, list) and ids and ids == [pid for pid in ordered if pid in ids],
                f"{track} 乐句越界、重复或乱序")
        if role == "lead":
            leads.extend(ids)
        matrix[track] = {}
        for section in main["sections"]:
            active = [pid for pid in section["phrases"] if pid in ids]
            matrix[track][section["id"]] = ("全" if active == section["phrases"]
                                              else "、".join(active) or "—")
    missing = [pid for pid in ordered if leads.count(pid) != 1]
    require(not missing, f"以下乐句需恰有一条主线（重唱另列 Double）：{missing}")
    return matrix


def load_plan(path: Path, *, records=None):
    root = path.resolve().parent
    records = records or RoundFiles()
    doc = records.read(path)
    index = local(root, doc["production"])
    require(index.parent == root, "工作室与制作索引应在同一歌曲目录")
    vocal = records.read(index)
    if isinstance(vocal, dict) and vocal.keys() == {"title"}:
        fields(doc, ("production",))
        return doc, index, None, {}
    if "studio" in vocal:
        require(local(root, vocal["studio"]) == path.resolve(), "制作索引绑定的是另一份工作室记录")
    fields(doc, ("production", "session", "cards", "parts", "backing"), ("mix_plan", "rough", "post"))
    require("main" in vocal, "先完成演唱方向和主记录")
    main = records.read(local(root, vocal["main"]))
    keys = ("scope", "materials", "style", "clock", "harmony", "register", "reference")
    texts(fields(doc["session"], keys), *keys)
    ids = {row["id"] for row in main["scope"]}
    pilots = {s["pilot"] for s in main["sections"] if s["pilot"] is not None}
    cards = doc["cards"]
    require(isinstance(cards, dict) and pilots <= cards.keys() <= ids, "录音卡应覆盖各段代表句且不越界")
    for card in cards.values():
        keys = ("subtext", "body", "cue", "reject", "question")
        texts(fields(card, keys, ("alternatives",)), *keys)
        options = card.get("alternatives", {})
        require(isinstance(options, dict), "备选唱法应按 Take 名列出")
        for name, intent in options.items():
            label(name)
            label(intent)
    matrix = arrangement(main, doc)
    if "mix_plan" in doc:
        mix = fields(doc["mix_plan"], ("buses", "balance", "dynamics", "space", "moves"))
        texts(mix, "balance", "dynamics", "space")
        tracks = roster(doc["parts"] + doc["backing"])
        require(isinstance(mix["buses"], dict) and mix["buses"].keys() == tracks.keys(), "每条实轨需要且仅有一个主去向")
        for bus in mix["buses"].values():
            label(bus)
        require(isinstance(mix["moves"], list), "自动化计划需要列表，可留空")
        for move in mix["moves"]:
            fields(move, ("phrase", "target", "aim"))
            label(move["aim"])
            require(move["phrase"] in ids and (move["target"] in tracks or move["target"] in mix["buses"].values()),
                    "自动化的乐句、目标轨或总线不存在")
    return doc, index, main, matrix


def studio(path, *, records=None):
    records = records or RoundFiles()
    doc, index, main, matrix = load_plan(path, records=records)
    vocal = review_round(index, records)
    if main is None:
        state = {"vocal": vocal, "stage": vocal["stage"], "next": vocal["next"]}
        return history_view(state) if records.history else state
    require(vocal["stage"] not in ("EDITED", "VOCAL_LOCK") or "arrangement_key" in vocal,
            "人声验收未绑定工作室编配，请保留旧锁并另轮核验")
    state = {"vocal": vocal, "stage": vocal["stage"], "next": vocal["next"],
             "session": doc["session"], "cards": doc["cards"], "sections": main["sections"],
             "matrix": matrix, "parts": doc["parts"], "backing": doc["backing"], "mix_plan": doc.get("mix_plan")}
    if "rough" in doc or "post" in doc:
        from tools.studio_post import handoff
        handoff(path.resolve().parent, doc, main, state, records)
    return history_view(state) if records.history else state


def sheet(state):
    """Produce a snapshot for people, never a second, editable source of stage truth."""
    vocal = state["vocal"]
    if state["stage"] == "DRAFT":
        return (f"# {vocal['title']} · 制作草案\n\n制作：DRAFT ｜ 下一步：{vocal['next']}\n\n"
                "先确认素材、歌手、演唱对象、真正的高潮与保护项。未录音、未听审。\n\n"
                "后续沿用 production.json 和 studio.json；本文件为建档快照，操作见 docs/studio.md。")
    brief = vocal["direction"]
    lines = [f"# {vocal['title']} · 制作单", "",
             f"制作：{state['stage']} ｜ 人声：{vocal['stage']} ｜ 整合链：{vocal['current_version']}",
             "", f"下一步：{state['next']}", "", "## 前期与演唱方向", ""]
    if "current_project" in vocal:
        lines.append(f"- 当前工程：{vocal['current_project']}")
    for key, title in zip(("scope", "materials", "style", "clock", "harmony", "register", "reference"),
                          ("本轮范围", "素材", "制作方向", "时钟", "和声", "音区", "参考")):
        lines.append(f"- {title}：{state['session'][key]}")
    lines.extend([f"- {brief['singer']}：{brief['address']}。{brief['arc']}；重心 {brief['peak']}。",
                  f"- 留力：{brief['reserve']}。保护：{brief['protect']}", "", "## 声部进入表", ""])
    section_names = [s["id"] for s in state["sections"]]

    def table(cells):
        lines.append("| " + " | ".join(v.replace("|", "&#124;").replace("\n", " ") for v in cells) + " |")

    table(["轨道", "角色", *section_names, "任务与配合"])
    table(["---"] * (len(section_names) + 3))
    for part in state["parts"]:
        name = part["track"]
        instructions = "；".join(part[k] for k in ("task", "sync", "line") if k in part)
        table([name, part["role"], *state["matrix"][name].values(), instructions])
    lines.extend(["", "## 给歌手的指示"])
    for section in state["sections"]:
        lines.extend(["", f"### {section['id']} · {section['role']} ｜ {section['intent']}", "",
                      f"{section['entry']} → {section['exit']}。{section['contrast']}。", ""])
        for pid in section["phrases"]:
            if pid in state["cards"]:
                card = state["cards"][pid]
                lines.extend([f"- {pid}｜{card['subtext']}；{card['body']}。{card['cue']}",
                              f"- 撤回条件：{card['reject']}。听辨：{card['question']}"])
                for name, intent in card.get("alternatives", {}).items():
                    lines.append(f"  - 备选 {name}：{intent}")
    lines.extend(["", "## 试唱与选段", ""])
    for name, take in vocal.get("sources", {}).items():
        lines.append(f"- {name} / {take['version']}：{take.get('intent', '原版')}；"
                     + ("仅历史回放" if vocal.get("history") else "有选段依据" if take["key"] else "待复核或仍为原版"))
    for pick in vocal.get("selected", []):
        lines.append(f"- {', '.join(pick['phrases'])} ← {pick['take']}：{pick['why']}")
    scope = [pid for section in state["sections"] for pid in section["phrases"]]
    lines.append("- 待选：" + ("、".join(vocal.get("unselected", scope)) or "无"))
    if "unheard" in vocal:
        lines.append(f"- 未实听乐句：{vocal['unheard']}；未实听接缝 {len(vocal['joins'])} 处；"
                     f"仅测量的动作 {sum(map(len, vocal['measured_trials'].values()))} 个")
    else:
        lines.append("- 整合版未完成复核，不代表已听。")
    lines.extend(["", "## 混音交接", ""])
    for row in state["backing"]:
        lines.append(f"- {row['track']}：{row['source']}，原媒体放在 {row['offset']} 秒；已对齐分轨不要再偏移。")
    if mix := state["mix_plan"]:
        lines.append("- 主路由：" + "；".join(f"{t} → {b}" for t, b in mix["buses"].items()))
        lines.extend(f"- {mix[k]}" for k in ("balance", "dynamics", "space"))
        lines.extend(f"- {m['phrase']} / {m['target']}：{m['aim']}" for m in mix["moves"])
    lines.extend(state.get("notes", []))
    return "\n".join(lines)


def init_song(parent, name, title):
    """Never reuse or rearrange an existing song, including a partially created one."""
    plan = draft(title)
    require(Path(label(name)).name == name and name not in (".", "..") and name == name.rstrip(" .")
            and not set(name).intersection('/\\:*?"<>|'), "只允许一个新目录名")
    require(parent.resolve() == parent.parent.resolve() / parent.name, "歌曲根目录不能是重定向的链接或联接点")
    root = parent / name
    root.mkdir(parents=True, exist_ok=False)
    for folder in FOLDERS:
        (root / folder).mkdir()
    for filename, data in (("production.json", {"title": title}), ("studio.json", {"production": "production.json"})):
        with (root / filename).open("x", encoding="utf-8") as stream:
            json.dump(data, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
    with (root / "PRODUCTION.md").open("x", encoding="utf-8") as stream:
        stream.write(sheet({"stage": "DRAFT", "vocal": plan}) + "\n")
    return root


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["init"])
    parser.add_argument("name", help="output 下尚不存在的直接子目录名")
    parser.add_argument("--title", help="显示名，省略则用目录名")
    args = parser.parse_args()
    try:
        print(init_song(Path(__file__).resolve().parents[1] / "output", args.name, args.title or args.name))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
