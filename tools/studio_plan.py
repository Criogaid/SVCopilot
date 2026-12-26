"""读取并校验工作室与制作索引的绑定、声部编配和混音计划，不决定批准或交付。"""

from pathlib import Path

from tools.json_records import fields, require, text as label
from tools.production_files import RoundFiles, local
from tools.project_clock import finite_seconds

ROLES = {"lead", "double", "harmony", "octave", "whisper", "call", "adlib", "fx"}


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
