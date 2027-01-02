# 同曲参考与逐句核验

先说出要辨别的差异。若一处像唱低了，可能是音心偏低，也可能是元音进得早、尾部下行时仍很响，或接话的人换了。保留 A 已成立的动作，再找能推翻第一反应的证据。这里的核验默认在本地完成。直接听辨须遵守[项目音频政策](../../../../.codex/tuning.md#codex-audio-policy-off-by-default)及上级限制。

## 确认版本、声部和时钟

只用获准的本地材料。按[参考对照](../../sv2-compare/SKILL.md)核对歌词、遍次、调高、结构与实际歌手。连同前字尾音、提前辅音、整颗元音和下一拍看同窗分轨与原增益总混。独唱、叠唱、回答分别查。混音、分离残留和声部交叠不能当独唱 F0。缺可靠参考就用谱、伴奏、现有实唱及相似句判断。

用 [reference_prep align](../../../../docs/audio-analysis.md#reference_prep参考录音) 求候选映射，在头、中、尾用独立伴奏瞬态复核。剪辑、变速或重复命中时分段查。只对齐分析时钟，保留演唱本身的抢拖拍。

| 输入位置 | 换算 |
|---|---|
| 工程导出 | 工程秒 = 文件秒 + `--origin`。整曲从 0 起，局部用 `sv_render` 实际 `range.start`。CREPE 输出文件秒已计入 `--start`，不再加一次。 |
| `reference_prep align` 与 `reference.py` | 参考文件秒 = `offset + rate × 工程秒`。参考裁片从原录音第 T 秒开始时，沿用原映射要从 `offset` 减去 T。 |
| `prosody --ref-origin` | 参考文件第 0 帧对应的工程秒。仅固定偏移时，工程秒 = 参考文件秒 + `ref-origin`，此时 `ref-origin = −offset`。速率不同不能靠改起点消掉漂移。 |

例如工程 11 秒，A 从工程 10 秒导出，参考整条录音比工程多 0.25 秒前导。A 用 `--origin 10`，读文件 1 秒。整条参考读 11.25 秒，逐句对照填 `--ref-origin -0.25`，短窗脚本填 `--offset 0.25 --rate 1`。若参考从原录音 10 秒裁出，同一拍读裁片 1.25 秒，分别用 `--ref-origin 9.75` 和 `--offset -9.75 --rate 1`。若直接用裁片求过映射，不再扣裁切量。

## 逐句看起、承、收

有同版[分组与音素表](sv2.md#同版采集)和两份已校时的单声部 F0，按 [tools.audio.prosody](../../../../docs/prosody.md) 看每个元音的起中尾、全窗中位数、相对轻重和可用字界。组内首末序号从 1 起，含末音。无可靠参考时改查[本版已有动作](../../../../docs/vocal-design.md#核对已有动作)。

- **先查能否比较。** 用 `--audio` 提供与两张 F0 表对应的 WAV。优先用 `crepe_pitch --bound` 并核双方 `matched`、声部和时钟。分离的参考主唱尽量加 `--ref-vocals`，给同起点、等长、同采样率和增益基准的拆分前合并人声。查 `support.weakLeadProject`、`excluded`、单侧缺帧及合并人声的谐波。高周期性也可能来自别的声部。合并人声只能用于排疑，不能代填主声。
- **再读差值。** `medianGapCents` 为目标干声减参考，正值表示目标较高。`contourGapCents` 是三窗对应差值的极差，没有方向，差一个八度也可能为零。`relativeLevelGapDb` 比较各自相对句内配对元音中位数的电平，正值表示目标相对电平更高。`timing=shared` 只能称同窗观察。独立核实同谱参考字界后才能用 `--ref-phones`，时间先换成工程秒。`laterThanReferenceMs` 为正表示目标元音较晚。
- **回到真实轨迹。** 三窗会抹去短暂折返。沿连续可信帧查转向、能量和下一字，缺测处断开。无平台时不推回稳，也不自动判持续滑音。音素表不变时仍用 [changes](../../../../docs/audio-analysis.md#changes两版哪里变了) 的 `--focus` 并排检查起、承、收和邻字的短窗能量，再核波形和频谱。前字延续不能算后字独立起音。

## 单句同窗 A/A2/B 或参考有速率差

用 Python 3.12 以上运行 [reference.py](../scripts/reference.py)。只适用于清楚的单声部。输入同 [phrase_review.py](../../../../tools/phrase_review.py)，48 kHz 双声道 WAV，24 位 PCM 或 32 位浮点。等所有文件写完，保留原件，各版独立输出。`--range` 是工程秒，每次最多 30 秒。A、A2、B 共用实际导出起点和设置。`--transpose` 是加到参考音高估计上的音分。

~~~powershell
python -B -X utf8 .agents/skills/sv-vocal-tuning/scripts/reference.py output/song/A.range.wav --origin 10 --range 11 17 --repeat output/song/A2.range.wav --candidate output/song/B.range.wav --frames
python -B -X utf8 .agents/skills/sv-vocal-tuning/scripts/reference.py output/song/A.range.wav --origin 10 --range 11 17 --reference output/song/solo.wav --offset 0.25 --rate 1 --transpose 0
~~~

- 以 5 ms 步长、48 ms 窗估计约 80–850 Hz 的周期。`pitchMethod=acf-24k-fractional/v2` 先按原始采样定位，再以 24 kHz 估计相邻周期位置，在小数采样处比较相关峰的高度。相对电平仍沿用 6 kHz 窗。不要把不同估计器版本的差当作改唱。孤立的八度差要看同窗谐波与另一测法，不能直接抹平。`summary` 的首末与峰值为工程秒，不能当作精确字界。`--frames` 输出时间、绝对 MIDI 音分（A4 = 6900）和各自相对本句有声帧中位数的电平。检查低电平、气声、失真、混响、折叠抵消和八度错误。
- `differences` 中 `bias_cents` 按键名左减右。`B-reference` 为正表示候选较高。只在所有输入共同有声的 `paired` 帧比较，无配对时留空。参考失声导致共同覆盖减少时，另列 `withoutReference`，只取本次 A、A2、B 实际提供的干声共同有声帧，保留原四方对照。两者沿用同一时间格。变速参考在边缘没有覆盖的纯干声余量不会被补进来。不要跨两种口径比较偏差。`sources` 记录每份 WAV 的路径、摘要及实取采样区间，`referenceClock` 单列参考时钟与移调。核各自覆盖，再对照 `A2-A`、`B-A` 和 `B-A2`。`rms_dbfs` 为原始双声道电平，静音留空。按[导出与验收](../../sv-render-review/SKILL.md#取同窗样本)区分重复导出与同版独立重合成，复制波形不能估计任一种波动。

## 从疑点回到演唱

把谱音（含引用移调与微调）、SV 计算帧、实际 F0 和参考分开。先查歌词落字、和弦功能、前后音程和解决。不要把参考偏差逐帧写进曲线。辅音早而元音贴拍可保留，字内挤压用 [boundary.py](../../../../tools/boundary.py) 核槽位和相邻发声。区分 `leftOffset` 的时间、`strength` 的力度与整句包络。谱面时值另需授权，`notes.lua` 不接受 `timing`。

用原增益总混核上下句、伴奏和回答，匹配电平的人声只比音色。若只在合听时重音消失，先查遮蔽。明确哪些差异值得保留、哪些无从归因、何处待听，再交回[调声入口](../SKILL.md)。
