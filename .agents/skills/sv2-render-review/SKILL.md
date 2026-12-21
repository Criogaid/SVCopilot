---
name: sv2-render-review
description: Use when exporting SynthV dry vocals, stems or mixes, guarding project changes, verifying A/A/B renders or reopened delivery files, or preparing randomized, level-matched PCM blind listening packs.
---

# SV2 导出与验收

按请求交付工程差异、音频和核验结果。已有录音可直接离线检查。导出前用 `sv_host_info` 核对目标宿主；有多个宿主时先用 `sv_select_instance` 选定。命令从仓库根目录运行，示例目录和轨名按实际替换。

## 先定哪些可以变

1. `cover.retake-selection-vs-edit-effect`　先确定采用哪次演唱，记下选用的 take 和拼接位置。要比较重唱先固定处理链选版本，再从同一选段复制 A、B，只改一个变量。换了 take 就不能把结果归因于这次编辑。
2. 记录基线 A 的工程路径、`sv_project_overview`、`sv_check_project` 和本轮允许改动的轨、区间、字段。另存候选 B，保留 A。比较速度与拍号、轨名和显示顺序、伴奏文件与偏移、声库和语言、静音、独奏、增益、声像与效果。
3. `cover.archive-one-variable-preflight`　比较两版快照。主引用另查，逐个核对共用组的每次引用。按轨和绝对起点、实际音高、时长、歌词配对，移动音符再核对组 ID 和前后音符。已是工程位置的字段不要重复加偏移。重名或多解时停下列出冲突。检查增删、换轨、音素、属性、声线继承和曲线点值，点数相同也要比内容。
4. 按轨、工程位置、字段列出原值和新值。快照没覆盖的字段用宿主读回或只读核对已保存工程，缺证据注明未核验。发现计划外差异就撤回单变量结论，排除差异后重做对照。不要离线改写 `.svp`。

已保存的日语歌曲可这样采集。每条命令独立启停专用宿主，可与其他宿主并存，勿插在连续导出之间。输出文件须为新路径。省略 `--track` 可覆盖所有有音符的人声轨。快照中的音符已加时间和音高偏移，曲线点仍在组内。

```powershell
python -X utf8 .agents/skills/sv2-project-build/scripts/project.py capture E:/review/返歌/A.svp E:/review/返歌/A.groups.json --track 主旋律 --track 返し --phones E:/review/返歌/A.phones.json
python -X utf8 .agents/skills/sv2-project-build/scripts/project.py capture E:/review/返歌/B.svp E:/review/返歌/B.groups.json --track 主旋律 --track 返し --phones E:/review/返歌/B.phones.json
```

## 取同窗样本

`cover.render-start-context`　固定宿主和声库版本、效果链、渲染起点与前置时长。不同起点可能改变延迟和混响的历史，即使最后裁到同一句也要重导。同一会话先独立导出未改的 A 和 A2，再导出 B。每次换新文件名前缀，保留原始增益，窗口两侧留入声和尾音。把长段拆成短窗，除改动处外再取一处相邻未改句作保护检查。涉及外部参考片段时先确认对应句与时间偏移，LRC 只用于找句，不用它定位采样点。以下依次为 `sv_render` 的三次调用，目录须已存在。

```json
{"action":"waitSynthesis"}
{"action":"start","destination":"E:/review/返歌","filename":"A","tracks":["主旋律","返し","伴奏"],"mixdown":true,"channels":2,"sampleRate":48000,"bitDepth":24,"range":[10,18]}
{"action":"wait"}
```

- 确认 `ready=true` 后启动。`tracks` 选单独写出的分轨，不会把总混限制为这些轨。仅混音用 `tracks: []`，仅分轨用 `mixdown: false`。要干声先核实人声轨无效果和伴奏串入，必要时在获准的副本上旁路效果，另做同条件的干声组。保留带效果的混音组。缺一路就标明。
- `range` 用工程秒，整曲省略。记下 `start` 返回的实际 `range.start/end`，结尾可能被裁短。每份局部 WAV 的第零帧对应实际起点。工程秒转帧用 `floor(t * sampleRate + 0.5)`，分别取整后减起点帧。检查覆盖长度，排除末尾多写的音频块。三次有效区间须一致。
- `wait` 返回仍在忙就查 `status` 或再等。只接收 `idle`、`lastExport.aborted=false`、每项 `written=true` 且路径与 `start.files` 逐一相符的结果。核对目录、唯一文件名、轨名与混音清单、文件非空、可解码、帧数和实际格式；气声打包可能多出声道。中止留下的残片不能用。空闲前勿保存、切工程或改面板。格式和选轨只对本次生效，`destination`、`filename` 会留下并随保存写入，交付前核对。详见 [sv_render](../../../server/README.md)。

## 看差异落在哪里

每版存一份 UTF-8 清单，如 `E:/review/返歌/A.files.json` 内容为 `{"主旋律":"A_主旋律.wav","返し":"A_返し.wav","伴奏":"A_伴奏.wav","mix":"A_MixDown.wav"}`。按返回文件名映射，勿按请求顺序猜轨。按同样方式建 A2、B。将下例存为同目录 `job.json`。

```json
{
  "intent":"只改主旋律力度，保留促音闭塞和故意晚入的回应，伴奏不变",
  "range":[11,17],
  "groups":"B.groups.json","phones":"B.phones.json",
  "audio":{"origin":10,"before":"A.files.json","repeat":"A2.files.json","after":"B.files.json",
           "tracks":{"主旋律":"change","返し":"keep","伴奏":"keep","mix":"change"}}
}
```

```powershell
python -X utf8 -m tools.phrase_review E:/review/返歌/job.json
```

用原始 48 kHz、24 位双声道 PCM。按[乐句核验](../../../docs/phrase-review.md)读逐轨结果，分别查 A、B 音素表中「っ」前后的闭塞时长、下一辅音起点和「返し」相对主旋律的晚入量。保留原定错拍，不强行对齐。遇到母音无声化的拍，结合辅音能量和前后音素定位，缺少 F0 不能单独判成漏唱。先看 A/A2 波动，再看 B 对两份 A 的差异。`block` 暂停交付，`review` 查条件，`not_applicable` 换有效窗口。通过只说明声明的技术条件成立。

- **电平与音色**　在同一句首末音素间量各轨 RMS dBFS，比较主唱减伴奏、主唱减同期最响其他人声的 dB 差。静音窗不算比值。查平衡保留原增益；查音色另做试听副本，把较响人声按固定增益衰减到较弱者的同窗 RMS，混音对照保持伴奏一致。记录增益，RMS 匹配只是等响近似。
- **声道与削波**　在相同有效帧内逐声道记录 A、B 峰值、`B RMS dBFS − A RMS dBFS`、触及 PCM 正负极值的样本占比与连续触顶的工程秒。先排查新增触顶，再做等响副本，事后降音量无法修复已削平的波形。触顶只作导出与混音的检查项，单独报告，不计入唱法好坏，也不作为调低 Loudness、组响度或轨道增益的理由。对比双声道 RMS 与 `(L+R)/2` 的 RMS，折叠后骤降就查反相、延迟和声像。需要宿主单声道成品时另用 `channels: 1` 导出并实测。采样峰值不能证明真峰值合格；有 LUFS 或真峰值要求时用对应仪表复测最终文件，缺仪表就注明。
- **残差**　用前中后多个有声窗口核对伴奏偏移。仅在分轨齐全、同增益、路由可相加时，按声道用浮点计算 `总混 − Σ分轨`，记录残差 RMS、峰值和最强窗口。异常先查漏轨、错位、总线处理和削波。只有混音时，须先在无人声段验证伴奏对齐与增益，减去伴奏所得只作估计。

## 盲听包

判断唱法好坏的 A/B 一律先等响（`--match-rms`）再比较：响一点常被听成更好，轻一点常被听成更干净。原电平包只用来查平衡和触顶。

`cover.clarity-vs-dry-brightness-vs-presence`　同一句分别打包原电平干声、匹配电平干声和原电平混音。把促音两侧、无声化的拍和晚入回应都留在窗内。分别记录字音辨识、干声亮度和伴奏中的突出程度，不能用其中一项替代另两项。若干声需旁路效果，改用另导的干声文件。两份输入须同起点、同格式，支持单或双声道 16/24 位 PCM WAV，扩展 WAV 头用 Python 3.12+。每次指定新目录。

```powershell
python -X utf8 .agents/skills/sv2-render-review/scripts/blind_pack.py E:/review/返歌/A_主旋律.wav E:/review/返歌/B_主旋律.wav E:/review/返歌/dry --origin 10 --range 11 17
python -X utf8 .agents/skills/sv2-render-review/scripts/blind_pack.py E:/review/返歌/A_主旋律.wav E:/review/返歌/B_主旋律.wav E:/review/返歌/matched --origin 10 --range 11 17 --match-rms --repeat
python -X utf8 .agents/skills/sv2-render-review/scripts/blind_pack.py E:/review/返歌/A_MixDown.wav E:/review/返歌/B_MixDown.wav E:/review/返歌/mix --origin 10 --range 11 17
```

默认逐采样保留原电平。`--match-rms` 按整窗所有声道计算 RMS，只衰减较响副本，各声道共用同一增益，静音窗或衰减后量化成全静音的副本拒绝匹配。源文件不改，`key.json` 的 `gain_db` 记录两版施加的增益。匹配整段混音会同时改变伴奏，不能据此声称人声已等响。

`audition.controlled-ab`　只给听者各包的 `public/`。每包独立洗牌，编号跨包不对应。`--repeat` 随机多放一份相同 PCM 检查听辨一致性，不能代替独立渲染的 A2。听感判断仅交给可用的 `sv2-phrase-critique`，先锁定片内秒数、差别与把握，再看各自的 `key.json`。重复样本结论冲突则标为未确认。技能不可用时只交技术结果与待听样本。

## 重开与交付

空闲后用 `sv_save_project` 另存到新路径。用 `sv_open_project` 重开交付文件，保持 `noteCleanup: "keep"`，不丢弃未保存编辑。核对实际路径、警告、媒体可读性、声部覆盖与工程差异。等合成后重新采集组和音素，同设置换前缀重渲染，把重开前后差异和同版波动一起报告。整曲交付另查首尾、尾响截断、静音段、误入的节拍器或参考轨和最终编码文件。列出文件路径、大小、版本、实际范围、格式、异常与未验项，答案和工作快照留在交付包外。
