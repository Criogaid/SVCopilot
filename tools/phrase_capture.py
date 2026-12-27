"""在当前专用宿主内，为 read_groups 选中的各组采集实测音素时间。"""

import argparse
import json
import os
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path
from tempfile import NamedTemporaryFile

from tools.host_session import call_tool, use_instance
from tools.json_records import read
from tools.phrase_captions import captions, group_keys
from tools.production_files import check_states, digest, file_states

# sv_phoneme_timing 限制整批的引用数和音符总数。
BATCH_SIZE = 256
BATCH_NOTES = 1 << 20

# 在同一次只读调用里建立索引。主组、空组和音频组占用下标，但不在 read_groups 的采集结果中。
INDEX = """
local rows, axis = {}, SV:getProject():getTimeAxis()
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
return {path=SV:getProject():getFileName(), groups=rows, undo=SVMCP.undoState}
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


def _direct_call(tool: str, /, **args):
    return call_tool(tool, args) if args else call_tool(tool)


def capture(source: Path, destination: Path, *, call: Callable[..., dict] = _direct_call,
            expected_undo: dict | None = None):
    """expected_undo 只取同轮分组采集的回执。独立补采不使用历史文件中的撤销状态。"""
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(f"拒绝覆盖已有文件：{destination}")
    source_state = file_states([source])
    source_digest = digest(source)
    data = read(source)
    groups = data["groups"]
    if not groups:
        raise ValueError("采集范围需要至少一个有音符的组")
    keys = group_keys(groups)
    tracks = list(dict.fromkeys(g["track"] for g in groups))
    score_times = any("startSeconds" in n or "endSeconds" in n for g in groups for n in g["notes"])
    query = {"source": INDEX, "args": {"tracks": tracks, "scoreTimes": score_times}}
    pid = call("sv_host_info")["pid"]
    call("sv_render", action="waitSynthesis")
    live = call("sv_eval", **query)
    if expected_undo is not None and live.get("undo") != expected_undo:
        raise RuntimeError("分组采集后工程撤销状态发生变化或无法核实，请重新采集两张表")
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
        results = call("sv_phoneme_timing", groups=batch)["groups"]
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
    if call("sv_eval", **query) != live or call("sv_host_info")["pid"] != pid:
        raise RuntimeError("采集过程中宿主或工程索引发生变化，未写出音素表")
    captions(data, phones)
    # 大表写完并关闭后再验源文件。即使同长度原地改写且时间戳相同，也不能沿用旧表。
    staged = NamedTemporaryFile("w", encoding="utf-8", dir=destination.parent, delete=False)
    try:
        with staged as stream:
            json.dump(phones, stream, ensure_ascii=False, allow_nan=False)
        if digest(source) != source_digest:
            raise ValueError(f"{source} 在测量期间改变，请重新采集")
        check_states(source_state)
        # Windows 的 rename 拒绝重名。POSIX 的 rename 会覆盖，用同目录硬链接独占发布。
        if os.name == "nt":
            os.rename(staged.name, destination)
        else:
            os.link(staged.name, destination)
    finally:
        Path(staged.name).unlink(missing_ok=True)
    return {"pid": pid, "groups": len(phones), "notes": sum(map(len, phones.values()))}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("groups", type=Path, help="同一工程刚采集的 read_groups JSON 文件")
    parser.add_argument("phones", type=Path, help="要新建的音素表 JSON 文件")
    parser.add_argument("--pid", type=int, help="目标宿主 PID，只有一个宿主时可省略")
    args = parser.parse_args()
    try:
        use_instance(args.pid)
        print(json.dumps(capture(args.groups, args.phones)))
    except (KeyError, TypeError, ValueError, OSError, RuntimeError) as exc:
        parser.exit(1, f"音素采集失败：{exc}\n")
