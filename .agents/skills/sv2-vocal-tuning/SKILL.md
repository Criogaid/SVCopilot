---
name: sv2-vocal-tuning
description: 在专用 SynthV 宿主里按一轮一类改动调教演唱（声线、组级参数、音高与表情曲线、发音时值、和声配比），渲染、自评并写回合报告。用于 output/kagiri-full/ 的调音回合。
---

# SV2 调音回合

输入：本轮 prompt 给出的轮次 `NN`、主题、范围、不准动的内容、成功标准、A/B 变体数量。产出：`output/kagiri-full/loop/rNN/` 下的变体工程、渲染音频和 `report.md`。报告写完、宿主已停时本轮结束。

先读这三份，它们管 API、坐标系和调教手法：
- `AGENTS.md` §4（`sv_eval` 脚本规范）
- `docs/sv-lua-api.md`
- `docs/sv-tuning-guide.md`

本曲的当前基线、冻结内容、已知事实和否决清单在 `output/kagiri-full/loop/LEDGER.md`，开工前读一遍。`output/kagiri-full/archive/` 是旧版本和已推翻的结论，不读、不引用，因为里面的判断已失效。

## 约束

- **曲风锚定原曲**：108 BPM、C♯ 小调、段落结构、主唱与 Wow 音符的起点/时长/音高、全部歌词（以 `lyrics.txt` 为准）、伴奏与对照轨、轨道划分，都保持基线原样。和声音符只修有依据的错误，并在报告里写明依据。
- **可调的是演唱**：音色和声线模式、组级参数、音高曲线、力度/气声/张力曲线、发音和时值细节、和声配比。
- **依据乐理和唱法**做决定（乐句结构、和声功能、重复段落一致处理）；原曲只用来检查有没有明显跑偏。
- **一轮只改一类**，这一类改动在工程里是一步撤销（脚本开头调用一次 `newUndoRecord()`）。需要改别的类时写进“下一步建议”。
- **文件**：每个变体另存为新文件 `output/kagiri-full/kagiri.<主题>-NN[a|b|c].svp`，编号用 prompt 给的，不覆盖已有文件。所有中间文件放在 `loop/rNN/` 里。
- **宿主**：只用下面的 `host.py` 启停。启动前确认没有别的 `synthv-studio.exe` 在运行；有的话不启动，在报告里写明并结束本轮，因为那可能是用户自己的会话。不按进程名结束任何 SynthV 进程。
- **自己完成本轮，不开 subagent**。确实需要分出子任务时，只能用 `openai/gpt-6.3-astra`、thinking `max`，并在报告里写明派了什么、为什么。
- 不改 `server/`、`tools/`、`docs/`、`.agents/`，不提交 git。想要的工具或文档改动写进报告的“MCP 反馈”或“可沉淀的经验”。

## 流程

1. **开宿主**：`python -X utf8 output/kagiri-full/analysis/host.py start`，输出 `started <pid> <version>`。用 `sv_host_info` 确认 pid 一致。
2. **打开基线**：`sv_open_project`，`path` 为基线的绝对路径（见 LEDGER）。用 `sv_project_overview` 核对轨道和音符数与 LEDGER 一致。
3. **做变体**：每个变体从基线开始（重新 `sv_open_project` 基线，`discardChanges=true`），用 `sv_eval` 改，再用 `sv_save_project` 带 `path` 另存。先读后写：一次 `sv_eval` 读出需要的数据（`SVMCP.writeJson` 写到 `loop/rNN/`），在宿主外计算，再一次 `sv_eval` 用 `SVMCP.readJson` 写回。
4. **渲染**：`sv_render` 的 `start`（`destination` 为 `loop/rNN/` 的绝对路径，`filename` 用变体名），再 `wait` 到写完。基线要在**同一个宿主会话**里重新渲染一份作对照，不要用以前的渲染，因为换一个宿主会话后，部分段落的合成结果会变（见 LEDGER“已知的宿主与声库事实”）。
   - 写了组级声线模式的变体，用 `sv_check_project` 核对：它按组名报出设了模式却仍在继承的组，这种组的模式不会生效。
5. **守卫与评分**：用 `output/tuning-kit/` 里的工具（用法见其 README）：
   - 工程守卫：变体对基线的冻结内容必须零差异；
   - 渲染评分：音高偏差、人声与伴奏电平、削波、对齐，逐变体出表；
   - 工具还没有或跑不起来时，自己写一次性脚本放在 `loop/rNN/`，并在报告里说明。
   - 比较两版的音高时，以宿主算出的音高（`SV:getComputedPitchForGroup`，取每个音符中间 60%）为主，因为混音上的逐音读数在短音收尾处会跳几百音分。混音读数只作参考，超线时先对照宿主音高再下结论。
   - 混音减伴奏得到的是全部人声之和。要把问题归到某条轨，可以用 `SV:getComputedPitchForGroup` 读宿主算出的音高；也可以用 `Track:getMixer():setMuted(true)` 静音其他轨后渲染分轨。推子状态会随工程保存，所以分轨渲染放在变体另存**之后**，渲染完重新打开基线或变体，不再保存。
6. **自评**：Pi 不能把音频直接交给你听，所以听感判断改用基线与各变体同一时间段的音高图和频谱图（画成 PNG 后用读图查看）加指标，判断写到秒。看图分不出好坏时直说，因为自然度这类问题要留给用户在里程碑试听。
7. **写报告** `loop/rNN/report.md`（格式见下）。
8. **停宿主**：`python -X utf8 output/kagiri-full/analysis/host.py stop`，确认输出 `exit ...`。停之前若工程有未保存修改，不保存，直接停；需要保留的内容都已经另存过。

## 报告格式

```
## 改了什么     范围、手法、具体数值、输出文件名
## 证据         每个变体的指标表 + 试听判断（时间点精确到秒）
## 结论         推荐的变体，以及没有把握的地方
## 下一步建议   最值得做的下一类改动
## 可沉淀的经验 本轮验证过、换一首歌也成立的做法或反例，并附证据位置
## MCP 反馈     每条一项：
  - 场景：我当时想做什么
  - 痛点：报错原文、需要绕的路、写了多少 Lua 样板、来回调用了几次
  - 建议：希望 MCP 提供什么
  - 频率/影响：本轮遇到几次，耽误多少
```

没有可写的条目就写“无”。时间点同时给工程时间（秒）和拍号位置，便于对照。
