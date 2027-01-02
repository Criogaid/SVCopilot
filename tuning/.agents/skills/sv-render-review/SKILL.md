---
name: sv-render-review
description: 对照 SV2 已有工程与渲染，按请求导出分轨、混音和盲听包，或验收已选版本的同窗 A/A2/B 与重开结果。不自行修复或选版。
---

# SV2 导出与验收

先分清任务。只有需要宿主时才按[共用流程](../sv-vocal-tuning/references/sv2.md)核实实例和范围。命令从 `tuning/` 运行，示例路径与轨名按实际替换。

- **只检查、验收现有文件**时只读比较已有证据，缺哪一版就说明，不另存、重开、改设置或补导。用户明确要求重开核验时，只做相应的安全重开和核对。
- **只导出**时仅导指定版本和范围，不创建候选、不另存工程、不自行换工程或变更混音。输出路径和前缀会留在工程。若要求宿主完全不变，使用已获准的隔离环境或报告限制。
- **调声对照与交付**由 [sv-vocal-tuning](../sv-vocal-tuning/SKILL.md) 提供 A、候选或选定版。先备好 A，再导 B，最后重开验收选定版。结果返回执行者，不因验收失败自行修复。

## 先定哪些可以变

有声库预测时按[声库校准](../sv2-voice-calibration/SKILL.md)核对已固定的档案修订和条件。档案不能替代本次对照。主动指出可能改变取舍的听感问题。默认音频不入模，仅按[音频政策](../../../.codex/tuning.md#codex-audio-policy-off-by-default)和上级限制处理例外。禁听或校准后只做本地测量，实听交给用户。导出文件不代表听过。

1. 记录 A 的实际工程路径、轨道信息和允许改动的轨、区间、字段。B 由执行者另存，保留 A。先用 `python -B -X utf8 -m tools.project_diff A.svp B.svp` 定位，另核速度与拍号、轨名和显示顺序、伴奏与偏移、声库和语言、静音、独奏、增益、声像与已有处理。
2. 比较两版快照。主引用另查，逐个核对共用组的每次引用。按轨和绝对起点、实际音高、时长、歌词配对，移动音符再核对组 ID 和前后音符。已是工程位置的字段不要重复加偏移。重名或多解时停下列出冲突。检查增删、换轨、音素、属性、声线三轴、预设、继承、`detune`、自动模式、Retake、音高控件、插值和实际曲线值；点数相同也要比内容。
3. 按轨、工程位置、字段列出原值和新值。快照没覆盖的字段用宿主读回或只读核对已保存工程，缺证据注明未核验。发现计划外差异就撤回单变量结论，排除差异后重做对照。不要离线改写 `.svp`。

需要采集的调声对照按[同版采集](../sv-vocal-tuning/references/sv2.md#同版采集)分别保存各版的组和音素表。`capture.lua` 中音符已含引用的时间与音高偏移，曲线点仍是组内坐标。逐引用核对 `first/last/muted`，主组、控件细节及未采字段另核。常规 A/A2/B 复用同一宿主和声库版本。独立合成的交付对照另列。

## 取同窗样本

先核对 [Render 面板](https://sv2.docs.dreamtonics.com/en/render) 的增益/声像旁路、效果旁路、Aspiration Output 和声道布局。附加通道或文件可能含完整人声加非周期分量，也可能是周期与非周期分离。先辨明流的含义，不能把分量当左右声道、完整干声或直接叠加。当前 `sv_render` 没有这些旁路和分离方式的设置参数；不猜字段。无法确认时注明限制，停止依赖它的对照。

试唱对照只导需要的文件，新导出的用新前缀，原增益与设置一致：

- **A 尽量复用。** 上一轮选定版是本轮 A。核实工程、合成状态、`range`、轨名、设置和会话一致，才复用已有导出。重开或发生重合成时重取 A。
- **会话首次试唱核 A2。** 用同设置再导未改的 A。若 `phrase_review` 的 `repeatDifference` 各轨峰值和 RMS 均为零，后续同条件试唱可引用这次验证，注明轨和窗口。出现差异、重启、换库或改设置后重核。波动持续则每次都导 A2。声库校准按自身要求。
- **只导改动的轨和总混。** 未改的人声轨和伴奏轨不单独写出，它们的变化会反映在总混里。总混有改动轨解释不了的差异，或改了共用组，再补导相关分轨。每段结束和最终验收时导齐全部分轨，核对未改轨。
- **只用一种位深。** 默认 32 位浮点，超过 0 dBFS 的采样不会被削掉，`phrase_review`、`reference.py` 和盲听包都能直接读，不必另导 24 位。

**每一份**都执行以下步骤：等 `ready=true`，启动并等它写完。

```json
{"action":"waitSynthesis","timeoutSeconds":45}
```

```json
{"action":"start","destination":"E:/Github/SV2/output/song","filename":"CutB","tracks":["主旋律"],"mixdown":true,"channels":2,"sampleRate":48000,"bitDepth":32,"range":[10,18],"wait":true,"timeoutSeconds":45}
```

返回的 `status.state` 还不是 `idle` 时接着等，直到 `state` 为 `idle`：

```json
{"action":"wait","timeoutSeconds":45}
```

- `range` 输入是工程秒数组。返回 `range.start/end` 是实际采用的起止，终点会裁至工程内容；末端写出可能多一个处理块。以真实起点为 `origin`、以可用音频交集选窗。例如导出 10–18 秒，分析 11–17 秒，保留前后文供换气及效果建立。各版起点必须相同，不能假定文件第 0 秒是工程零点。省略 `range` 导整曲，`origin=0`。局部和整曲不可混比，含长尾效果再做整曲复核。
- `tracks` 只选单独写出的轨，**不限制总混**。只混音传 `tracks:[]`，只分轨传 `mixdown:false`。核静音、独奏、引用静音及实际能量。分轨不自动等于干声；分轨会反映音量、声像、静音与独奏。空间音效、均衡器和压缩永久禁用，已有工程可能带处理。不能确认已旁路效果或排除串音就称“人声分轨”，不擅改混音。
- `start.files` 为路径列表。先防重名和覆盖；调用本身超时先查 `status`，不重复启动。不要循环查 `status`；想在等待中途看进度或中止，另发 `status` 或 `abort`，它们不用排队。只接收 `state=="idle"`、`lastExport.aborted==false`、`lastExport.files[]` 每项 `written==true` 且路径集合与本次 `start.files` 一致的文件。检查非空、可解码、帧数、样率、位深和实际声道；中止残片不可用。
- 空闲前不保存、不开工程、不改面板。选轨、混音、声道、样率、位深是本次导出选项；`destination`、`filename` 会留在工程，另存时核对。32 位实测为浮点 WAV。
- **分清两种 A2。** 重复导出检验本次导出的波动。重开也可能沿用缓存。判断独立合成的差异，需同版同条件的另一次独立合成作对照。记录来源和缓存状态，未知就写未知。复制文件、盲听包里的重复样本都不算 A2。不得清缓存、更改全局设置或重新抽取 Retake 来制造对照。

## 看差异落在哪里

在同一宿主试唱时，用 `sv_synth_changes` 核混音前的变化和 `notReady`（见[控制与边界](../sv-vocal-tuning/references/controls.md)）。导出后用 [changes](../../../docs/audio-analysis.md#changes两版哪里变了) 查总混和改动轨的全部可比范围，再定位到目标字。整曲用 `FullA`、`FullB`，从工程零点开始。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m tools.audio.changes output/song/FullA_MixDown.wav output/song/FullB_MixDown.wav
```

以下局部示例只用 `CutA`、`CutA2`、`CutB`。三次均从工程 10 秒起导出，同一版的分轨和总混取自同一次 `start`。工程 11–17 秒对应文件 1–7 秒。

```powershell
.venv/Scripts/python.exe -B -X utf8 -m tools.audio.changes output/song/CutA_主旋律.wav output/song/CutB_主旋律.wav --origin 10 --repeat output/song/CutA2_主旋律.wav --repeat-kind export --focus 11.2 11.35 --focus 11.35 11.5
```

- 未列出只表示本次可比范围内没有越阈的差异。核文件、起点、首尾覆盖、实际发声、工程回读和阈值。出现计划外变化先查工程差异、联动及混音，不能凭 `levelDb` 或 `bandsDeltaDb` 的大小判定误改或重合成。
- 有 A2 时查 `repeat.runs` 中 A/B、A/A2、A2/B 和未比较的尾段 `repeat.tailSamples`。加 `--focus` 可并排看字头、字腹、退音和邻字。`--repeat-kind` 由调用者说明，重复导出填 `export`，确实同版独立重合成才填 `resynthesis`，未知就省略。
- 比较 B 相对两次基线的方向、时机和幅度。反号或与可比的同版波动相当时先保留归因疑问。同向也要核保护项与原增益总混。一个 A2 不能代表全部波动，不能扣掉同版也有变化的区间。

每批存一份 UTF-8 清单，如 `output/song/CutA.files.json` 内容为 `{"主旋律":"CutA_主旋律.wav","mix":"CutA_MixDown.wav"}`。按实际返回文件名映射，分别建 `CutA2` 和 `CutB` 的清单。所有文件共用一个 `origin`，勿混入整曲。将下例存为同目录 `job.json`。

```json
{
  "range":[11,17],
  "groups":"CutB.groups.json","phones":"CutB.phones.json",
  "audio":{"origin":10,"before":"CutA.files.json","after":"CutB.files.json","repeat":"CutA2.files.json",
           "tracks":["主旋律","mix"]},
  "timing":[{"lead":"主旋律","part":"返し"}]
}
```

```powershell
python -B -X utf8 -m tools.phrase_review E:/Github/SV2/output/song/job.json
```

[phrase_review.py](../../../tools/phrase_review.py) 使用原始 48 kHz 双声道 WAV，24 位 PCM 或 32 位浮点均可。无本次 A2 时省略 `repeat`。`audio.tracks` 是不重复的轨名数组。意图和取舍写进[演唱记录](../sv-vocal-tuning/references/performance.md)。`groups`、`phones` 同时提供且来自同版。例中 B 的表须含「主旋律」和「返し」，A 的边界用 A 的表另核。只测音频可省略两表和 `timing`。

- 有 A2 时先看 `repeatDifference`（A/A2），再看 `difference`（A/B）和 `fromRepeat`（A2/B），另列 `rms`。缺 A2 时引用本会话可比的验证结果或写明未核。`active` 只表示该版音素是否覆盖窗口，未采可能为 null。
- `timing` 只配对工程起点、歌词和首音素相同的音，`deltaMs` 为 part 减 lead 的**首音素**时间。`unmatchedOnsets` 要逐一查；答唱错拍、不同文字或需要齐元音时，用[音素表](../sv-phoneme-edit/SKILL.md)和音频分开核，不按首辅音把整轨拉齐。无声化和闭塞缺 F0 不能单独判漏唱。

- **先定要量什么**　[音频分析脚本](../../../docs/audio-analysis.md)用 `tuning/.venv`。干声用 `voice_features` 查支撑与起伏、`voice_timbre` 查元音色彩、`pitch_gesture` 查滑音与落点、`diction` 查咬字和起音估计。这些工具的 `--compare` 共用一套窗口。改过读法或边界时各用本版两表另测。前元音延续不能当后字起声。合听另查 `mix_features`、`masking` 和 `blend` 的响度、遮蔽与音高线索。
- **粗糙声与强唱**　核目标元音的 `dip`、`peakDb` 与实际谐波。能量塌陷先查是否断声，浮点越过满刻度另报过载风险。仅凭峰值不能断言已削波。
- **漏字与变糊**　改过音素、时值、声线或口型后用 `words` 查整条，`--old` 给旧版导出和它的两张表。先核 `silentCoverage`。`silentVowels` 的 `alsoInOld=false` 是新增疑点，`null` 缺对照。用同窗波形和音素核对。短 `br` 也可断句，检查前字是否变成句尾，别把换气当歌词或把选区边缘当句尾。识别结果只提示复查。
- **瑕疵**　定稿前用 `voice_events` 查各条干声。`gaps` 落在整 0.5 秒附近时，对照波形和已保存工程的 [phrasing](../../../docs/score-analysis.md#phrasing断句与换气) `cutTails`，报告疑似截尾的轨、组、句尾与秒数，不仅凭间隔定因。需要延长组尾时交还[调声执行者](../sv-vocal-tuning/SKILL.md)核对授权、冻结项与制作锁；验收不调用写入脚本，不自行返修。
- **电平与音色**　在同一句首末音素间量各轨 RMS dBFS，比较主唱减伴奏、主唱减同期最响其他人声的 dB 差。静音窗不算比值。查平衡保留原增益；查音色另做试听副本，把较响人声按固定增益衰减到较弱者的同窗 RMS，混音对照保持伴奏一致。记录增益，RMS 匹配只是等响近似。
- **声道与削波**　在相同有效帧内逐声道记录 A、B 峰值、`B RMS dBFS − A RMS dBFS`、触及 PCM 正负极值（浮点为超过 ±1）的样本占比与连续触顶的工程秒。先排查新增触顶，再做等响副本，事后降音量无法修复已削平的波形。发现削波要报告位置与电平，不擅自降低人声力度。对比双声道 RMS 与 `(L+R)/2` 的 RMS，折叠后骤降就查反相、延迟和声像。需要宿主单声道成品时另用 `channels: 1` 导出并实测。采样峰值不能证明真峰值合格；有 LUFS 或真峰值要求时用 `mix_features` 复测最终文件。
- **残差**　用前中后多个有声窗口核对伴奏偏移。仅在分轨齐全、同增益、路由可相加时，按声道用浮点计算 `总混 − Σ分轨`，记录残差 RMS、峰值和最强窗口。异常先查漏轨、错位、总线处理和削波。只有混音时，须先在无人声段验证伴奏对齐与增益，减去伴奏所得只作估计。

## 盲听包

获准打包时，核两版来源、伴奏和工程时间。按[三包说明](../../../docs/studio.md)生成原电平人声、匹配电平人声、原电平混音。留住促音两侧、无声化的拍和晚入回应，分别查辨字、音色和合听突出程度。需要干声时只用已核实的干声。每对输入须同起点、同格式，支持单或双声道的 16/24 位 PCM 和 32 位浮点 WAV。三包要求同采样率，片段静音或浮点超满刻度时先查来源。每次指定新目录。

```powershell
python -B -X utf8 -m tools.blind_pack output/song/CutA_主旋律.wav output/song/CutB_主旋律.wav output/song/NewPack --origin 10 --range 11 17 --mix-pair output/song/CutA_MixDown.wav output/song/CutB_MixDown.wav
```

单独打包时省略 `--mix-pair`，仅需等响人声才加 `--match-rms`。按整窗所有声道的 RMS 衰减较响副本，保留源文件，`key.json` 的 `gain_db` 记录增益。匹配整段混音会连伴奏一起改变。

只给听者各包的 `public/`。每包独立洗牌，编号跨包不对应。`--repeat` 随机多放一份相同 PCM 检查听辨一致性。听者先写下片内秒数、差别与把握，再按各包的 `key.json` 核对。片内第 0 秒对应分析窗起点。重复样本结论冲突标为未确认。未听时只交技术结果与待听样本。

## 重开与交付

若本曲使用[制作记录](../sv2-production/references/record.md)，标明本次是哪个 Take 或哪份整合主记录、版本及实际路径。只向执行者返回该链的报告、风险与待听项。整合版需独立重开，跨选段接缝复核；不沿用 Take 窗口的结论，不写定稿确认。已锁工程的导出仍遵守只导出边界，避免更改已锁工程的保存设置。

承接[调教流程](../sv-vocal-tuning/SKILL.md)时，用原增益混音检查每句和每个交界。需要分窗时让同一个片段包含上一句的收音和下一句的起声，长间奏分别查两端。核对同词不同遍及其他轨的回答。按[演唱记录](../sv-vocal-tuning/references/performance.md)分别登记实测窗、实听窗和待听部分，初听片段不能充当重开版的验收。

只重开执行者已另存且与 `current_version` 相符的交付文件，或用户指定重开的文件。空闲且确认可切换后用 `sv_open_project` 配 `noteCleanup:"keep"`，不丢弃未保存编辑，不额外另存。核对实际路径、警告、媒体可读性、声部覆盖与工程差异。调声验收等合成后重采组和音素，同设置换前缀重导，把重开前后差异和同版波动一起报告。

获准整曲重开和导出时，可直接用 [deliver](../../../docs/audio-analysis.md#deliver交付前核对) 完成该轮核验。它会在专用工作宿主打开指定工程，保持占用缓存，另起临时宿主重合成并导出出声轨和总混。不能用于单纯只读审查。已保存的交付版不加 `--save`。

- 可采非主组时加 `--capture PREFIX`，从实际导出宿主取组、计算音高及音素边界。入选人声主组含音符时不支持，按[同版采集](../sv-vocal-tuning/references/sv2.md#同版采集)另核并注明限制。核 `binding` 中的工程和 WAV 摘要、`capture` 的轨名与两表摘要，分清工作宿主和实际导出批次。
- 比旧版优先用 `--old output/song/A.svp --old-report output/song/A.deliver.json --old-root output/song`，目录须包含旧工程、报告、导出和关联采集。核对工程、零点与分轨，伴奏媒体另核。有旧工程与音频但无报告时用 `--old OLD.svp --old-audio FOLDER PREFIX`，同版和零点只由调用者声明，`versusOld.source` 为 `declared`。
- 对照分轨、求和残差与 `overFullScale`。先查 `notCompared`、`editsNotCompared` 和 `editsPartiallyCompared`，再查 `editsWithoutSoundChange` 及没有 `edits` 的变化段。`edits` 只提示附近有工程差异。
- 即使两版都由 `deliver` 导出，也可能含重合成波动。若差异会影响选版，在获准范围内用同一保存版、同条件独立重合成再比。缺少可比证据就列为未归因。交付列出 `project`、`media` 和 `files` 的完整路径。

整曲另查首尾、尾响截断、静音段、误入的节拍器或参考轨和最终编码文件。列出文件路径、大小、版本、实际范围、格式、异常与未验项。区分记录覆盖、实测结论与用户听感；答案和工作快照留在交付包外。

用户确认定稿后，列出可以清理的试唱音频：所在目录、数量和总大小，并注明要保留的工程、选定版导出、交付文件和被记录引用的证据。由用户决定是否删除，不自行删除。
