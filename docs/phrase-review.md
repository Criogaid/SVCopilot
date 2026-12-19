# 按乐句核验 SV2 的演唱

先写一句能指导唱法的意图。比如「Wow 可以错落，回到歌词的第一个辅音要合上，主唱保持在中间」。先定哪些轨该动、哪些轨要保留，再比较分轨。技术核验能说明声音有没有按计划改变。唱得是否动人，需要回到上下句判断。

命令从仓库根目录运行。核验和 SVG 出图只用 Python 标准库，建议使用 Python 3.12 或更高版本读取 SV2 的扩展 WAV 头。只有采集新音素时间时需要连接 SV2。

## 把想唱的走向画给 Pi 看

在 Windows 上从这个仓库启动交互式 Pi，信任项目。已经开着 Pi 就输入 `/reload`。项目扩展只用 Pi 自带的接口和带 Tk 的 Python 3，不需要 npm 安装。加载时不会弹窗。

- **对着原曲线画**：直接说「打开 AVER 末副歌『魂辛辛』这一句，我想画一下」。Pi 先确认工程版本和声部，再用 `ask_pitch_curve` 打开小窗。青线是这版 SynthV 计算的音高，不是原唱录音。蓝条是谱面音高，歌词按谱面起止时间排列，没算出音高的地方断开。窗口标题下方标明工程、轨道和组名。
- **先画个想法**：输入 `/sv-curve` 打开空白画板，也可以输入 `/sv-curve か ら が ら`。有空格按音节分列，否则按单个字符分列。这里各字等宽，只表示先后和相对高低。

按住左键画线，松开后可以在别的字上另起一笔。鼠标移到某个字下方可看时间和与原线的高度差。支持 Ctrl+Z 撤销、Ctrl+Y 重做。可以补一句「别硬顶，晚一点再上去」。点「发送给 Pi」或按 Ctrl+Enter，把画布图、说明和走向交给当前对话；关闭窗口或按 Esc 不提交。只取画布，不截桌面。笔迹是唱法示意，没画的地方不代表要改，提交不会写入工程。

带原线时，Pi 读取[工程采集](../.agents/skills/sv2-project-build/SKILL.md)生成的分组 JSON，**不是直接读取 `.svp`**。例如：

```json
{"capture":"output/groups.json","track":"主唱","startSeconds":81.8,"endSeconds":84.5,"question":"最后一个字想怎么收尾？"}
```

选一条人声轨、最多 12 秒和 32 个音符，起止为工程秒。每次最多 32 笔。窗口不连接宿主；没有同版快照时先按采集流程准备，不要拿旧快照冒充当前唱法。回传的文字另附每笔的代表点（工程秒、手画 MIDI、原线 MIDI 或空值），完整形状看图。确定要改时再按[局部音高](../.agents/skills/sv2-pitch-editing/SKILL.md)核对工程、发音和上下句。

## 声部与区间

每句保存一份 UTF-8 的 `job.json`。以下示例检查左右叠唱的声像，主唱和 Wow 都应保持原样。

```json
{
  "intent": "Wow 结束时只让左右叠唱往中心靠，主唱和 Wow 保持原样",
  "range": [82.24, 86.97],
  "audio": {
    "origin": 81.8,
    "before": "wide.files.json",
    "repeat": "repeat.files.json",
    "after": "close.files.json",
    "tracks": {
      "叠唱·左": "change",
      "叠唱·右": "change",
      "主唱·副歌": "keep",
      "Wow 回应": "keep",
      "mix": "change"
    }
  },
  "groups": "capture.json",
  "phones": "phones.json",
  "timing": [
    {"lead": "主唱·副歌", "part": "叠唱·左", "maxMs": 15},
    {"lead": "主唱·副歌", "part": "叠唱·右", "maxMs": 15}
  ]
}
```

- `range` 是工程起止秒，含开始、不含结束。检查哪一小句就填哪一小句。多句合在一起时，一处变化就可能让整段显示有变化。
- `audio.origin` 是三次导出的共同起秒。整首从零开始，可省略。上例导出从 81.8 秒开始，第一段 0.44 秒留给前文。各版使用相同起止、效果器和导出设置，只改变本轮要试的内容。混响等效果会带入前文，整首与局部导出不宜混比。
- 核对分轨只需 `audio`。核对音头只需 `groups`、`phones` 和 `timing`。两者可以一起用。相对路径从声明所在目录解析，每份清单中的 WAV 路径则相对清单所在目录。
- 每个 `timing` 对按工程音符起点、歌词和首音素配对。若任一边的首音素落在区间内，就核对该音头。`deltaMs` 为配唱减主唱，负值是配唱先唱。故意错开的 Wow 可写 `{"lead":"Wow 回应","part":"呼应·左"}`，省略 `maxMs` 只观察。示例中的 15 毫秒仅适用于这两对齐唱。不同词或不同音符起点的卡农不宜这样配对。

## 准备材料

1. 同一宿主会话里对未改动的基线独立导出两次，分别记为 `before` 和 `repeat`。再导出候选 `after`。每次用同一条 `sv_render` 请求取总混和所需分轨，等写完再用。文件需为 48 kHz、24 位双声道 PCM WAV。保留原始电平和两个声道，别用转码或归一化后的文件。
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
   ```

   采集程序只读当前工程。它先用 `sv_render` 的 `waitSynthesis` 等合成稳定，按轨名查引用，再按每批最多 256 个组引用且合计不超过 1,048,576 个音符调用 `sv_phoneme_timing`，核对返回数量和引用顺序、宿主、工程路径、组身份、歌词、音符数量、位置与发音，拒绝未完成的合成和已有输出文件。音素表的值是各组返回的 `notes` 数组。键使用唯一组名，重名时使用 `UUID:offset`。离线核验也接受只覆盖部分声部的已有时间表，选中的每条轨必须完整。

   使用[工程采集技能](../.agents/skills/sv2-project-build/SKILL.md)时可一次生成这两张表。新分组表带宿主直接换算的 `startSeconds` 和 `endSeconds`。采集音素时独立读取同一音符的谱面起止秒，补入 `scoreStart` 和 `scoreEnd`，以微秒容差核对两次采集。原始 `start` 和 `end` 位于合成帧上，保留原值。带谱面秒的新分组表需要配套的新音素表。旧分组表仍可配旧音素表，只校验拍位和发音。

   若直接从 MCP 整理数据，`groups` 文件需要 `groups` 数组，各组包含 `track`、`name`、`id`、`offset` 和 `notes`。每个音符的 `onset` 是加过组偏移的工程位置，`duration` 和位置单位都是 blick，`lyrics` 是原歌词，`phonemes` 是宿主计算的空格分隔发音。音素表保持原始组内位置，音素起止则是工程秒。第一拍起唱的辅音可能早于工程零点，采集会保留负时间。音频窗口起点和容差仍须非负。两轨的首音素若都早于零点，窗口内不会有这对音头，需另查导出开头是否截断。宿主接口只返回每个音符的第一个音节。

## 核验与读图

```powershell
python -X utf8 -m tools.phrase_review 目录/job.json
python -X utf8 -m tools.phrase_review 目录/job.json --plot "叠唱·左" 目录/左侧.png
```

两条命令都会向标准输出写 JSON。第二条另存一张新图，不能覆盖旧图。用 `.svg` 可生成自包含的矢量图。用 `.png` 时调用 Windows 默认安装位置的 Edge，以临时配置在本机无界面渲染。指定分轨用本轨音素，`mix` 用 `timing` 指明的主唱。重叠唱词宜分轨查看。

图上 A、B 共用工程时间、双声道均方根电平和频谱色标。侧/中表示左右声道之差相对左右之和的能量比，极弱段留空。单侧变宽、两声道反相和混响都可能抬高它。歌词和音素来自同一份指定时间表，不能单凭边界认定某个辅音真的清楚。对比两版发音时分别采集。

| 状态 | 退出码 | 如何处理 |
|---|---:|---|
| `pass` | 0 | 声明的技术检查通过，仍需判断唱法和上下句。 |
| `observed` | 0 | 只有观察结果，没有设置要求通过的音头容差。 |
| `review` | 1 | 改动未体现、同版对照不足、音头无法配对等，按逐轨原因复核。 |
| `not_applicable` | 1 | 该段没有适用的声音或音头，先检查声部和区间。 |
| `block` | 1 | 保护轨明显变化、预期有声却静音，或音头超出约定容差。 |
| 输入或出图错误 | 2 | 查看标准错误，例如清单缺轨、错配时间表、区间越界。 |

逐项查看 `audio` 与 `timing`。`activeTracks` 只列出时间表覆盖且音素与本句相交的轨，未采集时为 `null`。静音、独奏、效果尾声和实际响度仍需从分轨判断。整句优先报告冲突和待复查项。若其他项通过而某个必改轨或严格音头要求没有可用样本，整句仍需复查。

比较工具分别计算两个声道所有采样的峰值差和均方根差。`difference` 比较 A 与 B，`repeatDifference` 比较两次 A，`fromRepeat` 比较第二次 A 与 B。候选相对两份基线的两项差异都超过[同版波动的两倍](../tools/phrase_review.py#L15)且峰值差大于 24 位的一个量化步长，才认定有明确变化。这是核对写入的保守余量，不能据此断定人耳听得到。

两份基线必须来自同一工程和设置。若两次导出的差异电平已经达到其中一份的信号电平，先复查导出条件。没有重复导出时，非零差异留待复查。有声的保护轨采样完全相同，说明这段波形没变。必改轨出现相同结果时要继续查。
