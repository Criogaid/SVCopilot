"""在当前专用宿主内，为 sv-project-build 采集的各组获取实测音素时间。"""

import argparse
import json
from collections.abc import Iterator, Sequence
from pathlib import Path

from tools.host_session import call_tool, use_instance
from tools.phrase_review import captions, group_keys, read

# sv_phoneme_timing 限制整批的引用数和音符总数。
BATCH_SIZE = 256
BATCH_NOTES = 1 << 20

# 在同一次只读调用里建立索引。主组、空组和音频组占用下标，但不在采集结果中。
INDEX = """
local project = SV:getProject()
if project:getFileName() ~= SVMCP.args.path then return {path=project:getFileName(), groups={}} end
local rows, axis = {}, project:getTimeAxis()
for _, name in ipairs(SVMCP.args.tracks) do
    local track, ti = SVMCP.track(name)
    for gi, ref in ipairs(SVMCP.refs(track)) do
        if not ref:isMain() and not ref:isInstrumental() then
            local g = ref:getTarget()
            if g:getNumNotes() > 0 then
                local lyrics, bounds = {}, {}
                for i = 1, g:getNumNotes() do
                    local note = g:getNote(i)
                    lyrics[i] = note:getLyrics()
                    if SVMCP.args.scoreTimes then
                        bounds[i] = {axis:getSecondsFromBlick(note:getOnset()+ref:getTimeOffset()),
                                     axis:getSecondsFromBlick(note:getEnd()+ref:getTimeOffset())}
                    end
                end
                rows[#rows+1] = {track=name, name=g:getName(), id=g:getUUID(),
                    offset=ref:getTimeOffset(), lyrics=lyrics, bounds=bounds, trackIndex=ti, groupIndex=gi}
            end
        end
    end
end
return {path=project:getFileName(), groups=rows}
"""


def timing_batches(note_counts: Sequence[int]) -> Iterator[tuple[int, int]]:
    start = total = 0
    for i, count in enumerate(note_counts):
        if count > BATCH_NOTES:
            raise ValueError(f"第 {i + 1} 个组的音符数超出单批上限 {BATCH_NOTES}，请拆分该组")
        if i - start == BATCH_SIZE or total + count > BATCH_NOTES:
            yield start, i
            start, total = i, 0
        total += count
    if start < len(note_counts):
        yield start, len(note_counts)


def capture(source: Path, destination: Path):
    data = read(source)
    groups = data["groups"]
    if not groups:
        raise ValueError("采集范围需要至少一个有音符的组")
    keys = group_keys(groups)
    tracks = list(dict.fromkeys(g["track"] for g in groups))
    score_times = any("startSeconds" in n or "endSeconds" in n for g in groups for n in g["notes"])
    query = {"source": INDEX, "args": {"tracks": tracks, "scoreTimes": score_times, "path": data["path"]}}
    info = call_tool("sv_host_info")
    pid = info["pid"]
    if not info["project"] or info["project"]["fileName"] != data["path"]:
        raise ValueError("当前工程路径与采集文件不一致，请核对宿主和工程")
    call_tool("sv_render", {"action": "waitSynthesis"})
    live = call_tool("sv_eval", query)
    if live["path"] != data["path"] or len(live["groups"]) != len(groups):
        raise ValueError("当前工程路径或组数与采集文件不一致，请重新读取")
    targets = []
    for row, group in zip(live["groups"], groups, strict=True):
        name = group["name"]
        if (any(row[k] != group[k] for k in ("track", "name", "id", "offset"))
                or row["lyrics"] != [n["lyrics"] for n in group["notes"]]):
            raise ValueError(f"组或歌词已变动，请重新读取：{name}")
        targets.append({k: row[k] for k in ("trackIndex", "groupIndex")})

    phones = {}
    for start, end in timing_batches([len(g["notes"]) for g in groups]):
        batch = targets[start:end]
        results = call_tool("sv_phoneme_timing", {"groups": batch})["groups"]
        if len(results) != len(batch):
            raise RuntimeError("批量音素结果数量与请求不一致，未写出音素表")
        for i, (target, result) in enumerate(zip(batch, results, strict=True), start):
            group = groups[i]
            if any(result[k] != v for k, v in target.items()):
                raise RuntimeError(f"音素结果的轨道或组索引不匹配：{group['name']}")
            if not result["computed"] or result["pending"] or len(result["notes"]) != len(group["notes"]):
                raise RuntimeError(f"音素尚未全部合成，请等合成结束后重新采集：{group['name']}")
            if score_times:
                # 合成时钟有自己的帧网格，另存当前速度图换算的谱面时间供配对。
                for note, (left, right) in zip(result["notes"], live["groups"][i]["bounds"], strict=True):
                    note["scoreStart"], note["scoreEnd"] = left, right
            phones[keys[i]] = result["notes"]
    if call_tool("sv_eval", query) != live or call_tool("sv_host_info")["pid"] != pid:
        raise RuntimeError("采集过程中宿主或工程索引发生变化，未写出音素表")
    captions(data, phones)
    with destination.open("x", encoding="utf-8") as stream:
        json.dump(phones, stream, ensure_ascii=False, allow_nan=False)
    return {"pid": pid, "groups": len(phones), "notes": sum(map(len, phones.values()))}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("groups", type=Path, help="同一工程刚采集的 groups.json 文件")
    parser.add_argument("phones", type=Path, help="要新建的音素表 JSON 文件")
    parser.add_argument("--pid", type=int, help="目标宿主 PID，只有一个已登记实例时可以省略")
    args = parser.parse_args()
    try:
        use_instance(args.pid)
        print(json.dumps(capture(args.groups, args.phones)))
    except (KeyError, TypeError, ValueError, OSError, RuntimeError) as exc:
        parser.exit(1, f"音素采集失败：{exc}\n")


if __name__ == "__main__":
    main()
