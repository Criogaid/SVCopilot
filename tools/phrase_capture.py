"""在当前专用宿主内，为 read_groups 选中的各组采集实测音素时间。"""

import argparse
import json
from pathlib import Path

from tools.host_session import call_tool
from tools.phrase_review import captions, group_keys, read

BATCH_SIZE = 256  # sv_phoneme_timing.groups 的 MCP 上限。

# 在同一次只读调用里建立索引。主组、空组和音频组占用下标，但不在 read_groups 的采集结果中。
INDEX = """
local rows = {}
for _, name in ipairs(SVMCP.args.tracks) do
    local track, ti = SVMCP.track(name)
    for gi, ref in ipairs(SVMCP.refs(track)) do
        if not ref:isMain() and not ref:isInstrumental() then
            local g = ref:getTarget()
            if g:getNumNotes() > 0 then
                local lyrics = {}
                for i = 1, g:getNumNotes() do lyrics[i] = g:getNote(i):getLyrics() end
                rows[#rows+1] = {track=name, name=g:getName(), id=g:getUUID(),
                    offset=ref:getTimeOffset(), lyrics=lyrics, trackIndex=ti, groupIndex=gi}
            end
        end
    end
end
return {path=SV:getProject():getFileName(), groups=rows}
"""


def capture(source: Path, destination: Path):
    data = read(source)
    groups = data["groups"]
    if not groups:
        raise ValueError("采集范围需要至少一个有音符的组")
    keys = group_keys(groups)
    tracks = list(dict.fromkeys(g["track"] for g in groups))
    query = {"source": INDEX, "args": {"tracks": tracks}}
    pid = call_tool("sv_host_info")["pid"]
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
    for start in range(0, len(targets), BATCH_SIZE):
        batch = targets[start:start + BATCH_SIZE]
        results = call_tool("sv_phoneme_timing", {"groups": batch})["groups"]
        if len(results) != len(batch):
            raise RuntimeError("批量音素结果数量与请求不一致，未写出音素表")
        for i, (target, result) in enumerate(zip(batch, results, strict=True), start):
            group = groups[i]
            if any(result[k] != v for k, v in target.items()):
                raise RuntimeError(f"音素结果的轨道或组索引不匹配：{group['name']}")
            if not result["computed"] or result["pending"] or len(result["notes"]) != len(group["notes"]):
                raise RuntimeError(f"音素尚未全部合成，请等合成结束后重新采集：{group['name']}")
            phones[keys[i]] = result["notes"]
    if call_tool("sv_eval", query) != live or call_tool("sv_host_info")["pid"] != pid:
        raise RuntimeError("采集过程中宿主或工程索引发生变化，未写出音素表")
    captions(data, phones)
    with destination.open("x", encoding="utf-8") as stream:
        json.dump(phones, stream, ensure_ascii=False, allow_nan=False)
    return {"pid": pid, "groups": len(phones), "notes": sum(map(len, phones.values()))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("groups", type=Path, help="同一工程刚采集的 read_groups JSON 文件")
    parser.add_argument("phones", type=Path, help="要新建的音素表 JSON 文件")
    args = parser.parse_args()
    try:
        print(json.dumps(capture(args.groups, args.phones)))
    except (KeyError, TypeError, ValueError, OSError, RuntimeError) as exc:
        parser.exit(1, f"音素采集失败：{exc}\n")
