---
name: sv-pitch-editing
description: Diagnose Japanese singing and other SynthV Studio Pro 1.11.0b1 pitch issues from measured frames, distinguish vibrato, drift, transitions and level changes, and make narrowly scoped pitch edits within the authorized tuning pass. Use for scoops, hard tuning, legacy curves and stylistic phrasing.
---

# SynthV 局部音高

默认只读。先报哪一轨、哪一句、哪一段有证据，哪里还听不准。用户明确要求改音高或[调教流程](../sv-vocal-tuning/SKILL.md)已传入演唱音高的授权范围时才写工程。谱面音级另行保护。先按[参考对照](../sv-vocal-tuning/references/phrasing.md)区分谱音、计算音高、实唱偏差与有意滑音。

## 从已保存工程重新采集

实机获准后，从仓库根目录用专用宿主采集非主组。替换工程和轨名，输出用两个新路径。每版各取一次，别拿旧快照判断当前演唱。仅离线时跳到合成样例。

```sh
python -X utf8 .agents/skills/sv-project-build/scripts/project.py capture output/song.svp output/a.groups.json --track Lead --phones output/a.phones.json
```

## 按日语发音选窗

- 「きっと」的 /k/、促音「っ」闭塞和 /t/ 释放单独标时。用音素表对照干声，从「と」实际起声处量落点。即使曲线连续也不跨闭塞算滑音。「好き」的 /u/ 若清化，同样留空。
- 「空（そら）」的「ら」拖成「あー」时，沿同一个 /a/ 标出各谱音和最后稳定段。长音符号不另算一次起音。只在末段持续元音量颤音，保留前面的倚入。
- 一字多音先把每个延音音符归到原假名，写下假名、元音、工程音符起点和参考秒。若 /a/ 唱成 60→62→64，分两对量，别把 62 算作过冲或把高音算给下一字。没平台就只描述走向。

## 定位和测量

1. 对照原唱时，用 LRC 行首找大致片段，再用同一声部的两个字头和元音核确认偏移与速度。记录参考秒和工程秒，遇剪辑或变速分段重对。叠唱、清辅音、换气和听不清的片段不判音准。参考音频与采集曲线分开报告。
2. 按轨名、组 UUID、引用起止、时间及移调偏移、音符起点/时长/音高/歌词锁定目标和前后音。遍历所有轨的 `SVMCP.refs` 查同 UUID。共享、裁剪、选区跨界或作用范围不明时先报告波及处，不能只改指定处就停。记下声库、自动模式与 `pitchOffset`。1.11.0b1 的谱面基准是音符 MIDI 加引用移调（无 `detune`）。
3. 等合成稳定后读同一引用的完整帧。0 是缺测。只比较同时间轴同网格的工程版本。配对帧的 `seconds` 必须相同。两版旧采集都缺实际秒时只能核对拍位网格，另验速度图。每次报中央 60% 与全音的有效帧/总帧、单侧缺测、中位差与最大绝对差。峰值大而中位数小，回查音头和尾巴。全音没配对时保持未知。

仓库根目录运行，样例全为合成数据。

```sh
python -X utf8 .agents/skills/sv-pitch-editing/scripts/pitch.py compare .agents/skills/sv-pitch-editing/fixtures/normal.json .agents/skills/sv-pitch-editing/fixtures/retake.json
python -X utf8 .agents/skills/sv-pitch-editing/scripts/pitch.py vibrato .agents/skills/sv-pitch-editing/fixtures/vowel.json --track Lead --first 0 --last 1072512000
python -X utf8 .agents/skills/sv-pitch-editing/scripts/pitch.py transition .agents/skills/sv-pitch-editing/fixtures/transition.json --track Lead --first 0 --last 479808000
python -B -X utf8 tools/tests/test_pitch_editing.py
```

实测时换成新采集的文件、轨名和工程 blick 半开区间。示例依次为首音中段 +10 音分、5 Hz 尾颤、同一「あ」跨两音的 10–90% 过渡 64 ms（过冲 30 音分，过 90% 后 68 ms 落稳）。缺声、时间不明或平台不稳时重选窗，不补帧。见[输入、算法和只读 Lua](references/measurement.md)。

## 从症状选一次实验

- **1 `pitch.local-transition`**。先核对记谱。取前后稳定平台，沿换音方向量从音程 10% 到 90% 的首次通过时间、越过目标的最大音分和持续回到目标带的时间，注明容差和保持时长。无稳定平台、同音或中间缺测就不报这些量。只试一个局部 `pitchDelta` 窗口，听元音落点是否仍准。
- **2 `pitch.vibrato`**。确认 Sing 和持续元音，分开量起颤前、尾段，排除单次下滑。1.11.0b1 可用 `vibratoEnv` 参数层或音符属性 `tF0VbrStart`/`tF0VbrLeft`/`tF0VbrRight`/`dF0Vbr`/`pF0Vbr`/`fF0Vbr`/`dF0VbrMod` 微调颤音。明确要减弱整颗长音时，可在已定位音符上试一次 `n:setAttributes({dF0VbrMod=0.6})`，先核原值，听音头是否也变了。只准改尾端时改用 `vibratoEnv`。
- **3 `pitch.reset-and-extract`**。1.11.0b1 不提供 `Note:getRetakes()`、`PitchControl*` 或 `SV:getComputedPitchForGroup`。需要重置或重新提取音高曲线时使用 MCP 工具 `sv_reset_pitch` / `sv_extract_pitch`（见[恢复条件和局部编辑示例](references/editing.md)）。
- **4 `cover.hard-tune-effect-vs-pitch-repair`**。分清自然修偏和刻意阶梯。后者先对照持音斜率和换音宽度，只在获准的小窗试一段较平的 `pitchDelta`，保留邻音。
- **5 `cover.import-legacy-pitch-layer`**。记录导入来源、插值方法和曲线覆盖。逐帧对照 `pitchDelta:get(工程位置-引用偏移)` 的音分与非零覆盖。缺属性不补零，来源未清不叠写、不迁移。
- **6 `cover.pitch-vs-level-oscillation`**。同一干声窗另看短时 RMS 包络，排除压缩、削波、串音。只有电平起伏就转力度诊断。两轴同频也不能推断因果，缺干声就保留疑问。

获准后先看[风格判断、写入与回退](references/editing.md)。保持独立基线，一轮只改一处，开一步撤销。回采邻音与目标，同范围干声 A/A、A/B 验证后再决定保留。
