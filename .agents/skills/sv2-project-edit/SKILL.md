---
name: sv2-project-edit
description: Use when inspecting or changing an existing SynthV project through MCP, applying a batch of lyrics or notes, guarding against stale targets, moving groups, or recovering after a timeout.
---

# 在现有工程里定位和写回

只读任务交付定位结果或修改预览。获准编辑时交付变更范围、原值和新值、回读与保存结果。保留当前歌曲及未授权的轨道。新建工程交给[建谱](../sv2-project-build/SKILL.md)。

1. **确认对象。** 用 `sv_host_info` 核对目标宿主的 PID、`owner`、工程文件名和未保存标记；有多个宿主时先用 `sv_instances` 和 `sv_select_instance` 选定用户所说的那个。用户打开的宿主（`owner: user`）可以直接编辑和保存，但不关闭它。窗口为 null、不可用、有其他窗口、上次异常退出或界面状态不明时按 [AGENTS.md](../../../AGENTS.md) 查看宿主截图。窗口 enabled 也可能有内嵌询问。保留恢复选择。需要隔离的试验另起专用宿主，不要在用户的工程里试。
2. **限定范围。** 从 `sv_project_overview` 和 `sv_check_project` 找轨道、丢失音频、重叠和未绑定声库。先取目标和邻音，只在需要时取全轨音高。轨道数组顺序用于索引，`displayOrder` 用于视觉位置。按[Lua 速查](../../../docs/sv-lua-api.md)核对坐标、语言和引用。写前备好基线，用新路径另存工作副本，记录其实际路径。
3. **先预览。** [notes.lua](scripts/notes.lua) 每批只改一个字段。用本地文件的原文作 `sv_eval.source`，将下面这样的请求作为 `args`。同名组用 `id` 和 `offset`（组 UUID、工程 blick 偏移）区分。主组、共享组、重复目标和超出引用裁剪范围的音符会被拒绝。索引从 1 开始，`pitch` 指组内 MIDI。先看每个目标的当前歌词、音高、时长、邻音、覆盖和预期改值。
4. **写入和验证。** 编辑意图已明确且预览符合要求时，同一请求加 `apply=true` 和 `expected=上次完整返回对象`。整个批次核对完才开一步撤销。遇到目标变动，重新定位并复算，别只替换 expected。成功后调用 `sv_render` 的 `waitSynthesis`，复查实际唱音、邻音及相关分轨，另存工作副本并重开核对。仅做预览时到第 3 步停止。
5. **失败恢复。** 回调报错可能已有部分写入。超时、重启或丢响应时先查 PID、工程、轨道和原字段，区分未改、已改或部分完成。已改就核验，不重放。部分完成时保留记录，用已知基线新建另一份候选；不替用户丢弃未保存修改。保存超时检查宿主路径、目标文件和内容，导出超时先查 `status` 和文件清单。

```json
{"field":"lyrics","targets":[{"track":"Lead","group":"Window","index":3,"value":"か"}]}
```

在本次已持有进程句柄的 Python 会话里，可按下例读取脚本并预览。修改其他批次时沿用同一接口。

```python
from pathlib import Path
from tools.host_session import call_tool
script = Path(".agents/skills/sv2-project-edit/scripts/notes.lua").read_text("utf-8")
plan = {"field": "pitch", "targets": [{"track": "Reply", "group": "Answer", "index": 2, "value": 63}]}
preview = call_tool("sv_eval", {"source": script, "args": plan})
```

发音字段和例子见[日语音素](../sv2-phoneme-edit/SKILL.md)。自动化与组级参数见[表情](../sv2-expression/SKILL.md)。只改授权字段，已有发音覆盖或手调音素槽会挡住歌词替换，先确认新读法下各槽的对应关系。音高和歌词都要改时，分批预览、回读。

## 剪切、迁移和特殊环境

- 编排变更先收集 `SVMCP.refs(track)`，目标组按 UUID、时间偏移和引用范围识别。编辑后索引可能变化，重新取 `SVMCP.indexOf(ref)`，避免按旧序号移除。移动单次出现用引用时间偏移，音符和曲线保持组内坐标。实际响起范围用 `setTimeRange` 复核。
- 要一处单独唱法时，先确认是否共用底层组。需要独立组才克隆、裁切并加入工程库，用新引用 `setTarget` 一次，核对原先的模式继承、调性偏移和边界曲线。复制局部音符和参数时保留两端有效值及插值，不把窗外控制带进来。验证源组、目标组、分界前后音高及分轨。拆开本身就会重新合成。
- 已保存 SV1 工程经 `sv_open_project` 转换时，记录用户作出的转换选择、`converted` 和 `lostTrackVoices`。先核对音符落在哪个新组，再按原始声线逐组恢复授权内容，保留旧文件。旧属性不能直接批量套到 SVR3。
- 不确定的 Lua 用法只用 `python -X utf8 -m tools.probe 试验.lua` 隔离验证。接口能力按本机 `tools/list` 和[服务端文档](../../../server/README.md)判断。版本不匹配转[宿主升级](../sv2-host-upgrade/SKILL.md)，不套用其他桥的操作名、偏移或 UI 自动化。
