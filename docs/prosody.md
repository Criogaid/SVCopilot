# 逐句对照演唱语气

`tools.audio.prosody` 对比已校时的两份单声部演唱。它列出每句最值得复听的字，将谱面、SV 计算音高、干声和参考分开。读者可以核对一句到底是音区不同、起落不同，还是元音时机和力度不同。命令不会访问宿主、改工程、拟合修音曲线或判定情绪。`heard` 始终为 `false`。

## 输入和调用

1. 取同版的 [分组和音素快照](phrase-review.md) 及单轨人声。组里要有速度图和引用范围。音高采集可缺，缺时 SV 一栏留空。先核对参考的调、速度、起点和段落，检查前中后的漂移。可用 [reference_prep](audio-analysis.md) 校时，不能只对上第一拍。不要用总混或多声部叠唱估计独唱音高。分离得到的参考仍可能有串音。
2. 两份单轨各取一次 [CREPE](audio-analysis.md) 结果。输入为每 10 ms 一帧的 `[文件秒, MIDI 或 null, 周期性]`，两边可以各有起点。已有文件可以直接复用。下例将新文件写到示例歌曲目录，请按实际路径和音频起点替换。

~~~powershell
$dir = 'output/song'
$py = '.venv/Scripts/python.exe'
& $py -B -X utf8 -m tools.audio.crepe_pitch "$dir/lead.wav" "$dir/lead-f0.json" --bin-centers
& $py -B -X utf8 -m tools.audio.crepe_pitch "$dir/ref.wav" "$dir/ref-f0.json" --bin-centers
& $py -B -X utf8 -m tools.audio.prosody "$dir/A.groups.json" "$dir/A.phones.json" `
    --version A --track Lead --dry-f0 "$dir/lead-f0.json" --ref-f0 "$dir/ref-f0.json" `
    --origin 0 --ref-origin -0.1 --audio "$dir/lead.wav" "$dir/ref.wav" `
    --phrase first Verse 1 8 --phrase second Verse 9 16 --text -o "$dir/comparison.json"
~~~

`--origin` 和 `--ref-origin` 都是音频文件第 0 帧对应的工程秒。若工程 10.0 s 对应参考文件 10.1 s，参考起点应填 −0.1。`crepe_pitch --start` 输出仍是文件秒，别再加一遍截取起点。节奏漂移不能用固定偏移补救。

- `--phrase` 后依次给乐句标识、组名、首音、末音。组内编号从 1 开始，包含两端。重名组按音素表键用 `UUID:引用偏移`。省略时按谱面的换气及至少 0.25 秒的停顿分句，语义跨句可显式选择。手选范围以外的连唱仍会参与识别换音。
- `--version` 标记这轮的采集。快照含 `version` 时会校验，一般还要核查 `sources.project` 与音频来源。裸 F0 表不能自行证明版本、声部或时间轴。
- 默认借用目标歌手的元音窗，`timing=shared`。这只能比较同窗声音，参考的字头可能在别处。若有独立核实的同谱音素表，可传 `--ref-phones`。格式同 `phones.json`，音素起止须已换成工程秒。使用相同的组、音符位置和音素身份。未配对的元音跳过。不能把 CTC 识别点当作元音边界。
- 省略 `--audio` 时仅需 Python 标准库和已有的 F0 表。加上两份同源 WAV 后从根目录 `.venv` 补测声学指标。`--text` 显示简报。`-o` 只新建 JSON，不覆盖同名文件。两者都不传时向标准输出写 JSON。

## 如何读一行

| 字段 | 单位与含义 |
|---|---|
| `score`、`onset`、`index` | 谱面工程秒范围、工程起点 blick、原组内序号。`focus` 以起点 blick 标识句内每一项非零差值绝对值最大的位置，供定位，不给优劣打分 |
| `timing` | 实测音素的起点、元音起点相对谱面起音的毫秒数，负值为早。末尾相对谱面结束。`laterThanReferenceMs` 仅在两套字界独立时给出，正值表示目标元音较晚。即便元音跨过组首而无法确认 F0 起落，仍保留未被裁切的音素时机。字头早不代表元音抢拍 |
| `valid / expected` | 元音中可信帧与应有帧。干声和参考各自要求周期性严格高于 0.55 和 0.60，可分别用 `--threshold`、`--ref-threshold` 调整。可用 `--vowels` 显式给出空格分隔的元音符号 |
| `medianCents`、`medianGapCents` | 含微调的谱音为零。完整元音的音高中位数只描述此窗。差值方向为干声减参考。句级值为已配对各音差值的中位数 |
| `svThirdsCents`、`thirdsCents` | SV 与每份音频独立的起、中、收三窗中位音分，每窗至少三帧。可信帧不足、连音过渡、共享或裁剪元音不补值。`motionCents` 为末窗减首窗 |
| `contourGapCents` | 三个对应窗的干声与参考差值的最大值减最小值。所有窗同时高一个八度时差值恒定，轮廓差为 0。首尾相同但中间多弯 120 音分，轮廓差为 120。它不指示应改多少音分 |
| `acoustics` | 元音 RMS（dBFS）、首尾三分之一的电平变化（尾减首）、2–5 kHz 相对 80 Hz–2 kHz 的频带比（dB）。分别至少需要 20 ms、60 ms、2048 个 48 kHz 样本。分轨有处理、换声库或换元音都会影响结果 |
| `relativeLevelGapDb` | 仅用两边都测到音高和能量的同一组元音，至少两个。每边先减本句中位电平，再求干声减参考，避免固定推子差影响判断。配对少时只能说明配对字之间的轻重 |
| `vibrato` | 复用 [F0 动作分析](vocal-design.md) 的周期拟合，仅在有足够连贯证据时出现 |

先看缺测和两边的字界，再看起落与句中重音。相邻 10 ms 的 F0 突跳达到 7 个半音时，音频轮廓暂缓判断，先查跳八度、串音或真实翻音。即使帧完整也可能跟到和声。文字版的 25 音分只用于筛选复听提示，没有据此判定音准或情绪。两个端点不足以区分抖动、颤音和单次转折，需结合上下文及原速听审。

针对性验证使用 `.venv/Scripts/python.exe -B -X utf8 -m unittest tools.tests.test_prosody`。
