# 风格要听哪一处

对照 [SynthVCopilot 方法来源和许可](../../../../docs/sv2-methods.md)，只提取可用本句检验的唱法假设。社区脚本只作静态对照，不运行。

- 流行轻唱比较直入和短倚入，强唱先听冲高后能否落稳，哭腔听收尾下坠是否吞字。说唱先核字调与重拍，跳过无稳定音高的片段。
- R&B 加花、戏腔和民歌装饰音先标参考里的折返点与归宿音。能听出多个落点就逐个核节拍，连续滑行才量一整段过渡。不要把有意的绕音拉直。
- 古典长线看相邻元音中心是否连贯，再比较起颤、宽度和收束。换声、约德尔、气泡音或嘶哑若主要差在音色，停止加大音高摆幅。音区、声线、张力和音色 take 另行授权。

## 获准写入与验收

先留独立基线，做同范围干声 A/A。读完所有引用和曲线再写。以下片段二选一，放在已检查目标身份、未共享且未裁剪的 `sv_eval` 中。`n` 是目标音符，`g` 是其组。一次只改一个因素，音符属性实验也要先开一次撤销。

```lua
-- 例一：只在空偏差层试一个已批准的局部峰。l,m,h 为组内 blick，d 为音分。
local c = g:getParameter('pitchDelta')
assert(#c:getAllPoints() == 0 and g:getNumPitchControls() == 0)
assert(n:getOnset() <= l and l < m and m < h and h <= n:getEnd())
assert(d ~= 0 and math.abs(d) <= 1200)
SV:getProject():newUndoRecord()
c:add(l, 0)
c:add(m, d)
c:add(h, 0)
return c:getAllPoints()
```

已有曲线先保存原点和窗边插值，只在能保留旧值、旧点与窗外形状时叠加目标增量。三次插值会越界，回采整条曲线和邻窗。不能保持就撤销。不要清组或同时添加 Smart Pitch。

```lua
-- 例二：此前已记录活动 ID 或有完整可恢复副本。只生成音高。
local takes = n:getRetakes()
local before = takes:getNumTakes()
SV:getProject():newUndoRecord()
local id = takes:generateTake(false, true, false)
takes:setActiveTake(id)
return {before=before, candidate=id, after=takes:getNumTakes()}
```

ID 0 是原始版本，数量不能推出此前活动 ID。保留候选 ID，恢复用已知旧 ID 或回到副本。超时先回读，别重复生成。等合成稳定，核对谱面、歌词、音素时值、音色设置、未选控制和所有邻窗。按相同歌手、范围、混音做 A/B，听目标是否改善、邻字有无代价。记录实测变化与保留或回退理由。没有实际试听就标明未验收。
