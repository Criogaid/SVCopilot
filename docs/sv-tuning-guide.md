# SynthV 2 调教规则（基于参考工程实测）

本文件给通过 `sv_eval` 调教或生成工程的 AI 使用。规则从作者本人的参考工程中统计得出，不是通用教程；与 `docs/sv-lua-api.md` 配合使用（后者管 API 和坐标系，本文件管"怎么调"）。

## 证据范围

- 参考工程位于本地 `reference/工程文件/`（不入库，含第三方工程，不得再分发）。
- **主要依据**：SV2 时期作品，均为 SVR3 / SV2 AI 声库：
  - `250706-今年夏天`（中文抒情，PASTEL / ROSE）
  - `260403-皆大欢喜`（日语，5 人）
  - `260411-Borderline`（日语，8 主唱轨 + 4 和声轨）
  - `260514-Maihime`（日语 EDM，4 主唱 + 4 和声）
- **次要依据**：2024–2025 年的 SV1 作品（POPY/ROSE AI，SVR2）。其中 `限りなく灰色へ`、`POPPY` 使用了"从人声提取音符"，时值与 `pitchDelta` 来自提取结果，**不能当作手调习惯**。
- 作者的作品几乎都是翻唱：工程里带原唱人声与伴奏音频轨用于对齐，音符按原唱扒出。原创曲没有这个参照，节奏与旋律的细节只能在写旋律时体现。

## 1. 分组：一句歌词一个组

- 按乐句切 `NoteGroup`，组名直接写这句歌词：
  - Borderline 共 122 组，每组中位数 15 个音符；Maihime 共 94 组，中位数 10 个。
  - 和声组名加 `h/` 前缀，喊声写成 `Hey-G` 这类组名。
- 组是承载声线模式与音量、张力等参数的单位。同一句歌词需要换音色或换力度时，就切成新的组，而不是去画参数曲线。
- 不要整段副歌塞进一个组；更不要把多段副歌整体复制后只改歌词。每句要能单独调声线。

## 2. 声线模式（Vocal Modes）

- 每组只开 1 个模式（偶尔 2–3 个），三个分量 `pitch`、`timbre`、`pronunciation` **取相同值**，并且取整档：0 / 20–25 / 50 / 80 / 100 / 150。
  - 例：`{Powerful = {pitch = 100, timbre = 100, pronunciation = 100}}`。
  - 不要用 48/50/42 这种三分量各不相同的零碎值。
- 模式名因声库而异，写之前先用 `sv_list_singers` 查该声库的 `vocalModes`；Lua 不校验名字，写错的名字不会报错。
- 模式选择跟着角色与段落走：
  - Borderline：副歌主要用 `Powerful` / `Pop` 的 50–100 档；喊声用 `Powerful 150`。
  - Maihime：按角色固定人设，例如竹下美依子每组都是 `Cute 0 + Lovely 50 + Soft 50`。
  - 今年夏天：抒情和声用 `Whisper` 0–70 档，加倍轨用 `Ballad / Mellow / Natural`。
- 给组单独设了模式时，工程文件里该组的 `vocalModeInherited` 都是 `false`。设了 `vocalModeInherited: true` 的组一律不带模式参数，直接继承轨道。
  - Lua 的 `getVoice()` / `setVoice()` 不读也不改这个继承标志，Lua 新建的组默认继承。实测 `setVoice` 写入 `vocalModeParams` 后该组仍是 `vocalModeInherited = true`，组级模式不生效。
  - 写组级模式的同一个 `sv_eval` 脚本里调用 `SVMCP.setVocalModeInherited(ref, false)` 关掉继承，与建组、设声线并入同一步撤销。单独修改某个已有的组时，也可以用 MCP 工具 `sv_vocal_mode_inheritance`（`trackIndex`、`groupIndex`、`inherited = false`）。只传 `trackIndex` 可列出整轨每组的继承状态，用于核对。

## 3. 动态靠组级参数，不画逐音符曲线

- SV2 时期作品几乎没有参数自动化：
  - Borderline 全工程只有 `loudness` 4 个点、`tension` 3 个点；
  - Maihime 只有 `tension` 9 个点；
  - 今年夏天几乎为 0。
- 力度、音色差异全部通过组级 `voice` 参数实现（Lua：`ref:setVoice{...}`）。

| 参数 | 实测取值 | 用法 |
|---|---|---|
| `paramLoudness` (dB) | 齐唱时每人 `-3`；全员和声下的和声组 `-7`；喊声 `-7`；独唱句 `0 … +4`（Maihime 常用 `+4`） | 按同时发声的人数做增益分配 |
| `paramTension` | `0.1 / 0.2`，个别到 `0.3–0.4` | 段落张力 |
| `paramBreathiness` | `±0.1 … 0.2`，抒情声部到 `-0.2` | 角色或段落气声 |
| `paramGender` | `-0.12 … +0.25` | 区分同一声库的不同角色 |
| `paramToneShift` | `±100` | 角色音色区分（皆大欢喜） |
| `singers` / `spacing` | `5` / `0.7`（文件里是 `choirNumStems` / `choirSeatingSeparation`） | 合唱叠层，用于喊声 |

- 逐音符画 `loudness`、`tension`、`breathiness`、`mouthOpening`、`vibratoEnv` 小起伏不是作者的做法，也不要以"一音符一点"的方式批量生成。

## 4. 音高

- SV2 作品完全依赖 SVR3 自动音高：Borderline、Maihime、今年夏天的 `pitchDelta` 都是 0，`pitchControls` 也基本为 0。
- 皆大欢喜的 294 个 `pitchControls` 是密集曲线；它的 `pitchDelta` 绝对值 p90 只有 0.55 音分，看起来是从旧工程转换来的，不作为常规手法。
- 颤音只用音符属性 `dF0VbrMod` 点调（取值 0 或 2，例如 `note:setAttributes({dF0VbrMod = 2})`）。不全局画 `vibratoEnv`。
- SV1 时期的 `dF0Left/Right`、`tF0*` 属性是 SVR2 声库的手法，SVR3 声库不要沿用。

## 5. 节奏与时值

- 音符落在**真实的节奏细分**上：16 分、32 分、三连音。
  - Borderline 约 82% 落在 16 分网格，偏离网格的主要是 32 分（120 BPM 下约 60 ms）和三连音（120 个）。
  - Maihime 有三连音 136 个。
  - 这些都是旋律本身的切分，**不是随机人性化抖动**。不要给音符加随机偏移。
- 时值分布（Borderline、Maihime、皆大欢喜）：p10 = 1/16，p50 = 1/8，p90 = 3/16 到约 1/4 拍以上。八分音符占比在 31–59% 之间。
  - 原创旋律如果 80% 都是八分音符、节奏型一路相同，听感会很机械。要在旋律写作阶段加入切分、前置弱起、三连音和长音。
- 约 85% 的音符与下一个音符无缝连接（legato）。
  - `-` 表示同一音节的延长（转音），`+` 用于多音节单词的分配。
- 慢歌整首扒速度：今年夏天有 27 个速度标记。

## 6. 呼吸

- 快歌很少放 `br`：Borderline 1740 个音符中只有 6 个，Maihime 只有 1 个。
- 抒情曲多一些：今年夏天 1070 个音符中有 36 个，饯别之鸟 867 个中有 70 个。
- 呼吸主要靠乐句间留空，由引擎自动处理。

## 7. 歌词与发音

- 日语助词手动指定音素：`は → w a`、`へ → e`、`を → o`。
- 日语歌里的英语词：设 `languageOverride = "english"`（音素集 arpabet），音素写成**日式英语**的发音，例如：
  - `World → w aa l d`
  - `Nonfiction → n ow` + `sh ao n`
  - `dance → d aa n s`
  - `doll → d ow l`
- 用日语声库唱中文时（SV1 作品），全曲音符设 `languageOverride = "mandarin"`（xsampa）。
- 念白、Rap 句子用 `note:setMusicalType("rap")`。Borderline 有 140 个，允许丰川祥子先富起来有 170 个。

## 8. 和声

- 和声单独成轨（`harmony1…4` / `<角色> - harmony`），组名对应主唱句。
- 节奏跟主唱：Borderline 和声 99% 的起音与主唱重合，Maihime 为 84–97%。这是 J-pop 和声的常态，不算缺陷。
- 音程：
  - Borderline 和声大多在主唱**下方** 3–5 个半音（小三度、大三度、纯四度合计约 80%），二度不超过 7%。
  - Maihime 还会大量用同度、八度叠唱（0 / 12）。
- 和声组大多继承轨道声线；在全员唱段里压到 `-7 dB`。
- 加倍：另开一轨用其他声库唱同一旋律，压到约 `-2.65 dB`，搭配 `Ballad / Mellow / Natural` 等柔和模式（今年夏天的 `Dup` 轨）。

## 9. 声像与混音

- 参考工程所有人声轨 `pan = 0`、`gain = 0`。声像与混音在外部 DAW 由混音师完成，不在 SV 内摆位。
- SV 导出人声时用单声道，不选"附加/分离气声声道"（见 `reference/工程文件/260913-SV导出音频声道注意事项`）。

## 10. 自检清单（提交前逐条核对）

先调用 MCP 工具 `sv_check_project`。它会自动检查以下几项：块是否重叠、音符是否落在块外、一块是否不止一句、声线取值、设了组级声线的块是否仍在继承、pan、默认块名、pitchDelta。其余各项（音素、和声音程、节奏型）仍要人工核对。

1. 每句歌词一个组，组名等于歌词；和声组名带 `h/`。
2. 每组声线模式只开 1 个（最多 3 个），三个分量相同且取整档；用 `sv_vocal_mode_inheritance` 确认设了模式的组 `vocalModeInherited = false`。
3. 动态写在 `paramLoudness/Tension/Breathiness/Gender` 等组级参数上，没有逐音符参数曲线。
4. 没有画 `pitchDelta`；颤音只用 `dF0VbrMod` 点调。
5. 旋律包含切分、三连音或 32 分弱起等节奏变化，八分音符占比不超过约 60%。没有随机时间抖动。
6. 助词 `は/へ/を` 和英语词的音素已手动指定。
7. 和声在主唱下方三度或四度为主；连续的二度要去掉。
8. SV 内 `pan = 0`；混音、摆位在外部完成。
