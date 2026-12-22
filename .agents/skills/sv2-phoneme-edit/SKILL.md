---
name: sv2-phoneme-edit
description: Use for Japanese SynthV pronunciation, kana and particle readings, consonant timing, geminates, breath events and vowel endings, or Mandarin glide edits. Inspect neighboring phones and verify local changes.
---

# 日语咬字、促音与相邻元音

先拿到一句的原词、读法、轨名、出现位置和问题音。只诊断就交字头／元音／收尾时间与下一项对照。明确要求修改时才做一处可撤销候选，交前后音、分轨与试听证据。

为语气调整咬字时，按[演唱行为规范](../../../docs/vocal-performance.md)先试唱整句。根据前句余气、词义与律动决定辅音何时准备、哪个元音落拍、怎样让出下一次起声。

## 先听哪一段

1. 先按[日语核词](../sv2-lyrics/SKILL.md)区分读错、落错、拖长和换人。揃える 是要齐辅音、齐元音还是齐收尾，按该句选择。切同一段干声与带伴奏版本，标前一字最后元音、目标辅音起点、目标元音核、后一字头。录音不清楚时保留不确定性。
2. 用[分组和音素采集](../sv2-project-build/SKILL.md)取同一版数据。从仓库根运行 [boundary.py](scripts/boundary.py)，如 `python -X utf8 .agents/skills/sv2-phoneme-edit/scripts/boundary.py groups.json phones.json --track Reply --group Answer --note 2`。重名时补 `--id 组UUID --offset 引用偏移blick`。输出目标和相邻音的模型起止秒、时长、相对合成音符起点的毫秒数和已存属性。`noteStart/noteEnd` 取自合成结果，`scoreStart/scoreEnd` 为速度图换算的谱面秒，两者可能相差一个合成帧。`clockChecked` 表示已用宿主换算的音符工程秒交叉核对。旧采集只有拍位，需重新采集才能排除变速后误用旧表。组首或组末另查隔壁组，不能把表中缺邻音当作休止。
3. 用下表只选一个变量。量完改动再回到词内、句内、带伴奏的语境。团队方法编号可在[方法索引](../../../docs/sv2-methods.md)反查。

| 现象和对应方法 | 操作与验收 |
|---|---|
| 读错 `pronunciation.phone-identity` | 先看实际声库、音符语种、`getPhonemes()` 的显式覆盖及计算读音。单字助词按句意核 `は → w a`、`へ → e`、`を → o`，不能全曲替换。英语短句先听原语言和日语借词两版。改音素后重新合成，核对手写和计算两列 |
| 字头晚、挤拍 `pronunciation.articulation` · `cover.local-phone-boundary-vs-shift` | 对齐独立拍点。若前后边界都同方向偏，先检查参考时钟和整句；只有字内边界偏，才动局部。母音按拍、子音在拍前很常见。不能把全部辅音强推到格线上 |
| 长音上的促音 `pronunciation.japanese-geminate` | 例如「きっと」可有 `ky i cl` 接 `t o`。查元音长度、闭塞起点和下一个爆破是否清楚。先在原音内试听闭塞槽的偏移。只在获准改谱且确需独立闭塞时拆音，保持总时值并保护下一字。保留「ん」的鼻音去向、拗音的介音和长音的连贯 |
| 局部元音存在感 `pronunciation.local-vowel-emphasis` | 字头已清楚，先在元音槽单试 strength。保留音高和整轨增益。若只在混音里糊，先查叠唱、齿音与伴奏遮蔽 |
| 清辅音或气声 `pronunciation.late-onset-vs-aspiration` | 先分别找噪声起点和第一段稳定周期。日语无声化的 i/u、擦音、促音可能没有 F0。只有同一演唱、可分离的气声与周期分量才比较分量能量。缺证据不据此挪音符 |
| 气口与尾音 `phrasing.breath-event` · `cover.terminal-cut-or-fry` | 对照谱面正间隙、重叠、独立 br、尾辅音和实际喉音。br 表示独立事件，气声参数改变质感，缩音符改变留白。先确定想听到哪一种，检查尾部是否盖住回答 |

## 用一处候选验证

沿用[预览和写前核对](../sv2-project-edit/SKILL.md)的 [notes.lua](../sv2-project-edit/scripts/notes.lua)。以下请求分别用于不同实验，示例值只为展示单位。先获取 preview，再带完整 expected 写候选。目标和 slot 从 1 开始，`symbol` 用计算结果的原始拼写。

```json
{"field":"leftOffset","targets":[{"track":"Reply","group":"Answer","index":2,"slot":1,"symbol":"ts","value":-0.025}]}
```

- `leftOffset` 是相对本音起点的边界设定，以秒表达；它不是给旧值加的毫秒差。需要保留前一个元音时，先核对候选会侵入多少，保留该元音和下一字头的对照。改内部闭塞时选择实际的 `cl` 槽。若只加强目标元音，改用 `field="strength"` 与它的槽。整音显式读法用 `field="phonemes"` 和空格分隔的已核音素串。改写音素会固定读法，已有手调槽时先解决重映射。
- `cover.protect-neighbor-phonemes` · `suzumof-consonant-duration-v1`。旧 JS 的 `dur` 倍率只适用旧版。这里用 SV2 的槽属性，保留该音原槽，缺失前槽以 `strength=0` 占位，防止空表折叠。只提交目标音，比较相邻音的属性和实际干声。不同组共用目标时先拆出独立引用。方法出处见[脚本来源](references/sources.md)。
- 合成后重新取快照与音素表。`sv_phoneme_timing` 是模型边界，手调后它可能完全相同而导出的波形已改变。比较 A/A 与 A/B 的目标窗和相邻窗，核实读回值和实际声音。波形不同不能证明听感更好。
- 需要拆音、跨轨拼接、普通话介音或双语切换时读[特殊发音](references/special.md)。遇到声库不接受的符号，保留原版，先纠正语种和记号。

交付具体到轨、引用、歌词和时间，标出本次保留的邻音以及仍需听辨的环节。
