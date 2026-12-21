# 风格要听哪一处

- 流行轻唱比较直入和短倚入，强唱先听冲高后能否落稳，哭腔听收尾下坠是否吞字。说唱先核字调与重拍，跳过无稳定音高的片段。
- R&B 加花、戏腔和民歌装饰音先标参考里的折返点与归宿音。能听出多个落点就逐个核节拍，连续滑行才量一整段过渡。不要把有意的绕音拉直。
- 古典长线看相邻元音中心是否连贯，再比较起颤、宽度和收束。换声、约德尔、气泡音或嘶哑若主要差在音色，停止加大音高摆幅。音区、声线和张力另行授权。

## 获准写入与验收

先留独立基线，做同范围干声 A/A。读完所有引用和曲线再写。以下片段放在已检查目标身份、未共享的 `sv_eval` 中。`n` 是目标音符，`g` 是其组。一次只改一个因素，音符属性实验也要先开一次撤销。

```lua
-- 例一：只在空偏差层试一个已批准的局部峰。l,m,h 为组内 blick，d 为音分。
local c = g:getParameter('pitchDelta')
assert(#c:getAllPoints() == 0)
assert(n:getOnset() <= l and l < m and m < h and h <= n:getEnd())
assert(d ~= 0 and math.abs(d) <= 1200)
SV:getProject():newUndoRecord()
c:add(l, 0)
c:add(m, d)
c:add(h, 0)
return c:getAllPoints()
```

已有曲线先保存原点和窗边取值，只在能保留旧值、旧点与窗外形状时叠加目标增量。三次插值可能越界，回采整条曲线和邻窗。不能保持就撤销。

```lua
-- 例二：在单音上微调音高过渡或颤音属性（先记录原值）。
local before = n:getAttributes()
SV:getProject():newUndoRecord()
n:setAttributes({dF0VbrMod=0.6})
return {before=before, after=n:getAttributes()}
```

需要重新生成整组自动音高或清除提取曲线时，使用 MCP 工具 `sv_reset_pitch` 或 `sv_extract_pitch`（先保存工作副本）。1.11.0b1 没有 `Note:getRetakes()`、`getNumPitchControls()` 或 `SV:getComputedPitchForGroup`。

等合成稳定，核对谱面、歌词、音素时值、音色设置和所有邻窗。按相同歌手、范围、混音做 A/B，听目标是否改善、邻字有无代价。记录实测变化与保留或回退理由。没有实际试听就标明未验收。
