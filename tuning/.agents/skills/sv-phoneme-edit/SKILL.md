---
name: sv-phoneme-edit
description: 核对 SV2 实际合成音素、元音落拍、促音、拨音与跨语种槽位。承接已授权的读法、leftOffset 或 strength 编辑与回读；不自行扩大修复范围。
---

# SV2 咬字、闭塞和元音落拍

先取原词、读法、声部和位置，按[咬字诊断](../sv2-diction/SKILL.md)确定问题。只检查时读取已有数据或只读查询，说明证据和不确定处。要改时由 [sv-vocal-tuning](../sv-vocal-tuning/SKILL.md) 给定范围与基线，按[同版采集](../sv-vocal-tuning/references/sv2.md)取得 `A.groups.json`、`A.phones.json`。一轮只做一处可撤销候选，不以工程里的注释替代用户授权。

## 分清三种时间、三种读音

先查[声库校准](../sv2-voice-calibration/SKILL.md)中同语言、音素环境和音区的响应。候选须匹配实际槽位与前后音，分别核对 `leftOffset` 的位移、`strength` 的瞬态及下一字落点。校准后只分析本地数据，下文的听辨项交给用户，不再传入音频。

1. **谱面**：`note:getOnset()` 加引用偏移，再用 `TimeAxis` 转工程秒。采集结果 `notes[].onset` 已经加过。独立对照鼓点、伴奏及前后元音；不要把辅音起点一律量化到拍上。
2. **合成**：等待合成后用 `sv_phoneme_timing`，例如 `{"trackIndex":1,"groupIndex":2}`；两者从 1 起，主组占 1。多组用 `groups` 数组，每批至多 256 个引用、合计 1,048,576 个音符。只看一段时加 `"range":[起秒,止秒]`，按返回的 `index` 对回组内音符；这时 `pending` 只计这一段。检查返回目标、`computed=true`、`pending=0`、音符数与符号。返回音符的 `onset/duration` 为组内 blick，音符及音素的 `start/end` 为合成帧对应的工程秒，可能不同于谱面换算。这里读的是**合成结果**，不是按倍率平分音符。多音节只返回首音节；`null` 是未就绪，空数组先查歌手、延音、重叠等。开头辅音可在负秒，尾音可接到下一字首辅音。
3. **实际声波**：在同窗干声和原电平混音查摩擦、爆破、第一段稳定元音、尾辅音和下一字。清化 i/u、擦音和闭塞可没有 F0。字头整体偏先查速度图、参考偏移和伴奏；只在混音含混时先查遮蔽（`masking`）、叠唱和齿音。`diction` 可列出疑似含混的字和元音能量升起的时刻（[用法](../../../docs/audio-analysis.md)），只当候选。
4. **读音**：`note:getPhonemes()` 是显式覆盖，`SV:getPhonemesForGroup(ref)[i]` 是计算读法，`SV:getComputedAttributesForGroup(ref)[i].phonemes[j]` 给 `symbol/language`。逐槽按最后一列的原始拼写定位，交叉核对合成符号。`position/activity` 不是边界秒或 `leftOffset`。日语助词按语境核 `は → w a`、`へ → e`、`を → o`，不全曲替换。

先排除[读音来源和音符间隙](https://sv2.docs.dreamtonics.com/en/phonemes)：对照组语言、已用词典、单音 `languageOverride`、音素集和显式覆盖；多音节另查 `evenSyllableDuration` 与后续音节的声波，不能用首音节推整音。若整组爆破或摩擦音都异常，先核组级辅音设置和兼容性。不要为单字改全局词典，也不要靠挖小休止给辅音让位。

从 `tuning/` 运行 [boundary.py](../../../tools/boundary.py) 检查目标和相邻音，例如：

```powershell
python -B -X utf8 -m tools.boundary output/song/A.groups.json output/song/A.phones.json --track Reply --group Answer --note 2
```

重名补 `--id` 和 `--offset`（UUID、引用偏移 blick）。结果列本组前中后三个音中的可用部分；组边另查隔壁组。`noteStart/noteEnd` 和 `relativeStartMs` 以合成音符为准，`scoreStart/scoreEnd` 和 `relativeScoreMs` 以谱面为准。`clockChecked` 表示有两次谱面换算可核对，不表示波形已对拍。`edited` 返回保存的 `attr.phonemes[slot]`，不是模型估计。空白占位的 `strength:0` 不等于强调。

## 只动导致问题的那一项

| 症状 | 首选对照 |
|---|---|
| 辅音清楚，元音来晚 | 看前字尾部和本字元音左边界；只在本字内部失衡时，单试元音槽 `leftOffset`，不是移谱音。复听辅音是否被截断 |
| 字头力度不合 | 单试相应槽 `strength`，正负围绕中性 0；不是 dB 或时长倍率。若元音轻，单试元音槽，不随手抬整句 |
| 「きっと」拖散 | 若实际分解为 `ky i cl` 接 `t o`，查 i 的支撑、cl 的闭塞起点和 t 的释放。分别核「ん」的鼻音去向、拗音及长音。只有明确允许改谱才拆音，保持总时值 |
| 尾部需要气口 | 分清独立 `br`、元音气声和实际留白。`br` 可以正好接到下一个音的起点，宿主会给辅音让位。同组里重叠 1 blick，两个音就都没有声音，存盘后用 [phrasing](../../../docs/score-analysis.md#phrasing断句与换气) 的 `dropped` 检查。再核合成和干声。不要未经授权缩短邻音 |

## 预览 → 写入 → 复查

用 [notes.lua](../../../tools/lua/notes.lua) 的绝对路径作 `sv_eval.file`。每次只传一种 `field`；以下是**两轮独立**的 `args` 示例，不是处方。`index`、`slot` 均从 1 起，重名在每个目标补 `id` 和 `offset`。同一批不重复一个音符。脚本拒绝主组、共享组、范围外或歧义目标。

```json
{"field":"leftOffset","targets":[{"track":"Reply","group":"Answer","index":2,"slot":2,"symbol":"a","value":-0.015}]}
```

```json
{"field":"strength","targets":[{"track":"Reply","group":"Answer","index":2,"slot":1,"symbol":"ts","value":-0.1}]}
```

- `leftOffset` 是该槽左边界的**偏移设置，单位秒**；例子是设为 −15 ms，不是再减 15 ms。不是音符起点，也不保证合成边界等量移动。`strength` 也填目标值。旧版扁平 `dur/strength/alt` 不能直接写或换算。
- 先预览，逐项核原读法、符号、槽和邻音。停播后原请求加 `apply:true` 及 `expected:完整预览对象`。脚本保留已有逐槽属性，缺少的前序槽用 `{strength=0}` 占位。`{{},{},{leftOffset=x}}` 会收缩，第三槽可能落到第一槽。
- 整音固定读法用 `field:"phonemes"` 和已核的空格分隔串。已有逐槽编辑时先解决重映射，不直接清空。改读法、歌手或语种后重采再定槽。跨语种和拆组见[特殊发音](references/special.md)；保留[来源与许可](references/sources.md)。
- 等合成，重采 B 的两份表并读回实际槽数、前后槽、符号和偏移。仓库日语 /ts/ 例中 `leftOffset=-0.025` 改了波形，原生边界却没变；这两种证据要分开。把目标元音、辅音和邻字的变化交回执行者，按[导出复核](../sv-render-review/SKILL.md)比较 A/A2 和 A/B。未经实听标待听。
