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
- **宿主**：只用下面的 `host.py` 启停。`host.py start` 启动前会自己检查：本机已有 `synthv-studio.exe` 进程或 MCP 端口有应答时拒绝启动。遇到拒绝就不要再试，在报告里写明并结束本轮，因为那可能是用户自己的会话。不按进程名结束任何 SynthV 进程。需要自己查进程时，用 Python 的 `subprocess.run(["tasklist", ...])` 传参数列表；不要在 Git Bash 里直接写 `tasklist /FI`，`/FI` 会被改写成 `//FI`，还会被 Pi 的权限系统拦下。
- **每条 bash 命令都设 `timeout`**（一次性分析脚本一般 120 秒以内），因为没有超时的命令一旦卡住，整轮就停在那里没人发现。例如 `x in range(a, b)` 里的 `x` 是浮点数时，Python 会逐个遍历，范围是 blick 量级（几十亿）时等于死循环；比较区间要写成 `a <= x < b`。
- **自己完成本轮，不开 subagent**。确实需要分出子任务时，只能用 `openai/gpt-6.3-astra`、thinking `max`，并在报告里写明派了什么、为什么。
- 不改 `server/`、`tools/`、`docs/`、`.agents/`，不提交 git。想要的工具或文档改动写进报告的“MCP 反馈”或“可沉淀的经验”。

## 流程

1. **开宿主**：`python -X utf8 output/kagiri-full/analysis/host.py start`，输出 `started <pid> <version>`。用 `sv_host_info` 确认 pid 一致。宿主会话用 `output/tuning-kit/session.py` 的 `Session`：它会核对 pid，把每次调用记进 `calls.log`，并封装了打开工程、等合成、带 `args` 跑 Lua、同次导出混音与分轨、另存。只读采集用 `output/tuning-kit/lua/read.lua`。用法见 tuning-kit README 的“专用宿主会话与只读采集”一节。本轮不要再复制上一轮的会话脚本或 `read.lua`。需要单独调 MCP 时，用 `tools/host_session.py` 的 `call_tool(name, arguments)`，各工具的默认超时已设好；Pi 的工具列表里没有 SV2 工具时也这样调。宿主中途退出时，连接会断开，`output/crash/` 里可能留有崩溃摘要：把它写进 MCP 反馈，导出按失败处理，不要凭文件存在就当成功。
2. **打开基线**：`sv_open_project`，`path` 为基线的绝对路径（见 LEDGER）。用 `sv_project_overview` 核对轨道和音符数与 LEDGER 一致。
3. **做变体**：每个变体从基线开始（重新 `sv_open_project` 基线，`discardChanges=true`），用 `sv_eval` 改，再用 `sv_save_project` 带 `path` 另存。先读后写：一次 `sv_eval` 读出需要的数据（`SVMCP.writeJson` 写到 `loop/rNN/`），在宿主外计算，再一次 `sv_eval` 用 `SVMCP.readJson` 写回。路径、轨道名、输出文件这类小参数用 `sv_eval` 的 `args` 传（脚本里读 `SVMCP.args`），不要先写 `job.json` 再把带轮次号的路径写死在 Lua 里；这样同一份 Lua 下一轮可以原样复用。
4. **渲染**：`sv_open_project` 会先等宿主把编辑合成完（`sv_render status` 的 `synthesisJobs` 可查），写入、另存后可以直接重开。仍建议先在当前状态渲染变体再重开，省一次加载。只改了组参数（响度、张力等）时，用分轨按组核对渲染里确实出现了预期的变化。
   `sv_render` 的 `start`（`destination` 为 `loop/rNN/` 的绝对路径，`filename` 用变体名），再 `wait` 到写完。要分轨时在同一次 `start` 里带 `tracks`（轨道名列表），需要混音时再带 `mixdown: true`：混音和各分轨来自同一次合成，不用静音其他轨，也不用重开工程，工程的渲染设置不变。基线要在**同一个宿主会话**里重新渲染一份作对照，不要用以前的渲染，因为换一个宿主会话后，部分段落的合成结果会变（见 LEDGER“已知的宿主与声库事实”）。
   - 写了组级声线模式的变体，用 `sv_check_project` 核对：它按组名报出设了模式却仍在继承的组，这种组的模式不会生效。
5. **守卫与评分**：用 `output/tuning-kit/` 里的工具（用法见其 README）：
   - 工程守卫：变体对基线的冻结内容必须零差异；
   - 渲染评分：音高偏差、人声与伴奏电平、削波、对齐，逐变体出表；
   - 工具还没有或跑不起来时，自己写一次性脚本放在 `loop/rNN/`，并在报告里说明。
   - 比较两版的音高时，以宿主算出的音高为主，因为混音上的逐音读数在短音收尾处会跳几百音分。混音读数只作参考，超线时先对照宿主音高再下结论。读宿主音高用 `SVMCP.pitchFrames(ref, step, {"pitchDelta"})`：网格以工程 0 为原点，两版、各组的同一帧号就是同一时刻，可以直接逐帧配对。
   - “音符中间 60%”用整数 blick 判定：`duration <= 5 * (t - onset) < 4 * duration`，`t`、`onset`、`duration` 都是整数 blick。宿主外构造时间数组时用 `numpy.int64`，Windows 上 NumPy 默认是 32 位整数，歌曲后半段会溢出而且不报错。用浮点秒判定时，82 ms 的短音曾多算或少算一帧，让同一处改动看起来改善了 14 音分。最后换算成秒只用于显示。
   - 改动涉及拆组、起音、收音或字头时，除了中间 60%，再报告一次全部共同有声帧（单侧有声的帧另列，不补零），因为中段完全一致时，字头或尾音仍可能差上百音分。
   - 统计口径（分段表、哪些段是通过条件、超线比例按全曲还是逐段）在出变体之前定下来写进报告，不要边看结果边加口径。百分位数不能由子段的百分位数合并得到。
   - 混音减伴奏得到的是全部人声之和。要把问题归到某条轨，读宿主算出的音高，或者用 `sv_render` 的 `tracks` 导出目标轨和其余各轨，核对“混音 − 各分轨 ≈ 0”后再归因。
   - 本轮不保存变体（只做诊断或临时试验）时，验收改成：临时修改前后各读一次相关宿主状态并比较改动范围；丢弃修改、重开基线后核对原始点表；核对基线文件的 SHA-256。这时用守卫对基线自比，证明不了临时改动的范围。
6. **自评**：Pi 不能把音频直接交给你听，所以听感判断改用基线与各变体同一时间段的音高图和频谱图（画成 PNG 后用读图查看）加指标，判断写到秒。看图分不出好坏时直说，因为自然度这类问题要留给用户在里程碑试听。现有两个 `.venv` 都没有 Matplotlib，画图用 `uv run --offline --no-project --python 3.12 --with matplotlib --with soundfile --with numpy python -X utf8 脚本.py`（本机缓存里有这些包）。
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
