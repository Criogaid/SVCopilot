---
name: sv2-expression
description: Use for SynthV vocal modes, group dynamics, tension, breathiness, timbre, growl, and local automation edits or threshold checks in a Japanese vocal phrase.
---

# 声线、力度与局部曲线

输入为一段歌、声部、重音与限制。仅诊断时给出能区分原因的对照。需要改唱法时，交一个能重开验证的候选和相邻未改句对照。

1. **先认角色和音区。** 读[调教规则](../../../docs/sv-tuning-guide.md)，用 `sv_list_singers` 查绑定、模式名称、语种与版本，确认目标引用是否另选了歌手。先听无伴奏，再放回原伴奏。干声已经有力却听不清时先查同音区遮蔽、叠唱字头和电平。低音接唱不必模仿原声库的最低音色。
2. **按乐句定动态。** 按[演唱行为规范](../../../docs/vocal-performance.md)先试唱整句，听清前句留下的气息、重音元音和下一次起声。要改变基础质感时先按下节试听声库模式，重新核对音色、发音与音高。只为仍未唱出的动作加局部控制，各项可先后进入和退出。促音闭塞保留静音。吸气事件和元音咬字走[发音处理](../sv2-phoneme-edit/SKILL.md)。
3. **预览再改。** [expression.lua](scripts/expression.lua) 用于一组一个参数。按[工程写回](../sv2-project-edit/SKILL.md)的方式把脚本全文与请求传给 `sv_eval`。先预览，再给原请求加 `apply=true` 与 `expected=完整预览对象`。组级字段是 `paramLoudness`、`paramTension`、`paramBreathiness`、`paramGender`，用 `value` 指定目标值。用宿主实际范围限制候选，不取最大值当推荐。例 `{"track":"Reply","group":"Answer","field":"paramBreathiness","value":0.1}`。
4. **复核。** 等合成，检查新旧组参数、模式继承、自动化原点与实际取值，再做[同窗分轨和混音](../sv2-render-review/SKILL.md)。将双人问答放回前后句判断谁提出问题、谁接住句尾。保留原始增益对照平衡，另做等响副本判断音色。

## 声线模式与风格

`timbre.vocal-mode`。先比较同声库、同音区、同歌词、同一 take。读取 `ref:getVoice()`，列出已有模式及组引用的 `SVMCP.getVocalModeInherited(ref)`。设置模式用实际支持的名字，按本项目惯例三个分量等值。非空模式表会替换整张表，只写新模式会把旧模式删掉。先复制要保留的模式，再改选中项。关闭某个模式要将它的三个分量都置零，空表不会清空模式。授权新模式时在同一撤销记录中设 `ref:setVoice{vocalModeParams=modes}` 和 `SVMCP.setVocalModeInherited(ref,false)`，返回后再查继承和 `sv_check_project`。组级力度要写到实际演唱的引用。读取模式名只能证明该库提供这个选项，实际效果按分轨确认。

`expression.lua` 支持一次调一个模式。把 `sv_list_singers.installed` 中当前有效声库的完整条目作为 `singer`，其余字段例如 `{"track":"Reply","group":"Answer","field":"vocalModeParams","mode":"Powerful","value":50}`。预览会列明旧模式和继承状态。写入会关闭本组的继承，旧的组级模式也会随之参与合成。预览后重新核对有效绑定和版本，无法确认时不写。脚本只能检查传入的清单，无法用 Lua 自行解析绑定。未点名的模式保留原值，关闭已设模式传 0。

- 日语流行和摇滚先选重音与元音的推进方向。强唱从换声点两边各取一句，比较力度、张力和音色偏移的独立候选。唱得更响不一定更用力。耳语保留字头起声，尾元音才试放松。希望发声减弱时，分开比较 voicing 和 breathiness，听清音与尾部噪声的差异。
- `turbo-manual-growl`。只在演唱目标明确要求粗糙感时，取短持音，先留干净版，分别试偏差起伏、发声和张力，再按需要叠合。检查低频调制、字头可辨性、削波和长音中心。周期响度、声带粗糙与音高颤动分开判断。不要把跨歌手的参数组当作固定处方。
- 需要戏剧性的真假声交替、民族或古典唱法时，先画词重和连贯的气息线，核实装饰音是独立落点还是一段连续转音。音高测量和演绎候选见[音高编辑](../sv2-pitch-editing/SKILL.md)。

## 自动化窗口

`automation.local-window-fence`、`0x1f320-parameter-control`。横坐标为**组内整数 blick**。授权小窗后才用下例。保存窗外点和原插值，在两端锚定原值，仅新增或替换点表中指定的位置。旧窗内未点名的点也保留。已有非线性曲线或多次引用会被拒绝；空曲线须明确 `newLinear=true` 才建线性层。既有三次插值先按小步距读取宿主实际值，检查两边泄漏和过冲，不自动改插值。

```json
{"track":"Reply","group":"Answer","field":"loudness","first":0,"last":2116800000,"newLinear":true,"points":[[705600000,3],[1411200000,3]]}
```

`automation.threshold-duration`。同一请求去掉 `points,newLinear`，只加 `threshold: 1.5`，测量线性曲线严格高于门槛的秒数。空表或窗口没有两端明确覆盖时不下结论。算法在每个控制点和变速点分段，按工程时钟累计。该数值描述参数包络，不能替代实际声压。

`rigo-copy-automation`、`uta-parameter-curve-arithmetic-transfer`。把源组控制点加引用偏移，再按目标锚点平移并减目标组偏移。先定按拍还是按秒复制，变速时两者不同。复制与运算先核对两条 lane 的定义、单位、插值和边界，旧点与末端之外都要比。响度 dB 相加代表线性倍率相乘，混合波形或平均倍率时先转线性。参数裁切要单列，不将音分、半音或张力的数字直接相加。
