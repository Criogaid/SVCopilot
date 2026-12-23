---
name: sv-expression
description: Use for SynthV vocal modes, group dynamics, tension, breathiness, timbre, growl, and local automation edits or threshold checks in a Japanese vocal phrase.
---

# 声线、力度与局部曲线

输入为一段歌、声部、重音与限制。仅诊断时给出能区分原因的对照。需要改唱法时，交一个能重开验证的候选和相邻未改句对照。

1. **先认角色和音区。** 用 `sv_list_singers` 查绑定、模式名称、原生语种与版本，确认目标引用是否另选了歌手。先听无伴奏，再放回原伴奏。干声已经有力却听不清时先查同音区遮蔽、叠唱字头和电平。低音接唱不必模仿原声库的最低音色。
2. **按乐句定动态。** 日语先圈实词的元音核、句尾助词、长音和下一句起点。结合[段落设计](../sv-vocal-tuning/references/performance.md)和上一句的收音选择方向，例如词头明确后退、长音后半才推进、尾句有意收掉。促音闭塞期间别拿响度补静音。若声线转换比加音量更接近意图，按下节试一个模式。若气声只是尾部，保住前面清辅音。吸气事件和元音咬字走[发音处理](../sv-phoneme-edit/SKILL.md)。
3. **预览再改。** [expression.lua](scripts/expression.lua) 用于一组一个参数。按[工程写回](../sv-project-edit/SKILL.md)的方式把脚本全文与请求传给 `sv_eval`。先预览，再给原请求加 `apply=true` 与 `expected=完整预览对象`。组级字段是 `paramLoudness`、`paramTension`、`paramBreathiness`、`paramGender`、`paramToneShift`，用 `value` 指定目标值。用宿主实际范围限制候选，不取最大值当推荐。例 `{"track":"Reply","group":"Answer","field":"paramLoudness","value":-3}`。
4. **复核。** 等合成，检查新旧组参数、模式继承、自动化原点与实际取值，再做[同窗分轨和混音](../sv-render-review/SKILL.md)。将双人问答放回前后句判断谁提出问题、谁接住句尾。保留原始增益对照平衡，另做等响副本判断音色。

## 声线模式与风格

1.11.0b1 的 Lua `ref:getVoice()` 不读写 `vocalModeParams`，声线模式通过组内参数层 `vocalMode_<Mode>`（百分比刻度，范围 `-150..150`，默认 `0`，以 `curve:getDefinition().range` 为准）和继承标志 `SVMCP.getVocalModeInherited(ref)` 控制。先比较同声库、同音区、同歌词。获准更改整组且确认可以脱离继承时，在同一撤销记录中写入 `vocalMode_<Mode>` 参数层并调用 `SVMCP.setVocalModeInherited(ref,false)`，返回后复查继承标志和该参数层的实际取值。读取模式名只能证明该库提供这个选项，实际效果按分轨确认。

声线模式编辑需要从本版源码[构建并加载桥接](../../../README.md)。可先用 `sv_eval` 传 `args.singer={}`，查询目标 `SVMCP.getSingerBinding(ref)`。预览和应用会分别从当前宿主读取实际绑定并检查共享状态。绑定不明、歌手或版本改变时保留原曲线，重新取目录与预览。非声线参数无需歌手条目。

`expression.lua` 支持 `field="vocalMode"` 一次调一个模式。把 `sv_list_singers.installed` 中当前有效声库的完整条目作为 `singer`，其余字段例如 `{"track":"Reply","group":"Answer","field":"vocalMode","mode":"Powerful","value":80}`（支持负值百分比，最小 `-150`）。预览会列明目标参数层、原曲线点和继承状态。写入要求组未被多处引用，并会关闭本组的继承；关闭已设模式传 `0`（清空该模式参数层）。

**只改局部时**用 `field="vocalMode_<Mode>"`，保留组内原曲线点。按前述办法补入当前有效的完整 `singer` 条目。例中的名称、组内整数 blick 和百分比都要换成该句的实值。

```json
{"track":"Reply","group":"Answer","field":"vocalMode_Powerful","first":705600000,"last":2116800000,"points":[[1411200000,30]]}
```

局部写入复用下文的自动化窗口。主组、共享组或仍继承轨道声线的组会被拒绝。先核对轨道与组的模式、预设、旧曲线和其他引用。只有明确允许且能保持窗外声音时，才在工作副本上独立验证解除继承的影响，再取新预览。无法隔离时保留原有绑定，记录受限原因。读取尚不存在的模式可能生成空参数层，只在工作副本预览。核对窗外采样、两侧邻音和重开后的实际听感，非线性插值可能改变相邻区间。

- 日语流行和摇滚先选重音与元音的推进方向。强唱从换声点两边各取一句，比较力度、张力和音色偏移的独立候选。唱得更响不一定更用力。耳语保留字头起声，尾元音才试放松。希望发声减弱时，分开比较 voicing 和 breathiness，听清音与尾部噪声的差异。
- 只在演唱目标明确要求粗糙感时，取短持音，先留干净版，分别试偏差起伏、发声和张力，再按需要叠合。检查低频调制、字头可辨性、削波和长音中心。周期响度、声带粗糙与音高颤动分开判断。不要把跨歌手的参数组当作固定处方。
- 需要戏剧性的真假声交替、民族或古典唱法时，先画词重和连贯的气息线，核实装饰音是独立落点还是一段连续转音。音高测量和演绎候选见[音高编辑](../sv-pitch-editing/SKILL.md)。

## 自动化窗口

横坐标为**组内整数 blick**。1.11.0b1 的 8 条内置组级参数层及范围如下（使用固定插值模式，Lua 没有 `setInterpolationMethod`）：

- `pitchDelta`：`-1200..1200` cents（默认 `0`）
- `vibratoEnv`：`0..2` x（默认 `1`）
- `loudness`：`-48..24` dB（默认 `0`）
- `tension`：`-2..2`（默认 `0`）
- `breathiness`：`-2..2`（默认 `0`）
- `voicing`：`0..1`（默认 `1`）
- `gender`：`-2..2`（默认 `0`）
- `toneShift`：`-800..800` cents（默认 `0`）
- `vocalMode_<Mode>`：`-150..150` 百分比（默认 `0`）

说明：1.11.0b1 的 Rap 语调由音符级 `NoteAttributes`（`rIntonation`、`rTone`）控制，不是组级曲线；在同一组上两次调用 `NoteGroup:getParameter("rapIntonation")` 会触发宿主释放后使用（UAF）崩溃，`expression.lua` 已拒绝该字段。

授权小窗后才用下例。保存窗外点，在两端锚定当前值，仅新增或替换点表中指定的位置。旧窗内未点名的点也保留。多次引用会被拒绝。

```json
{"track":"Reply","group":"Answer","field":"loudness","first":0,"last":2116800000,"points":[[705600000,3],[1411200000,3]]}
```

同一请求去掉 `points`，只加 `threshold: 1.5`，测量窗口内曲线严格高于门槛的秒数。空表或窗口没有两端明确覆盖时不下结论。非线性曲线按细步距（最高约 2 ms 或 256 段）配合变速点分段累计。该数值描述参数包络，不能替代实际声压。

把源组控制点加引用偏移，再按目标锚点平移并减目标组偏移。先定按拍还是按秒复制，变速时两者不同。复制与运算先核对两条 lane 的定义、单位、插值和边界，旧点与末端之外都要比。响度 dB 相加代表线性倍率相乘，混合波形或平均倍率时先转线性。参数裁切要单列，不将音分、半音或张力的数字直接相加。
