---
name: sv-expression
description: 检查 SV2 声线模式、继承、力度、张力、气声与音色。为已授权的调声任务预览和写入组基准、模式三轴或局部自动化，不独立选版。
---

# SV2 声线、力度与局部曲线

直接询问时只诊断。要求修改时由 [sv-vocal-tuning](../sv-vocal-tuning/SKILL.md) 确定范围和基线；在其委托内执行本页，不另起流程。按[共用流程](../sv-vocal-tuning/references/sv2.md)核实歌手、引用与权限。先看原句、重音、元音核、换声点和下一口气。只有混音里听不清，先查遮蔽和叠唱字头。

查[声库校准](../sv2-voice-calibration/SKILL.md)的同元音、音区、作用域和模式轴响应。用已测区间估计最小变化，联查稳定音、字头与原始电平；几项叠加的变化用 `tools.audio.voice_estimate` 估算（读档案 `report` 指向的文件，适用范围见 `docs/audio-analysis.md`），没有这项实测就不能把各项的变化相加。校准后仅以本地 A/B（A2 每个会话验证一次）决定是否保留，不重复试听。单纯查档不写入。

## 选对作用范围

先对照 [Voice Panel](https://sv2.docs.dreamtonics.com/en/voice-panel) 的预设、Unison、整组辅音、调音和声线继承。Unison 或其他叠唱开启时不能把合成的多声部当独唱校准；合适的对照缺失就标限制。不要为取样关掉效果、套预设或重置整组。V1 兼容库不试模式的音高与发音轴。

- **整组基准**写 `ref:setVoice` 的 `paramLoudness`、`paramTension`、`paramBreathiness`、`paramGender`、`paramToneShift`。例如 `{"track":"Reply","group":"Answer","field":"paramLoudness","value":-3}`。整组必须都在授权范围内。`getVoice()` 没返回某键，不等于它现在的有效值是 0。
- **整组声线模式**写 `ref:setVoice{vocalModeParams=...}`。每个模式有 `pitch`、`timbre`、`pronunciation` 三轴，2.3.1.0 实测各为 **0–150**，支持小数。负值与超界输入会被宿主截断，脚本先拒绝。换音色可先只动 `timbre`，再核字头和音高，不默认三轴等量。
- **局部变化**写 `ref:getTarget():getParameter(...)`，坐标为组内整数 blick。`vocalMode_<Mode>` 是有正负的标量曲线，**不是**三轴表，也不能据此推断三轴最终值。模式曲线、组设置、轨道继承分别读。只改局部不顺手解除整组继承。

## 预览和写入

把 [expression.lua](../../../tools/lua/expression.lua) 的绝对路径传给 `sv_eval.file`，一轮一个字段。以下 JSON 均为 `args`。先不传 `apply`；核对路径、轨、UUID、范围、偏移、原值和拟写内容。停播，在**同一请求**增加 `apply:true`、`expected:完整预览对象`。不摘字段、不四舍五入。预览失效重新读，不重放写入。脚本拒绝主组、音频、同轨重名；共享目标不能改局部曲线或模式。

**两类模式请求都要补两个对象**：`project` 为本次 `sv_host_info.project`（已保存且 `modified=false`），`singer` 为本次 `sv_list_singers.installed[]` 中已核对的完整条目。预览及应用各查一次。脚本比对已保存引用的数据库，**不能在 Lua 内获知实时组绑定或未保存标志**。不能以调用 `getParameter` 成功证明模式存在，虚构名也可能返回定义。未保存、文件不可读、绑定不符、预设未解析或模式目录缺失就停；需要时另存可读的工作副本。

```json
{"track":"Reply","group":"Answer","field":"vocalModeParams","mode":"Powerful","value":{"timbre":45},"detach":true}
```

- 例中 `Powerful` 仅为占位。只在明确同意**整组脱离继承**且当前 `inherited=true` 时传 `detach:true`。脚本以当前有效的轨道主引用模式表为起点，预览显示 `trackVoice`、原 `voice` 和 `afterModes`。若已有隐藏的组模式，先核实允许用新表替代它们。已独立的组省略 `detach`，以组表为准。
- `value` 对象只更新指定轴；数字表示三轴同设。非空 `vocalModeParams` 会替换整张表，所以保留其他模式；`{}` 不会清空。停用一个模式传数字 `0`，回读三轴而非只看键。脚本不删原来的局部曲线。
- `SVMCP.setVocalModeInherited(ref,false)` 在脚本成功返回后由原生层落实，与本次改动共用撤销。另一次调用 `SVMCP.getVocalModeInherited(ref)` 或按**重新定位的**索引查 `sv_vocal_mode_inheritance`，再读 `getVoice()` 及曲线。不能用本次返回的 `detachRequested` 充当验证。
- 只想局部试唱时，下面的例子要求组已独立，仍需补 `project` 和 `singer`。若组继承或有预设而不能隔离，保留现状，不把整组当作练习区。

```json
{"track":"Reply","group":"Answer","field":"vocalMode_Powerful","first":705600000,"last":2116800000,"points":[[1411200000,30]],"newLinear":true}
```

## 曲线的定义和边界

以下是 2.3.1.0 空白组 `getDefinition().range` 及默认值的实测，代表可写范围，不是建议用量。对当前宿主再次查定义和插值；别把界面滑块刻度直接写进 Lua。

| 字段 | 范围 | 默认 |
|---|---:|---:|
| `pitchDelta` | −1200…1200 cents | 0 |
| `loudness` | −48…24 dB | 0 |
| `tension`、`breathiness`、`gender` | −2…2 | 0 |
| `voicing` | 0…1 | 1 |
| `vibratoEnv` | 0…2 | 1 |
| `toneShift` | −800…800 cents | 0 |
| `vocalMode_<Mode>` | −150…150 | 0 |

```json
{"track":"Reply","group":"Answer","field":"loudness","first":0,"last":2116800000,"points":[[705600000,1.5],[1411200000,0.6]],"newLinear":true}
```

1. `first/last` 要落在引用可用范围，内部点严格递增。脚本锚定两端旧值，只新增或替换点名位置，保留其余旧点。已非空的曲线只改 `linear`。空曲线默认可能是 `cubic`，须显式 `newLinear:true` 才建线性曲线。不要为了局部编辑把已有非线性曲线整条改成线性。
2. 窗外按 `curve:get(localBlick)` 采样，包括相邻音和极值附近；三次插值可能超出控制点，浮点回读用小容差。复制前明确按拍或按秒，将源组点转工程坐标再减目标偏移。
3. 同一窗口去掉 `points` 和 `newLinear`，给 `threshold:1.0`，只读测曲线**严格高于**门槛的秒数。要求两端有明确控制点覆盖。线性曲线按节点和变速点分段计算；其他插值在工程秒上加密采样（目标间隔不超过 2 ms，每窗最多 24 秒），返回 `estimated:true` 与实际最大间隔 `maxStepSeconds`。近似跨越不能当精确边界，参数包络也不是实际声压。
4. 复唱时分开比较力度、张力、漏气与共鸣。要爆发，可先收住前一字，再让重音长元音打开；要耳语，先留清楚字头，尾部才放气。粗糙感先试短持音，不能把规则宽颤音当嘶吼。涉及[咬字](../sv-phoneme-edit/SKILL.md)或[音高](../sv-pitch-editing/SKILL.md)时只返回关联风险，不在同一试验追加修改。交回回读结果，由执行者对照[原增益和等响样本](../sv-render-review/SKILL.md)。
