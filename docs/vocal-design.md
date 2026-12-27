# 单句演唱设计：为什么选这个字，已有动作要不要留

从仓库根目录运行，只读本地 JSON 和和弦表，结果输出到终端。标准库即可，不连接宿主，不合成、不听音，也不写制作记录、曲线或声库档案。

~~~powershell
python -X utf8 -m tools.vocal_design docs/examples/vocal-design/job.json --text
~~~

[虚构短句](examples/vocal-design/job.json)中，「あ」在第 1 小节第 4 拍后半进入，跨过第 2 小节的 F 和弦。**让前一个「と」带过去，「あ」先在本音上站稳；不要在空强拍上再冲一次。** 试探时后半放松，最迟 2.75 s 让位，留给 2.85 s 的回答。改为「坚定」时支撑留到尾段，再干净收住。两遍的谱音、拍点、回答空间相同。只有谱面，所以此例结论是“待测”，不是“已唱成”。

反例：若这句只有吸气和没有字头的延音，或两个候选同样有力又无词义证据，主事件留空，不按比例补选。连唱降到下个音，不在前字追加フォール。

## 每次只给一条语义乐句

不带 --text 输出完整 JSON。作业文件路径相对于所在目录解析；每份结果绑定 version、track、window、来源和 fingerprint。版本由提供快照的人确认，不能从路径推断。换工程、范围、歌手、语义、时间轴、输入帧或响应修订后重新生成；指纹用于辨别输入，不是许可或在线状态证明。

- 必需 capture 是 [capture.lua](../tools/lua/capture.lua) 的采集 JSON，track 是准确的轨名，version 是本次版本标识。直接给 window（工程秒，左闭右开）；保留选区外的音符作上下文。不要只截取关键词。重叠音、同轨重复起点和错配音素不能作为独唱。
- 也可以给 phrase 和 performance、production、studio **其中一个**记录路径。用 [performance](../tools/performance.py) 重放 A/B；未登记最终版不意味着仍在初版。单链设计按该记录目录核对实测报告；使用制作索引时按索引目录核对，含选段、工程、编配、技术复核、锁和返工来源。不要用单链绕过整轮检查。
- production / studio 默认看整合主链。P02 选了 `soft` 的 s1、尚未整合时，主链仍是 r00。查试唱时指定 `"take":"soft","phrase":"P02","version":"s1"`。工作室编配、父轮授权与本轮范围取交集。另给更窄的 window 只读该窗，不按整句预测。持久保护始终有效，`trial_frozen` 只约束当前动作。档案列有某个模式不会扩大允许范围。
- `emotion.recordKey` 使设计指纹随记录和实测文件变化，不是审批键。`vocalStage`、`vocalApproved` 指整合轮次，不代表单个 Take 被选中或混音获批。`unheard`、`joins`、`measured_trials` 和 `measurement_coverage` 是目标链的记录，不表示此设计工具听过录音。无制作记录仍可直接用 window；设计不是写入授权。
- chart 用[谱面分析](score-analysis.md)的文本格式；没有谱表不猜和声。若拍点、估计和弦与谱面冲突，给 conflicts 字符串数组，禁用强弱和和声断言。功能仅提示调内主、下属和属倾向，不强行解释借用和弦或推断解决。
- words 数组每条以字头 **工程 onset blick** 定位，可给 word、stress 或 contrast 的文字依据、weak 或 unvoiced 布尔值。不按单个假名猜词性。没有 words 时，旧记录的 stress 只有完整匹配唯一字头才参与排序，长句说明原样保留。intent 记录潜台词；可选 style 为“试探”或“坚定”，其他句意不自动映射固定唱法。answer 是不得侵占的下一入口工程秒。若问题不在音高，dimension 可选“咬字”“声线”“气息”“力度”。
- events 保留每个音节内的谱音、1 起组内索引、组 UUID、轨名、引用偏移和裁剪。先按原索引配对，再忽略完全裁掉的音；跨界音保留原 seconds，只在实际 sounding 范围测谱窗并标受限。连续的 -、+ 不另起字；同音延续不推迟倚音重心。延音有自己的音素时沿用真实发声边界，只有共用一个元音才按谱界分割。闭塞、吸气、清化不承重。
- `main` 是待核的重音候选。`baseline` 仅按拍位、时值、跳进和明确轻读作对照。候选另看指定转折、词重音、强不协和及解决、提前跨拍与和弦支撑。对照 `reasons` 和 `against`，换声部或相同词再现时，先看谁在回应、重音由哪个元音接住。人声响度峰和谱面强位都不能单独决定词义。必要时另查 `changes --focus`，结合字腹、伴奏和下一个入口再决定。

## 核对已有动作

以下字段按需加到作业。声波先由现有 [crepe_pitch](../tools/audio/crepe_pitch.py) 在根目录 .venv 中离线处理；这里不读 WAV，不进行分离。音素表取自同版 [phrase_capture](../tools/phrase_capture.py)，用实际音素工程秒而非按音符等分。

~~~json
{
  "phones": {"file": "phones.json", "version": "v3", "track": "Solo"},
  "vowels": ["a", "i", "u", "e", "o"],
  "audio": {"source": "dry", "file": "crepe.json", "version": "v3",
            "track": "Solo", "origin": 1.5, "step": 0.01, "threshold": 0.35}
}
~~~

- dry 必须是已核实的同版单人干声。总混、叠唱、未排除残留的分离声或错版只留警告，实唱栏为空。帧是 [WAV 内秒, MIDI 或 null, 周期性]；origin 为实际导出 range.start。CREPE 已包含其 --start，不要再加一次。step 为秒，周期性必须严格大于门限。vowels 默认上例的精确音素；按语种补齐，清化、闭塞和气口不要列入。
- 推荐用 `crepe_pitch --bound` 并在 `audio` 里加 `"wav":"Solo.wav"`。`audioBinding` 记录实际文件摘要是否匹配和可用范围。完整 10 ms 格以外的尾帧不当作有声支持。没有摘要的旧表保留作诊断，未核实的项目、分轨与时钟不能支撑写入。
- observed.notes 的 midi 是含引用移调的谱音再加 detune/100；SV 使用采集秒，缺省按速度图分段积分。sv 与 dry 永不互补。scoreWindowMedianMidi 只描述谱窗，不等于稳定中心。未提供音素时不猜字头或回稳。comparison 按最近半个干声步长一对一匹配，报告共同帧、各自单侧帧和实唱减 SV 的中位音分差。
- 有效岛内保留工程秒、周期性、步长、覆盖和缺项。total 是整个元音窗应有的帧数（SV 按变速网格、干声按声明步长）；received 是收到的帧数，valid 是其中可信的帧数。干声缺时间戳、截掉头尾或有低可信帧时不推算控制量。例：1 秒元音只收到末尾 80 ms，10 ms 步长时为 8/100，不是 8/8。
- SV 零、低可信帧、音素断口、超过 1.5 个步长或 40 ms 的空洞切断连续性。至少 60 ms 的稳定段才给 centerCents（相对谱音），startCents、endCents 则相对该中心。无平台只报走向。多音同向偏先核对调音，不逐字抵消。
- [引用裁剪](score-analysis.md#采集坐标与工程时钟)不改原谱和源组序号。`seconds` 标原谱，`sounding` 标有效测量窗；原谱音头或音尾被裁掉时，不能在截断点推断起音或收音动作。被裁掉的后续强拍不参与提前归属。
- transitions 用 [tools.pitch](../tools/pitch.py) 的双平台、10–90% 时间、过冲与过 90% 后回稳。先带上相邻上下文，按双侧平台与实际滑动区间确定唯一归属，再分析窗内每个音。选区边缘的过渡可引用窗外一音；不输出该音的设计。相邻测量窗重叠不等于同一次滑动。两采样点间的直接跳变不证明滑音。settleMs 从新元音起点量；连唱不把前音下降重复标成独立收声。
- 颤音须在同一连续元音内有反复交替极值、至少两周期、至少 20 帧与 0.6 s、拟合解释比例至少 0.72、峰峰至少 12 音分。保守门限会漏报短颤或不规则颤。输出起颤窗、Hz、峰峰音分与半周期包络；趋势（音分/秒）、孤立折返和残差 RMS 分列。它们不能证明哭腔、破音或力度。只有连续信号时可单独调用 tools.f0_gestures.contour(工程秒数组, 相对谱面音分数组)，不得先删除空帧再拼接。

### 没有稳定段时怎样比较短元音

例如两个试唱都在移动，前一个起声偏低再回正，另一个从一开始就贴着谱音。把每个音的 `observed.notes[].dry.vowelThirds` 和 `sv.vowelThirds` 分开读。它们按实际元音的工程秒分成三段，依次给出半开区间 `window`、`frames` 和 `medianCents`。音分以含微调的谱音为零，负值偏低，正值偏高。变速时三段帧数可以不同。缺少主平台时，`--text` 会列出这些中位数。

仅报告完整、独立、连续的单个元音。每段至少三帧，引用裁剪、与相邻无音素记录的谱音共享、进出滑音桥、多元音、低周期性或缺帧均留空。以另有声母和元音的延音为独立发声。读数描述这一小段，无法定位精确的过冲峰值或证明音准稳定，不参与 `decision`，也不能作为控制目标。短音与变速的可运行示例见 [独立信号测试](../tools/tests/test_f0_gestures.py)。

### 最早贴近谱音和主平台是两件事

要判断提前进入的字有没有接住下一拍，先看 `observed.notes[]` 中 `dry.firstNearScore` 与 `sv.firstNearScore`。两者独立记录最早合格窗的 **[首帧工程秒, 末帧工程秒]**，不是导出区间。以单个完整元音为限：窗长至少 60 ms，最大与最小差 ≤14 ct，首尾相差 ≤6 ct，每帧离含微调的谱音 ≤25 ct。沿用稳段搜索，不在检出的颤音内寻找。音符被引用裁剪、共用元音、已有入桥、跨元音、丢帧或低可信时不给这个音的首窗。null 不是迟到。

- 例：元音始于 44.020 s，首次合格窗 44.290–44.350 s，承重点 44.348 s。第一帧早 58 ms，但要到拍后约 2 ms 才有足够证据。差距比 10 ms 采样步长还小，不能据此说听起来晚。首窗不是整段从此不再偏离，也不是感知落拍。
- `settleMs` 保持 `sv2-f0/v1` 含义：独立起音取所选主平台（最长合格段）的起点；有入桥时取换音后最后一次连续回稳。例中主平台可从 44.850 s 才开始，旧指标仍是 830 ms。后面长段漂移到无法确认主平台时，早先短窗可单独存在，不能由它补中心或推算控制量。`firstNearScore` 只读，不能作 `goal.metric`。
- [pitch_gesture](audio-analysis.md) 的同名字段用另一种中心、容差和连续帧数；不能直接与这里的 `settleMs` 比，或借来查声库响应。

可复查的合成对照：同一套音符，分别让首窗在拍前结束和跨拍才满窗，同时核对旧指标未被替代。

~~~powershell
python -B -X utf8 -m unittest tools.tests.test_vocal_design.Acceptance.test_report_first_window_relative_to_accent_without_changing_goal
~~~

### 前一个字带起，还是新字才滑入？

~~~powershell
python -B -X utf8 -m tools.vocal_design docs/examples/vocal-design/entry.json --text
~~~

[合成反例](examples/vocal-design/entry.json)与开头的例子同谱。元音在 1.750 s 相接，模拟干声的上行 10%–90% 在 1.810–1.890 s，完全在新元音内。新字确实站稳了，却不是原想的「と」带上去。先对照两种语气，别再叠一次上滑。这里的帧是人为构造的测试输入，不是实机、听审或声库响应。

- `observed.notes[].approach` 是相邻元音的证据；跨句、缺边界或共用元音时可为 null。`left` 为前音工程 onset blick，`oldEnd`、`start` 是前元音末与新元音首的工程秒，`gapMs` 是两者的时间间隔。间隔不等于静音，可能还有鼻音、辅音或闭塞。此时保护中间的发音，只核新字自己的入口，不排除前字本身可以蓄势。
- 两元音相接，且有同版干声时，`approach.dry` 区分「旧元音内」「跨元音」「新元音内」和「边界未定」。判的是已测滑动 **10%–90% 这段**，端点距字界不超过半步时不强分。只在换字前已回稳时判「旧元音内」；即使曾过 90%，若到新字才回稳，也只说明旧字有准备。`transitions[].owner`（位于 `observed.transitions.sv/dry`）仍按起势位置命名：「旧元音准备」可以跨界，不等于在旧字上已经到达。
- 测量窗在边界两侧各最多 280 ms，只取相邻元音。无可靠过渡时区分「临界窗缺测」和「未确认滑动」；前者包括丢时间戳与低周期性，后者也可能只是完整采样的单帧跳变。沿音程方向首次过 10% 后又退回 10% 以内，不把多次尝试合并为一条可归属滑音；此保守规则也可能漏掉有波动的真实滑音。无干声或元音分开时 `dry` 为 null，不借 SV 补测。
- 若主窗内没有足够的平台，`nearbyPlateaus` 可在相接的两元音内找邻近稳音，补查慢滑。必须是覆盖原窗的同一段可靠干声，10%–90% 仍在原窗内。`windows` 给出实际支撑窗。主窗与补查可以分别回答“未确认”和“支持滑动”。这时保留运动，不强分属于哪个字，也不从入口与回稳时间推算新的控制量。
- 只在没有数值目标、且原本设计为从前字准备上行时，以上证据参与入口判断。真实滑动全在新元音内、交界证据不足或不明确，会提出待核问题。新字低起仍保留实测，不等于独立滑入已证实。锁、短音、非音高转交、明确的数值目标按原有规则优先；没有额外控制量，也不自动改谱。

## 从差距到一条待验建议

`target` 标明元音或谱面依据、承重点、支撑区间和最迟让位时间。短音也能传递反问或催促。检查已有的转折和气息，已有动作达到目标就保留。短音有差距时，可试一处字头或收口，不用长音响应推控制量。连续滑行没有平台时依各段 `trajectory` 判方向，断帧处留空。跨字元音归属未清，先核整个元音。

`decision.pitchContext` 给出原 `pitchDelta` 插值、谱音组内 blick 窗、含端点的点数与相邻点。先核实原值、移动方向和窗外形状，原线完整保留作 A。原有音高线不妨碍核对获准的力度和咬字。咬字转交的 `phoneWindow` 显示完整音素，`window` 才是本次核对范围。提前辅音超出范围时，越界部分只作参照。

只有已确定需要比较的实唱动作，才填写数值目标。下面的区间只是输入格式示例。

~~~json
{"goal": {"metric": "endCents", "range": [-60, -40]}}
~~~

范围是本次要核对的**实唱动作**，不是曲线值。支持 startCents、endCents、settleMs、peakToPeakCents。gap 只到最近边界。无目标范围不反推参数。

| 结论 | 下一步 |
|---|---|
| 保留 | 已达目标，或暂不能判定唯一重心，或只需核对其他维度。保留当前音高。 |
| 待测 | 缺可靠平台、指标、同版响应或出现调音疑点；核对 decision.question。 |
| 受限 | 选区、共享、锁、已有控件、冻结或相邻起声有风险。先查 blocks，不清线、不换组。 |
| 建议 | 一个同条件、局部、可撤回的验证假设。不是可执行点列或已验证的听感。 |

只有需要最后一类时才提供以下证据，缺少时不要补造：

1. 数值建议需要同版快照。直接调用 capture.lua 时可传 args.version；旧快照没有版本字段时，先独立核对实际工程版本，再把文件的 SHA-256 固定为作业的 captureSha256（PowerShell：Get-FileHash -Algorithm SHA256 -LiteralPath groups.json）。摘要只确认文件没变，不能证明工程身份；换版后不可沿用。
2. frozen 是不重复的名称数组，例如 ["pitch"]，不能写成字符串。score 只保护谱音。locked 明确为 false、exclusive 为 true 表示已另核上游未锁和未采集轨也无共享，reference 完整照抄目标 music[].ref（track、id、offset、first、last）。快照中已知冲突不能靠声明解除。
3. voice 给出 profile 固定路径、bankId、revision、bank、response ID、conditions、control 和当前回读 baseline。身份及背景取自独立核对，不从响应反填。conditions 对应[校准协议](../.agents/skills/sv2-voice-calibration/references/profile.md)中除 midiRange 外的所有条件，context 以“起句：”“上行：”“下行：”或“同音：”开头。只读固定条目，不扫描、补测或更新档案。
4. 声线实际继承时查 tracks[].mainVoice，否则查组 voice。若有非零模式，还要在两端 conditions.modeParams 中列出对应模式及三轴回读，并采集相应 vocalMode_名称 曲线。缺轴值、缺有效继承源或已有局部模式变化时待测。普通指标仅 pitchDelta / cents，颤深仅 vibratoEnv / ratio，后者须核实整个元音窗的采集值。control 还须指定 axis=pitch、scope=local。
5. 仅用非示例 v2 单因素 validated 响应。metric.method 为 sv2-f0/v1、单位 cents 或 ms。独立试验和留出报告的相对路径按仓库根解析；两份 JSON 均须能核对 window、readback 和 sideEffects，试验还要有 A、A2、B，留出要有 actualDelta。旧材料不足时保留待测。[虚构输入](../tools/tests/test_vocal_design.py)见 Fixture.response 和 write_reports。
6. 检查 A/B/A2、分辨率、留出方向与容差、音高中心及下字副作用，只在可辨别的相邻两档内插值。多组同轴档位有歧义时不选。若获准做试验，仍须走既有调声协调流程，按同一元音、原工程秒与尺度复测；方向相反、未超同版波动或牵动邻字就撤回。不得据此自动修改工程或替用户确认。

## 离线复查

~~~powershell
python -B -X utf8 -m unittest tools.tests.test_vocal_design tools.tests.test_f0_gestures
python -B -X utf8 -m unittest tools.tests.test_pitch_editing tools.tests.test_score tools.tests.test_phrase_review
~~~

- [动作夹具](../tools/tests/test_f0_gestures.py)：原换音 64 ms、30 音分、68 ms；原 5 Hz 与独立延后 5.5 Hz，误差上限 0.1 Hz。闭塞、短音、断帧、单次下坠、直音和只有响度变化不报持续颤音。
- [贯通验收](../tools/tests/test_vocal_design.py)：同句只换意图，不改观测；验证达标、缺测、错库、越界、已有控件及制作锁。曾把 5 ms 网格的单帧跳变误认成 4 ms 滑音，已转成回归反例，不算独立留出。
- Holdout 四条预标乐句：主事件命中 2、误报 0、漏报 0、主动保留 2。另两条下行分别始于旧元音和新音节，归属与方向均命中；无重复入口或尾坠，锁定时均不建议动作。这是小样本条件检查，不代表真实歌曲准确率或听感。
