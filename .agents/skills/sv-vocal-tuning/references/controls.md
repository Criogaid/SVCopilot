# SV2 调教前的能力清单（2.3.1.0）

在规划第一句、续调或换声库前核对。以下列的是本仓库已验证的入口，不是全部界面功能。先查[实际发声范围与兼容性](sv2.md)，再决定唱法。讨论和只读听审只用已有材料。

1. **确认能用什么。** 对照本次连接的 `tools/list` 与下表。核实实例、工程副本、音轨、目标组 UUID 和引用偏移、语言、有效歌手和版本、可用声线、继承、共享、自动化原值和冻结项。离线清单不能证明歌手已加载。已列明的入口直接选择，只有实际接口缺失或行为不符时再排查。
2. **先看完整走势。** 按[声库校准](../../sv2-voice-calibration/SKILL.md)查适用的参数响应；校准后的“试听”均指为用户准备的听辨，不再次输入音频。分析上一句怎样交给这一句、哪个字承重、下一句需要多少余量。对照旋律、和弦解决、鼓点、参考 F0、元音落拍与句内相对强弱。先排查版本、时钟、错词、移调和遮蔽。给每段选代表句，把适用的手段、要保留的部分和受限原因写入同一份计划。
3. **选最小有效范围。** 全段同一问题才考虑整组。一个字查音符和音素，半个长音查小窗。每句分别判断声库模式、`leftOffset` 和 `strength`，再配合音高、张力和响度。先说清希望听到什么、在哪个字发生、怎样算改坏，再试一个变量。别为了用完清单而写参数。

## 先选 MCP 工具

| 何时 | 入口和边界 |
|---|---|
| 开始、恢复、多实例 | 代理 `sv_instances` 列实例，`sv_select_instance` 选 PID。本版直连提供以下 13 个宿主工具，前两个是代理能力，不另计。`sv_host_info` 核 PID、版本、窗口、文件及未保存状态。`sv_project_overview` 核工程索引、显示顺序、组数、音符数、伴奏路径和存在性，具体音符另用 Lua。 |
| 开副本、补伴奏、留版本 | `sv_open_project` 先确认没有未保存修改，`noteCleanup:"keep"`。`sv_add_audio_track` 从工程零点导入，偏移另核。空闲后 `sv_save_project` 另存新路径，重开查伴奏、声库和参数。 |
| 确认谁唱、能用什么声线 | `sv_list_singers` 等目录就绪，对照安装条目、版本、语言、`vocalModes` 和轨道绑定，另核组覆盖。`sv_set_singer` 仅用于获准换歌手，额外组空名会恢复歌手继承。`sv_vocal_mode_inheritance` 查或改模式继承，影响整个引用。两种继承分开查。 |
| 读写音符、音素、引用、曲线和组默认值 | `sv_eval` 在界面线程运行可信 Lua，`source` 或绝对 UTF-8 `file` 二选一，数据经 `args` 进入 `SVMCP.args`。优先使用下列已有脚本。具体参数无需各自独立的 MCP 工具。 |
| 字头、元音落点和尾音 | 合成稳定后用 `sv_phoneme_timing` 查 `computed` 和 `pending`。它读取宿主的合成时间，不等于按谱面推算或 WAV 实测；先核目标、数量和符号，再用干声复核。 |
| 改动有没有进到声音里、有没有带动别处 | 写入前 `sv_synth_changes` 传 `{"action":"mark"}`，写入后传 `"compare"`，不用导出。它列出变化的组和工程秒，`over3Db` 是频谱差 3 dB 以上的位置。没有列出就是没生效；列出整句而 `over3Db` 为空，多半只是重新合成。它不含混音台，也不判断听不听得出。 |
| 明确要求音频转谱 | `sv_extract_notes` 从音频轨做 Voice-to-MIDI，生成新轨，已处理音频偏移，不改已有音高层。无独立的重置或提取音高 MCP；计算帧用 `SVMCP.pitchFrames`，重唱用已授权的 Retake。 |
| 试听与验证 | `sv_render` 先 `waitSynthesis`，再 `start` 导出混音和分轨，用 `status` 核空闲、未中止和文件写出。`abort` 仅用于要中止的本次导出。`range:[起,止]` 按工程秒局部导出，核返回的 `range.start/end`，不传则全曲。 |

## `sv_eval` 按听感选参数

**组内曲线**用 `ref:getTarget():getParameter(name)`。下表为 SV2 2.3.1.0 空白组的实测范围与默认值，执行前核 `getDefinition()` 和原曲线。范围只表示边界。局部保留原点、两端值和插值，回读窗内与窗外，尤其听前后元音。

| 证据或意图 | 局部控制、范围和默认值 | 先试与复听 |
|---|---|---|
| 谱音对，滑入偏高或持音漂移 | `pitchDelta` −1200…1200 cents，0 | 只在有声区调落稳和归位。分别看中央元音、过渡和前后音程，保留经过音的解决。 |
| 长音尾颤抢字、颤得太早 | `vibratoEnv` 0…2 倍，1 | 先听原有颤音。只改尾部强弱用包络，整音可另试 `dF0VbrMod`，不假设有独立的起颤时间和速度旋钮。 |
| 重音不突出，弱字过满 | `loudness` −48…24 dB，0 | 在词组上安排起伏，原增益听律动和遮蔽。只有一个音素不清时先查 `strength`。 |
| 元音需要更紧或更松 | `tension` −2…2，0 | 对照声库模式，等响听压迫感、穿透力和高音音准。加大会变亮，但整段抬高容易听成压喉。 |
| 尾声想留气、近声太干 | `breathiness` −2…2，0 | 在元音后段试，核字头、齿音和底噪。 |
| 有声部分收得太硬 | `voicing` 0…1，1 | 对照气声单独试有声量，检查断字、清辅音和下一口气。 |
| 共鸣色彩和原角色不合 | `gender` −2…2，0 | 小幅试听音色，守住歌手辨识度与元音。 |
| 同一音高听起来像用了不合适的音区 | `toneShift` −800…800 cents，0 | 试听音区色彩，复验实唱 F0。修谱另用 `pitch`。 |
| 情绪转折、换声或段落对比 | `vocalMode_<Mode>` −150…150%，0 | 按当前库原名和大小写选。在同词同音区等响试听。近声可试 Soft 或 Calm，持续倾诉试 Ballad，长元音后段推进试 Powerful，尾部留白试 Whisper。仅选实有模式，检查辨字、音准、下句衔接和原增益。 |

## 选对 SV2 的写入层

| 范围 | 可用手段 | 验证 |
|---|---|---|
| 整个引用的五个基准 | `paramLoudness`、`paramTension`、`paramBreathiness`、`paramGender`、`paramToneShift` | 从 `ref:getVoice()` 看已有设置；查全组及曲线，不把缺键当零 |
| 整组模式 | `vocalModeParams[mode]` 的 `pitch/timbre/pronunciation`，各 0…150 | 非空表整张替换，保留其他模式；三轴归零才停用。继承中先核主引用有效值，明确许可才脱离，返回后另查继承 |
| 单音与音高控件 | 先核 Sing/Rap、Expression Pad 和现用 Take；`dF0VbrMod` 可试歌唱音整音颤动，`rTone/rIntonation` 只核说唱。`PitchControlPoint/Curve` 与 Retake 是独立层 | `getPitchAutoMode` 不等于 Sing/Rap 或表达面板。看计算帧，不假设旧过渡、颤音速度等字段可写 |
| 一个音素的字内位置 | `note:getAttributes().phonemes[j].leftOffset` 为秒 | 用真实 `symbol/language` 查目标，复核左右音素和元音落点。不是倍率、时长或实际移动保证 |
| 一个音素的力度 | 同槽 `strength` 是有正负的设置，中性 0 | 与字内时间分开试听，没有固定 dB 换算。保留已有槽，空前槽用 `{strength=0}` 防止收缩 |
| 读法 | 显式 `phonemes`、`languageOverride` 和 `phoneset` 与实际计算读法分开查 | 换音素前先解决旧槽映射；不套旧版变体下标 |
| 授权范围内的轨道平衡 | 人声和伴奏均用 `track:getMixer()`。增益 `getGainDecibel/setGainDecibel`（−24…24 dB）、声像 `getPan/setPan`（负左正右）、静音 `isMuted/setMuted`、独奏 `isSolo/setSolo`。已有授权直接沿用。保留原伴奏和干声，不用人声参数代替推子。空间音效、均衡器、压缩永久禁止 | 停播后一次撤销，另存重开读回。同窗重导分轨和总混，核左右声道、静音与独奏。`sv_synth_changes` 不含混音台 |
| 获准的谱音与边界 | 局部 MIDI `pitch`、音分 `detune`；`timing` 是计划类别，不是脚本字段 | 按组内 `setTimeRange` 改音符时值须另核权限和相邻音。检查引用移调、停顿、总时值和和声解决 |

[Voice Panel](https://sv2.docs.dreamtonics.com/en/voice-panel) 的调音、Unison 和整组辅音设置，以及 [Mouth Opening](https://sv2.docs.dreamtonics.com/en/parameters) 等参数都可能影响判断。与目标相关时只核实已有值和实际声波；本清单没有验证其写入路径，不能把界面名称拼成 `sv_eval` 参数。需要改变而无法可靠操作时，说明具体缺口。

## 从选择到执行

- [notes.lua](../../../../tools/lua/notes.lua) 一批收 `pitch`、`lyrics`、`phonemes`、`xsampa`、`glide`、`leftOffset`、`strength` 之一。`pitch` 是组内 MIDI；`xsampa/glide` 只按[特殊发音](../../sv-phoneme-edit/references/special.md)的适用范围。音素覆盖或语种变化后重合成、重定槽。
- 本技能组的 [expression.lua](../../../../tools/lua/expression.lua) 处理表中局部曲线、五项基准、整组 `vocalModeParams`。名字与大小写来自 `sv_list_singers`。按[模式协议](../../sv-expression/SKILL.md)补入最新 `project` 及 `singer`，不要用同名的其他脚本代替。局部模式不解除继承，现有非线性曲线不全局改插值。
- 一句或整段的方案已经定好、要同时写多个字段或多个组时，用 [perform.lua](../../../../tools/lua/perform.lua)，不要为每首歌另写写入脚本。它收音素读法、`leftOffset`、`strength`、五项基准、`vocalModes` 和曲线，时间用工程秒，全部核对后一步撤销写入；计划格式见文件开头，数据大时用 `{"plan":"计划.json 的绝对路径"}`。单变量试验仍用前两个脚本。它不核对歌手绑定和预设：`modes` 须来自该组实际歌手的目录，组或轨道带预设时先按[模式协议](../../sv-expression/SKILL.md)查清。
- 三个脚本均用 `sv_eval.file` 和 `args`，先只读预览，再加 `apply:true` 与完整 `expected`。其他已核能力用专项 Lua，在核身份、原值、范围和邻音后只开一步撤销。禁止异步回调。对照[音高写入](../../sv-pitch-editing/references/editing.md)和[音素写入](../../sv-phoneme-edit/SKILL.md)。[review.py](../scripts/review.py) 只查记录，不是工程写入器。
- 读回值只代表宿主接收，不证明达到了演唱目标。按执行者提供的同窗 A 和本会话的 A2 验证结果另存并复核 B。用原电平混音查整句和接缝，匹配电平的干声查音色。把结果和限制交回执行者，由它选版、重开和交付。
