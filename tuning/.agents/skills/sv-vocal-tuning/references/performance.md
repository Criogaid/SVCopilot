# 从段落到逐句验收

## 动笔前先分析

按[声库校准](../../sv2-voice-calibration/SKILL.md)查档，先定音乐意图，后选可比响应。以下听辨问题供制定检查目标和用户复听，不授权模型在校准后接收音频。

分析已有的伴奏、原演绎和可用参考。歌词里谁对谁说话，哪句话一直没说出口？看低音与和声在哪里产生期待，鼓和其他乐器在哪里给歌手让位。结合原唱音区、换气、吐字和重复句判断谁主动推进、谁收住。按遍次记下来，先定本次的情绪重心和留给后段的变化。片段之外没有证据的部分只作设想。

把每个交界唱一遍。前句是唱到尽头再换气，还是留住元音的支撑一路带过去？下一句是借鼓点撞进来，还是提前交代辅音，把元音留给强拍？要突然转折时也说清让听者在哪里听见转折。跨两句的动作分窗验证，只改其中一句时，另一边作为只读对照。

- **主歌到副歌。** 主歌可以语气平静、字头很清楚。过渡段先缩短轻字，临近落拍时给声线留出空间。副歌第一个字延续原有音色，等最重要的元音才打开。也可以让人声突然收住，让编曲承担爆发。先对照词义和伴奏。
- **同词再现。** 比较前一句、说话对象、音区、和声与气息。第一遍像试探，第二遍像确认时，可以保留相同的起音，把第二次支撑延长到元音后半，提前收好尾辅音。动机未变时可以同唱。不要为区分遍次整段加响。
- **声线选择。** 先确定哪个元音要改变发力、共鸣或气声，再查这位歌手在相近音区、元音和上下行方向的反应。模式名只定位控制。在原增益对照接力和语义，必要时另核等响比较。若只剩噪声、挤压或含混，退回原版。
- **逐句判断。** 先定位准备、辅音、承重元音、归韵和下一次起声。分别决定哪里分配时间、哪个音素需要强调、哪一段需要改变音色。根据新渲染再决定剩余动作。即使同一个字，`leftOffset`、`strength` 和声线也可以分别选择试改、保留、受限。

## 一份记录贯穿本轮

在歌曲工作目录维护一份 UTF-8 JSON，参照[虚构示例](example.json)替换全部内容。`initial_version` 填本轮已保存的基线，另记版本对应的绝对工程路径和各次导出清单。先填范围和段落，`phrases` 从空对象也能开始。下面的只读命令只验记录，不读取 SVP、报告或音频，不决定唱法。

```powershell
python -B -X utf8 .agents/skills/sv-vocal-tuning/scripts/review.py output/song/performance.json
```

命令行与制作、设计入口共用 [tools/performance.py](../../../../tools/performance.py)。单份记录只回放声明，不查关联制作锁，也不证明文件存在。若已进入制作流程，按[制作记录](../../sv2-production/references/record.md)核对对应索引，不能用单链通过、`complete` 或盲听包代替写前检查或用户批准。

1. `scope` 按时间列出本轮目标句及起止工程秒。重复歌词使用不同 ID。若两段之间还有未授权的歌词，在后一句加 `"separate": true`，用 `cues` 分别列出两端的真实接句。跨轨回答、乐器接唱和范围外的邻句也放在 `cues`，听审窗须包含所指句的入口或出口。这些窗口不扩大写入范围。
2. `modes` 填实际声库可用的模式名。`frozen` 严格区分大小写，可填下列动作的控制名、`vocalMode_` 加实际模式名或下文的保护类别。遇到未知名称先核用户意图，不能删掉后继续。只有获准调谱才在 `score_edits` 列出 `pitch` 或 `timing`。默认保护谱音和音符边界，允许在授权范围内调演唱偏移和字内分配。冻结优先。
3. `sections` 每一遍单列，按演唱顺序恰好覆盖全部目标。写伴奏依据、动机、入口、出口、对照和声线理由。`modes` 只列本段拟试的可用模式。非空时 `pilot` 必须指向本段代表句且试至少一个所列模式；不换色或受限时填 `modes:[]`，仍可为音高或咬字指定代表句，无需指定才填 `pilot:null`。`peak` 是全轮重心，`reserve` 说明留力处。
4. 每句分别写参考事实与本版意图。`decisions` 写 `entry/stress/exit/listen_for` 及 `voice/leftOffset/strength` 各自的 `action` 和 `why`。`test` 需要对应动作，`keep` 说明原唱法的具体长处，`blocked` 标明冻结、共享引用、没有音素边界等限制。无须试改也要写理由，`gestures` 留空。
5. 逐项填 `control`、`aim` 和必要作用域，写清字、位置和预期听感。尚未轮到的动作不填试唱版本。核完整句及伴奏后写 `result`，注明选定版、证据、局限和待听处。无需试改也写结果；`pending` 的 `result` 不是补听指令。
6. 检查重开版本、实测范围、实听范围和接缝。`accepted` 只列选 B 的动作，不保证实际文件已继承它们；工程差异与音频仍按[导出与验收](../../sv-render-review/SKILL.md)分别核实。

## 先选版，再进入下一项

- **调度**：按段落顺序，每段先 `pilot` 后其余句。`scope`、`sections[].phrases` 永远按时间排列；接缝也按时间验，不按执行顺序验。只给 `next` 的第一个待办动作绑定版本。比如 P01、P02、P03 同段，代表句 P03，就按 P03 → P01 → P02 做，按 P01 → P02 → P03 查接缝。
- **继承**：整份记录共用一条工程版本链。每轮 `baseline` 必须是检查器返回的 `current_version`。`candidate` 一律用新 ID、新路径，包括重试落选的方案。选 B，下一基线变为 B；选 A，仍是 A。例如 r00 → r01 选 B，r01 → r02 选 A，下一项必须从 r01 开始，不能从 r00 或 r02 开始。
- **落地**：每个 ID 对应一份不可变的已保存工程。写 B 前核对真实路径、未保存状态、上一项改动与冻结层；若当前打开的不是 A，先按共用流程安全切回。仅改版本字符串不能证明继承。A、A2 和重开导出各用新文件，不因此更换工程 ID。
- **续调**：中断时若 B 已存在，先核实工程差异及已导出内容，不重放写入。要退回更早版本、换文件或接入外部修改时，保留旧记录，核验指定起点，另开一轮，记明来源与原因。无 `initial_version` 的旧表只能从首个 A 推断起点；无动作时须补核实的起点。旧签名不匹配时留档，不照抄旧选择。

## 控制与保护范围

- 局部用 `pitchDelta/vibratoEnv/loudness/tension/breathiness/voicing/gender/toneShift`、`vocalMode_` 加实有模式名、`leftOffset`、`strength`。单音或控件可记 `dF0VbrMod`、`rTone`、`rIntonation`、`pitchControl`、`retakePitch`、`retakeDuration`、`retakeTimbre`。`pitch`、`detune`、`timing` 属谱面，默认禁止。歌词、显式读法和结构调整另核权限。这些是**记录名**，不是同一个 Lua 接口的参数。
- 整组须覆盖该组全部受影响的演唱，`group` 写轨名、UUID 和偏移。模式例：`{"control":"vocalModeParams","mode":"Soft","axis":"timbre","group":"Lead/uuid@0","aim":"主歌全组弱化硬起音"}`。`axis` 是 `pitch`、`timbre`、`pronunciation` 或 `all`，省略表示三轴。局部模式用 `control:"vocalMode_Soft"`，不带 `mode/group/axis`。两者都需先把模式列入该段和总表。整组基准例：`{"control":"paramTension","group":"Lead/uuid@0","aim":"让整组高音少些挤压"}`。
- `all` 冻结所有动作。`score` 保护谱音、微调和音符边界，但允许授权的演唱偏移和字内处理。`score_edits:["pitch"]` 同时允许谱面微调，仍须遵守更窄的用户限制。显式冻结 `pitch` 还保护音高属性、控件、音高 Retake、偏差与颤音，并阻止直接试改组模式的 pitch 轴。`timing` 包含字内偏移和时值 Retake；`phonemes` 包含 `leftOffset/strength`；`dB` 包含响度与音素力度。
- `voice`、`modes` 或 `vocalModeParams` 保护全部模式，`vocalMode_<Name>` 同时保护该模式的整组和局部。`tone` 还保护音色参数、音色 Retake、说唱语调和音素力度。五个 `param*` 与对应局部曲线互相保护。冻结的是记录内直接动作，不代表其他参数没有间接影响；若要求实际音高或时值不动，须重测。
- 用户明确的持续保护放在 `frozen`。只为一次试唱固定的变量写在相应 `gesture` 内，如 `"trial_frozen":["pitch"]`。两类相加，不扩大谱面权限。当前动作完成才结束这次临时固定。来源不明时核对原约定。
- `legacy_records` 列出仍用 `dur` 的旧记录，只读回放。旧 `vocalMode` 是计划标签。返工另建 SV2 计划，按同版合成时间重判 `leftOffset`、`strength` 和模式维度。不要把旧倍率换名套用，也不要给旧记录补试验冻结或子窗。

## 技术与听审分账

使用档案的动作在取 `trials` 前填可选字段 `"calibration":"output/_voice-calibration/B0001/profile-000003.json#R01"`，必须换成实际读取的路径和响应 ID。没有适用条目就省略。它参与动作签名，切换修订后重新对照。脚本只核对标识和记录结构，不读档案、音频或报告；调用者负责查证。

同一项 A/B 或同一重开窗，`measured` 和 `heard` 可同时登记，至少有一项。两者分别验证。重开版按 `reopened.mix[].window` 分列范围。若只听了半秒，单列半秒，保留整窗测量。一次试唱的 `gesture.evidence` 只描述一项完整对照。只核了部分片段时保留原实测和 `measured_trials`，将已听范围按各自实际版本记在补充记录，未建制作索引时另留听审笔记，不能把半秒填作整次 A/B 已听。旧的 `heard` 保留原文，不能推断听者。已签版不改旧表，带听者与准确来源的短听、用户反馈见[补充记录](../../sv2-production/references/record.md#锁后补听或收到反馈)。下例只记录测量。

```json
{"choice":"B","evidence":{"trial":"本次 trials.P01","measured":{"report":"work/voice-calibration/p01-ab.json","summary":"元音频带比 +0.55 dB，重渲差 0.10 dB，下一字晚 1 ms，未过保护线；语气待听。"}}}
```

实测可继续下一项。全部句子的结果齐后才填 `version`，取 `mix_key`。重开版原电平混音按工程秒登记，例如：

```json
{"reopened":{"version":"r03","mix":[{"window":[1.5,6.7],"key":"本次 mix_key","measured":{"report":"work/voice-calibration/r03-reopen.json","summary":"实测覆盖两句及交界，前后元音未截断；自然度未听。"}}]}}
```

- `report` 是本曲目录下的真实证据路径，`summary` 摘要须说明读数、比较结果与局限。`measured_trials` 列出没有实听的动作签名；`measurement_coverage.missing/joins/complete` 只表示重开版测量记录是否覆盖乐句和接缝，不是音质合格。
- 顶层 `unheard/joins` 只按本表实听窗计算。试唱只测了没听，或重开版缺实听句、接缝时，`complete` 不会为真。技术复核可以独立交付，不把“待听”或用户整版确认填进单项 `heard`。

## 把证据与实际版本对应起来

1. 当前动作填 `"baseline":"r01","candidate":"r02"`，运行检查取得该句的 `trials.P01`。核实本轮 A、B 和本会话的 A2 验证结果后按上文填实测证据；若用户亲自听过该次对照，可在保留测量的同时加听感。只听未测时可用 `"choice":"A","evidence":{"trial":"本次完整标识","heard":"缩短后 s 含混，保留原版"}`。每项选定后再运行检查。
2. 句意、重音、段落、冻结项、动作、顺序、范围或版本变动时，保留旧记录。清掉当前表中受影响的选择、证据，以及依赖它们的后续试唱版本、句结果、`version` 和 `reopened`，按执行顺序重新核验。签名包含前序选择，后续即使跨句也不照搬。
3. `pending` 清空后才填 `version`，必须等于 `current_version`。运行检查取得 `mix_key`，按原增益混音核验这份保存版。用户实际听过的记录例：`{"reopened":{"version":"r03","mix":[{"window":[1.5,6.7],"key":"本版 mix_key","heard":"收尾能接住低音，下一句辅音清楚"}]}}`。长句可分窗，短接缝需同窗跨过交界，长间奏分别查两端。版本或记录改变后重新核验。
