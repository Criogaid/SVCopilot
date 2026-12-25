# 风格要听哪一处

- 流行轻唱比较直入和短倚入，强唱先听冲高后能否落稳，哭腔听收尾下坠是否吞字。说唱先核字调与重拍，跳过无稳定音高的片段。
- R&B 加花、戏腔和民歌装饰音先标参考里的折返点与归宿音。能听出多个落点就逐个核节拍，连续滑行才量一整段过渡。不要把有意的绕音拉直。
- 古典长线看相邻元音中心是否连贯，再比较起颤、宽度和收束。换声、约德尔、气泡音或嘶哑若主要差在音色，停止加大音高摆幅。音区、声线和张力另行授权。

## 保护已有 SV2 编辑

先按[共用流程](../../sv-vocal-tuning/references/sv2.md)留下独立基线和同窗 A/A2，核对引用及窗外授权。检查 `n:getPitchAutoMode()`（当前接口只读）、`n:getDetune()`、`n:getAttributes()`、`n:getRetakes()`、`g:getNumPitchControls()` 和各 `g:getPitchControl(i)`。音高控件与参数点不是同一层；只比数量不能证明未动。

- `PitchControlPoint` 的位置是组内 blick，音高用半音。`PitchControlCurve:getPoints()` 的每对值是相对于自身 `getPosition()`、`getPitch()` 锚点的时间和音高差；再加引用偏移才到工程坐标。别当成 `pitchDelta` 的音分点。
- 2.3.1.0 空白音符实测能回读 `dF0VbrMod`。旧过渡、起颤、频率、相位等一批属性即使写入不报错也没有回读；缺失不是零，不能假设音符和组仍支持旧默认值。说唱的 `rTone/rIntonation` 不是普通歌唱的滑音控制。先听 AI 已有动作，保留自然过渡。

## 一轮只动一种来源

1. **局部偏差。** 预备、落点、持音、退出各找听觉锚点。大跳可以前一元音先提气、落点从下方靠拢；叹息可以先高后落；快速经过音少做弯折。动作要在原速可辨，并在下一音前归回所需中心。按[局部窗口协议](../../sv-expression/SKILL.md)使用 [expression.lua](../../sv-expression/scripts/expression.lua)，`first/last` 为组内整数 blick，`points` 为曲线**目标值**，不是增量。下例只示意空曲线中的短下探，不是固定模板。

```json
{"track":"Lead","group":"Verse01","field":"pitchDelta","first":0,"last":705600000,"points":[[70560000,-85],[282240000,0]],"newLinear":true}
```

   先预览，确认窗边值、旧点、有效范围和授权，再给原请求加 `apply:true`、`expected:完整预览对象`。已有线性曲线要在原值上计算目标，空曲线才允许新设线性。非空非线性曲线不就地改插值、不清空、不擅自拆组；无安全候选就保留。

2. **起颤与持音。** 只改尾端时用 `vibratoEnv`，保留头部；整音获准时可在完成身份核对、开启一步撤销后试 `n:setAttributes({dF0VbrMod=0.6})`，读回原本其他属性与新值，实测起音和尾部是否如愿。数字回读不证明声库一定响应。
3. **Retake。** 在副本对已定位音符取 `takes=n:getRetakes()`。确需重新试音高时才在一步撤销内用 `id=takes:generateTake(false,true,false)`，三个布尔值依次代表时值、音高、音色；保存返回 ID，按需 `takes:setActiveTake(id)`，再合成。`getNumTakes()` 不是当前 ID，`0` 是初始唱法，不一定是本轮基线。原选择不明就用基线副本回退，不删旧 Take，不批量重抽。
4. **导入和恢复。** 当前 MCP 没有独立的全组重置音高或提取偏差工具。`sv_extract_notes` 只用于明确提出的 Voice-to-MIDI，会从音频轨新建结果轨并处理音频偏移；不叠加第二次偏移。旧曲线先核来源、单位、插值、覆盖和原唱法，转档不能代替复听。

## 验收与回退

重采真实计算帧和音素；按同轨、同窗、同增益核目标、邻音和窗外。除了谱音、歌词和曲线点，还要检查 `curve:get` 采样、已有控件、Retake、模式继承及计算结果。若差异延伸到未授权处或压掉原有律动，报告应选回 A。把证据交回执行者进行[导出复核](../../sv-render-review/SKILL.md)，分开记录实测和实听。
