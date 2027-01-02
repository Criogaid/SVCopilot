---
name: sv-pitch-editing
description: 测量 SV2 演唱音高、滑音、颤音和换声，区分谱音、计算音高、F0 与响度。承接已授权的 pitchDelta、音高控件或 Retake 试验，不默认修谱。
---

# SV2 局部音高

只检查时报告轨道、句子、有效证据与不确定处。要求编辑时由 [sv-vocal-tuning](../sv-vocal-tuning/SKILL.md) 确定演唱音高权限和基线，本页仅执行委托的动作。谱面音级另行保护。先按[参考对照](../sv-vocal-tuning/references/phrasing.md)区分谱音、计算音高、实唱偏差与有意滑音。

## 先分清四个量

查[声库校准](../sv2-voice-calibration/SKILL.md)中同元音、音区、进入方向和自动状态的起音、回稳、尾颤及换色连带偏差。不要把声线变化造成的偏移直接反写成整条音高补偿。校准后只用本地有效帧和重渲对照，听辨项留给用户。

1. **谱音中心**：`note:getPitch() + ref:getPitchOffset() + note:getDetune()/100`。引用移调单位半音，单音微调单位音分。`capture.lua` 中的 `pitch` 已含引用移调，`detune` 另列。另核 Voice Panel 的 Key Shift 与 Pitch Shift 是否已反映在读数中；同一偏移不能加两次。整组同向偏先查调音，不逐音补偿。
2. **生成与编辑**：先查 Sing/Rap、Expression Pad、声线模式、Retake 及颤音，再看音高控件和 `pitchDelta`。`getPitchAutoMode()` 不能替代这些判断。按[音高生成规则](https://sv2.docs.dreamtonics.com/en/pitch)，V2 声库的 Rigid 区域下音高不随 AI Retake 改变；不要反复抽取或擅自重置。Rap 不能套歌唱颤音。单音 `expValueX/Y` 等字段只按已核实的[属性](https://resource.dreamtonics.com/scripting/Note.html)读取，未知值不推断象限。
3. **计算音高**：按[共用采集](../sv-vocal-tuning/references/sv2.md)在同一宿主为 A/B 各取 `groups`、`phones`。`SVMCP.pitchFrames` 读取宿主实际计算的 MIDI 帧。`0` 为缺测，不是演唱 MIDI 0。不能拿谱音加偏移伪造，也不再叠加移调或偏差。
4. **实际声波**：干声分析和听感另记。参考先对齐工程时钟，原唱滑音不是必须复制的误差，伴奏和叠唱不作独唱 F0。只拿到快照不能声称听过。

## 按日语发音选窗

有同版快照、音素和单轨 F0 时，可用[只读动作分解](../../../docs/vocal-design.md)核对两种音高来源、换音归属与有效岛。缺帧不跨接，无稳定平台时不要推算回稳。

- 「きっと」的 /k/、促音「っ」闭塞和 /t/ 释放单独标时。用音素表对照干声，从「と」实际起声处量落点。即使曲线连续也不跨闭塞算滑音。「好き」的 /u/ 若清化，同样留空。
- 「空（そら）」的「ら」拖成「あー」时，沿同一个 /a/ 标出各谱音和最后稳定段。长音符号不另算一次起音。只在末段持续元音量颤音，保留前面的倚入。
- 一字多音先把每个延音音符归到原假名，写下假名、元音、工程音符起点和参考秒。若 /a/ 唱成 60→62→64，分两对量，别把 62 算作过冲或把高音算给下一字。没平台就只描述走向。

## 定位和测量

1. 对照原唱时，用 LRC 行首找大致片段，再用同一声部的两个字头和元音核确认偏移与速度。记录参考秒和工程秒，遇剪辑或变速分段重对。叠唱、清辅音、换气和听不清的片段不判音准。参考音频与采集曲线分开报告。
2. 按轨名、组 UUID、引用起止与偏移、音符起点/时长/歌词/谱音锁定目标及邻音。用 `SVMCP.refs` 跨轨查复用，核裁剪、声库、自动模式和音高控件。共享组、裁剪、跨界或范围不明，先查所有受影响处；不能隔离就保持只读。
3. 等合成稳定后读同一引用的完整帧。0 是缺测。只比较同时间轴同网格的工程版本。配对帧的 `seconds` 必须相同。两版旧采集都缺实际秒时只能核对拍位网格，另验速度图。每次报中央 60% 与全音的有效帧/总帧、单侧缺测、中位差与最大绝对差。峰值大而中位数小，回查音头和尾巴。全音没配对时保持未知。

`tuning/` 运行，样例全为合成数据。

```sh
python -B -X utf8 -m tools.pitch compare .agents/skills/sv-pitch-editing/fixtures/normal.json .agents/skills/sv-pitch-editing/fixtures/retake.json
python -B -X utf8 -m tools.pitch vibrato .agents/skills/sv-pitch-editing/fixtures/vowel.json --track Lead --first 0 --last 1072512000
python -B -X utf8 -m tools.pitch transition .agents/skills/sv-pitch-editing/fixtures/transition.json --track Lead --first 0 --last 479808000
```

实测时换成新采集的文件、轨名和工程 blick 半开区间。示例依次为首音中段 +10 音分、5 Hz 尾颤、同一「あ」跨两音的 10–90% 过渡 64 ms（过冲 30 音分，过 90% 后 68 ms 落稳）。缺声、时间不明或平台不稳时重选窗，不补帧。见[输入、算法和只读 Lua](references/measurement.md)。

## 从症状选一次实验

- **1 `pitch.local-transition`**。先核对记谱。取前后稳定平台，沿换音方向量从音程 10% 到 90% 的首次通过时间、越过目标的最大音分和持续回到目标带的时间，注明容差和保持时长。无稳定平台、同音或中间缺测就不报这些量。只试一个局部 `pitchDelta` 窗口，听元音落点是否仍准。
- **2 `pitch.vibrato`**。确认歌唱音和持续元音，分开量起颤前与尾段，排除单次下滑。只准改尾端先试局部 `vibratoEnv`，它是包络，不保证在原本无颤处凭空产生颤音。整音获准时可单试 `dF0VbrMod`，核回读和整音实际变化。
- **3 `pitch.retake-and-controls`**。AI 起音不稳时先分清控件、局部参数与自动唱法。只在副本、明确授权的单音试音高 Retake；不是全轨重置。`sv_extract_notes` 是音频转**新音轨**，不是给已有主唱重提曲线。见[恢复条件和局部编辑](references/editing.md)。
- **4 `cover.hard-tune-effect-vs-pitch-repair`**。分清自然修偏和刻意阶梯。后者先对照持音斜率和换音宽度，在获准的小窗根据实际非零帧与目标中心的差值试补偿，重新测平直程度，保留邻音。平直的 `pitchDelta` 不等于平直的歌声。
- **5 `cover.import-legacy-pitch-layer`**。记录导入来源、插值方法和曲线覆盖。逐帧对照 `pitchDelta:get(工程位置-引用偏移)` 的音分与非零覆盖。缺属性不补零，来源未清不叠写、不迁移。
- **6 `cover.pitch-vs-level-oscillation`**。同一干声窗另看短时 RMS 包络，排除压缩、削波、串音。只有电平起伏就转力度诊断。两轴同频也不能推断因果，缺干声就保留疑问。

按委托先看[写入与回退](references/editing.md)。保持独立基线，一轮只改一处，开一步撤销。回采邻音与目标，交回读数与限制，由执行者按[同窗 A/B 对照](../sv-render-review/SKILL.md)决定保留或退回。
