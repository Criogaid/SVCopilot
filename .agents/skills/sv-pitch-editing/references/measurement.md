# 测量输入和边界

`transition` 和 `vibrato` 都接受新采集加选窗参数，或单独的 `{"seconds":[...],"f0":[...]}`。秒数严格递增，MIDI 全部有声，最大间隔 40 ms。不要先删静音或把多个引用拼成一段。

## 换音

`transition` 允许在同一引用里跨音符，只选一个换音。窗口至少 200 ms。两端各取覆盖至少 60 ms 的样本，以中位数为平台。相差至少 50 音分，各点偏离平台不超过音程的 8% 且最多 10 音分。这些是分析筛选条件，不能当作合格唱法的标准。

沿起点到终点的方向归一化。首次穿过 10% 和 90% 的两帧间做线性插值，`rise_ms` 是两次通过的间隔，下行同理。`overshoot_cents` 是顺方向超过终点的最大值，没超过就为零。`settled_s` 从最后一次出界后的首个样本算起，直到窗尾须连续在容差内至少 60 ms。`return_after_90_ms` 从首次 90% 算到稳定。结果只覆盖所选窗口。

## 同帧与颤音

`compare` 读两份 `capture.lua` 型 JSON。顶层 `step` 为正整数 blick，`groups[]` 含 `track,frame,step,count,f0,notes`。`notes[]` 含工程 `onset,duration,pitch`。按轨、起点、音高唯一匹配，核对时长及提供的 `id,offset,first,last,pitchOffset`。第 i 个样本（从 0 数）在 `(frame+i)*step`，音符右端不含。示例候选减原版，首音中段 +10 音分，邻音 0。两版 `tempo/quarter/meter`、实际帧秒、`detune/lyrics/type` 有记录时要一致；一侧缺字段也应重新采集。输出 `detune` 单位音分，示例缺项返回 null。`all` 包含整个音符，`central` 为拍长 20% 至 80%。仅两侧非零时配对，另列 `one_sided`。

`vibrato` 用轨名和工程 blick `[first,last)` 选一个音内的连续单元音。优先用组内逐帧 `seconds`，否则用顶层 `quarter` 和从 0 递增的 `tempo:[{position,bpm},…]` 按恒速段累加，跨速度标记拆分时间。也可不带选窗参数直接传 `{seconds:[...], f0:[...]}`，逐帧工程秒和 MIDI 等长。SV2 在完成合成后可这样用 `sv_eval.source` 只读小窗。`args` 含唯一的 `track/group`、工程 blick 的 `first/last` 及正整数 `step`。本例返回的独立时间窗用于 `transition` 或 `vibrato`，不是 `compare` 的完整采集。

```lua
local a = SVMCP.args
local r = SVMCP.group(a.track, a.group)
assert(not r:isInstrumental() and math.type(a.step) == "integer" and a.step > 0)
assert(r:getOnset() <= a.first and a.first < a.last and a.last <= r:getEnd())
local f = SVMCP.pitchFrames(r, a.step)
local axis = SV:getProject():getTimeAxis()
local w = {seconds={}, f0={}}
for i = 1, f.count do
    local b = (f.frame + i - 1) * f.step
    if a.first <= b and b < a.last then
        w.seconds[#w.seconds + 1] = axis:getSecondsFromBlick(b)
        w.f0[#w.f0 + 1] = f.f0[i]
    end
end
assert(#w.f0 > 0, "No samples in this window")
return w
```

`SVMCP.pitchFrames` 调用 `SV:getComputedPitchForGroup(ref,start,step,count)`，按工程零点对齐并检查返回长度。步长为固定 blick，`stepSeconds=0.005` 只是建网格时的目标，变速后不是逐帧固定 5 ms。传第三参数 `{"pitchDelta","vibratoEnv"}` 时才另有对应采样；内部已扣引用偏移。首读缺帧应等合成稳定再有限重读，不足就报告。用[音素边界](../../sv-phoneme-edit/SKILL.md)排除闭塞、无声化与非目标音节，即便计算帧连续也不能证明有声。

至少 20 帧、0.6 秒、间隔不超过 40 ms。保留原始顺序和零帧，遇缺口重选窗口。联合拟合直线与 3–9 Hz 单一正弦（步长 0.05 Hz，至少两周期）。示例 76 帧，5 Hz、峰峰 40 音分、漂移 +10 音分/秒。`gain` 是相对直线减少的残差平方和比例。纯直线频率为空。弱增益、贴搜索边界、变速颤音或换窗结果不稳时不据此定性。
