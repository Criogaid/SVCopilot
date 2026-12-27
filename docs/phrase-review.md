# 乐句测量与 Pi 扩展用法

`phrase_review` 测量两版分轨的电平、差异和声部起音偏移，只输出数值，不给结论。

命令从仓库根目录运行。测量和 SVG 出图只用 Python 标准库，建议使用 Python 3.12 或更高版本读取 SV2 的扩展 WAV 头。只有采集新音素时间时需要连接 SV2。

## 让当前 Pi 会话直接听音频

在 Windows 仓库根目录启动交互式 Pi，信任项目，已有会话先用 `/reload`。项目扩展只为支持音频输入的 `openai/gpt-6.3-astra`（Responses）启用音频传送。需要 Python 3 和本机 FFmpeg（PATH 或 `~/.agent-tools/bin/ffmpeg.exe`）。不依赖 SynthV 运行，也不用另配密钥。

**发送前先确认有权提交该片段。** `/audio` 和 `listen_audio` 会把音频直接发给当前模型网关。普通复核默认做本地测量。拖入文件路径本身不代表要求试听。明确要求直接听，或本地证据无法解决会影响取舍的关键听感问题时，助手先说明问题和时间，再按当前音频政策取最短必要片段。禁听要求和声库校准限制始终适用。

- **手动发送**可输入 `/audio "D:\音乐\主唱 A.wav" 2:38-2:42 高音听起来紧吗？`。时间紧跟路径，按文件头计时。每次只写一个范围，用秒数或分秒表示，省略单位。`158-162`、`2.55–3.92`、`0:02.55 - 0:03.92` 都可用。分秒写法中秒数要补足两位，可加小数。
- **听前 30 毫秒**请写 `/audio "file.wav" 0-0.030 起音清楚吗？`。`0-30` 表示 30 秒。带单位的 `0-30 ms`、多个范围或用小节数和拍数限定片段都会提示改写。先把所需片段换成文件里的起止时间。
- **省略范围会发整份文件**。范围后和整文件提问都可写普通问句，例如 `2番の歌い方は？`。含其他不明确数字的提问可能被拒绝。遇到这种情况，先按明确时间范围发送片段，再用文字补充问题。
- **文件名**可相对仓库根目录。每次只写一个路径。带空格、引号或多处扩展名时，用成对的英文引号括住整个路径。比如 `"a.wav copy.wav"` 是一个文件。带引号的 `"@a.wav"` 保留文件名开头的 `@`，不带引号的 `@a.wav` 引用 `a.wav`。
- **让助手对照**可以说「听一下两版主唱 2:38 到 2:42，比较起音」。`listen_audio` 一次可取一到四段。各版文件原点不同时需先换算到同一工程窗口。
- **单次附带**适用于手动命令和工具默认行为。普通复核的原卡尚未获回答时可以随请求重试。初校受[校准记录](../.agents/skills/sv2-voice-calibration/SKILL.md)与上级规则限制，已预扣但中断时不得借重试再次附带。只引用卡片文字不会重发音频。当前分支已有回答、原卡被编辑或旧版手动命令自动设了常驻时，不再自动附带。只有实际收到音频的那一版可标为已听。
- **重复附带**仅在用户明确要求且当前政策允许时使用 `listen_audio` 的 `keep`。合计最多 600 秒，超出时该次改为单次。恢复会话或 `/reload` 后，仍需附带的片段会重新读取，编码内容一致才发送。上下文压缩或分支摘要后停止重发摘要前的片段。

支持 WAV、MP3、FLAC、M4A、AAC、Ogg 和 Opus。每段最短 12.5 毫秒、最长 300 秒，每个请求合计最多 1200 秒。工具上限不增加可试听额度。只取第一条音轨，转为 24 kHz 单声道后按左右端点各自取最近采样，半帧向后，含起点、止于终点前。越界会报错。再用 128 kbps Opus 压缩，不做响度匹配。判断声像或立体声相位仍要检查原文件。

卡片将实际片段分为 48 格，显示各格峰值的平方根。展开可看完整路径。会话文件保留问题、绝对路径、时间范围和波形，不保存音频数据。插件把 `input_audio` 放入相应的消息或工具结果。网关或其他扩展的日志与留存由各自管理。

## 把想唱的走向画给 Pi 看

在 Windows 上从这个仓库启动交互式 Pi，信任项目。已经开着 Pi 就输入 `/reload`。项目扩展只用 Pi 自带的接口和带 Tk 的 Python 3，不需要 npm 安装。加载时不会弹窗。

- **对着原曲线画**：直接说「打开 AVER 末副歌『魂辛辛』这一句，我想画一下」。Pi 先确认工程版本和声部，再用 `ask_pitch_curve` 打开小窗。青线是这版 SynthV 计算的音高，不是原唱录音。蓝条是谱面音高，歌词按谱面起止时间排列，没算出音高的地方断开。窗口标题下方标明工程、轨道和组名。
- **先画个想法**：输入 `/sv-curve` 打开空白画板，也可以输入 `/sv-curve か ら が ら`。有空格按音节分列，否则按单个字符分列。这里各字等宽，只表示先后和相对高低。

按住左键画线，松开后可以在别的字上另起一笔。鼠标移到某个字下方可看时间和与原线的高度差。支持 Ctrl+Z 撤销、Ctrl+Y 重做。可以补一句「别硬顶，晚一点再上去」。点「Send to Pi」或按 Ctrl+Enter，把画布图、说明和走向交给当前对话；关闭窗口或按 Esc 不提交。只取画布，不截桌面。笔迹是唱法示意，没画的地方不代表要改，提交不会写入工程。

带原线时，Pi 读取 [`project.py capture`](../tools/project.py) 生成的分组 JSON，**不是直接读取 `.svp`**。例如：

```json
{"capture":"output/groups.json","track":"主唱","startSeconds":81.8,"endSeconds":84.5,"question":"最后一个字想怎么收尾？"}
```

选一条人声轨、最多 12 秒和 32 个音符，起止为工程秒。每次最多 32 笔。窗口不连接宿主；没有同版快照时先按采集流程准备，不要拿旧快照冒充当前唱法。回传的文字另附每笔的代表点（工程秒、手画 MIDI、原线 MIDI 或空值），完整形状看图。

## 声部与区间

每句保存一份 UTF-8 的 `job.json`。以下示例比较左右叠唱声像改动前后的录音，并测量两边叠唱相对主唱的起音。

```json
{
  "range": [82.24, 86.97],
  "audio": {
    "origin": 81.8,
    "before": "wide.files.json",
    "repeat": "repeat.files.json",
    "after": "close.files.json",
    "tracks": ["叠唱·左", "叠唱·右", "主唱·副歌", "Wow 回应", "mix"]
  },
  "groups": "capture.json",
  "phones": "phones.json",
  "timing": [
    {"lead": "主唱·副歌", "part": "叠唱·左"},
    {"lead": "主唱·副歌", "part": "叠唱·右"}
  ]
}
```

- `range` 是工程起止秒，含开始、不含结束。检查哪一小句就填哪一小句。多句合在一起时，一处变化就可能让整段显示有变化。
- `audio.origin` 是三次导出的共同起秒。整首从零开始，可省略。上例导出从 81.8 秒开始，第一段 0.44 秒留给前文。各版使用相同起止、效果器和导出设置，只改变本轮要试的内容。混响等效果会带入前文，整首与局部导出不宜混比。
- `audio.tracks` 是不重复的轨名数组。`audio.repeat` 可省略。
- 测量分轨只需 `audio`。测量音头只需 `groups`、`phones` 和 `timing`。两者可以一起用。相对路径从 `job.json` 所在目录解析，每份清单中的 WAV 路径则相对清单所在目录。
- 每个 `timing` 对按工程音符起点、歌词和首音素配对。若任一边的首音素落在区间内，就测量该音头。`deltaMs` 为配唱减主唱，负值是配唱先唱。不同词或不同音符起点的卡农不宜这样配对。

## 在同一专用宿主从空白副本建谱

`tools.project build` 仍从新开的空白宿主开始。如果已经在一台专用宿主中试过声部，可从本轮预留的空白模板另存一份新的工作副本，用 `project.build(..., blank_copy=...)` 建新谱。只对自己保存的空白模板使用。先核对 PID、owner、路径、无未保存修改、空白模板来源和预期的拍号、混音设置。不要用现有歌曲或删除音符后的文件当空白模板。

`s` 为已核验的 `Session`，`folder` 是本轮的 Path，`plan` 是已复核的分唱表对象。模板、工作用空白副本与输出三份路径不同。示例里的两个新文件必须不存在。

```python
from tools import host_session, project

# 先核实可换工程，保留原模板和每次使用的工作副本。
s.open_project(folder / "blank.svp")
copy = folder / "blank-for-take.svp"
s.save_as(copy)
with host_session.at_instance(s.identity):
    result = project.build(plan, folder / "take.svp", None, blank_copy=copy)
```

`blank_copy` 只核对当前已打开的工作副本，不负责打开它。要使用伴奏时，第三个参数传给定伴奏的 Path。必须为 agent 宿主、已保存、单条人声轨、仅空主组、空工程库、仅一个起始速度标记。预检与提交之间复核宿主、文件、空白主组和撤销状态。停播后才提交。分唱表不得携带 `blankPath`、`blankId` 或 `expected`。失败时先看当前工程及实际生成的文件，不自动覆盖副本或重放。另存完成后核对新路径、轨道、组、歌手、语言和媒体，再按谱、音素与实际渲染复验。

## 准备材料

1. 导出未改动的基线，记为 `before`，再导出候选 `after`。宿主会缓存合成结果，同一会话里重复导出同一版通常逐采样相同，所以 `repeat`（基线的第二次导出）只需在会话开始时导一次，用来确认这一点。每次用同一条 `sv_render` 请求取总混和所需分轨，等写完再用。文件需为 48 kHz 双声道 WAV，24 位 PCM 或 32 位浮点均可，选一种即可。浮点会保留超过 0 dBFS 的采样。保留原始电平和两个声道，别用转码或归一化后的文件。
2. 每份 `*.files.json` 都是轨名到文件路径的映射，总混使用 `mix`。保留原轨名的空格，用宿主返回的实际文件名。已有调音会话可以直接保存 `Session.render` 返回值。下例中 `s` 是已核对的会话，`out` 是输出目录，`label` 每次换一个新名字。

   ```python
   import json

   tracks = ["主唱·副歌", "叠唱·左", "叠唱·右", "Wow 回应"]
   files = s.render(out, label, tracks=tracks, mixdown=True, range_seconds=(81.8, 87.5))
   with (out / f"{label}.files.json").open("x", encoding="utf-8") as stream:
       json.dump({k: v.name for k, v in files.items()}, stream, ensure_ascii=False)
   ```

3. 需要歌词、声部分工或音头时，在候选工程合成完成后调用调音工具箱的 `Session.read_groups`。保留要检查的整条人声轨。调用后保持工程不动，立刻采集音素。旧时间表只用于其对应的版本。

   ```python
   s.wait_synthesis()
   s.read_groups({"output": str((out / "capture.json").resolve()), "tracks": tracks,
                  "stepSeconds": 0.005, "params": ["pitchDelta"]})
   ```

   ```powershell
   python -X utf8 -m tools.phrase_capture 目录/capture.json 目录/phones.json
   # 多宿主时必须加 --pid 实际PID；先核对是生成 capture.json 的那个宿主。
   ```

   采集程序只读当前工程。它先用 `sv_render` 的 `waitSynthesis` 等合成稳定，按轨名查引用，再按每批最多 256 个组引用且合计不超过 1,048,576 个音符调用 `sv_phoneme_timing`，核对返回数量和引用顺序、宿主、工程路径、组身份、歌词、音符数量、位置与发音，拒绝未完成的合成和已有输出文件。音素表的值是各组返回的 `notes` 数组。键使用唯一组名，重名时使用 `UUID:offset`。离线测量也接受只覆盖部分声部的已有时间表，选中的每条轨必须完整。

   运行 `python -X utf8 -m tools.project capture 工程.svp groups.json --phones phones.json` 可一次生成这两张表。新分组表带宿主直接换算的 `startSeconds` 和 `endSeconds`。采集音素时独立读取同一音符的谱面起止秒，补入 `scoreStart` 和 `scoreEnd`，以微秒容差核对两次采集。原始 `start` 和 `end` 位于合成帧上，保留原值。带谱面秒的新分组表需要配套的新音素表。旧分组表仍可配旧音素表，只校验拍位和发音。

   [可见区间](score-analysis.md#采集坐标与工程时钟)不改变原组键或槽位。先把音素行按原序号配对，再排除静音和引用范围外的音；不要从输入表删行。仍出声的音缺音素或原谱秒不符时拒绝配对。局部裁剪只截去被切过的一侧，`Syllable.original` 保留原始音素，`phones` 用于测量。裁掉音头时不把截断点纳入两轨起音差。同轨有两个可见音节共用原始起点时，按起点配对的接口仍拒绝歧义，需分开采集。

   若直接从 MCP 整理数据，`groups` 文件需要 `groups` 数组，各组包含 `track`、`name`、`id`、`offset` 和 `notes`。每个音符的 `onset` 是加过组偏移的工程位置，`duration` 和位置单位都是 blick，`lyrics` 是原歌词，`phonemes` 是宿主计算的空格分隔发音。音素表保持原始组内位置，音素起止则是工程秒。第一拍起唱的辅音可能早于工程零点，采集会保留负时间。音频窗口起点和容差仍须非负。两轨的首音素若都早于零点，窗口内不会有这对音头，需另查导出开头是否截断。宿主接口只返回每个音符的第一个音节。

## 在改音素前核对时间原点

用同版的组表与音素表，按组内 1 起算的音符、槽位查看前后文。这里只读，不往工程写入。轨内重名可用 `--id` 和 `--offset`（组引用的 blick 偏移）消歧。

```powershell
python -X utf8 -m tools.boundary docs/examples/vocal-design/score.json docs/examples/vocal-design/phones.json --track Solo --group demo --note 1 --try-left-offset 2 0.020
```

这是人工示例。第 2 槽 `o` 的模型左界为 1.540 s。拟将 `leftOffset` **替换为** 0.020，不是给已有编辑再加 20 ms。`leftOffsetHypotheses` 列出三种算法，均不是实唱预测：

| 从哪里起算 | 加 0.020 后的工程秒 `at` | 相对模型左界 `shiftMs` |
|---|---:|---:|
| `fromModelNote` 合成帧音头 | 1.525 | −15 |
| `fromScore` 谱面音头 | 1.520 | −20 |
| `fromPhone` 音素模型左界 | 1.560 | +20 |

即使拟填的值和已存值完全相同，`shiftMs` 的参照仍是模型左界，不是对前一版的改变量。不同原点下，正值也可能给出相反的移动方向。`afterPreviousStartMs` 是离前一音素开始还有多少毫秒的空间（拟定位置减前音素开始），`untilPhoneEndMs`、`untilNextStartMs` 分别是到本音素结束、下一音素开始的剩余毫秒。零或负值提示碰到或跨过该界，不裁掉负时间，也不判定宿主会怎样处理。只看同组相邻三音内的音素；未给出的邻界或谱秒为 `null`。预演要求这几个音均可见且没被裁切，模型音符与已知谱面区间相交，音素起点不倒序。这只是基本检查，不能证明全部时钟或槽都正确。省略 `--try-left-offset` 只看原报告，`edited` 仍是采集到的槽属性。

[宿主实测限制](sv-lua-api.md#verified-pitfalls)：即使采集的合成时序不变，渲染仍可能改变。保存后核对槽号与符号，用同版重导和相同工程秒的干声对照元音、收尾和下一字，不要把假设写成“测得边界”。

## 测量与读图

```powershell
python -X utf8 -m tools.phrase_review 目录/job.json
python -X utf8 -m tools.phrase_review 目录/job.json --plot "叠唱·左" 目录/左侧.png
```

两条命令都会向标准输出写 JSON。第二条另存一张新图，不能覆盖旧图。用 `.svg` 可生成自包含的矢量图。用 `.png` 时调用 Windows 默认安装位置的 Edge，以临时配置在本机无界面渲染。指定分轨用本轨音素，`mix` 用 `timing` 指明的主唱。重叠唱词宜分轨查看。

图上 A、B 共用工程时间、双声道均方根电平和频谱色标。侧/中表示左右声道之差相对左右之和的能量比，极弱段留空。单侧变宽、两声道反相和混响都可能抬高它。歌词和音素来自同一份指定时间表，不能单凭边界认定某个辅音真的清楚。对比两版发音时分别采集。

测量成功时退出码为 0。输入或出图错误为 2，原因写在标准错误，例如清单缺轨、错配时间表、区间越界。

| 字段 | 内容 |
|---|---|
| `range` | 工程起止秒 |
| `activeTracks` | 时间表覆盖且音素与本句相交的轨，未采集时为 `null` |
| `audio.<轨名>.active` | 该轨在本句是否有音素，没有该轨的时间表时为 `null` |
| `audio.<轨名>.rms` | `before`、`after`、`repeat` 各自的均方根电平，满刻度为 1，没有 `repeat` 时该项为 `null` |
| `audio.<轨名>.difference` | 改动前与改动后的峰值差 `peak` 和均方根差 `rms` |
| `audio.<轨名>.repeatDifference` | 两份基线之间的差异，没有 `repeat` 时为 `null` |
| `audio.<轨名>.fromRepeat` | 第二份基线与改动后的差异，没有 `repeat` 时为 `null` |
| `timing[].attacks` | 各音头的时间、歌词、首音素和 `deltaMs` |
| `timing[].maxAbsMs` | 偏移绝对值的最大值，没有可配对的音头时为 `null` |
| `timing[].unmatchedOnsets` | 只有一边有音符，或歌词、首音素不同的音符起点（blick） |

差异按两个声道的所有采样计算。`repeatDifference` 反映同一版两次导出之间的波动，两份基线需来自同一工程和设置才有可比性。数值不能说明人耳是否听得出，`active` 也只来自音素表，静音、独奏和效果尾声要看分轨电平。
