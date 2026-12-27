"""核对同一批导出的保存工程、分组表和音素表。只读，不需要宿主或音频环境。"""

from tools.capture import Capture
from tools.json_records import require
from tools.phrase_captions import captions, group_keys
from tools.project_clock import TIME_EPS, ProjectClock, finite_seconds
from tools.project_diff import QUARTER, Project


def _check_group(ref, group, row, label):
    notes = group["notes"]
    shift, transpose = ref["blickOffset"], ref.get("pitchOffset", 0)
    require(row["name"] == group.get("name", row["name"]) and len(row["notes"]) == len(notes)
            and row.get("pitchOffset", transpose) == transpose, f"{label} 组名、音符数或移调与工程不符")
    muted = ref.get("mute", False)
    require(row.get("muted", muted) == muted, f"{label} 引用静音状态与工程不符")
    view = dict(row, muted=muted)
    # 引用边界是绝对位置。人声的 -1 表示自动结束，终点由末音和组偏移决定。
    end = ref.get("blickAbsoluteEnd")
    if end == -1:
        end = shift + max(n["onset"] + n["duration"] for n in notes)
    for edge, value in (("first", ref.get("blickAbsoluteBegin")), ("last", end)):
        if value is not None:
            require(row.get(edge, value) == value, f"{label} 引用裁剪 {edge} 与工程不符")
            view[edge] = value
    for index, (saved, note) in enumerate(zip(notes, row["notes"]), 1):
        where = f"{label} #{index}"
        require((note["onset"], note["duration"], note["pitch"], note["lyrics"]) ==
                (saved["onset"] + shift, saved["duration"], saved["pitch"] + transpose, saved["lyrics"]),
                f"{where} 采集的音符与工程不符")
        if "detune" in note:
            require(note["detune"] == saved.get("detune", 0), f"{where} 音高微调与工程不符")
        muted = note.get("muted", False) or (note.get("attr") or {}).get("muted", False)
        require(muted == (saved.get("attributes") or {}).get("muted", False), f"{where} 音符静音状态与工程不符")
        # override 是指定读音。phonemes 是本次合成的读音，由 captions 和音素表核对。
        if "override" in note:
            require(isinstance(note["override"], str)
                    and note["override"].split() == saved.get("phonemes", "").split(),
                    f"{where} 指定读音与工程不符")
    return view


def check_capture_score(project: Project, voices, data) -> Capture:
    """以保存工程补齐旧表缺失的时钟及引用边界，返回可复用的只读坐标。"""
    require(data.get("quarter", QUARTER) == QUARTER, "采集的速度图分辨率与工程不符")
    if "tempo" in data:
        ProjectClock.from_doc(data)  # 同时检查宿主给出的 positionSeconds。
        require([(m["position"], m["bpm"]) for m in data["tempo"]] == project.tempo,
                "采集的速度图与导出工程不符")
    for track in data.get("tracks", []):
        name = track["name"]
        require(name in project.tracks, f"工程中没有采集轨道 {name}")
        mixer = project.tracks[name]["mixer"]
        for field, saved in (("muted", "mute"), ("solo", "solo")):
            if field in track:
                require(track[field] == mixer[saved], f"{name} 轨道静音或独奏状态与工程不符")

    expected = {}
    for name in voices:
        track = project.tracks[name]
        require(not track["mainGroup"]["notes"], f"{name} 主组含音符，当前采集只支持非主组")
        for ref, group in project.references(track).values():
            if not group["notes"] or ref.get("isInstrumental"):
                continue
            key = name, ref["groupID"], ref["blickOffset"]
            require(key not in expected, f"无法区分重复的组引用 {key}")
            expected[key] = ref, group
    groups = []
    for row in data["groups"]:
        key = row["track"], row["id"], row["offset"]
        require(key in expected, f"采集的工程或分组与导出工程不符 {key}")
        ref, group = expected.pop(key)
        groups.append(_check_group(ref, group, row, f'{row["track"]} / {row["name"]}'))
    require(groups and not expected, "采集的工程或分组与导出工程不符")
    capture = Capture.from_doc(dict(quarter=QUARTER, tempo=project.data["time"]["tempo"], groups=groups))
    for row in groups:
        if "seconds" in row:
            require(row["count"] == len(row["seconds"]), "采集帧数与工程秒不符")
            capture.clock.frame_times(row)
    return capture


def _check_time(span, timed, word, duration, where):
    if duration is not None and span.sounding:
        require(span.sounding[1] <= duration + TIME_EPS, f"{where} 可见谱面超出实际导出时长")
    parts = timed["phonemes"]
    if not parts:  # 没有独立起音时，空槽没有可以核对的合成时钟。
        return
    # 只要求合成帧和原音有交集。裁剪不移动原音，起止都不必逐帧对齐。
    bounds = span.seconds
    if "start" in timed and "end" in timed:
        a, b = finite_seconds(timed["start"]), finite_seconds(timed["end"])
        require(a <= b, f"{where} 合成帧首尾颠倒")
        if bounds:
            require(a <= bounds[1] + TIME_EPS and b >= bounds[0] - TIME_EPS,
                    f"{where} 合成帧与对应谱面时段不相交")
        else:
            bounds = a, b
        # 只使用原生读取器的硬限制，不为提前辅音规定唱法上的最大时值。
        # sv_voice.c add_note_phonemes 的 offset 在 (-60, 60) 内，两端点按微秒取整。
        require(abs(parts[0]["start"] - a) <= 60 + TIME_EPS, f"{where} 首音素偏移超过合成表范围")
    # 只看本字整段是否错位。首辅音能完整落在拍前或零点前，元音能延续到后面的音。
    # 以未裁剪的原音素核对原音，不能把截断点当成新字头。
    starts = [p["start"] for p in parts if p["end"] > p["start"]]
    if starts and bounds:
        require(min(starts) <= bounds[1] + TIME_EPS, f"{where} 音素全部晚于对应的谱面时段")
    if duration is not None and word:
        require(all(a < duration for _, a, b in word.phones if a < b), f"{where} 音素起点超出实际导出时长")


def check_capture_phones(data, timing, *, capture=None, duration=None):
    """逐字核对分组和实测音素。duration 是从工程零点导出的实际帧数除以采样率。"""
    if duration is not None:
        require(finite_seconds(duration) > 0, "实际导出时长必须为正数")
    rows = data["groups"]
    keys = group_keys(rows)
    require(isinstance(timing, dict) and set(keys) == timing.keys() and all(
        isinstance(timing[k], list) and len(timing[k]) == len(g["notes"])
        for k, g in zip(keys, rows)), "导出音素表与分组覆盖不符")
    capture = capture or Capture.from_doc(data)
    for gi, (group, spans) in enumerate(zip(rows, capture.groups, strict=True)):
        source = group["track"], group.get("id", gi + 1), group.get("offset", 0)
        require(not spans or spans[0].key[:3] == source, "核对过的轨道或引用与当前分组不符")
    result = captions(data, timing, capture=capture)
    for gi, group in enumerate(rows):
        label = f'{group["track"]} / {group["name"]}'
        by_onset = result[group["track"]]
        previous = None
        for span in capture.visible(gi):
            index = span.key.index - 1
            note = group["notes"][index]
            word = by_onset.get(span.onset)
            where = f"{label} #{span.key.index}"
            if word and word.source != span:
                word = None  # 同起点另一引用的音素不属于本槽。
            if (span.visible == (span.onset, span.end)
                    and note["lyrics"].strip() not in ("", "-", "+", "br", "sil", "pau", "cl", "っ", "ッ")):
                require(word and any(s.strip() and a < b for s, a, b in word.phones), f"{where} 缺少实际合成音素")
            _check_time(span, timing[keys[gi]][index], word, duration, where)
            if word:
                # 跨组、跨轨可以交叠。仅拦截同一组内前后两字的整段音素完全逆序。
                if previous and previous.source.end <= span.onset:
                    require(word.end >= previous.start - TIME_EPS, f"{where} 音素与前字顺序颠倒")
                previous = word
    return result
