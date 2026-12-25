# 音频分析脚本

`tools/audio/` 下的脚本用根目录 `.venv` 运行，输出 JSON 数值，不判断好坏。`-o` 只写新文件，省略时写到标准输出。`--range`、`seconds` 等时间都是工程秒，区间导出的 WAV 用 `--origin` 给出文件开头对应的工程秒。`--groups`、`--phones` 和 `--track` 用[乐句测量](phrase-review.md#准备材料)的分组表与音素表，按句和音符输出。换气音符（`br`）和 0.25 秒以上的停顿会断句。

输入为单声道或双声道，采样率不限。`frame_features` 和 `crepe_pitch` 输出逐帧数据，用法见各自的 `--help`。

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

## mix_features：总混

```powershell
.venv/Scripts/python.exe -X utf8 -m tools.audio.mix_features MixDown.wav --vocal AVER.wav --backing INST.wav --step 5
```

| 字段 | 内容 |
|---|---|
| `loudness` | BS.1770-4 的整体、最大瞬时（0.4 秒）、最大短时（3 秒）响度与响度范围 |
| `peak` | 采样峰值、4 倍过采样的真峰值及其位置，`overs` 为达到或超过满刻度的采样数 |
| `stereo` | 左右相关系数、左右之差相对之和的能量、右减左的电平 |
| `vocalMinusBacking[].differenceLu` | 人声减伴奏的 K 加权电平，只统计人声出声的帧 |
| `vocalMinusBacking[].bandsDb` | 各频段的人声减伴奏 |
| `vocalMinusBacking[].backingLouderShare` | 伴奏比人声响的帧所占比例 |

单声道文件按左右相同的双声道计算。比较人声与伴奏时，分轨须来自同一次导出并带有混音设置。伴奏更响不等于人声被盖住，还要看频段。

## reference_prep：参考录音

```powershell
.venv/Scripts/python.exe -X utf8 -m tools.audio.reference_prep separate 原曲.flac 输出目录 --range 30 54
.venv/Scripts/python.exe -X utf8 -m tools.audio.reference_prep align 原曲.flac 伴奏.wav
.venv/Scripts/python.exe -X utf8 -m tools.audio.reference_prep phonemes AVER.wav --groups G.json --phones P.json --track AVER
```

- `separate` 用本地 htdemucs 分出 `_vocals.wav` 和 `_backing.wav`（32 位浮点），两份相加等于原曲。`--range` 是原文件内的秒数，返回的 `origin` 是输出开头对应的原文件秒。
- `align` 求 `参考秒 = offset + rate × 工程秒`。逐个窗口找最像的位置，再取多数窗口共同支持的一条直线。`used` 是支持它的窗口数，`matches` 列出各窗口的残差。支持的窗口太少或只集中在一段时，结果不可靠。变速或剪辑过的参考只能分段对齐。
- `phonemes` 用本地模型听出日语音素。有音素表时列出与预期不同之处：`expected` 是预期、`heard` 是听到的，为空表示漏听或多听。整句、两段、三段各听一遍，取差异最少的一遍。

模型会漏听连续重复的词和长音，差异只是候选，不能证明唱错。两版用同一方法比较，才看得出某处是否变清楚。
