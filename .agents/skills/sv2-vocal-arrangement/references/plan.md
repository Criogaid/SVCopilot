# 离线分唱表

从仓库根目录运行。示例以日语短句演示分唱。建轨前核对两库是否可用。输出路径必须尚不存在。

```sh
python -X utf8 .agents/skills/sv2-vocal-arrangement/scripts/arrange.py .agents/skills/sv2-vocal-arrangement/references/example.json plan.json
python -X utf8 -m unittest tools.tests.test_vocal_arrangement
```

复制 [示例](example.json) 作新曲输入。先填时间轴，再填分句和轨道。

- 必填 `bpm` 为第 0 拍速度。可选 `tempo` 为后续变速点数组，如 `[{"beat":4,"bpm":108}]`。速度均为 20–400，beat 是绝对四分音符拍位，换算为 blick 后须大于零且严格递增。定速可省略 tempo。沿用原曲速度图，不能把秒数直接当拍位。

- `phrases` 是句名到非空音符数组的映射。每音必填 `onset,duration,pitch,lyrics`，可选非空的 `language`、`phonemes` 原样传递。前两项为工程绝对起拍和时长，单位均为四分音符，起拍非负，时长为正。音高是 0–127 的 MIDI 整数，歌词是非空字符串。按时间排列，保留休止。先把引用偏移和移调计入，勿重复加。
- `tracks` 是非空数组。每轨给唯一 `name`、`singer`、`language` 和非空 `parts`。每项给轨内唯一 `name`、来源句名 `phrase` 和 `role`，额外字段见下表。

| role | 额外字段与处理 |
|---|---|
| line | 每个来源必须且只能有一次，保留原时间。可选整数 octaves 整八度移动，默认 0 |
| double | 同时加唱，允许同样的 octaves。只生成独立谱面，另行确认演唱差异 |
| response | 必填 at 指定复述首音的绝对拍位，保留内部时距。可选 octaves |
| lower / upper | 下 / 上三度。必填 scale 与 chords，不接受八度或时移 |

示例在开头留一拍（120 BPM 时为 500 毫秒）。原先「きっ」落在第 0 拍，两轨的首辅音实测分别早于音频起点 95 和 125 毫秒，导出时可能被截断。示例把音符、和弦、复述和变速点一起后移一拍。真实工程已有伴奏和时间基准，自动平移会破坏对齐。生成器保留原拍位，先核对首音素与音频起点，再决定是否需要给全部素材预留时间。

Lead 和 Reply 在第 1 拍同起，Reply 唱下三度。两段和弦分别覆盖第 1 至 2 拍、第 2 至 3 拍。休止四分之一拍后，Reply 在第 3.25 拍低八度回答。该音跨第 4 拍的变速点，仍占一拍。Lead 在第 4.5 拍复述原谱音高。response 复用来源句的节奏和音高，若要复述降过八度的回答，需同样指定 octaves。跨变速区复述时，拍数相同但秒数可能不同。

试唱文件可把每条试句及音阶分别写入 phrases。首位候选用 line，其余用 double，在各自的轨上用 response 排另一个八度，at 取全套原区结束后留出换气的位置。需不同歌词或旋律时另写来源句，用 line 分配。

scale 是局部调式七个不重复的绝对音级，C=0 至 B=11。chords 为按起拍排列且无重叠的数组，每项含 onset、duration 和不重复的和弦音级数组 pcs。按音阶走两级，跨八度连续。每音覆盖的所有半开区间都要有和弦依据。调外音、缺标或越界会拒绝生成。转调处另分句，需自定义走向可把独立和声写成新来源。非和弦音在标准错误列出组名、窗口和音高，保留候选供听审。

输出与 [建轨脚本](../../sv2-project-build/scripts/build.lua) 对接。保留 bpm、传入的 tempo 和轨序。每轨只含 name、singer、language、groups，每组只含 name、notes。分唱字段留在输入文件，blankId 由建轨时提供。组按首音排序，同轨每组须在下一组开始前结束，允许首尾相接。若要在组内休止处插入另一组，先拆句。跨轨可重叠，仍需检查同一歌手能否实际接唱。谱面边界无法证明合成音素也不相撞。
