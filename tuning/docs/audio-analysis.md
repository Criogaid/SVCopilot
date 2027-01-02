# 音频分析脚本

`tools/audio/` 下的脚本输出测量结果，通常用 `tuning/.venv` 运行。`-o` 只写新文件，省略时写到标准输出。要比较哪一版在一句里换了重心，先读[逐句对照演唱语气](prosody.md)。要找两次导出在什么地方不一样，先查 `changes`。每个版本配自己的音频、分组和音素表，见[准备材料](phrase-review.md#准备材料)。

按谱面测量的 `--range` 使用工程秒，区间导出的 WAV 用 `--origin` 标明文件零点对应的工程秒。`crepe_pitch` 和 `reference_prep split` 的 `weakLead.range` 使用文件秒。换算时只加一次对应文件的工程起点。声学分句保留换气音符 `br` 和至少 0.25 秒的停顿。

输入为单声道或双声道，采样率不限。`frame_features` 和 `crepe_pitch` 输出逐帧数据，用法见各自的 `--help`。 `frame_features` 只创建新文件。它保留原有 44.1 kHz 亮度标尺，取原始声道平均或左声道后直接转换，不绕经 48 kHz。

`common.load`、`Clip.cut` 与乐句复核先减文件或片段原点，再将左右端点量化到最近的采样（半帧向后），区间左闭右开。读取不对缺失区间补零。分组测量使用[原谱和可见区间](score-analysis.md#采集坐标与工程时钟)；`pitch_gesture` 和 `diction` 不把被裁掉的音头判为延迟，相关 `scoreOffsetMs` 留空。被裁掉的收音也不能作为句尾下滑的依据。

`voice_features`、`voice_timbre`、`pitch_gesture`、`blend` 和 `crepe_pitch` 都用 CREPE 测音高，网络输出按预处理后的帧缓存在 `.cache/crepe.sqlite`。只复用内容相同的帧。截取位置、片段边缘的补零和重采样都可能改变输入帧。首次测量仍然慢，约与音频等长。几个脚本可以同时启动，相同的部分只算一遍。缓存最多约 1 GB，超出时先删最早的，随时可以整个删掉 `.cache/`。

## 音频窗口与复测

### 同一字切成两段测，稳窗怎么变了

主判断尽量从同一次解码的整条干声按工程秒取帧。若分开跑，先统一文件、原点、帧格、上下文和周期性门限。以下用同一片段对照通常输出与按音高格中心换算的结果，输出文件另取新名。

默认输出仍是逐帧列表 `[文件秒, MIDI 或 null, 周期性]`，不会覆盖原文件。`--bound` 另把该列表放进 `frames`，附 `source`、音源全文件 `sha256` 与 `coverage`。后者给出原采样率、总帧数和实际读取的原采样区间 `[first,last)`。末端可能还有模型补齐的中心帧，原表保留，逐字分析时不让它支持下个音。推荐用于跨版本比较。摘要只绑定提供的文件，不证明分离后的歌手或帧生成过程。周期性和门限用同一浮点精度，严格大于才算有声。旧表中的 0.35 不能由保留的 MIDI 推断出更精确的周期性。`--start` 后的时刻从实际读到的文件采样起算，不要把裁片起点再加一遍。

Viterbi 解码的 `--bound` 表还带与原表等长的 `viterbiBins`，保存有声帧抖动、平滑前的选格，无声处为空。用它核对格点跳变被平滑成的短斜坡和确有中间格的移动。选格本身不会补齐断帧，也不能证明歌手做了滑音。普通数组、旧表和 Python 的 `leaps` 没有这列，沿用可用的频率证据。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m tools.audio.crepe_pitch Lead.wav usual.json --start 15.36 --end 20.48
.venv/Scripts/python.exe -B -X utf8 -m tools.audio.crepe_pitch Lead.wav centers.json --start 15.36 --end 20.48 --bin-centers
```

[torchcrepe 的 Viterbi 解码](https://github.com/maxrmorrison/torchcrepe/blob/master/torchcrepe/decode.py#L53-L78)先选音高格，随后在[换算频率](https://github.com/maxrmorrison/torchcrepe/blob/master/torchcrepe/convert.py#L10-L21)时加入随机抖动。即便固定种子，片段起点不同也会让同一帧用到不同的抖动值。`--bin-centers` 仅把第二步的频率改用 [CREPE 的固定格点](https://github.com/marl/crepe/blob/master/crepe/core.py#L88-L109)，沿用相同的 3 帧频率平滑、周期性中值和门限。JSON 仍为 `[秒, MIDI 或 null, 周期性]` 的数组，需另记使用的模式。Python 接口为 `crepe_pitch(..., bin_centers=True)`，不可与 `leaps=True` 同用。上游仍会消耗随机数。

每格相隔 20 音分，固定格点会产生台阶和看似平稳的段落。只用来查结论对抖动是否敏感；不要按新窗改动旧报告、声库档案或判据。即使输入帧一致，512 帧一批的 Viterbi 路径也可能随两端上下文而变化。偏半帧的两次截取不能直接配对。若两种读数影响是否调某个字，回到同窗看音高走势、辅音与伴奏拍点。

`common.read_window` 保存一次分析所需的原采样率、原声道、只读 float64 数据。`Window.clip()` 在原区间裁过后转 48 kHz 双声道；CREPE 仍从原声道取均值，按文件秒分别 `round` 两端，独立重采样至 16 kHz。若 48 kHz 末端向上取整，多读的尾帧只给音高，不进入片段滤波。母带真峰值和立体声使用原采样率，粗混开启遮蔽时复用全曲总混的切片。需要改采样时自行 `copy()`。

音高补测可以共享同一个 `Voice` 的原始窗口，不能把另一路音源的新数据接到它的旧曲线上。复用前核对规范路径、文件身份、大小和时间戳；窗口之外按原方式单读。没有常驻 PCM 缓存，换版后新建 `Voice`。若在同一文件上原地改写还保留全部元数据，不能依靠文件属性识别，应丢弃旧窗口。CREPE 磁盘缓存仅保存网络输出，`leaps`、周期性门限和后处理每次重新计算，未通过的帧仍留空。`voice_estimate` 不加载测量模型，`words` 到识别前才加载对应依赖。

`.venv/Scripts/python.exe -B -X utf8 -m tools.tests.measure_audio_cost` 复测两条帮助命令的独立进程启动中位数。加 `--model` 在临时目录用本机 `torchcrepe` 和合成信号比较空库、热库的读盘次数、耗时、有效帧和报告。Windows x64 上同时列出进程累计峰值工作集，非单函数分配量；不比较不同机器的绝对秒数。测试不用用户歌曲，不下载模型，也不写入日常缓存。

## changes：两版哪里变了

```powershell
.venv/Scripts/python.exe -X utf8 -m tools.audio.changes A.wav B.wav
.venv/Scripts/python.exe -X utf8 -m tools.audio.changes A.wav B.wav --groups A.groups.json --phones A.phones.json --track 主旋律
```

逐采样比较同一条轨或总混的两版，不用事先知道改了哪里。一首四分钟的歌约 2 秒。两份音频须从同一工程秒开始，采样率相同。

| 字段 | 内容 |
|---|---|
| `seconds` | 两份音频各自的起止工程秒，长度不同时只比较重叠部分 |
| `identical` | 长度和每个采样都相同 |
| `changes` | 各变化段的工程秒 `start`、`end`，给了音素表时附上歌词 |
| `differencePeakDb` | 两版之差的峰值 |
| `levelDb`、`bandsDeltaDb` | 该段两版的电平，以及各频段的变化（B 减 A） |
| `changedSeconds`、`outsidePeakDb` | 变化段的总长，以及其余部分残留差异的峰值 |

- 差异峰值超过 `--threshold`（默认 −80 dBFS）才算变化。没改过的部分重复导出也可能留下 −95 dBFS 左右的差异，所以 `identical` 为假不等于有实质变化。
- 变化段比改动的范围大：改一个字，宿主常把前后一两秒一起重新合成。
- **波形变了不等于声音变了。** 实测有一句没改过任何参数，重新合成后差异峰值达 −13.5 dBFS，电平却相同，频段差在 0.25 dB 以内。要连 `levelDb` 和 `bandsDeltaDb` 一起看，听感仍由人判断。

### A2：三个文件一起查，不减掉同版差异

~~~powershell
.venv/Scripts/python.exe -B -X utf8 -m tools.audio.changes A.wav B.wav --repeat A2.wav --groups A.groups.json --phones A.phones.json --track Lead
~~~

A2 是 **A 的独立重导**，不是 B 的副本。三份文件须同轨、同增益、同原点、同采样率和声道数，先核对各自工程和设置；工具能拒绝复用同一文件，不能证明另存的波形来自哪次合成。默认不自动移位、归一化或扣除差异。若只有 B 的重开版，可把 B 和它的重开版作为 A、A2 对照另一版，注意此时主报告的差值方向也随之改变。

不加 `--repeat` 时仍是两版比较。加上后，顶层所有字段（含 `identical`）仍只描述 A 与 B。另看 `repeat`：

- `range` 是三版实际共同覆盖的工程秒，`sampleRate` 是原采样率。`tailSamples` 分别列出所选范围内各版未参与三方比较的尾长，单位是采样时刻数，不乘声道数；没有比较的部分不能说相同。
- `runs` 在原始采样上独立检验 `A/B`、`A/A2`、`A2/B`，`pairs` 列出峰差严格超过 `--threshold` 的组合。每 10 ms 一帧，相邻且标志相同才拼起来，**不套用 `--gap`**。区间左闭右开，末帧不补零，非整步按实际采样边界。不同于顶层两版分析使用的 48 kHz 网格，非 48 kHz 文件可能出现不同的阈值结果。
- `sameSampleTimes` 是同一采样时刻至少有一个**相同声道**三对同时越阈的次数；有无这种重合也会分段。三对都列出但计数为零，可能只是同帧不同采样或左右声道的变化。不能把三组阈值判断当作可传递的相等关系。

例：A 与 B 都和 A2 有差，但 A、B 之间未越阈，不能把 A2 当标准答案。若前后两处仅 A/B、A/A2 越阈，中间还有 A/B、A2/B 越阈的一个字，合段后再做差可能抹掉这个字。先按 `runs` 定位，再看原电平、频段、工程差异与音素；已知短窗可用 [phrase_review](phrase-review.md) 核三对。**同版也出现过，不是忽略候选差异的理由。**

### 把一句里的变化拆到字内

当音素表相同、总电平接近，却怀疑力度落点变了，用 `--focus` 重复指定短窗。每个窗都要落在共同音频和选区内。先看包含前字和后续接唱的一段，再把声母、元音起中尾或字后的疑点各列一行。窗由实际问题决定。

~~~powershell
.venv/Scripts/python.exe -B -X utf8 -m tools.audio.changes A.wav B.wav `
  --range 2 3 --focus 2.20 2.27 --focus 2.27 2.49 --focus 2.49 2.55 `
  --groups A.groups.json --phones A.phones.json --track Lead `
  --b-timing B.groups.json B.phones.json --repeat A2.wav --repeat-kind resynthesis `
  -o checks/entry.json
~~~

- `focus.sources` 按 A、B、A2 分别记录音源文件和 SHA-256。两份时间表须来自各自同一批导出。提供 B 表时才能在 B 视图看到音素，A2 不借用。标签按谱面起点 blick、歌词、符号、音素实际起止工程秒排列。只标出与当前窗有交集的音素。数据有摘要不代表用户批准或验证了导出来源。
- `repeatKind` 是调用者声明。只重复输出或重开但沿用缓存填 `export`，已独立重新合成才填 `resynthesis`，不确定就省略。用 `B-A`、`A2-A`、`B-A2` 同窗看方向。候选相对两次基线的差值若反号，应复核归因。相同方向仍需看邻字和其他条件。一个 A2 无法估计变动分布。
- `rmsDb` 是整窗电平。`thirdsDb` 仅在每段至少 20 ms 时保留首中尾电平。静音不报虚假的分贝差。`highDb` 是 2–5 kHz 能量，至少 10 ms 且采样率不低于 10 kHz。短窗频率分辨率有限。`strongest5ms` 和 `strongest60ms` 给出 5 ms 和 60 ms 最强窗的起点与电平。前者容易突出辅音或个别脉冲，后者便于查连续支撑。窗口不够长时留空。`lastEquivalent` 是约 0.005 dB 内并列强窗的最晚起点。平稳音可能全程并列，不能当作唯一重音或辅音实际爆破点。
- `energyCenterMs` 把每个采样的声道平均功率当权重，给出能量集中位置相对**本窗实际起点**的毫秒数。窗短于约 5 ms 或接近数字静音时留空。用同一声部、同一窗口和 A2 判断重心有没有挪。匀强长音和中间静音的对称双峰都可落在中点。先查辅音和尾气是否进窗，再结合分段电平、音高和节拍解释，不能据此推算元音起点或给歌词排重音。
- 有已确认的单声部干声时，可加 `--f0 A.json B.json`，有 A2 时再加它的文件，均用 `crepe_pitch --bound` 取得。每行给工程秒、MIDI 或空、周期性、从该时刻开始 10 ms 的电平。该短窗只用于核实声音支持，并非模型感受野。周期性须大于 0.55，短窗越过所选范围或已知的实际裁片末端、低于数值底噪时留空。旧表 `f0Coverage` 为 `null` 时裁片范围不明。先查 `expected`、`valid` 和 `samePitchGrid`，不同格点不逐帧相减。看原测滑行方向另用 `pitch_gesture`。分离主声用 [prosody](prosody.md) 核查，不能把总混当独唱。
- 例如某辅音标注窗的整体电平变强，把前段和爆破附近分开量，若只在前段有变化，检查前一元音是否延长。对比波形、频带、实际起音和后续元音，再决定是否改辅音。

共用的功率谱按声道分别计算后合并功率。相邻半窗交叉覆盖，归一化各采样的窗平方权重。开头和末尾各自镜像，不把两个端点拼在一起。默认频点总功率等于实际区间均方。声库 `voice_response.share` 测稳态频带比例时单独让边缘渐弱，避免人为边界掩盖弱谐波。短窗仍需移动边缘复核。与旧工具的报告比较时，两侧同法重算。

## deliver：交付前核对

用于[工作室混音交接](studio.md)时，`binding` 记录完整导出的工程零点及保存工程、各分轨和总混的文件摘要。已有报告缺少该字段仍可单独查阅，但不作为新工作室的同版绑定。已有整批导出可用 `tools.audio.studio rough` 按声部和乐句离线核对；母带测量用 `tools.audio.studio meter`，二者均不启动宿主。

有接话的工程可在 `rough` 加 `--calls`，分别查各条 `call` 轨的电平与相对伴奏的差值。配合 `--mask` 还可比较仅伴奏和加入其他人声时的遮蔽，见[工作室分层复核](studio.md#整合粗混和-mix-prep)。

```powershell
python -X utf8 -m tools.host start output/song/host.pid
.venv/Scripts/python.exe -X utf8 -m tools.audio.deliver output/song/host.pid output/song/新版.svp output/song/renders/新版 新版 --old output/song/旧版.svp --old-report output/song/旧版.deliver.json --old-root output/song -o output/song/新版.deliver.json
```

上述命令适用于已获准重开工程的交付复核。在专用宿主中重开指定工程，保持其打开，再由工具另起导出宿主，从零合成并输出 48 kHz 双声道 32 位浮点分轨和总混。导出宿主做完即关，工作宿主仍在。单纯导出没有切换工程或另存授权。`--save` 仅用于获准另存的工作宿主和新路径。不要覆盖已有工程和试听文件。

`--old-report` 核对旧工程、导出零点、实际分轨和已声明的采集表。旧工程与报告公共目录未覆盖所有旧文件时，用 `--old-root` 明确歌曲目录。只有旧导出目录时可把这两项换成 `--old-audio output/song/renders/旧版 旧版`。此时 `source=declared`，需要先核实旧工程、轨名和整曲零点。空格、下划线或大小写冲突时换用明确清单。不要拿局部导出来冒充从零开始。

工程内逐字匹配轨名。通过文件名认轨时才按 Windows 的大小写规则和宿主的空格替换处理。报告键 `mix` 专属总混，文件后缀是 `MixDown`。例如 `Mix` 可以作为一条人声，`mix` 会与报告冲突。另有 `MixDown` 轨时不要与总混同名导出。`Session.render` 不指定 `tracks` 时无法从概览分辨导出开关，会预先核对全部轨名。只导总混可明确设 `tracks=[]` 和 `mixdown=True`。

要查某个字的起滑、弱尾或落拍，可以在同次导出加 `--capture PREFIX`。下面的命令保留前缀中的点号。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m tools.audio.deliver output/song/host.pid output/song/新版.svp output/song/复核版 Mix --capture output/song/实唱.2 -o output/song/复核版.json
```

实际导出宿主重开工程，合成就绪后先采集，再用同一会话渲染。这里会新建 `实唱.2.groups.json` 和 `实唱.2.phones.json`。前者含组、谱面和计算音高，后者给合成音素边界。报告的 `capture.tracks` 列出入选的人声。`capture.groups` 与 `capture.phones` 各记录 `path` 和 `sha256`，与同一报告的工程和零点配对。`binding.files` 仍只标识 WAV。计算音高与音素表不能代替干声波形的实际测量，旧版 WAV 也不能借本次采集证明边界相同。

范围以导出轨道为准，跳过伴奏和空轨，采集其中非空的普通组，组内静音仍应看快照。没有可采人声、入选人声的主组含音符、两表已有其一、与日志或报告重名，都会拒绝这次采集。采集失败不继续渲染。写出中途失败时保留已经生成的文件，换新名称复核。省略 `--capture` 时沿用原流程。

| 字段 | 内容 |
|---|---|
| `project`、`media`、`files` | 工程、伴奏和各导出文件的完整路径，`files` 附时长、格式、峰值及其位置、超过满刻度的时刻数（两个声道同时超过只算一次） |
| `silencedTracks` | 没有导出的轨道：静音、被独奏盖掉或没有内容 |
| `mixMinusStems` | 总混减去各分轨之和的残差峰值。总线有处理或漏轨时会变大 |
| `versusOld.projectChanges` | 工程改了什么：`edits` 按轨道和组列出字段与工程秒，`group` 为 `null` 表示整条轨 |
| `versusOld.soundChanges` | 同轨共有范围内的变化段、附近工程改动、采样率、A/B 实际帧数和 `commonFrames` |
| `versusOld.editsWithoutSoundChange` | 同轨两版都覆盖了该工程区间，在比较阈值下未检出波形变化 |
| `versusOld.editsPartiallyCompared`、`editsNotCompared` | 仅部分覆盖或无法比较，含短到没有可比采样的区间 |
| `versusOld.notCompared` | 缺旧版对应轨 |
| `mediaBinding` | `path-only` 只说明原媒体路径。WAV 摘要可核实际导出，不能证明所引伴奏源此后没变 |

- 同会话重复导出可能复用缓存。相同波形只证明这次重复一致。要估计合成本身的变化，给同一工程另做独立重合成并标明条件。在相同工程秒和原增益下，比较两份 A 与 B，也看未改声部。一次对照不能定出通用阈值。
- 变化段的 `edits` 为空，只说明前后 2 秒内找不到已列改动。先核对文件、时钟和工程差异，再比较同版波动。两边都由 `deliver` 导出也不能把差异直接归因于编辑。时间显示或已合并的变化段不能替代逐采样证据。
- 只看工程差异时不需要宿主：`python -X utf8 -m tools.project_diff 旧.svp 新.svp`。它按轨名和组对应，轨道改名会列成一删一增。
- 不替代试听，也不检查咬字、断声等瑕疵。逐字检查用 [words](#words整首逐字检查)，咔嗒声和切断的句尾用 `voice_events`。

## voice_features：干声

```powershell
.venv/Scripts/python.exe -X utf8 -m tools.audio.voice_features A.wav --range 41.35 41.77 --compare B.wav
```

不给音素表时，`--range` 应只含一个持续的元音。给了 `--compare` 时输出 `A`、`B` 和 `delta`（B 减 A），两份音频须从同一工程秒开始，且音符时间一致。

| 字段 | 内容 |
|---|---|
| `rmsDb`、`peakDb` | 电平与采样峰值，0 为满刻度 |
| `bandsDb` | 各频段占总能量的分贝数 |
| `sibilance` | 5–12 kHz 最强的 20 ms：`relativeDb` 相对整段电平 |
| `consonant.relativeToVowelDb` | 元音前的辅音相对元音的电平 |
| `midi`、`voiced` | 音高中位数，以及测得到音高的帧所占比例 |
| `dip` | 元音中间最深的电平塌陷，取相对前后两侧较低一侧的分贝数 |
| `roughness.amplitude` | 25–150 Hz 的响度起伏：`depth` 为相对平均振幅的峰值比例，`rateHz` 为最强的频率，`regularity` 为能量集中在该频率的程度，1 为完全规则 |
| `roughness.pitch` | 同一范围的音高起伏，`depth` 为峰值音分 |
| `vibrato` | 0.5 秒窗口内拟合 3–9 Hz 的正弦：`depthCents` 为峰值音分，`fit` 为吻合程度，`onsetSeconds` 为最早达到一半幅度的窗口起点 |
| `breath.hnrDb`、`hnr2k6kDb` | 谐波与噪声之比，后者只看 2–6 kHz |

- 起伏的频率上限 `topHz` 不超过基频的 0.7 倍，低音测不到较快的粗糙声。
- 噪声也会产生不规则的音高起伏，`regularity` 低时先看 `breath`。粗糙声和快速颤音同样会拉低 `breath`，它不等于气声量。
- `vibrato.fit` 低时，`rateHz` 和 `depthCents` 没有意义。元音不足 0.5 秒时 `vibrato` 为 `null`。
- 分离出的人声带残留，和声也会混进来，粗糙度与 `breath` 只宜在宿主导出的干声上比较。

## voice_timbre：音色

```powershell
.venv/Scripts/python.exe -X utf8 -m tools.audio.voice_timbre A.wav --groups G.json --phones P.json --track 名 --range 41 46 --compare B.wav
```

参数与 `voice_features` 相同，只量元音。

| 字段 | 内容 |
|---|---|
| `alphaDb` | 1–5 kHz 相对 50 Hz–1 kHz 的能量，越高越亮 |
| `h1h2Db` | 第一谐波减第二谐波。未去除共振峰的影响，只适合比较同一元音、同一音高的两版 |
| `sprDb` | 2–4 kHz 最强谐波相对 2 kHz 以下最强谐波，即歌手共振峰一带的强弱 |
| `cppDb` | 倒谱峰突出度，噪声越多越低 |
| `subharmonic` | 二分之一、三分之一基频处的分量相对整数谐波的电平（`halfDb`、`thirdDb`），以及高出邻近底噪多少（`…AboveFloorDb`）。明显高出底噪才说明有周期成倍的粗声 |
| `resonances` | 频谱包络的峰，元音的共振峰在其中。`gapHz` 为该处谐波采样点的间距，真实位置可在其中任意处 |
| `envelopeDb` | 1/3 倍频程的频谱包络，已去掉音高的影响 |
| `distanceDb` | 只在对比时给出：两版包络去掉总电平差后的均方根差，0 为音色相同 |

- 谐波间距超过 250 Hz 的峰不列出。音高在 250 Hz 以上又没有颤音或滑动时，`resonances` 常为空，这是测不出，不是没有共振峰。
- 合成元音上，列出的峰误差通常在 50 Hz 以内；相距 400 Hz 左右的两个共振峰可能并成一个。
- `halfDb` 很高且 `h1h2Db` 也很高时，多半是音高测高了一个八度，先核对 `hz`。
- 重复导出的 `distanceDb` 为 0。同一元音移高 3 个半音约为 3 dB，共振峰整体移 10% 约为 7 dB。
- “闷在喉咙里”“嘴没张开”不等于不够亮。《無限灰》同一段副歌里，被这样批评的版本反而更亮，`h1h2Db` 更低，数据见 [voice_levels](#voice_levels工程里用了多少张力与气声)。继续往亮里加，方向就反了。
- 只在音符相同的两版之间比亮度。不同声部的元音和音高不同，原始数值的高低会误导。

## voice_levels：工程里用了多少张力与气声

```powershell
python -X utf8 -m tools.voice_levels 我们的.svp 参考.svp
python -X utf8 -m tools.voice_levels 我们的.svp --track 主唱 --groups
```

只读 `.svp`，不启动宿主，也不需要 `.venv`。每行一条 JSON，默认列出会出声的轨，`--track` 只看一条，`--groups` 逐组列。

`singer` 取有可见音的引用上的歌手名，空名回退到主引用。混用时整轨 `singer` 留空，`singers` 分列名称，`trackSinger` 可核主引用。空名仍可能是未知。这里按名称归并，同名不同版本、语言或后端无法区分。选声库档案前核对同版引用与 `sv_list_singers.installed` 的身份。`notes` 含可见的 `br`，`seconds` 是可见谱面起止。统计跳过静音音与整音裁掉的部分，跨速度变化按工程秒加权。

- `levels` 的每一项是 `[平均, 低, 高, 占比]`，为组级值加曲线值，按音符时长统计。低和高是第 10 和第 90 百分位，占比是离开默认值的时长比例。占比接近 1 是整段都在用，很小是只在几处用。全程停在默认值的参数不列。
- 声线模式取音色轴。组设为继承时用轨道的表。
- `pitch` 只看手绘的 `pitchDelta` 和音高控件：`drawn` 是画过的音占多少（偏离满 5 音分才算），`cents` 是这些音偏离幅度的第 25、50、75 百分位，`under50` 是其中不到 50 音分的比例，`controls` 是控件个数。控件数是保存量，不能证明它在可见段起效。没有可列的手绘偏差但保存了控件时另看 `storedControls`。
- `trackVoice` 是轨道主引用自己的非零设置。它只计入直接写在主组里的音符，其他组不加；宿主会不会把它叠加到其他组，没有核对过。
- 曲线按直线插值。与宿主采样的曲线逐点比过（6130 点），95% 的点张力、气声差不到 0.002，声线模式差不到 0.14。手绘音高的汇总与宿主采样一致，三次插值的组低估约 3%。
- 不支持 Synthesizer V Studio 1 工程和有同名轨道的工程。

AVER AI 2 唱《無限灰》副歌时，几版设置、实测音色与用户评价的对照。前三列是整条副歌轨的平均；后两列是第一段副歌里七十多个相同元音与 62 版之差的中位数：

| 版本 | 张力 | 气声 | Powerful | `alphaDb` | `h1h2Db` | 评价 |
|---|---|---|---|---|---|---|
| 42 | 0.21 | 0.11 | 39 | −2.7 | +3.0 | 调得很好了 |
| 52 | 0.38 | −0.06 | 84 | +2.8 | −4.6 | 像舌头捋不直（整段还加了 `mouthOpening` 0.19） |
| 62 | 0.33 | 0.01 | 74 | 0 | 0 | 已经很棒了 |
| 75 | 0.57 | −0.12 | 99 | +4.0 | −2.7 | 压得太死、声音全在喉咙里 |

受认可的 AVER 参考《花になって》张力和气声都是 0，力量来自平均 65、占比 0.86 的 Powerful 曲线。这些只说明先查哪里，不能当门槛：只有一首歌，几项又是一起变的；《ザムザ》里张力 0.20 加 Powerful 的一版，也胜过张力 0 加 Calm 的一版。

手绘音高同样先看画得多浅，再看画了多少音。下表除《花になって》外都是我们自己的版本：

| 版本 | `drawn` | `cents` 中位 | `under50` | 评价 |
|---|---|---|---|---|
| 《ザムザ》FullPitch，星尘主唱 | 1.00 | 22 | 0.91 | 听者：调整太多，衔接太圆滑太美声，不如没画过的第一版 |
| 《無限灰》72，副歌 | 0.99 | 62 | 0.38 | 太拘泥于数据和原唱，放不开手脚；此前用户多次要求精调全曲曲线 |
| 《プロポーズ》，AVER | 0.95 | 48 | 0.51 | 太形式化，没有张力 |
| 《春雷》bold | 0.44 | 81 | 0.32 | 到处加滑音 |
| 《花になって》f4694，Main | 1.00 | 243 | 0.07 | 用户最认可的 AVER 参考 |

- 画满全曲本身不是问题。SV2 社区工程里画过八成以上音的有 34 份，`cents` 中位最低 114，多数在 140–260。
- 浅而满的曲线多半是在校准，不是在表达。《無限灰》72 版主要照原唱录音逐帧调整，画了一万多个点，单音中央偏离谱面的 P90 反而从 93.9 降到 69.2 音分。
- `pitchDelta` 是相对自动音高的控制量。先看这版已有的自动过渡和手绘，再对齐 SV 计算音高、可靠的单轨 F0 与电平。同一条深弯在有声元音和接近无声的收尾，听感可能很不一样。
- 手画的颤音和音间过渡也算进幅度，做法不同的工程不能直接比大小。几版还同时改了别的参数。这些数字只提示先查哪里，不是要凑到的目标。

## pitch_gesture：音高动作

```powershell
.venv/Scripts/python.exe -X utf8 -m tools.audio.pitch_gesture A.wav --groups G.json --phones P.json --track 名 --range 41 46 --compare B.wav
```

必须给出分组表和音素表。每个音从元音开始量到音尾，可能含韵尾。没有歌词的转音音符也单独成行。先看原始连续段和覆盖，再查是否存在稳定段。总混、分离串音和不同字界不能直接拿来判断偏差。

| 字段 | 内容 |
|---|---|
| `scoreOffsetMs` | 元音开始减谱面音头，负数为提前 |
| `f0Coverage` | 元音到音尾 10 ms 网格总帧数 `frames`、补测后的有声帧数 `voiced`、首尾连续缺测帧数 `headMissing`、`tailMissing`。全无声时首尾计数均为总帧数，不能相加。总有声不足 8 帧仍报覆盖，中心留空。首端或尾端连续缺 3 帧以上时，对应起音或收音的偏差和时间留空 |
| `islands`、`used` | 原测各段独立报告。`trajectory` 依时间保留首帧、最高、最低和末帧的工程秒与相对谱音音分，同帧去重。`used` 为原测最长连续段的帧数，等长取靠前段。补测的 `refilledFrames` 只影响覆盖及带 `source=leaps` 的候选折返 |
| `middleCents`、`centerCents` | 前者是中段相对谱面的中位数，后者必须有连续平台支持。没有平台时仍能描述方向，但断帧、短音、颤音和持续滑行都可能没有平台 |
| `islands[].edgePlateau` | 若短直音与更长的颤音相隔超过 25 音分（按颤动全幅算），局部窗和高度单列，整字中心与依赖它的进入、收音留空。先查它是进音时停了一下，还是尾部换了位置。颤音的边缘遇到突出起落时，只尝试一次排除异常边缘后按原要求复查周期与拟合 |
| `islands[].quantizedPlateau` | 表面直音可能只是缓慢滑过某个音高格。`stepSeconds` 给相邻三次近等距换格的时刻，`binStep` 给方向。只使用相连有声段做反证，不增加本字帧数。截取恰好只剩一个格时仍可能保留局部平台，须连同前后元音复查 |
| `startCents`、`settleMs` | 起音离中心多远，多久后稳定。负数为从下方滑入 |
| `endCents`、`leaveMs` | 音尾离中心多远，提前多久离开中心。负数为滑落 |
| `joined` | 是否与后一个音相连。相连时，音头和音尾的偏离多半属于音间滑动 |
| `bends` | 音中间离开又回到中心的短促动作（30–300 ms）：时间、最大偏离和宽度，翻音和转音都在其中 |
| `transition` | 与前一个音之间的滑动：`fromCents` 为前音减本音，`glideMs` 为走完 10%–90% 的时间，`midpointMs` 为中点相对元音开始，`overshootCents` 为越过本音，`preparationCents` 为离开前先向反方向的偏移 |

- 在连续段里找至少 60 ms、全幅不超过 14 ct、首尾差不超过 6 ct 的局部窄窗。检查相邻窗是否仍在同向漂移，跳过与已确认颤音重叠的部分。长时间缓慢下行也可能一度接近谱音。参看 [首个近谱窗与主平台](vocal-design.md)。
- 没有独立音素的 `-`、`+` 需要同组元音确实延入。空白、闭塞或缺帧另起连续段。音素表里一个空隙即使短于帧距，也不能用两边的周期性把它补成连续演唱。
- `islands[].periodicitySummary` 和 `blend` 的 `platformPeriodicity` 分别统计原测连续段及实际稳音窗。看默认门限和严格高于 0.55、0.60 的帧数，判断门限变化会影响多少证据。保留的帧不一定相连。补测时看 `originalF0Coverage`，不要用补测后的 `f0Coverage` 为原测背书。缺少周期性的历史输入留空。
- 两个确认中心相差不到 80 音分、起止裁切、遇到休止或已知清辅音、缺测、直接阶跃，或 10% 到 90% 间没有实际采样时，不报可量的 `transition`。音素集不同或清浊边界有疑问时，核对声谱。
- 声学检查识别宿主 `xsampa:` 前缀，保留原标签。词内有时长的已知清辅音会截断 F0 连续段，包括短于采样步长的闭塞。`transition` 只用前字末段和新字首段的相接稳音。长字在闭塞后另有元音时，整字 `centerCents` 可能指向较长的后段。不要把两个中心混用。日语识别模型可处理的标签范围不随此前缀扩展。
- 三帧频率均值能把一次跳变抹成十几毫秒的坡。仅有两个中间帧且正好符合这类平滑结果时，干声不认作可量的滑音。重复的等间隔 CREPE 音高格也可能把一段慢滑伪装成几个短平台。保留原测时刻和极值，结合 SV 计算帧、频谱及邻音判断。
- `bends` 要有相近高度的稳定段作前后参照，候选离开后回到原中心。连续摆动单看每一个峰不算多次转音。规则颤音另见 `islands[].vibrato`，未识别出周期仍可能有颤动。
- 浊辅音自带的音高下沉也会算进 `startCents`、`transition` 和 `bends`，不一定是有意的唱法。

## diction：咬字

```powershell
.venv/Scripts/python.exe -X utf8 -m tools.audio.diction A.wav --groups G.json --phones P.json --track 名 --range 41 46 --compare B.wav
```

必须给出分组表和音素表，只支持日语音素。

`diction`、`words` 和 `reference_prep phonemes` 按日语识别模型的词表对齐。SV2 把同一音符内的「ん」写作可选韵尾 `-N`，识别时只将这个精确符号映射到 `N`。例如「めんね」的 `m e -N n e` 按 `m e N n e` 评分，后面的辅音 `n` 另占一个位置。采集数据、`diction` 的原音素拼写和时值保持原样。参见 [SV2 音素表](https://resource.dreamtonics.com/sv230b1_phoneme_changes.html) 与 [识别模型词表说明](https://huggingface.co/air-air/japanese-hubert-base-phoneme-ctc-v4-ONNX)。

同一个模型标签无法区分独立成拍的 `N` 和依附元音的 `-N`，时长需查音素边界。原先跳字的句子恢复连句评分后，邻字的分数也可能变化。对照时用同一版本工具重测两边。其他未知音素仍会让 `diction` 拒绝该请求，`words` 则跳过所在的字。

| 字段 | 内容 |
|---|---|
| `clarity` | 每个音素听起来是它自己的可信度，0 到 1。与换成其他任何音素、或没有这个音相比得出 |
| `rivals` | 与 `clarity` 逐个对应，最像的另一种听法。空字符串表示像是没有这个音 |
| `consonantMs` | 元音前的辅音长度，取自音素表 |
| `scoreOffsetMs` | 音素表里的元音开始减谱面音头 |
| `onset.halfMs` | 500–1500 Hz 的幅度升到一半的时刻减谱面音头。按声道滤波后合并功率，只给出起音线索 |
| `onset.riseMs`、`riseDb` | 从一成升到九成所用的时间，以及升幅（最多记 60 dB） |

- 整句一起算概率，不需要先切分音频。两分钟的副歌约 7 秒。故意标错的 56 个音素中有 52 个低于 0.5，46 个指出了实际唱的音；标注正确的 182 个中有 17 个低于 0.5。
- 误低集中在连唱的同一元音（「をおも」）、长音、清化元音和句尾。先看两版之差，再去听低的地方。
- 元音连着唱时，无明确再起、升幅不足 6 dB、上升属于邻字或边界裁掉起音，都让 `onset` 留空。字头已站稳约 20 ms，字腹再强也先查第一次上升。缓入、短音和相连声母有歧义，核对前一元音、闭塞和下一字。不能凭 `halfMs` 指定音素应移动几毫秒。

## words：整首逐字检查

```powershell
.venv/Scripts/python.exe -X utf8 -m tools.audio.words 新版/A.wav --groups 新版.groups.json --phones 新版.phones.json --track 名 --old 旧版/A.wav 旧版.groups.json 旧版.phones.json
```

改完音素、时值或声线后，查有没有字没唱出来，或整段变糊。两版各用自己的分组表和音素表，时值和音素可以不同，按歌词顺序对应。省略 `--old` 时只查一版。四分钟的主唱每版约 15 到 30 秒，可用 `--range` 只查一段。

| 字段 | 内容 |
|---|---|
| `silentVowels` | 相对邻近元音很弱的区间。`silent` 为工程秒，合计 `silentMs`。`belowNearbyDb` 为该元音最响处相对参照的降幅。`alsoInOld` 在旧版未匹配或不能检查时为 `null` |
| `silentCoverage` | `checked` 是有相对电平参照的元音数。`tooShort` 是不足 8 个 5 ms 格的数量。`insufficientNeighbors` 是缺少三个至少 50 ms 参照的数量。旧版见 `versusOld.silentCoverage`。全轨同样弱时不能证明实际在唱 |
| `briefVowels` | 音素表里元音短于 20 ms 的字 |
| `clarity` | 日语音素的 `clarity`（含义同 `diction`）：平均值、低于 0.2 的个数、平均值最低的五句。`skippedWords` 为含其他语言音素、没有测的字数 |
| `versusOld.worse` | 清晰度比旧版低 0.5 以上的音素，`heardAs` 为新版最像的另一种听法，空字符串表示像是没有这个音。音素改过的字只比较各自最不清楚的一个 |
| `versusOld.better`、`comparedWords` | 清晰度高出 0.5 以上的音素个数，以及两版都能比较的字数 |
| `versusOld.sustainPairs`、`sustainDrops` | 可比较的持续音数量，以及新版相对旧版明显变弱的连续区间。`start` 和 `end` 为工程秒，`ms` 为时长。`oldDb`、`newDb` 为同窗双声道 RMS 的 dBFS 值，`dropDb` 为各自扣除起音参照后旧版减新版的中位差，正值表示新版收得更多。 |

- 检查持音时必须传 `--old`。除同词和完整同音素序列外，要求韵核起点相差不超过 20 ms，两边没有切断或同轨音素重叠。只看韵核或独立的鼻音，`n a` 中字头的 `n` 不参与。两版共同区间首尾各避开 30 ms，再分成不重叠的 20 ms 窗，先合并声道功率。两边各用头五窗的中位电平作参照，低于 −55 dBFS 则跳过。之后连续至少四窗相对旧版弱 20 dB 以上且旧版这些窗都达到 −60 dBFS 才列出。
- 例如干声在收尾 200 ms 失去支撑，清晰度分数可能不动。先比较两版的发音、SV 计算音高、实际干声和声部安排，再决定保留哪一版。这个读数不判断声带是否振动，也不能确认是否为误删。刻意渐弱也能触发。整字从开口就轻、短促音或没有配对的字不靠这一项排查。空列表要和 `sustainPairs` 一起读。

- 音素表只说宿主打算唱多久，不说有没有声音。《Fighting My Way》有一版的「かっ」在表里有 130 ms 元音，实际整段比附近低 26 dB，用这个脚本能查出来。
- 先保留全轨 `br` 划分自然句界，再切选区，最后才跳过不评分的事件。`silentVowels` 以低于参照 20 dB、合计至少 40 ms 为线索。自然句尾的短渐弱可免报，选区边缘或识别器跳字不能制造句尾。分句变化本身就会影响整句 CTC 分数，即使音频完全相同。两侧应同法重测并核对波形。CTC 的单声道输入仍可能因相位抵消而失真。
- 整段变糊要看 `clarity.mean` 和 `worse` 的个数。《無限灰》同一段副歌，被听出发糊的一版平均值从 0.71 降到 0.61，`worse` 46 个；另一版听感正常，`worse` 8 个。
- 单看一版时，低清晰度多半是误低（见 `diction`），不要逐个去改。用了がなり等粗糙唱法，`worse` 也会多几个。

## mix_features：总混

```powershell
.venv/Scripts/python.exe -X utf8 -m tools.audio.mix_features MixDown.wav --vocal AVER.wav --backing INST.wav --step 5
```

| 字段 | 内容 |
|---|---|
| `seconds`、`sourceRange` | 同一截窗的工程秒（显示到毫秒）和原文件采样帧区间 `[first, last)`。第 `i` 帧的工程秒为 `origin + i / peakRate`，文件首帧为 0 |
| `loudness` | 以 `meterRate`（48 kHz）计算 BS.1770-4 的整体、最大瞬时（0.4 秒）、最大短时（3 秒）响度与响度范围 |
| `peak` | 在原采样率 `peakRate` 下量采样峰值，并用 4 倍过采样估计真峰值。`peak.seconds` 是真峰值所在的工程秒，`overs` 逐声道数绝对值达到或超过 1 的原始采样 |
| `stereo` | 原采样率下的左右相关系数、左右之差相对之和的能量、右减左的电平 |
| `vocalMinusBacking[].differenceLu` | 人声减伴奏的 K 加权电平，只统计人声出声的完整 50 ms 帧 |
| `commonSeconds`、`frames50ms`、`tailMs` | 共同区间、能放进的完整帧数与末尾未统计的毫秒。尾段不足一帧时，不能按整句无声解释。静音后的滤波余响不构成新发声。人声活动时没有可测伴奏则差值留空 |
| `vocalMinusBacking[].bandsDb` | 各频段的人声减伴奏 |
| `vocalMinusBacking[].backingLouderShare` | 伴奏比人声响的帧所占比例 |

总混和 [studio meter](studio.md) 共用同一套测量。单声道总混（`channels=1`）算响度和左右关系时按左右相同处理，`overs` 对每个原始采样只数一次。双声道同一帧两侧都触顶计两次。对照 `deliver` 的 `overFullScale` 时，后者按帧计数，至少一侧的绝对值严格大于 1 才计一帧。一次触顶本身不能证明波形已削平。

旧版 `mix_features` 报告若没有 `peakRate`，其峰值取自转换后的 48 kHz 双声道，复查削顶时请用原文件重测。

比较人声与伴奏时，分轨须来自同一次导出并带有混音设置。需要相加的多条人声或多条伴奏若长度相差超过 0.1 秒，先核对导出。给音素表时选总混范围内的完整乐句，否则从总混或 `--range` 起点按 `--step` 分段，步长至少一个总混采样帧。即使伴奏提前结束，后面的窗口也会列到总混选区末尾。

各分轨按自己的原采样率核对两端，再在共同区间用 48 kHz 分析。重采样向上取整的尾帧不能补足缺失区间或凑满响度分析块。短句或末段凑不齐 50 ms，或任一分轨未完整覆盖该窗时，该行保留时间和 `issue`，`active` 和电平对照留空。`active=0` 表示已有完整帧但没有检出人声活动。伴奏更响不等于人声被盖住，这一点看 `masking`。

## masking：人声被伴奏盖住多少

```powershell
.venv/Scripts/python.exe -X utf8 -m tools.audio.masking --vocal AVER.wav --backing INST.wav Harmony.wav --groups G.json --phones P.json --track AVER
```

用听觉模型估计人声单独听的响度，以及放进伴奏后还剩的响度。和声也算伴奏时一起列在 `--backing` 后面。不给音素表时按 `--step` 秒分段。

| 字段 | 内容 |
|---|---|
| `sones` | 人声单独听的响度（宋） |
| `lostPhon` | 放进伴奏后少了多少方，每 10 方约等于听感上轻一半，最多记 60。人声本来就几乎听不见时为 `null` |
| `bandsLostPhon` | 各频段分别少了多少 |
| `notes[].consonantLostPhon`、`vowelLostPhon` | 每个字的辅音和元音各少了多少 |

- 按整体响度相当于 75 dB SPL 播放估算，可用 `--level` 改。同一首歌比较各句、各字或两版时才有意义。
- 模型为 Moore、Glasberg 与 Baer（1997）的部分响度。它会高估音乐中的遮蔽，因此按 Ma、Reiss 与 Black（2014）的听音实验把阈值降低 10 dB。没有考虑左右声像分开和前后音之间的遮蔽。
- 音高低于人声基频的频段本来就没有多少人声，`50-250` 损失大是正常的。

## blend：音高与伴奏合不合

```powershell
.venv/Scripts/python.exe -X utf8 -m tools.audio.blend AVER.wav --backing INST.wav --groups G.json --phones P.json --track AVER --range 60 90
```

逐音比较人声与同时响着的伴奏。必须给出音符，`--compare` 等参数与 `voice_features` 相同，两版共用同一份伴奏。 先看 `platformSeconds` 的实际测量范围，两版的稳定窗不同时 `delta` 留空。无可靠结论时读 `issue`。

| 字段 | 内容 |
|---|---|
| `backingTuningCents` | 伴奏整体比 A4 = 440 Hz 高多少音分 |
| `tuningCents`、`nearestMidi` | 平台音心相对伴奏调音下最近半音的余量，以及对应 MIDI 序号。唱错半音也可能接近 0。两版跨过半音边界时给 `delta.centerCents`，不直接相减两个余量 |
| `bestShiftCents` | 这个音整体移动多少音分时，与伴奏泛音的粗糙感最小。半音以内没有最低点时为 `null` |
| `relief` | 移过去后粗糙感减少的比例。接近 0 表示移不移差别很小，此时 `bestShiftCents` 没有参考价值 |

- 粗糙感按 Sethares 对 Plomp 与 Levelt 实验的拟合曲线计算，只反映泛音之间的拍频，不等于好不好听。倚音、色彩音本来就该有张力，蓝调音和滑音也会偏离。
- 取干声主连续段的稳定平台，至少 150 ms。持续滑行、只有颤动没有直声、缺测两侧各自太短时留空。伴奏整体或局部、人声局部合并声道后功率损失超过 10 dB 时，暂缓判断以免跟随残留声。这是测量的保守限制，不能据此判定演唱有问题。 `platform.window` 是首末帧时刻。`platform.audioWindow` 是声音真正参与对照的半开窗口，末端不会越过元音边界去凑够 150 ms。
- 伴奏里若有同旋律的导唱或和声，结果会偏向它们。

## voice_response：声库对参数的反应

```powershell
python -X utf8 -m tools.host start output/calibration/host.pid
python -X utf8 -m tools.voice_sweep output/calibration/host.pid output/calibration/AVER "AVER AI 2"
python -X utf8 -m tools.host stop output/calibration/host.pid
.venv/Scripts/python.exe -X utf8 -m tools.audio.voice_response output/calibration/AVER -o output/calibration/AVER/response.json
```

先让这位歌手在空白工程里用几十种设置唱同一句，再逐音测量每种设置比原样变了多少。`voice_sweep` 约 2 分钟，须用刚启动的专用宿主。`voice_response` 首次约 15 分钟，要有约 15 GB 空闲内存；之后有音高缓存，约 2 分钟。音区越多越久，五个音区首次要按一小时算。

扫描的内容：组级的响度、张力、气声、性别和 `toneShift`，曲线的 `mouthOpening` 和 `voicing`，以及每个声线模式的 50、100 和单独的三个轴。默认在 MIDI 57、66、75 三个音区各唱「かみすての」，用 `--registers` 换音高。另有两条轨作检查：`holdout` 换词、换音高、取中间值，检查插值预测；`combined` 唱同一句，把几项设置叠在一起，检查各项的变化能不能相加。

| 字段 | 内容 |
|---|---|
| `baseline` | 原样时各音区的数值，`noise` 是几个原样组之间的最大差别 |
| `responses[].points[]` | 一档设置在各音区的变化：`[中位数, 最小, 最大]`，对该音区的五个音统计。没列出的指标没有超过波动 |
| `responses[].holdout` | 每个指标在留出句上的 `[幅度在容差内, 方向一致, 检查次数]` |
| `holdout[]` | 逐项的预测、实测和容差 |
| `combined.score` | 叠加检查，每个指标 `[幅度在容差内, 方向一致, 检查次数]`。预测是逐音把各项单独的变化相加。`pair` 为两项，`all` 为五个组级参数全用、有的再加一个声线模式，`same` 为同一参数的组级值加曲线值，与两倍的组级值比 |
| `combined.rows[]` | 每种叠加在各音区的预测、实测和容差，`parts` 是叠加的各项 |
| `misheard` | 比原样多出来的音素误认，`at` 是该句音素的下标。只支持日语 |

指标依次为电平、1 kHz 以上与以下之差（`alphaDb`）、1–2、2–5 和 5–12 kHz 占比、谐噪比、倒谱峰、前两次谐波之差、共鸣移动的半音数（正为上移）、稳定段音高、元音起点、辅音相对元音的电平、颤音深度。前几项的定义同 `voice_features` 和 `voice_timbre`。

- 数值只说明声音变了多少，不说明好不好听。鼻音感之类没有对应指标。
- 最小与最大相差很大时，变化取决于元音，要在实际乐句上再测。
- 预测按档位和音区插值，只适用于同一声库、版本和语种，且其他参数保持原样。
- AVER AI 2 的叠加结果（2.3.1.0，MIDI 51–82 五个音区）：同一参数的组级值与曲线值直接相加。不同参数叠加时，按各项之和估计，落在容差内的指标比例为：两个组级参数 99%，一个参数加一个模式 94%，两个模式 90%，五六项一起 80%。含 Whisper 的两项叠加较差（89%）。五六项一起时，频段占比的变化约为预测的八到九成。换声库要重测。
- 同一参数在不同音高上的作用可能相反。AVER AI 2 的 `tension` 在 MIDI 57 以上加大就变响，在 51 上 +0.3 反而轻约 1 dB。要唱的音低于或高于默认音区时，用 `--registers` 把两端包进去。
- 容差在看留出句之前就写死在脚本里：重复波动和分辨率的两倍、预测幅度的三成，取较大者。

## voice_estimate：一组设置会让声音变多少

```powershell
.venv/Scripts/python.exe -X utf8 -m tools.audio.voice_estimate output/calibration/AVER/response.json loudness=2 tension=0.15 Soft=30 --midi 66 72
```

读 `voice_response` 的结果，按档位和音区插值后逐项相加，几秒出数，不启动宿主。设置要放在 `--midi` 前面，写成 `参数=值`、`模式=百分比` 或 `模式.轴=百分比`。同一参数既有组级值又有曲线值时，先加起来再写。没测过的参数、超出测过的档位或音区都会报错，不外推。

`estimates[].change` 是各音高上的总变化，`parts` 是每一项各占多少，小于分辨率的不列。`holdout` 是这几项设置在留出句上的 `[幅度在容差内, 检查次数]`。

2.3.1.0 用 AVER AI 2 在一首完整的歌上核对过：同一首歌分别按原有曲线、一组轻的和一组重的组级设置导出，与去掉表情的版本逐音比较（471 个音）。

| 指标 | 每个音的误差中位数 |
|---|---|
| 电平 | 0.3–0.5 dB，实际变化 2–6 dB |
| 共鸣 | 约 0.15 个半音，实际变化 0.6–1.1 个 |
| `alphaDb`、频段占比、`h1h2Db` | 原有曲线 0.4–0.6 dB，组级设置约 1 dB |
| `cppDb` | 0.5–0.8 dB |
| `hnrDb`、`consonantDb`、`vibratoCents` | 大体不比猜“没有变化”更准，不要用 |

- 上表用的是 MIDI 57–75 的响应。换成 51–82 五个音区的响应，误差差不多（电平 0.4–0.6 dB）。
- MIDI 76 以上的 37 个音，用补测过 82 的响应，电平误差 0.5–0.6 dB，`alphaDb` 误差 1.1–1.4 dB，预测的变化不明显大于它时不要用。补测只是让工具肯给出这些音的数，准确度和按 75 估算差不多。
- 估算的是一段里各音的中间水平，音与音之间的差别估不出来。按元音分开预测试过，总体没有更准。
- 只用来定起点。写进工程后仍要导出，用 `voice_features` 和 `voice_timbre` 量实际变化。

## voice_events：瑕疵与换气的位置

```powershell
.venv/Scripts/python.exe -X utf8 -m tools.audio.voice_events AVER.wav
```

扫描整条干声，不需要音符，一首歌约 5 秒。可用 `--range` 只看一段。

如需在收音后找再次响起的一小段声音，加上同一版本的 `--groups`、`--phones` 及对应干声的 `--track`。三者一起提供。`--origin` 是文件第一个采样的工程秒。录音、音素表与分组必须同版并且已对齐。

```powershell
.venv/Scripts/python.exe -X utf8 -m tools.audio.voice_events output/song/A_Lead.wav --groups output/song/A.groups.json --phones output/song/A.phones.json --track Lead --range 12 18 -o output/song/releases.json
```

| 字段 | 内容 |
|---|---|
| `clicks` | 孤立的尖峰。`aboveDb` 为它比两侧 15 ms 内的声音突出多少，14 dB 以上才列出 |
| `gaps` | 声音正响着突然变成数字静音。`ms` 为静音长度，`beforeDb`、`afterDb` 为前后 2 ms 的电平 |
| `flats` | 波峰被削平。`count` 为 50 ms 内的次数 |
| `breaths` | 换气的起点、时长和电平。`belowNextDb` 为比之后 1 秒内最响处低多少，之后没有更响的声音时为 `null` |
| `releaseRises` | 仅带音素输入时返回。`gap` 是前字末音素至后字首音素的工程秒，`after` 和 `before` 为前后两个歌词栏。`quietStart`、`quietMs`、`quietDb` 为低谷起点、毫秒数及 RMS。`seconds`、`ms`、`levelDb` 为回升段对应的值。`belowPreviousDb` 为前字最后至多 60 ms 的 RMS 减去回升段 RMS，正数表示回升段较轻。电平单位均为 dBFS。 |

- 检查同轨相邻音节之间的完整间隙。以 5 ms 不重叠窗取双声道平均功率。前字末段至少 −60 dBFS，低谷连续至少 20 ms 不高于 −65 dBFS，随后至少 20 ms 达到 −60 dBFS，回升段比低谷至少高 10 dB。连续 10 ms 低于 −60 dBFS 才划出下一段空隙。单个低帧不足以从持续的声母中截出一段回声。
- 音频需要覆盖前字末段和整个间隙。无下一字的曲末、涉及边界被裁的音素、重叠覆盖、空音素表占用的谱面时间、相邻显式换气或与检测换气重叠的回升不列。音素边界可能与实际擦音有偏差，特别是改过 `leftOffset` 的工程。空列表不能证明毫无余声。
- 这项只报告能量变化。连续变弱的尾音、未降到低谷的回钩、尚未回落便接到新字的声音，都要另看干声和实际基频。复听时带上前字元音及下一字声母，不能从一次提示推断重新发声或判断混音里可闻。

- 列出的只是可疑位置，要听过或看过波形才能算瑕疵。很轻的塞音爆破偶尔会进入 `clicks`；轻的咔嗒声落在齿音里时可能漏掉。
- 分组正好停在最后一个音时，宿主可能把句尾切断在整 0.5 秒处（见 [sv-lua-api.md](../../docs/sv-lua-api.md)），会列在 `gaps` 里。轨道开了混响时尾音不会变成静音，这里就查不到，改用 [phrasing](score-analysis.md#phrasing断句与换气) 的 `cutTails`。
- 句尾元音之后呼出的气也算进 `breaths`。短于 90 ms 的换气不列出。
- 分离出的参考人声有残留和拼接痕迹，只适合看 `breaths` 的大致位置。

## backing_features：伴奏的和声与节奏

```powershell
.venv/Scripts/python.exe -X utf8 -m tools.audio.backing_features INST.wav --groups G.json --chords chords.txt --range 36 54 --plot backing.png -o backing.json
```

拍线取自分组表的速度图和拍号，小节线没对上歌曲时用 `--downbeat` 给出一个小节首的工程秒。没有分组表时用 `--bpm` 加 `--downbeat`（按 4/4 拍），都不给则按半秒分段。`--chords` 用[谱面分析的和弦表](score-analysis.md#和弦表)，拍中间换和弦处会切开统计。

`--plot` 出一张 PNG：和声部分的常数 Q 谱、每拍的上方音级、每拍的低音音级，以及低、中、高三个频段的起音，竖线为拍，粗线为小节首。一次看 15 到 30 秒最清楚。

| 字段 | 内容 |
|---|---|
| `tuningCents` | 相对 A4=440 Hz 的调音偏差 |
| `tempo` | 起音自相关最强的几个速度。倍速、半速和三连音速度常一起出现，不作取舍 |
| `grid.phaseShare` | 一拍分成 12 格，起音强度落在各格的比例，第 1 格是拍点 |
| `grid.peakBeat`、`grid.segments[].offsetMs` | 起音最集中处在拍内的位置，以及每 16 拍相对拍线的偏移。偏移逐段变大或变小说明速度有出入，超过半拍会绕回 |
| `grid.offbeats` | 八分和十六分反拍落在前后两个正拍之间的位置：0.5 为平直，0.667 为三连音。`middleHalf` 是中间一半起音的范围，宽过 0.1 时几种节奏混在一起，`place` 为空。起音不到 8 个时整项为空 |
| `harmony[].tones`、`bass` | C3 以上和 C3 以下的音级，最强为 100，弱于三成的不列。空表示该拍几乎没有和声 |
| `harmony[].inChord` | 和弦表里的和弦音占上方音级强度的比例 |
| `onsets[]` | 起音时间及低（30–150 Hz）、中（150–2500 Hz）、高（5–11 kHz）频段的强度 |

- 它不猜和弦名，也不判断强拍。底鼓落在哪一拍只是线索，小节首以谱面或用户确认为准。
- 音级按泛音模板拟合，低音的泛音会归还给低音，因此与低音同名的上方音常被漏掉，读和弦要连同 `bass` 一起看。底鼓会在低音区留下相邻几个半音的一片，不是贝斯音。
- `inChord` 适合比较两份和弦表，或找出和弦表可疑的几拍，不是正确率。伴奏里的旋律和经过音也会拉低它。
- `peakBeat` 只取最集中的一处，反拍重的伴奏会取到反拍，要与 `phaseShare` 和图一起看。
- `grid.offbeats` 在已知摇摆的合成鼓点上误差不超过 0.01。真实伴奏各段会有出入：《無限灰》全曲十六分为 0.657，抽查五段各 30 秒，三段在 0.65 到 0.69 之间，两段因混杂为空，要用 `--range` 逐段看。《飛行艇》的伴奏十六分音少，全曲都为空，此时不能拿来对照人声。
- 含人声的混音会把人声音高算进 `tones`，先用 `reference_prep separate` 取伴奏。

## reference_prep：参考录音

```powershell
.venv/Scripts/python.exe -X utf8 -m tools.audio.reference_prep separate 原曲.flac 输出目录 --range 30 54
.venv/Scripts/python.exe -X utf8 -m tools.audio.reference_prep split 输出目录/原曲_vocals.wav 输出目录
.venv/Scripts/python.exe -X utf8 -m tools.audio.reference_prep align 原曲.flac 伴奏.wav
.venv/Scripts/python.exe -X utf8 -m tools.audio.reference_prep phonemes AVER.wav --groups G.json --phones P.json --track AVER
```

- `separate` 用本地 htdemucs 分出 `_vocals.wav` 和 `_backing.wav`（32 位浮点），两份相加等于原曲。`--range` 是原文件内的秒数，返回的 `origin` 是输出开头对应的原文件秒。
- `split` 把人声再分成 `_lead.wav`（主唱）和 `_harmony.wav`（其余声部），两份相加等于输入。只用 CPU 时约为音频时长的 1.5 倍。主唱叠唱自己的部分可能分到任意一边。
- `weakLead` 提示需要回查的区间。原采样率下每 1 ms 看 20 ms 的分声道平均功率。`lead` 比拆分前的人声低至少 18 dB，持续至少 60 ms 才列出。输入有效性采用[同文件相对电平](prosody.md)，不到 200 ms 的输入以最高完整窗为参照。`range` 已包含截取起点，单位是输入文件秒。`inputDb`、`leadDb` 为区间电平，全零主唱为 `null`。独唱换人、和声独唱、合唱和残留也可能触发。未标记不保证分离正确，不用合并人声代填独唱音高。
- `align` 求 `参考秒 = offset + rate × 工程秒`。逐个窗口找最像的位置，再取多数窗口共同支持的一条直线。`used` 是入选拟合的窗口数，`withinTolerance` 是其中拟合后仍在 50 ms 内的数量。`matches` 列出各窗口的残差。至少三窗且中心跨度达到两倍窗长才同时拟合速率和起点（`fitMode=affine`），否则只拟合偏移（`offset`），不能排除漂移。支持太少、只集中在一段、相关性低或复核时丢窗，先查时间关系。变速或剪辑过的参考只能分段对齐。
- 只有一段副歌时，相关再高也可能对上了另一遍。`alternative` 列出能用**另一组峰**覆盖主映射所有已用窗口的已搜索候选中支持度最高的一条，沿用相同的 `offset`、`rate` 和残差单位。`relativeSupport` 是第二组与第一组相关系数总和之比，不是概率。数值接近 1 时，先把独有的前奏、过门或尾奏纳入对齐，确认遍次再逐字比较。工具不移动任何工程素材。
- 每窗只搜索相隔约 0.3 秒以上的前三个峰。至少两个已用窗口各自找到不同的峰，且另一条映射拟合后各窗残差不超过 50 ms，才返回第二个候选。`null` 也可能是窗口不足、部分重复、候选被截断或短窗没有试到合适的偏移，不能据此断定匹配唯一。
- `phonemes` 用本地模型听出日语音素。有音素表时列出与预期不同之处：`expected` 是预期、`heard` 是听到的，为空表示漏听或多听。整句、两段、三段各听一遍，取差异最少的一遍。
  无谱时每次最多识别 20 秒，通常前进 18 秒，最后一段向前多取上下文。每个非末窗的最后 1 秒交给下一窗识别，同一 20 ms 帧只使用一次，先去除文件和选区外的补零帧，再跨窗合并连续的相同符号。即使尾段短于 100 ms 也送入识别。`seconds` 是检测帧中心对应的工程秒，不能当作完整音素的边界。通常显示到毫秒，末点舍入会越界时保留六位小数。比首帧中心还短的片段可能没有检测结果。短尾仍可能漏读或错读，需另取带前文的窗口核实。

模型会漏听连续重复的词和长音，差异只是候选，不能证明唱错。两版用同一方法比较，才看得出某处是否变清楚。

`phonemes` 也能听带伴奏的混音，用来找歌词容易被盖住的句子：对干声和混音各跑一次，比较每句的 `matched`。模型比人更怕伴奏，听错不等于人听不清，只能比较同一首歌的各句或两版。《プロポーズ》的 24 句里，干声听对 84%，混音听对 41%；哪句掉得多与 `masking` 的 `lostPhon` 大体一致（秩相关约 0.7）。两者都指向的句子先处理。

## song_analysis：从录音取和弦与音符

```powershell
.venv/Scripts/python.exe -X utf8 -m tools.audio.song_analysis chords 原曲_backing.wav --bpm 126 --downbeat 0.28 --chart chords.txt -o chords.json
.venv/Scripts/python.exe -X utf8 -m tools.audio.song_analysis notes 原曲_vocals_lead.wav --again 原曲_vocals.wav -o lead.json
.venv/Scripts/python.exe -X utf8 -m tools.audio.song_analysis notes 原曲_vocals_harmony.wav --lead 原曲_vocals_lead.wav -o harmony.json
.venv/Scripts/python.exe -X utf8 -m tools.audio.song_analysis notes 原曲_vocals_harmony.wav --lead 原曲_vocals_lead.wav --backing 独立伴奏.wav -o checked.json
.venv/Scripts/python.exe -X utf8 -m tools.audio.song_analysis compare lead.json 谱.groups.json --track 主旋律
```

没有现成乐谱时，从录音得到可以改的草稿。有谱就用谱，或用 `compare` 找出录音与谱不同的地方。先用 `reference_prep separate` 取出伴奏和人声，再用 `split` 分出主唱与和声。

`chords` 由五个模型投票，附带每段的调。给出 `--groups`，或 `--bpm` 加 `--downbeat`（按 4/4 拍）时，另列小节和拍，`--chart` 写出可直接交给 `score.py` 和 `backing_features` 的[和弦表](score-analysis.md#和弦表)。

| 字段 | 内容 |
|---|---|
| `keys[]` | 每段最贴合的音阶，写成同一组音的大调与小调，不判断是哪一个。`inScale` 为和弦音落在音阶内的比例 |
| `chords[].agreement` | 五个模型里根音和大小调与结果相同的比例，按时长计 |
| `chords[].alternative` | 有两成以上的模型时间认成另一个和弦时列出 |
| `chords[].inChord` | 和弦音占上方音级强度的比例，含义同 `backing_features` |

保留首次转谱的 JSON。复查同一份录音时，可以从第一次起给 `notes` 加 `--seed 73217`（任意 0 到 2147483647 的整数）。结果记录 `gameSeed` 和 `onnxruntime` 版本。保持音源、截取范围、语言、模型文件、运行环境和调用次序相同，在独立命令行进程里复测。省略时沿用原行为。

[GAME](https://github.com/openvpi/GAME/blob/main/ALGORITHMS.md) 的断音过程涉及随机取样。[ONNX Runtime 的 CPU 随机算子](https://github.com/microsoft/onnxruntime/blob/main/onnxruntime/core/providers/cpu/generator/random.cc)维护内部状态。程序在新建 GAME 会话前设置本进程的随机种子，一条命令只设一次。`--again` 和 `--lead` 等后续步骤顺序消耗这个序列。固定种子只为追踪变化来源，不保证跨机器、跨版本、其他模型完全一致，也不说明音符更准确。

`notes` 转出 `seconds`、整数 `pitch` 和未取整的 `midi`。`tuningCents` 是整段的音准偏差，取整前已扣除。`doubts` 列出可疑的原因：

| 标记 | 含义 |
|---|---|
| `short` | 短于 0.15 秒 |
| `disagree` | 用 `--again` 再转一次时没有出现同一个音 |
| `oneSide` | 和声只在两声道的和或差里听到一次 |
| `unheard` | 能同时听几个声部的 M0TET 在这个音的一半时间里没听到它 |

转和声时给出 `--lead`，漏进和声轨的主唱音会被剔除，`leadNotesDropped` 是剔除的数量，`overLeadDb` 是该音比主唱响多少。

**检查伴奏残留。** 两次转谱一致也可能是同一个合成器声部漏进了两份输入。若有独立的同版纯伴奏，可给 `notes` 加 `--backing`。先核对版本、遍次和时间轴。两文件必须从同一工程秒开始，`--origin` 同时适用于两者。工具不做变速或自动对齐。不要把用同一段人声相减得到的伴奏当成独立证据。

每个原有候选多一项 `backingMatch`。在该音内，取转谱用的中置分量 `mid`（左右和的一半）；只从声道差转出的音用 `side`（左右差的一半）。从人声窗两端各留 10 ms 供微移，在等长、去直流的窗口内测量。`zeroShare` 是不移位时，伴奏乘单一增益可解释的人声候选能量比例。`bestShare` 是在 ±10 ms 搜索下的最大值，采用[标量投影](https://arxiv.org/abs/1811.02508)计算，两项都在 0 到 1 之间。`gain` 是最强匹配的有符号倍数，`lagMs` 为正表示伴奏的匹配片段在文件里更晚。纯周期声音可有多个同分位置，数值打平时取离零最近的一个。该偏移不能作为移动整轨的依据。

输入没有覆盖整窗、音符短于 30 ms（裁去两端后不足 10 ms）、该分量为静音或无有效变化时报告 `null`。优先核查比例高且独立伴奏里也有完整起收的音。相同节奏或同音齐唱也能得到高值，滤波和不同母带则会把值拉低。这个选项不改变原有 `doubts`、主唱泄漏规则、音符或音频，不能单独证明谁在唱。两次独立转谱的边界可能不同，比较相似度时务必使用同一份候选及秒窗。

`compare` 自动求 `offsetSeconds`（加到录音秒数上得到谱的秒数）和 `semitones`（加到录音音高上得到谱的音高），再列出音高不同、只在谱上和只在录音里的音。它能发现谱与录音不同调。

准确度只在两首歌上核对过，换一首歌会变：

- **和弦**：《無限灰》全曲 216 秒，与和弦谱相比，根音和大小调对的时长占 80%。`agreement` 低于 0.6 时对 52%，0.97 以上对 88%。
- **主唱**：《プロポーズ》两段各 45 秒，与网上流传的谱相比，没有标记的音 253 个里对 225 个，有标记的 32 个里对 19 个。谱上的音约八成能找到。
- **和声**：同样两段，没有标记的音 61 个里对 44 个，有标记的 111 个里对 46 个。谱上的音只找到约四分之一，和声比主唱轻很多时更少。只能当线索，要逐个听过再用。

转音符的模型带随机性，同一段再转一次，个别音会不同。

## 模型权重

`models/` 不入库，换机器时按下表重新下载。CREPE 和和弦识别的权重随 `torchcrepe`、`lv-chordia` 安装，不用另外下载。

| 用途 | 放在 | 来源 | SHA-256 |
|---|---|---|---|
| 日语音素识别 | `models/phoneme-ctc/` 的 `model_q4.onnx`、`vocab.json`、`preprocessor_config.json` | [air-air/japanese-hubert-base-phoneme-ctc-v4-ONNX](https://huggingface.co/air-air/japanese-hubert-base-phoneme-ctc-v4-ONNX)（Apache-2.0），模型在其 `onnx/` 目录，是 [prj-beatrice 原模型](https://huggingface.co/prj-beatrice/japanese-hubert-base-phoneme-ctc-v4)的量化版 | `0151f5bd899a86aab0d34c06dba74689e60a95e6dce0a6642b6c005b74aef630`（`model_q4.onnx`） |
| 主唱与和声拆分 | `models/karaoke/mel_band_roformer_karaoke_becruily.ckpt` | [becruily/mel-band-roformer-karaoke](https://huggingface.co/becruily/mel-band-roformer-karaoke)，页面没有写明许可证，只在本机自用，不要分发 | `d3aa262ac01df870b9fc033e9c7b6cad33fe04fc9c148b6c40841326a515a0e0` |
| 歌声转音符 GAME | `models/game/` 的五个 `.onnx` | [openvpi/GAME](https://github.com/openvpi/GAME) 发布页的 GAME-1.0.3-medium-onnx（MIT） | `encoder` `fb00295a…17e36fe`，`segmenter` `49c20f89…465ffda`，`estimator` `2662a01e…a43642b`，`bd2dur` `6672d56b…6cf27402`，`dur2bd` `49d10d1e…e8dd0996` |
| 多声部歌声音高 M0TET | `models/m0tet/linear/` 的 `train_config.yaml`、`checkpoint_info.json`、`model.safetensors` | [solbon1212/m0tet](https://huggingface.co/solbon1212/m0tet) 修订 `415bac5b`（CC BY-NC 4.0，仅限非商业用途），代码 MIT，随 `requirements.txt` 安装 | `30e6abd612e2bdf9770be54cc07e080adb8979fe929e14117650387f587246ef`（`model.safetensors`） |
| 人声分离 htdemucs | `models/torch/hub/checkpoints/` | [955717e8-8726e21a.th](https://dl.fbaipublicfiles.com/demucs/hybrid_transformer/955717e8-8726e21a.th) | 以 `8726e21a` 开头 |
