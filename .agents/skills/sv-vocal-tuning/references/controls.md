# SV1 调教前的能力清单

在规划第一句、续调或更换声库之前通读。先按本次任务缩小可选范围，再决定唱法。讨论和只读听审只用已有材料。

1. **确认能用什么。** 对照本次连接的 `tools/list` 与下表。核实实例、工程副本、音轨、目标组 UUID 和引用偏移、语言、有效歌手和版本、可用声线、继承、共享、自动化原值和冻结项。离线清单不能证明歌手已加载。已列明的入口直接选择，只有实际接口缺失或行为不符时再排查。
2. **先听完整走势。** 放回伴奏，听上一句怎样交给这一句、哪个字承重、下一句需要多少余量。对照旋律、和弦解决、鼓点、参考 F0、元音落拍与句内相对强弱。先排查版本、时钟、错词、移调和遮蔽。给每段选代表句，把适用的手段、要保留的部分和受限原因写入同一份计划。
3. **选最小有效范围。** 全段同一问题才考虑整组。一个字查音符和音素，半个长音查小窗。每句分别判断声库模式、`dur` 和 `strength`，再配合音高、张力和响度。先说清希望听到什么、在哪个字发生、怎样算改坏，再试一个变量。别为了用完清单而写参数。

## 先选 MCP 工具

| 何时 | 入口和边界 |
|---|---|
| 开始、恢复、多实例 | 代理 `sv_instances` 列实例，`sv_select_instance` 选 PID。直连或固定 URL 仅有下列 13 个宿主工具。`sv_host_info` 核 PID、版本、窗口、文件及未保存状态。`sv_project_overview` 核实际轨序、音符、伴奏路径和存在性。 |
| 开副本、补伴奏、留版本 | `sv_open_project` 打开独立副本，保留未保存修改。`sv_add_audio_track` 从工程零点导入，偏移另核。空闲后 `sv_save_project` 另存新路径，重开查伴奏、声库和参数。 |
| 确认谁唱、能用什么声线 | `sv_list_singers` 等目录就绪，对照安装条目、版本、语言、`vocalModes` 和轨道绑定，另核组覆盖。`sv_set_singer` 仅用于获准换歌手，额外组空名会恢复歌手继承。`sv_vocal_mode_inheritance` 查或改模式继承，影响整个引用。两种继承分开查。 |
| 读写音符、音素、引用、曲线和组默认值 | `sv_eval` 在界面线程运行可信 Lua，`source` 或绝对 UTF-8 `file` 二选一，数据经 `args` 进入 `SVMCP.args`。优先使用下列已有脚本。具体参数无需各自独立的 MCP 工具。 |
| 字头、元音落点和尾音 | 合成稳定后用 `sv_phoneme_timing` 查 `computed` 和 `pending`。它依据读音和时长权重估计工程秒，用干声核实际边界。 |
| 明确要求在编辑器内提取或重置音高 | `sv_extract_pitch` 启动当前编辑器的音频提取命令，`started` 只代表排队。`sv_reset_pitch` 在 Instant Mode 下重置当前组。两者都可能改变工程。参考 F0 对照用离线分析，保留现有音高线。 |
| 试听与验证 | `sv_render` 先 `waitSynthesis`，再 `start` 导出混音和分轨，用 `wait` 或 `status` 核空闲、未中止和文件写出。`abort` 仅用于要中止的本次导出。SV1 全曲导出，离线按同一时钟切句。 |

## `sv_eval` 按听感选参数

**组内曲线**用 `ref:getTarget():getParameter(name)`。下表为 1.11.0b1 的实测范围与默认值，执行前核 `getDefinition()` 和原曲线。范围只表示边界。局部保留原点、两端值和插值，回读窗内与窗外，尤其听前后元音。

| 证据或意图 | 局部控制、范围和默认值 | 先试与复听 |
|---|---|---|
| 谱音对，滑入偏高或持音漂移 | `pitchDelta` −1200…1200 cents，0 | 只在有声区调落稳和归位。分别看中央元音、过渡和前后音程，保留经过音的解决。 |
| 长音尾颤抢字、颤得太早 | `vibratoEnv` 0…2 倍，1 | 先听原有颤音。只改尾部强弱用包络，整音起颤、速度另查音符属性。 |
| 重音不突出，弱字过满 | `loudness` −48…24 dB，0 | 在词组上安排起伏，原增益听律动和遮蔽。只有一个音素不清时先查 `strength`。 |
| 元音需要更紧或更松 | `tension` −2…2，0 | 对照声库模式，等响听压迫感、穿透力和高音音准。 |
| 尾声想留气、近声太干 | `breathiness` −2…2，0 | 在元音后段试，核字头、齿音和底噪。 |
| 有声部分收得太硬 | `voicing` 0…1，1 | 对照气声单独试有声量，检查断字、清辅音和下一口气。 |
| 共鸣色彩和原角色不合 | `gender` −2…2，0 | 小幅试听音色，守住歌手辨识度与元音。 |
| 同一音高听起来像用了不合适的音区 | `toneShift` −800…800 cents，0 | 试听音区色彩，复验实唱 F0。修谱另用 `pitch`。 |
| 情绪转折、换声或段落对比 | `vocalMode_<Mode>` −150…150%，0 | 按当前库原名和大小写选。在同词同音区等响试听。近声可试 Soft 或 Calm，持续倾诉试 Ballad，长元音后段推进试 Powerful，尾部留白试 Whisper。仅选实有模式，检查辨字、音准、下句衔接和原增益。 |

**音素与谱面**先取 `SV:getPhonemesForGroup(ref)`、显式读音、`note:getAttributes()` 和邻音。索引从 1 开始，复核槽位和符号。权重只改目标槽，保留其余数组。

| 听到什么 | 控制与作用范围 | 验证 |
|---|---|---|
| 辅音拖长，元音晚，尾音准 | `dur` 调字内比例，脚本倍率 0.2…1.8 | 对照辅音、元音、促音和下一字。单音素无内部时值可分。 |
| 落点准，某个音素轻重不合 | `strength` 独立调音素力度，脚本倍率 0.2…1.8 | 听咬字与重音。没有固定 dB 换算。 |
| 字读错或同一音素发音不合 | 先查 `lyrics`、`phonemes`、语言覆盖和连音。`alt` 是非负整数发音变体索引 | 仅在获准改读法时试实有变体。改读音先检查原槽能否重映射。 |
| 整个字及邻字边界一起偏，或音级错 | 核 `getPitchOffset()` 与时钟。获准修谱才用组内 MIDI `pitch`、`setTimeRange` 调 `timing` | 保持相邻休止、连音与总时值，查前后音程、歌词落字和和弦解决。 |

**整组与音符属性**。先查 `ref:getVoice()` 和 `note:getAttributes()`，获准才分别用 `ref:setVoice(...)` 与 `note:setAttributes(...)` 传变更字段。以下是实机可写回的键。写后可读到数值，仅说明宿主接受了它。实际听感受歌手、唱法模式、已有覆盖和自动化影响。

| 作用范围 | 字段与使用时机 |
|---|---|
| 仅整组引用的五项基准 | `paramLoudness`、`paramTension`、`paramBreathiness`、`paramGender`、`paramToneShift` 分别对应同名曲线的整组基准。整组一直偏才试，核全部乐句和局部叠加。 |
| 组默认或单音，音高过渡 | `tF0Left`、`tF0Right` 检查过渡两侧的时长，`dF0Left`、`dF0Right` 检查两侧深度。滑音抢拍、过冲时先定位是哪一侧，连听相邻两音。 |
| 组默认或单音，持续元音 | `tF0VbrStart` 起颤位置，`tF0VbrLeft`、`tF0VbrRight` 进入和退出，`dF0Vbr` 深度，`fF0Vbr` 速率。先听稳定段够不够长。 |
| 仅单音，偏移与微动 | `tF0Offset` 查音高过渡相对字头的时差，`tNoteOffset` 查整音时间偏移。`pF0Vbr` 查颤音相位接续，`dF0VbrMod` 查整音颤动幅度，`dF0Jitter` 查细碎抖动。没有对应证据时保留。 |
| 仅单音，特定模式 | `rTone`、`rIntonation` 仅在说唱音符上核语调。禁用组曲线 `rapIntonation`。`exprGroup` 为表达分组标识，先查原分组，常规调声保留。另有上表 `dur`、`strength`、`alt` 三个数组。 |

## 从选择到执行

- [notes.lua](../../sv-project-edit/scripts/notes.lua) 一批只收 `pitch`、`lyrics`、`phonemes`、`dur`、`strength`、`alt` 中的一个字段。[expression.lua](../../sv-expression/scripts/expression.lua) 收内置曲线、`vocalMode_<Mode>` 窗口、五项 `param*` 或整组 `vocalMode`。两者由 `sv_eval` 运行，预览后才传 `apply=true` 和完整 `expected`。`timing`、其余音符属性及九项过渡和颤音默认值需要专项 Lua，在写入前做同样的目标、原值和邻音核验。`review.py` 只校验记录。
- 声库模式先取 `sv_list_singers.installed` 完整条目。新版桥接在 `args.singer` 为对象时提供 `SVMCP.getSingerBinding(ref)`，包含组覆盖。无法确定实际绑定时不写。`getVoice()` 不提供 `vocalModeParams`。局部用 `first/last/points`，继承中或共享时拒绝。整组字段 `vocalMode` 会替换该模式整条曲线并关闭组继承，只在允许覆盖整组时用。细节见[表情](../../sv-expression/SKILL.md)。
- `SVMCP.track`、`SVMCP.refs`、`SVMCP.group`、`SVMCP.indexOf` 定位本次引用，跨轨查相同目标 UUID。音符和曲线是组内整数 blick，加 `ref:getTimeOffset()` 后用 `SVMCP.toSeconds` 转工程秒，反向用 `SVMCP.fromSeconds` 再减偏移。`SV.QUARTER` 为 705600000 blick。移动引用、改速度图、增删音轨或组、语言与编配调整单独核权限，勿用它们修局部咬字。
- 只在副本上预览。确认目标、邻音、实际歌手、共享、继承和边界仍一致再开一次撤销，遇超时先回读。禁止异步回调和宿主弹窗。先核参数差异，再等合成、同窗比 A/A2/B 和未改轨。原增益听整句和接缝，等响干声听音色。撤回没有明确收益的动作，重开所选版本再听。
