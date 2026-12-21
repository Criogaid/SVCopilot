---
name: sv2-project-build
description: Use when building and reopening a new SynthV project from a Japanese vocal plan, binding singers, tempo and accompaniment, or capturing notes, pitch and phonemes from a saved project.
---

# 建立或采集 SV2 工程

输入是已排好分唱的 JSON 或已有的已保存工程。新建时交付单独的 `.svp` 和重开检查结果。采集时交付只读快照，可加一张音素表。只读审稿或听审直接用现有材料。

## 新歌

1. 按[素材对齐](../sv2-cover-prep/SKILL.md)查时钟，用[分唱计划](../sv2-vocal-arrangement/SKILL.md)确认声库、语种和换人位置。制作试唱时在首音前留出预备拍，零点起唱的清辅音可能落到文件外。已有伴奏的歌曲先核对全局起点，不能只移人声。日语歌优先用 `japanese`，检查助词、促音、英文插句和发音覆盖。先按 `sv_list_singers` 的正式名称选库。
2. 从仓库根运行下例，父目录已存在，每次指定新文件。[示例计划](scripts/example.json)用两轨日语短句，含一次变速。交付带伴奏时追加 `--backing 伴奏.wav`，文件需已对齐工程零点。导入会建立外部引用，搬家时连同素材一起交付。
3. 核对实际轨序、声库、语种、各轨组数和音符数、伴奏路径与 `findings`。详查起止和歌词时再采集，对照原计划。需要试听再按[渲染核验](../sv2-render-review/SKILL.md)导出。构建成功只说明工程结构成立。

```sh
python -X utf8 .agents/skills/sv2-project-build/scripts/project.py build .agents/skills/sv2-project-build/scripts/example.json output/duet.svp
python -X utf8 .agents/skills/sv2-project-build/scripts/project.py capture output/duet.svp output/groups.json --phones output/phones.json
```

[命令入口](scripts/project.py) 每次另起一个全新专用宿主（可与用户已打开的宿主并存），结束时只正常关闭本次启动的进程，从不强关；不手填 PID。已拥有独立调音会话时可直接使用下方脚本。多步工作复用同一个专用宿主，不要每步重启。宿主状态不明按 [AGENTS.md](../../../AGENTS.md) 检查窗口。恢复选择由用户处理。

## 文件契约和已有会话

- [build.lua](scripts/build.lua) 只处理空白工程。顶层 `bpm` 是首拍速度，`tempo` 可选，后续 `{beat,bpm}` 严格递增。轨道顺序是目标显示顺序，每轨需 `name,singer,language,groups`。每组 `name,notes`，音符的 `onset,duration` 使用工程绝对四分音符拍位与长度，`pitch` 为 MIDI 整数，`lyrics` 为实际输入，另可指定单音的 `language` 和 `phonemes`。同轨按时间排列，终点按绝对拍位取整，避免连音间出现一格缝。先用原计划作 `sv_eval.args` 预检，再把返回的 `blankId` 加回同一计划确认创建。用 `newUndoRecord` 一次建谱，首拍先删后加，倒序创建人声轨，非主组按首音偏移放置。随后按轨名重新找工程索引，逐轨用 `sv_set_singer` 绑定。声库切换和导入各有自己的撤销记录。命令行已完成这些步骤。
- [capture.lua](scripts/capture.lua) 读取指定轨道的非空人声非主组。先调用 `sv_render` 的 `waitSynthesis`，将当前工程路径和唯一轨名传入 `args`，如 `{"path":"E:\\music\\duet.svp","tracks":["Lead"],"stepSeconds":0.005,"params":["pitchDelta","tension"],"output":"E:/music/g.json"}`。输出文件名由宿主按本地编码打开，命令行会用临时文件中转。短帧或未完成时先核实工程，再重新采集。主组、裁剪和同一 UUID 同一偏移的多处引用另查。
- 命令行可重复加 `--track Lead` 和 `--track Reply`，默认采集所有有音符的人声轨。`groups[].notes[].onset` 与 `pitch` 已含引用偏移，`startSeconds/endSeconds` 是谱面起止秒，曲线点在组内，`frame,step,f0` 是工程网格，`seconds` 是按速度图换算的每帧秒数。`stepSeconds` 用于求起点处的固定 blick 间隔，变速后秒间距会变。接[日语核词](../sv2-lyrics/SKILL.md)、[音高分析](../sv2-pitch-editing/SKILL.md)或[乐句核验](../../../docs/phrase-review.md)时保持同一工程和版本。音素表读取失败时已有分组表仍保留，先核查原因再换新路径。

对已有工程的修改走[安全写回](../sv2-project-edit/SKILL.md)。已有编排不通过空白建谱脚本重建。
