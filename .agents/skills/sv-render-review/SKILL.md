---
name: sv-render-review
description: 对照 SV2 已有工程与渲染，按请求导出分轨、混音和盲听包，或验收已选版本的同窗 A/A2/B 与重开结果。不自行修复或选版。
---

# SV2 导出与验收

先分清任务。只有需要宿主时才按[共用流程](../sv-vocal-tuning/references/sv2.md)核实实例和范围。命令从仓库根运行，示例路径与轨名按实际替换。

- **只检查、验收现有文件**：只读比较已有证据，缺哪一版就说明，不另存、重开、改设置或补导。用户明确要求重开核验时，只做相应的安全重开和核对。
- **只导出**：仅导用户指定版本和范围，不创建候选、不另存工程、不变更混音。输出路径和前缀会留在工程；如要求宿主完全不变，应使用获准的隔离副本，否则报告限制。
- **调声对照与交付**：由 [sv-vocal-tuning](../sv-vocal-tuning/SKILL.md) 提供 A、候选或选定版。按阶段先备好 A，再导 B，最后重开验收选定版。A2 每个会话验证一次。结果只返回执行者，不能因验收失败自行修复。

## 先定哪些可以变

按[声库校准](../sv2-voice-calibration/SKILL.md)核对已固定的档案修订、预测和保护条件。档案不能替代本次 A/A2；实际响应与预测不符就报告差异。校准后模型只做本地测量，以下盲听和实听由用户完成，导出文件不代表已听过。

1. 对照时记录 A 的工程路径、`sv_project_overview` 返回的轨道信息和允许改动的轨、区间、字段。B 由执行者另存，保留 A。比较速度与拍号、轨名和显示顺序、伴奏文件与偏移、声库和语言、静音、独奏、增益、声像与效果。
2. 比较两版快照。主引用另查，逐个核对共用组的每次引用。按轨和绝对起点、实际音高、时长、歌词配对，移动音符再核对组 ID 和前后音符。已是工程位置的字段不要重复加偏移。重名或多解时停下列出冲突。检查增删、换轨、音素、属性、声线三轴、预设、继承、`detune`、自动模式、Retake、音高控件、插值和实际曲线值；点数相同也要比内容。
3. 按轨、工程位置、字段列出原值和新值。快照没覆盖的字段用宿主读回或只读核对已保存工程，缺证据注明未核验。发现计划外差异就撤回单变量结论，排除差异后重做对照。不要离线改写 `.svp`。

需要采集的调声对照按[同版采集](../sv-vocal-tuning/references/sv2.md)保存 A、B 的组和音素表。`capture.lua` 中音符已含引用的时间与音高偏移，曲线点仍是组内坐标。逐引用核对 `first/last/muted`，主组、控件细节及未采字段另核。A/A2/B 在同一宿主、同一声库版本做，不要为每次采集都另起宿主。

## 取同窗样本

先核对 [Render 面板](https://sv2.docs.dreamtonics.com/en/render) 的增益/声像旁路、效果旁路、Aspiration Output 和声道布局。附加通道或文件可能含完整人声加非周期分量，也可能是周期与非周期分离。先辨明流的含义，不能把分量当左右声道、完整干声或直接叠加。当前 `sv_render` 没有这些旁路和分离方式的设置参数；不猜字段。无法确认时注明限制，停止依赖它的对照。

试唱对照只导需要的文件，新导出的用新前缀，原增益与设置一致：

- **A 尽量复用。** 上一轮选中的版本就是这一轮的 A。工程文件、`range`、轨名、导出设置和宿主会话都相同时，直接用它已有的导出，否则重导 A。
- **A2 每个会话导一次。** 首次对照前把未改的 A 再导一遍，用 `phrase_review` 的 `repeatDifference` 比较。各轨均为 0，之后的试唱就省略 A2，并在记录里引用这次结果。不为 0，或重启宿主、换声库、改导出设置后，要重新验证；波动仍在时每次都导 A2。声库校准按它自己的 A/A2/B 要求做。
- **只导改动的轨和总混。** 未改的人声轨和伴奏轨不单独写出，它们的变化会反映在总混里。总混有改动轨解释不了的差异，或改了共用组，再补导相关分轨。每段结束和最终验收时导齐全部分轨，核对未改轨。
- **只用一种位深。** 默认 32 位浮点，超过 0 dBFS 的采样不会被削掉，`phrase_review`、`reference.py` 和盲听包都能直接读，不必另导 24 位。

**每一份**都执行以下步骤：等 `ready=true`，启动并等它写完。

```json
{"action":"waitSynthesis","timeoutSeconds":45}
```

```json
{"action":"start","destination":"E:/Github/SV2/output/song","filename":"B","tracks":["主旋律"],"mixdown":true,"channels":2,"sampleRate":48000,"bitDepth":32,"range":[10,18],"wait":true,"timeoutSeconds":45}
```

返回的 `status.state` 还不是 `idle` 时接着等，直到 `state` 为 `idle`：

```json
{"action":"wait","timeoutSeconds":45}
```

- `range` 输入是工程秒数组。返回 `range.start/end` 是实际采用的起止，终点会裁至工程内容；末端写出可能多一个处理块。以真实起点为 `origin`、以可用音频交集选窗。例如导出 10–18 秒，分析 11–17 秒，保留前后文供换气及效果建立。各版起点必须相同，不能假定文件第 0 秒是工程零点。省略 `range` 导整曲，`origin=0`。局部和整曲不可混比，含长尾效果再做整曲复核。
- `tracks` 只选单独写出的轨，**不限制总混**。只混音传 `tracks:[]`，只分轨传 `mixdown:false`。核静音、独奏、引用静音及实际能量。分轨不自动等于干声；分轨会反映音量、声像、静音与独奏。空间音效、均衡器和压缩永久禁用，已有工程可能带处理。不能确认已旁路效果或排除串音就称“人声分轨”，不擅改混音。
- `start.files` 为路径列表。先防重名和覆盖；调用本身超时先查 `status`，不重复启动。不要循环查 `status`；想在等待中途看进度或中止，另发 `status` 或 `abort`，它们不用排队。只接收 `state=="idle"`、`lastExport.aborted==false`、`lastExport.files[]` 每项 `written==true` 且路径集合与本次 `start.files` 一致的文件。检查非空、可解码、帧数、样率、位深和实际声道；中止残片不可用。
- 空闲前不保存、不开工程、不改面板。选轨、混音、声道、样率、位深是本次导出选项；`destination`、`filename` 会留在工程，另存时核对。32 位实测为浮点 WAV。
- **重复导出不等于重新合成。** SV2 可以缓存音素、音高和渲染音频，重开也可能复用。记录缓存状态或“未知”，A/A2 只能证明此次导出差异；不能把波形相同当作独立合成无波动。不要为对照清缓存、更改全局设置或重新抽取 Retake。

## 看差异落在哪里

还没导出、只想知道改动有没有生效时，用 `sv_synth_changes`（见[控制与边界](../sv-vocal-tuning/references/controls.md)）。导出后先用 [changes](../../../docs/audio-analysis.md#changes两版哪里变了) 比较 A、B 的总混和改动轨，列出所有变化段，不要只看改过的那一句：

```powershell
E:/Github/SV2/.venv/Scripts/python.exe -B -X utf8 -m tools.audio.changes A_MixDown.wav B_MixDown.wav
```

- 计划改的地方不在列表里，说明改动没有生效，或导出的不是这一版。先查清再试听。
- 列表里有计划外的段，先回读工程。工程没改而 `levelDb`、`bandsDeltaDb` 几乎不变，多半是宿主重新合成，记下即可；数值明显变了，就当作误改处理。

每版存一份 UTF-8 清单，如 `E:/Github/SV2/output/song/A.files.json` 内容为 `{"主旋律":"A_主旋律.wav","mix":"A_MixDown.wav"}`。按返回文件名映射，勿按请求顺序猜轨。按同样方式建 B。将下例存为同目录 `job.json`。

```json
{
  "range":[11,17],
  "groups":"B.groups.json","phones":"B.phones.json",
  "audio":{"origin":10,"before":"A.files.json","after":"B.files.json",
           "tracks":["主旋律","mix"]},
  "timing":[{"lead":"主旋律","part":"返し"}]
}
```

```powershell
python -B -X utf8 -m tools.phrase_review E:/Github/SV2/output/song/job.json
```

[phrase_review.py](../../../tools/phrase_review.py) 使用原始 48 kHz 双声道 WAV，24 位 PCM 或 32 位浮点均可。本会话首次对照在 `audio` 里加 `"repeat":"A2.files.json"`。`audio.tracks` 是不重复的轨名数组，不是目标变化字典。意图和取舍写进[演唱记录](../sv-vocal-tuning/references/performance.md)，不塞入 job。`groups`、`phones` 同时提供且来自同版；这里是 B。A 的边界应另用 A 的表核。只测音频时可省略两表和 `timing`。

- 有 A2 时先看 `repeatDifference`（A/A2），再看 `difference`（A/B）和 `fromRepeat`（A2/B），另列 `rms`。没有 A2 时引用本会话的验证结果。`active` 只表示该版音素是否覆盖窗口，未采可能为 null。结果只有测量，没有“通过/拒绝”的听感判定。
- `timing` 只配对工程起点、歌词和首音素相同的音，`deltaMs` 为 part 减 lead 的**首音素**时间。`unmatchedOnsets` 要逐一查；答唱错拍、不同文字或需要齐元音时，用[音素表](../sv-phoneme-edit/SKILL.md)和音频分开核，不按首辅音把整轨拉齐。无声化和闭塞缺 F0 不能单独判漏唱。

- **先定要量什么**　[音频分析脚本](../../../docs/audio-analysis.md)用根目录 `.venv` 运行。`voice_features` 量干声的频段、齿音、颤音、粗糙度、气声和元音中的断声，加 `--compare` 直接给出 B 减 A。`voice_timbre` 量元音音色，`pitch_gesture` 量滑音和音准落点，`diction` 量咬字和听感起点，后三者也可加 `--compare`。`mix_features` 量响度、真峰值和每句人声减伴奏，`masking` 量人声被伴奏盖住多少，`blend` 量音高与伴奏合不合。只看与本次意图有关的字段，同时核对伴随变化，不逐项追求“更好”的数。
- **粗糙声与强唱**　除起伏的速度和深度外，必查目标元音的 `dip` 和 `peakDb`。改动后元音中间新出现明显塌陷，或峰值越过满刻度，先当作断声或过载处理，再谈音色。
- **漏字与变糊**　改过音素、时值、声线或口型后，用 `words` 查整条，`--old` 给改动前的导出和它的两张表。列出 `silentVowels` 中 `alsoInOld` 为 `false` 的新增疑点，核对同窗波形与音素；`worse` 明显多于 `better` 时，标明可能影响整段的改动，建议执行者复查。验收者不修字、不撤回、不选版。
- **瑕疵**　定稿前用 `voice_events` 查各条干声。`gaps` 落在整 0.5 秒附近时，对照波形和已保存工程的 [phrasing](../../../docs/score-analysis.md#phrasing断句与换气) `cutTails`，报告疑似截尾的轨、组、句尾与秒数，不仅凭间隔定因。需要延长组尾时交还[调声执行者](../sv-vocal-tuning/SKILL.md)核对授权、冻结项与制作锁；验收不调用写入脚本，不自行返修。
- **电平与音色**　在同一句首末音素间量各轨 RMS dBFS，比较主唱减伴奏、主唱减同期最响其他人声的 dB 差。静音窗不算比值。查平衡保留原增益；查音色另做试听副本，把较响人声按固定增益衰减到较弱者的同窗 RMS，混音对照保持伴奏一致。记录增益，RMS 匹配只是等响近似。
- **声道与削波**　在相同有效帧内逐声道记录 A、B 峰值、`B RMS dBFS − A RMS dBFS`、触及 PCM 正负极值（浮点为超过 ±1）的样本占比与连续触顶的工程秒。先排查新增触顶，再做等响副本，事后降音量无法修复已削平的波形。发现削波要报告位置与电平，不擅自降低人声力度。对比双声道 RMS 与 `(L+R)/2` 的 RMS，折叠后骤降就查反相、延迟和声像。需要宿主单声道成品时另用 `channels: 1` 导出并实测。采样峰值不能证明真峰值合格；有 LUFS 或真峰值要求时用 `mix_features` 复测最终文件。
- **残差**　用前中后多个有声窗口核对伴奏偏移。仅在分轨齐全、同增益、路由可相加时，按声道用浮点计算 `总混 − Σ分轨`，记录残差 RMS、峰值和最强窗口。异常先查漏轨、错位、总线处理和削波。只有混音时，须先在无人声段验证伴奏对齐与增益，减去伴奏所得只作估计。

## 盲听包

已有同起点、同伴奏的人声与合听时，使用 [--mix-pair 三包命令](../../../docs/studio.md) 一次生成下述三组；先核实两套来源和工程时间。包内只发各自的 `public/`。

同一句分别打包原电平干声、匹配电平干声和原电平混音。把促音两侧、无声化的拍和晚入回应都留在窗内。分别记录字音辨识、干声亮度和伴奏中的突出程度，不能用其中一项替代另两项。若干声需旁路效果，改用另导的干声文件。两份输入须同起点、同格式，支持单或双声道的 16/24 位 PCM 和 32 位浮点 WAV。浮点片段超过满刻度时，播放器会削波，先核对峰值。每次指定新目录。

```powershell
python -B -X utf8 -m tools.blind_pack E:/Github/SV2/output/song/A_主旋律.wav E:/Github/SV2/output/song/B_主旋律.wav E:/Github/SV2/output/song/dry --origin 10 --range 11 17
python -B -X utf8 -m tools.blind_pack E:/Github/SV2/output/song/A_主旋律.wav E:/Github/SV2/output/song/B_主旋律.wav E:/Github/SV2/output/song/matched --origin 10 --range 11 17 --match-rms --repeat
python -B -X utf8 -m tools.blind_pack E:/Github/SV2/output/song/A_MixDown.wav E:/Github/SV2/output/song/B_MixDown.wav E:/Github/SV2/output/song/mix --origin 10 --range 11 17
```

默认逐采样保留原电平。`--match-rms` 按整窗所有声道计算 RMS，只衰减较响副本，各声道共用同一增益，静音窗或衰减后量化成全静音的副本拒绝匹配。源文件不改，`key.json` 的 `gain_db` 记录两版施加的增益。匹配整段混音会同时改变伴奏，不能据此声称人声已等响。

只给听者各包的 `public/`。每包独立洗牌，编号跨包不对应。`--repeat` 随机多放一份相同 PCM 检查听辨一致性，不能代替独立渲染的 A2。先实际试听，写下片内秒数、听辨差别与把握，再看各自的 `key.json`。盲听片段的第 0 秒对应分析窗起点，不是导出起点。重复样本结论冲突标为未确认。没有可用的试听渠道就只交技术结果与待听样本。

## 重开与交付

若本曲使用[制作记录](../sv2-production/references/record.md)，标明本次是哪个 Take 或哪份整合主记录、版本及实际路径。只向执行者返回该链的报告、风险与待听项。整合版需独立重开，跨选段接缝复核；不沿用 Take 窗口的结论，不写定稿确认。已锁工程的导出仍遵守只导出边界，避免更改已锁工程的保存设置。

承接[调教流程](../sv-vocal-tuning/SKILL.md)时，用原增益混音检查每句和每个交界。需要分窗时让同一个片段包含上一句的收音和下一句的起声，长间奏分别查两端。核对同词不同遍及其他轨的回答。按[演唱记录](../sv-vocal-tuning/references/performance.md)分别登记实测窗、实听窗和待听部分，初听片段不能充当重开版的验收。

只重开执行者已另存且与 `current_version` 相符的交付文件，或用户指定重开的文件。空闲且确认可切换后用 `sv_open_project` 配 `noteCleanup:"keep"`，不丢弃未保存编辑，不额外另存。核对实际路径、警告、媒体可读性、声部覆盖与工程差异。调声验收等合成后重采组和音素，同设置换前缀重导，把重开前后差异和同版波动一起报告。

整曲导出、分轨求和、峰值和新旧对照不要另写脚本，用 [deliver](../../../docs/audio-analysis.md#deliver交付前核对) 一次做完，`--old` 给开工前的工程和它的导出。它另起宿主从零合成，避开缓存里的旧唱法；旧版也要用它导出，变化段才只反映工程改动。先查三处：没有 `edits` 的变化段、`editsWithoutSoundChange`、`overFullScale`。交付时直接列出 `project`、`media` 和 `files` 里的完整路径。

整曲另查首尾、尾响截断、静音段、误入的节拍器或参考轨和最终编码文件。列出文件路径、大小、版本、实际范围、格式、异常与未验项。区分记录覆盖、实测结论与用户听感；答案和工作快照留在交付包外。

用户确认定稿后，列出可以清理的试唱音频：所在目录、数量和总大小，并注明要保留的工程、选定版导出、交付文件和被记录引用的证据。由用户决定是否删除，不自行删除。
