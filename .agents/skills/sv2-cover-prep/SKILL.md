---
name: sv2-cover-prep
description: Prepare a SynthV cover from UST, MIDI, lyrics, or audio. Use before arranging or tuning to verify tempo, reference excerpts, repeated sections, lead identity, and LRC syllable placement, or diagnose drift and transposition.
---

# 翻唱素材准备

交付可追溯的谱面、逐遍对齐证据和未决项。只读原件与工程，不写 `.svp`。先问清要还原哪版录音、哪一遍、哪条人声，以及是否有意改调或改速。已有记录能回答就直接用。

1. 为每个声部留文件名、摘要、来源版本、处理记录、起点和时间单位。把目标原唱、实际分析文件、伴奏、谱面和裸唱基线分开。校音版只代表处理后的唱法。
2. UST 按下方逐文件转换。MIDI、MusicXML、音频候选谱按[来源和对齐核验](references/alignment.md)准备。先核实展开后的段序、歌词和尾段，再测时钟。
3. 按同一份核验说明，用伴奏拍点检查全局和分段时差，再按遍次做 LRC 铺词和短窗听辨。缺原声时只交谱面，注明未验证的演唱判断。
4. 给 `sv2-vocal-arrangement` 交各声部 JSON、统一时间轴、源事件到遍次的映射和取舍表。每个发声事件标为主用、另层复用、跳过或未决，附移调半音与理由。检查漏音、重复占用和同轨重叠。由 `sv2-project-build` 接收已确定的部分。时钟失败的区间禁用该映射，保留原谱和失败证据。

## 从仓库根目录运行

输入和父目录需已存在。每次取新 `.json` 路径，两条示例可独立执行。

```sh
python -X utf8 .agents/skills/sv2-cover-prep/scripts/cover_prep.py lead.ust lead.json --encoding cp932
python -X utf8 .agents/skills/sv2-cover-prep/scripts/cover_prep.py lead.ust lead-check.json --encoding cp932 --anchors beats.csv --tolerance-ms 12
python -X utf8 tools/tests/test_cover_prep.py -v
```

- 按来源显式选 `cp932` 或 `utf-8-sig`（含无 BOM 的 UTF-8）。抽查原词，解码成功仍可能选错。只收单轨、480 tick/四分音符、`[#SETTING]` 有 Tempo、从 `[#0000]` 连号至 `[#TRACKEND]` 的顺序谱。正整数 Length，唱音 NoteNum 为 0–127。重复键、插件片段、零点速度冲突等直接报错。保留去首尾空白的原词，只认大写 `R` 为休止。别名、连音、呼吸标记另审。脚本忽略合成参数和其他扩展，遇非标准时间语义先核实或重新导出。
- JSON 顶层有 `source, sha256, encoding, ppq, tempos, notes`。`tempos` 是从零开始的 `{tick,bpm}` 变化表，事件上的 Tempo 从该事件起生效并延续。`notes` 每项有 `id,tick,length,lyric,pitch,start_s,end_s`。按 `(sha256,id)` 回查，`id` 从 0 起且含休止，`pitch=null` 为休止。先按原始 `[tick,tick+length)` 建时间轴，再筛唱音。秒数从谱首分段累加，跨声部核对变速点与共同拍点，不直接拼秒数。与宿主交换用 `tick * SV.QUARTER / ppq`，宿主索引从 1 起。
- 无拍点只产谱。带拍点的 `clock` 按下文核验，示例 12 ms 仅演示参数。退出 0 表示转换或所给拍点检查通过，1 表示留下 `passed=false` 报告，2 表示参数、输入或文件错误。脚本不解析 MIDI、音频或 LRC，也不从 CSV 猜遍次或验证拍点来源。

## 日语 UST 切句交给编排

先按 `lead.json` 的 `notes` 检查原词、休止、换气和遍次。逐句明确 `--phrase 句名 首id 尾id`，两端都包含，编号含 `R`。下例编号仅示意，用实际事件替换。

```sh
python -X utf8 .agents/skills/sv2-cover-prep/scripts/slice_ust.py lead.json slices.json --phrase A1 16 30 --phrase A2 32 45
```

1. 只用原始提取结果。范围可不相邻，未选事件不输出。重名、范围相交、全休止、时轴断裂、对齐失败或编排速度超出 20–400 BPM 时退出 2。脚本不猜分句、重叠、声部或移调，也不按参考倍率改谱。
2. `phrases` 中每音保留 `lyrics,pitch`，`onset,duration` 为从谱首算的绝对起拍与时长，单位四分音符。休止占时间但不发音，不延长邻音填空。共享边界取到小数点后九位。用 `source.events[句名]` 的 `id,tick,length,noteIndex` 对照原谱，句内 `noteIndex` 从 0 起，首尾及句中休止均为 `null`。全曲起速在 `bpm`，其余变速在 `tempo`，即使截取中段也不归零。
3. 逐音保留 `ん`、`っ`、`cl`、`-` 和拗音，不把促音并到前字。独立促音、失去前音的延音、漢字、`a か` 等連続音别名及未识别写法保留原词，列入 `pending`，退出 1 并留草稿。按原谱、音源别名表与同遍听辨逐项记下确认读法或继续待定。只做假名外形筛查，退出 0 也需确认声库发音。
4. 保留草稿作证据。核清后在新文件只取 `bpm,tempo,phrases`，按[日语分唱示例](../sv2-vocal-arrangement/references/example.json)补 `tracks`，确认声库后设 `language` 为 `japanese`。每句指定一次 `line`，其余复用由编排显式安排。不要把 `pending` 或 `source` 塞进分唱输入。用 `python -X utf8 .agents/skills/sv2-vocal-arrangement/scripts/arrange.py job.json plan.json` 验证，再按源映射逐音核对。
