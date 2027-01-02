# 制作人工作台

只读检查和人工制作指引，不是自动录音、插件控制或发布服务。每次用指定轮次，不自动切换工程。普通单字仍走原调声入口，不需要建立制作记录。程序不听音、不授权、不推定审美通过。

## 制作单与目录

仅当用户明确要建新歌时使用 `python -B -X utf8 -m tools.studio init 新歌目录名 --title "显示名"`。它在仓库 `output/` 下新建一个未占用的目录、下表的八个空目录和 `production.json`、`studio.json`、`PRODUCTION.md` 草案。没有谱、音频或任何预填批准。既有目录不运行此命令，保持原布局。确定方向后按示例补齐两个索引和主记录，再查制作单。

从 `tuning/` 运行。第二条只向标准输出打印 Markdown；[示例制作单](../tools/examples/production/PRODUCTION.md) 可直接阅读，不含歌曲素材。

```powershell
python -B -X utf8 .agents/skills/sv-vocal-tuning/scripts/review.py --studio tools/examples/production/studio.json
python -B -X utf8 .agents/skills/sv-vocal-tuning/scripts/review.py --studio tools/examples/production/studio.json --sheet
```

获准制作后，用歌曲目录下的 [studio.json 示例](../tools/examples/production/studio.json) 关联同目录 [production.json](../.agents/skills/sv2-production/references/record.md)。文件路径从歌曲目录算。`PRODUCTION.md` 是可再生成的制作单，每次留新版本。状态从记录与实际文件计算。后期状态不解除人声锁。

`--production --check-edit INDEX` 只看轮次。写前重读宿主工程路径和未保存状态，加 `--target` 传入当前工程绝对路径。独立试唱加 `--take ID`。核对已获准返工的新轮后，先另存，未登记的工作副本加 `--copy-of` 指向选定来源。核实 `edit_check` 所示链、声部、窗口和单次冻结。`local_scope` 只覆盖列明的局部，不能按整曲交接。见[写前检查与返工](../.agents/skills/sv2-production/references/record.md#写前检查与返工)。

| 推荐目录 | 留存 |
|---|---|
| 01_Source | 词谱、Demo、导唱、参考、伴奏和乐器原始素材，保留原件 |
| 02_PreProduction | 调与和声、节拍时钟、音域与换声、声部进入表、动作与保留项 |
| 03_Recording | 独立演唱、补录、比较、选段理由，盲听答案放私有目录 |
| 04_VocalEditing | 整合主记录及各版 SVP、测量、对照和返工 |
| 05_VocalLock | 已确认人声版本的路径、重开报告、分轨、合听和交接清单 |
| 06_Mixing | DAW 工程、每版混音、分组、自动化、时间码反馈和批准 |
| 07_Mastering | 获批混音、母带各版、目标格式与复测 |
| 08_Delivery | 仅对外交付件；内部归档及回执留在包外 |

不搬旧工程。真人现场的话筒、监听、乐器收录在这里对应**输入条件**：记录干湿和监听差别、速度与剪辑、哪次录音、不能动的原始素材。合成歌手则先核已有声库档案、读法、伴奏时钟和原电平。缺导唱就从乐谱出发，估计和弦与谱冲突时保留原谱、注明不确定。只拿到两轨伴奏时不要假设能单独调鼓或吉他。

## 分清谁批准了什么

| 核对入口 | 确认前 | 确认后 |
|---|---|---|
| `--production` 或 `--studio` 的 `vocal` | 选段和重开实测齐后取得 `review_key`；登记技术复核后取得 `lock_key`，仍只是 `EDITED` | 有本轮用户确认才到 `VOCAL_LOCK`。人声 `approved_key` 绑定原确认，用于新返工和计算 `handoff_key` |
| `--studio` 顶层 | `handoff_key` 绑定人声批准、录音卡、粗混复核与混音方案；首版混音从这里出发，后续版引用上一版 `mix_key` | 无未决反馈并确认最新混音后，顶层 `approved_key` 才是母带来源；不能用 `vocal.approved_key` 代替 |

看 `materials` 区分 `verified`（已核对保存工程与实际导出）、`declared`（保留的文字或外部报告）及 `unverified_comparisons`（A/B 中旧版的对应关系未核实）。有 `issues` 时先核材料，不能用旧结论交接或返工。核过文件仍要读报告本身，不能由摘要判断歌唱质量。实测和实听可同时记在同一项。已签名后，另用[补充记录](../.agents/skills/sv2-production/references/record.md#锁后补听或收到反馈)保存版本、听者、音频与用户原话。

`unheard`、`joins` 和 `measured_trials` 不随批准自动清零。盲听包里的片段与答案不是实测报告、技术复核报告或正式交付件。混音变化不撤销人声确认，人声确认变化则须核对所有下游引用。

旧返工与交接若只绑定批准前的人声技术键，在原命令加 `--history` 可只读回放（可配 `--sheet`）。输出标为历史，不给出新的选段、审批或交付键。它不能用于写前检查，也不能使已变化的文件通过。继续制作请按[旧记录与返工说明](../.agents/skills/sv2-production/references/record.md#写前检查与返工)另轮核验。

## 编配先于试唱

技术复核前，在制作索引填 `"studio":"studio.json"`；对应的工作室记录必须反向指向同目录这一份 `production.json`。如使用多轮，每轮各自命名。人声技术复核绑定 `session`、`cards`、`parts` 和 `backing`。把回答改成 Double、换伴奏或修改录音指示都需要重新核验。混音计划和混音返修不改变人声锁。仅做独立人声可省略工作室；已经定稿但未绑定编配时，不要给旧锁补字段，获准后另轮核验。

`session` 记录素材、制作风格、速度与时间原点、和声、音域和参考约束。每个段落的代表句在 `cards` 用潜台词、身体状态、指示、撤回条件和一个听辨问题连接上下句。备选只是演唱指示，不是已完成的 Take。

`parts` 每条实名轨道给出不同的演唱标识、按时间排列的乐句 ID、音乐职责与齐字或让位的理由。每句只指定一条主线。按需用 lead、double、harmony（另填 line 说明音级、和弦与解决）、octave、whisper、call、adlib、fx。详见[人声编配](../.agents/skills/sv2-vocal-arrangement/SKILL.md)。回答跟随所属句，在主记录 cues 标出回答入口。声部进入表的“全”指本段每句都参与，不代表持续发声。缺一遍不自动补齐。先确定谁负责高潮，再开始调主唱。

## 试唱对照

输出到新建的私有目录，禁止把新包建在任一 `public` 目录下，否则会把新答案放进旧包的听者副本。

只对确有不同读法的乐段试唱；保留前句余气、承重元音和下一起声。先核声库、伴奏、增益、工程原点和来源，合听必须和人声是同一对版本，不把任何调声记录当试听事实。四个 WAV 同一起点；每对格式相同。例（原点 10 秒，听工程 11–17 秒）：

```powershell
python -B -X utf8 -m tools.blind_pack A_Vocal.wav B_Vocal.wav NewPack --origin 10 --range 11 17 --mix-pair A_Mix.wav B_Mix.wav
```

分别交 `mix/public`（原合听）、`vocal/public`（原人声）、`matched/public`（整窗 RMS 近似等响人声）。不交 key.json；每包独立洗牌，编号不跨包映射。原电平看冲击与距离，等响比起收和质感，合听查语义有无丢失。旁路不明不称干声。用户写下片内秒和听辨后再对各包答案，冲突留待听。按气口录入原选段表；整合后重新测，不把选段依据当成整合结论。

## 整合、粗混和 Mix Prep

只有在用户授权的调声流程内才操作 SV2。这里直接消费已有结果，不重开、不切换、不重导。主记录必须先有已保存的整合 `version`；`projects` 映射该文件。按[导出核对](audio-analysis.md#deliver交付前核对)取得同版整曲报告。新报告附工程与 WAV 的内容标识和零点。旧报告缺这些依据时仍可单独阅读，不能凭改文件名接入正式交接。

以下示例的 `deliver.json` 相对于歌曲目录，`-o` 相对于命令执行目录；只能写新报告。先审查、再锁版，不用先锁版才能发现问题。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m tools.audio.studio rough output/song/studio.json deliver.json --mask -o output/song/rough-r1.json
```

- 支持同一次完整的 48 kHz 双声道 32 位浮点 WAV，全部从工程 0 秒导入。检查工程、文件绑定、轨道、静音、帧数和时长。只对计划内分轨求和；`mix` 是已导出的参考，不是另一条输入。原始伴奏若从 1.25 秒开始，只有单独换回原媒体才用这个偏移。原始伴奏和导出的伴奏不能同时用。
- 每个乐句与额外接句窗：`levels` 依次给主唱、实际有信号的叠唱或和声组合、全人声与总混的原增益 RMS 和峰值。没有某声部就没有那组读数。静音不算低音量。看 `active` 查不该参与的轨，`residual` 看总混减分轨。总线处理、声像和旁路都可能产生差异，不能自动认定误改。
- `active` 为技术筛查：窗内任一声道绝对值高于 0.00001 的帧累计至少 5 ms（更短的窗须全覆盖），不代表听清了歌词。主唱、和声、叠唱等必须在指定乐句有信号；call、adlib 和 fx 也可在所属句的接句窗出现。仅在别句出声不能抵扣。`missing_parts` 非空时先核实真实入口和轨道，不发交接标识。
- `leadVsBacking` 是相对电平，不是遮蔽。可选 `--mask` 用整份总混的综合响度一次标定播放音量（假设 75 dB SPL，见 `maskReference`），不逐句重设音量。比较同窗内仅伴奏与再加其余人声的估计损失。总混不能标定、主唱缺失或窗短于分析帧时列出限制。逐字定位用 [masking](audio-analysis.md#masking人声被伴奏盖住多少)，音高对伴奏用 blend。
- 有人声接话时，可以在上例加 `--calls`。每个窗口的 `calls` 按轨名列出分配给该句且实际有信号的 `call` 轨。`level` 给出整窗原电平，`vsBacking` 在该轨活跃的 50 ms 帧上计算相对伴奏的电平，仅使用从窗首起的完整帧。窗口不足 50 ms 时该字段为 `null`。若信号只落在剩余尾段，整窗可能有电平但活跃帧占比为零。若活跃帧内伴奏的原始或 K 加权平均功率不高于显示下限（−120 dB），保留活跃比例，相对读数留空。同时指定 `--mask` 才会在可测时给出每轨的 `masking`。`withOtherVoices` 包括伴奏、主唱和其他人声，排除正在测的这条接话。所有轨共用全曲标定。
- 例如主唱已收声，回答延至下一拍。接句窗内 `leadVsBacking.differenceLu` 可以为空，此时查 `calls["回答"].vsBacking.differenceLu`。未分配、无信号的接话不列入，空表表示该窗无可列接话。主窗仍需有主唱，缺轨检查照常执行。这里按声部表和信号筛查，不能识别谁唱了哪个字。
- `warnings` 标出浮点超零、总混残差、完全相同的 Double 窗等线索。检查失真、声道、真实发声和音素再决定动作。超零报告原值，不降 SV2 演唱强度、不自动限幅。只测出差异，不能证明第二遍真的是独立演唱。

把下列字段加到歌曲自己的 `studio.json`。这里只是结构示意，示例中反馈还没解决。每次修改后重跑 `--studio`；不加 `--sheet` 取得文件身份与下一步使用的 key。

```json
{
  "rough": {
    "report":"rough-r1.json",
    "printing":{
      "主唱":{"kind":"unknown","basis":"未核对 Render 效果旁路，仅称人声分轨"},
      "回答":{"kind":"printed","basis":"已确认包含意图中的效果"},
      "钢琴":{"kind":"unknown","basis":"立体声伴奏"}
    },
    "feedback":[{"at":6.9,"owner":"arrangement","issue":"回答压住收尾","protect":"主唱最后一次收声"}]
  }
}
```

只有确认效果旁路、增益及声道含义时才标 `dry` 并写明依据。输出清单必须恰好覆盖所有真实输入，不含参考总混。对每条反馈用工程秒填写问题与保护项；处理并复核后再补 `result`，不要用空泛的“已解决”。`review` 是完成整批检查后填入 `rough` 的人工结论，包括异常与限制。确认人声、无未决反馈、有混音方案且核对完成后才有 `handoff_key`。

| owner | 优先排查 | 处理 |
|---|---|---|
| production | 整曲起伏、调性或文本对象不成立 | 回到制作方向，确认权限 |
| direction | 主唱独唱就已没有那句应有的冲动 | 换演唱指示与 Take |
| arrangement | 双字头、回答冲突、过厚或该有的声部没进 | 核声部进入表与实际分轨 |
| editing | 字被吞、尾音被切、换气挤占元音 | 查时序、音素、换声和精修 |
| mix | 合听才被盖、效果遮字、总线过载 | 退给混音师，不回推嗓音 |
| master | 目标格式、真峰值、播放兼容性或曲间不一致 | 复查母带与源混音 |

涉及锁定唱法时，需新轮、新工程、新交接，不在旧混音上假装声部已经修改。只锁定片段时在 `session.scope` 写清范围，不能将片段确认泛化成全曲确认。

## DAW：混音、修改和批准

看[示例](../tools/examples/production/studio.json)中的 `mix_plan`。请混音师按零点摆齐分轨，复原路由，按速度图核对首、中、尾、末字收声和回答的第一声辅音。先在原增益下确认词义、主次和高潮。从静态平衡、声像、换气和留白解释问题，留下可复听的原增益对照。`space` 描述原有远近与留白，`dynamics` 记录力度。空间音效、均衡器和压缩永久禁用，方案里也不安排这些处理。

```json
{
  "post":{
    "mixes":[
      {"id":"m1","source_key":"本次 handoff_key","file":"06_Mixing/m1.wav","changes":"先定静态平衡和回答距离",
       "feedback":[{"at":6.9,"owner":"mix","issue":"尾响占住回答","protect":"保留原呼吸","result":"m2 缩短这一处发送，待比较"}]},
      {"id":"m2","source_key":"录入 m1 结果后返回的 mix_key","file":"06_Mixing/m2.wav","changes":"只改回答前的尾响","feedback":[]}
    ],
    "approval":{"key":"最新 mix_key","user_confirmation":"仅填写用户明确认可当前混音的原话"}
  }
}
```

先只登记 m1 得 `MIXING`；逐条处理反馈，录入真实结果后再取 m1 的 `mix_key`。用新文件登记 m2，比较后记录剩余问题。上一版有未决事项不能直接跳过；当前版有未决事项不能批准。只有明确确认当前混音才填 `approval` 得 `MIX_APPROVED` 与 `approved_key`。来源或文件变动应保留历史另轮复核，不要直接替换旧批复的标识。

## 母带和交付

以下命令只测已有文件。母带由工程师依用户要求制作，不由测量工具生成。原生采样率下 4 倍过采样估计真峰值，立体声在源文件测量，响度按现有 48 kHz K 加权实现；目标边界需在最终系统复验。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m tools.audio.studio meter output/song/07_Mastering/v1.wav --approved-key $approvedKey -o output/song/meter-v1.json
```

`$approvedKey` 必须来自本次母带所据混音的 `approved_key`。先核实实际来源；省略 `--approved-key` 仍可测量，但报告不能正式验收。上一混音版的测量不能仅靠更改 `master.source_key` 沿用。工具检查记录关联，不会从波形鉴定制作来源。

以下为加入 `post` 的字段，不是默认响度标准。请换成订单中的采样率、位深、区间和真峰值上限。只接受对应的双声道 WAV。检查音色、动态、单声道、不同设备、首尾和编码结果；没有实际核过的项目保留待办，不能把提示文字填成通过。全曲或专辑还要比较曲间一致性。实测与记录匹配才进入 `MASTERED`，不是自动完成母带制作。

```json
{
  "master":{
    "source_key":"当前 approved_key","file":"07_Mastering/v1.wav","report":"meter-v1.json",
    "target":{"sampleRate":48000,"format":"PCM_24","lufs":[-16,-13],"maxTruePeakDb":-1},
    "checks":{"tone":"音色与低频检查结果","dynamics":"高潮及动态检查结果","mono":"单声道折叠检查结果","devices":"设备与曲间差异","ends":"首尾与静音检查结果","encoding":"最终编码回听结果"}
  }
}
```

把 `delivery` 加入 `post`。订单 `order` 先确定，每项规定采样率、声道和 WAV 格式（PCM_16、PCM_24、FLOAT）。Master 必含且与已验收母带内容相同。按实际约定加 Instrumental、Acapella、TV Mix、Backing Vocal、各 Stem；不要把人声总和当成伴奏，也不要私自决定 TV Mix 留哪条伴唱。不同 Stem 分别列名。非 WAV 编码与平台实际上传另验。

核验时分别检查 WAV 全文件与音频数据块。改 RIFF 注释不产生新的音频；同一段采样不能同时充当 Master 和 TV Mix。参考总混、已知匿名盲听包内的试听件不能作为正式输出。扩展 WAV 的有效位深与容器不一致时不接受。转换编码或重新处理后的内容仍需人工复核。

```json
{
  "delivery":{
    "master_key":"当前 master_key",
    "order":{
      "Master":{"sampleRate":48000,"format":"PCM_24","channels":2},
      "TV Mix":{"sampleRate":48000,"format":"PCM_24","channels":2}
    },
    "files":{"Master":"08_Delivery/Master.wav","TV Mix":"08_Delivery/TV.wav"},
    "archive":"内部归档说明.md",
    "receipt":{"key":"本次 delivery_key","user_confirmation":"仅在实际接收方签收后填写原话"}
  }
}
```

先省略 `receipt`。检查 `manifest` 中每条的大小、帧数和文件摘要，按清单逐项验内容、结尾、实际编码及是否带入参考轨；工具不能凭文件名认出 TV Mix 里到底唱了什么。只发送清单中的成品，不发送整个上级目录、试唱、报告、答案或工程私有路径。归档说明留在包外，包含工程和媒体定位、声库版本、批准版本、外部效果依赖和恢复步骤，不移除证据。只有接收方对这一份清单确认后才填回执得 `DELIVERED`。检查器无法鉴定确认原话或实际发行动作。
