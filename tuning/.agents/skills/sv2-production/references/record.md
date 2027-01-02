# 制作记录（P0）

使用一个 UTF-8 制作索引，把各次演唱的意图和音乐取舍串起来。每一条链仍按[演唱记录](../../sv-vocal-tuning/references/performance.md)核验。检查器只读本地资料，不进入宿主，不自动建档、写工程、渲染或决定艺术好坏。

## 从一句指示开始

从 `tuning/` 验证虚构的[制作单](../../../../tools/examples/production/production.json)和[整合主记录](../../../../tools/examples/production/performance.json)：

```powershell
python -B -X utf8 .agents/skills/sv-vocal-tuning/scripts/review.py --production tools/examples/production/production.json
```

期望 `DIRECTED`，重心在 P02，先保留 P01 的余气。示例没有真实歌手、工程或测量记录。实际制作把路径换成 `output/歌名/production.json`；索引里的路径以索引所在的歌曲目录为基准，不越出该目录。试唱前先核对实际工程，替换全部示例内容。

- 仅有 `{"title":"制作名"}` 是 `DRAFT`。补齐 `brief` 的歌手、对谁唱、现有声部职责和须保护的音乐细节；`main` 指向整合链的演唱记录。主记录含 `initial_version`、范围与段落，`phrases` 可以先留空。检查器据此展示方向，绝不把计划当成已经唱过。
- 按时间把每个可单独判断的完整乐句放入主记录的 `scope`，同词不同遍用不同 ID。未获准修改的中间段用 `separate` 与两端的 `cues`。不要为了选一个好字，把一个呼吸单元切成几十个 ID。
- 单独制作人声不必建工作室。要按声部表正式交接时，技术复核前就让本轮索引加上例中的 `studio` 字段，指向同目录反向引用本轮的工作室记录。前期、录音卡、编配及伴奏变动后旧技术复核失效；纯混音计划不改变人声定稿。

## 独立试唱（TAKES）

例如只拿 P02 比较“挽留到底”和“临时改口”。以下为分步加入索引的字段片段，文件名、版本和标识都要换成实际值。

```json
{
  "projects": {"r00":"r00.svp","hold01":"takes/hold01.svp","release01":"takes/release01.svp"},
  "takes": [
    {"id":"hold","intent":"长音撑到最后才松开，仍要让回答进来","performance":"takes/hold.json"},
    {"id":"release","intent":"长音唱到一半像改了主意，收声不能变成断字","performance":"takes/release.json"}
  ]
}
```

- 执行者核对已保存的共同起点 `r00`，在 `projects` 列出它。每个保存过的候选用独立版本 ID 和路径，落选的也保留。不预登记文件。获准返工时，尚未编辑的临时工作副本不当作新候选。只沿用主记录的范围和保护，选择与证据另核。
- 每个 Take 用独立的演唱记录。例：`hold.json` 也从 `r00` 开始，范围只保留原 P02 和工程秒，重排段落、代表句和两侧接句。改唱法意图，不扩大冻结与调谱权限。切换 Take 时确认没有未保存编辑，安全回到共同基线；不用 hold 的结果继续做 release。
- 按原命令逐链检查各自的 `performance.json`（无 `--production`），完成单项 A/B、同会话 A2 检查及重开实测。制作流程内各条链的 `measured.report` 路径也从**制作索引所在目录**起算。证据须真实、非空且能定位。无可用模式时 `decisions.voice` 应为 `blocked` 并说明原因。
- 再查制作索引。看 `sources` 中每条的版本、未完成项、实测和待听。只有另有选定版且重开实测覆盖本 Take 的乐句与接缝，才返回该来源的 `key`。没有改进选回基线时直接选 `BASE`。不为了获得标识编造实测。
- 每次已决定的 A/B 都核验候选工程内容。中间版改变也会使选段或整合复核失效。不同链不能用改名副本当独立候选，落选的也不例外。各链各存自己的测量报告；复制同一报告、换个文件名不算独立复核。返工会追溯全部旧轮，而不只上一轮。

## 按呼吸单元选段（COMPED）

```json
{
  "comp": [
    {"phrases":["P01"],"take":"BASE","key":"实际的 sources.BASE.key","why":"保留原来接下句的余气"},
    {"phrases":["P02"],"take":"release","key":"实际的 sources.release.key","why":"暂选中途收回；回答是否自然待用户听"}
  ]
}
```

按实际演唱顺序记录。一次可选连续几句，不能跨 `separate`。少选时看 `unselected`，来源变化先复核，不把旧理由机械挂到新标识。整段同唱可以只用一个来源；没有必要多录时允许明确选 `BASE`。

选齐只得到选段表，**不是完成整合**。由调声执行者从共同基线沿 `main` 独立实施，使用全新候选 ID 和真实工程；可以把选中的音乐动作带过来，不能复制候选的验收记录或拼接 WAV 当作 SVP。沿整段检查声库上下文；如需换来源，保留原轮，从受影响处重新核对。未改处的理由照实记在主记录。

## 整合复核与定稿

1. 将整合版路径加入 `projects`。按[导出与验收](../../sv-render-review/SKILL.md)核实工程、歌手、差异与保护项，重开同版，在原增益合听里查全部授权句、交界和回答；按主记录自己的 `mix_key` 填实测证据。每句各测一遍不一定覆盖接缝。查 `measurement_coverage.missing/joins`；`unheard`、`joins`、`measured_trials` 仍是未实听项。
2. 实测齐才有 `review_key`。核对实际工程、选段落地、未改轨、漏字、截尾与过载，确认阻断问题已处理。仅在技术复核通过后加 `technical`（下例第一项）。`report` 指真实复核报告，`summary` 写结果与限制。重查得到 `EDITED` 及 `lock_key`。不把测量改写成听过来追求原检查器的 `complete`。
3. 给用户具体版本、原增益合听、风险与一个听辨问题。**仅用户明确确认此范围、此版本人声定稿后**才加 `lock`（下例第二项），记录原话。偏好某个 Take、同意方案、没回复都不算。确认整版不替代逐句听审。重查应为 `VOCAL_LOCK`，这时才有绑定版本和确认原话的人声 `approved_key`。`lock_key` 仍是批准前的技术复核键，不能用来启动新返工。

```json
{
  "technical":{"key":"本次 review_key","report":"review/c1.json","summary":"填写本轮实际复核结果和未听部分"},
  "lock":{"version":"c1","key":"本次 lock_key","user_confirmation":"仅填用户针对 c1 的明确确认原话"}
}
```

检查器核对记录、版本与材料。在核验导出、写前目标或返工候选时会读取 SVP。它不能独立鉴定听感、报告原话或用户是否真的批准。签名失效或文件缺失时先查来源，不直接换标识、删锁或改名重试。定稿仍引用原轮的实测报告、候选与主记录，请保留。

## 锁后补听或收到反馈

补充证据放在制作索引旁边。`production.r02.json` 对应 `production.r02.observations.json`，文件是一个数组。保留原表、原锁和旧反馈，每次按**实际评价的工程版本**准备一条。命令只打印含材料标识的空模板，绝不开始试听。

```powershell
$review = ".agents/skills/sv-vocal-tuning/scripts/review.py"
$index = "output/song/production.r02.json"
python -B -X utf8 $review --production $index --note-for r03
python -B -X utf8 $review --production $index --note-for r03 --render checks/r03.deliver.json
python -B -X utf8 $review --production $index --note-for r03 --wav cuts/r03.wav 4.25 mix
```

首个模板适合只知道版本的用户意见。`--render` 核对完整导出，`--wav` 用于单独文件，后两个参数是文件零点的工程秒与轨名。单独文件只验证音频身份与时长，和工程的对应关系仍属声明。材料路径从索引目录算。用实际模板里的 `key` 和 `source`，不要复制下例占位符。

```json
[
  {
    "version":"r03", "key":"本次模板给出的键",
    "source":{"render":"checks/r03.deliver.json"},
    "feedback":[{"quote":"这里别收太早","window":[4.3,4.7]}],
    "heard":[{"listener":"user","track":"mix","window":[4.25,4.8],
              "question":"松开后是否还接得住回答","finding":"用户明确听了这半句，要求保留尾音支撑"}]
  }
]
```

- `feedback` 只记原话，`track`、`window` 未指明就省略。`heard` 只记确实听过的材料和工程秒，注明 `listener` 为 `user` 或 `model`。用户评价整版不自动说明听过某个 A/B。模型短听仍先满足项目音频政策，校准后不再收音频。未听的栏留空，没发生的事不存模板。
- 再查 `--production` 看 `observations`。每条都带版本，`entry` 对应数组中从 1 开始的位置。错版、越界或材料变动查 `issues`。不同版的反馈只作为提出假设的线索。后补记录与原表的 `unheard` 可同时存在，它们不重签、放行返工或改写当时的覆盖。要定稿仍须当前版本的用户明确确认。

## 写前检查与返工

涉及已有制作时，从用户指定的歌曲目录和轮次开始。`--production --check-edit INDEX` 只看轮次，输出 `round_only`。实际编辑前从宿主重新读取已保存工程的绝对路径，确认无未保存改动，再核文件与演唱链。

```powershell
python -B -X utf8 .agents/skills/sv-vocal-tuning/scripts/review.py --production --check-edit $index --target $hostProject
```

默认核整合链，独立试唱加 `--take hold`。只在选定链的句、时间和声部内工作。检查不授予权限，不能证明宿主内存状态，也不阻止别的软件保存。记录无效、误选工程或已锁时停止写入并核对。切换工程、选版或文件有变后重查。纯复查去掉 `--check-edit` 和目标参数。

用户明确要求某处返工时，保留 `production.json` 及原文件，同目录新建如 `production.r02.json`，不按文件名排序。新主记录从旧定稿 ID 和同一保存路径出发，只列原范围内获准的乐句并补两端接句；其余候选、证据和记录用新路径。索引新增例如：

```json
{"rework":{"from":"production.json","key":"原轮人声 approved_key","reason":"用户要求末句别过早松开","scope":["P02"]}}
```

整句返工保留原 ID 和工程秒。若相邻乐句被省略或分开，整合版和 Take 仍要各自用一段连续实测覆盖原来的衔接。再返工仍能看到这一项，不能拼两段或只沿用旧版结果。复核窗可越过边界，写入只在授权窗里。只改 P02 主唱某字时，可把上例 `scope` 换成下方的子窗。新主记录 `scope` 使用相同的 `id/window/tracks`，不带 `parent`。试听窗 `cues` 跨过两个边界，避免切掉辅音和接话。下方秒数为示例。

```json
[{"id":"call","parent":"P02","window":[5,5.4],"tracks":["主唱"]}]
```

每个子窗都要落在父句内，声部只可收窄。分开的窗在后一项标 `separate:true` 并留两侧对照。整组控制须核同一组的所有引用和实际谱音范围。`pending_groups` 要等前序选版再核。谱隙不保证没有发声，另看音素和波形。局部批准只覆盖 `local_scope`，不沿用成整曲验收。

复核新轮 `rework`、用户授权及旧定稿身份后，执行者用宿主另存全新工作副本。核尚未编辑且未登记的副本时用 `--target $new --copy-of $old`，其中 `$old` 是当前选定的来源，两个参数都给绝对路径。原定稿不能当写入目标。另存后即使可见字段相同，也要核实来源。正式候选用新路径、登记并选定后，恢复普通 `--target` 核对。新轮不带旧 `technical`、`lock` 或选段。

看 `edit_check.scope` 内本次试唱的实际声部与句 ID，顶层仍指整合链。`chain_score_edits` 是长期谱面例外，`trial_score_edits` 再扣除各句当前试验的临时保护，`score_edits` 取共同范围。任何字段都不能放宽用户保护。

### 保存以后怎么查

返工每选一次 A/B，就用本轮索引再跑 `--production`。查 `saved_trials` 里的链、句子、基线、候选和单项控制。选 B 时逐步比对两份保存工程，包括中间版和 Take。只改了导出名或另存时间不能证明唱法有变。若 B 动了别处，保留 B 和实测或听审记录，选回 A，再从它另存一个新候选。原锁仍显示原来的确认，若 `materials.issues` 提示无法核实，暂停使用该版交接或返工。

留意 `tools.project_diff` 的 `unplacedGroups`。宿主重开再另存可能丢掉库中未挂轨的组。没有对应波形不表示用户不需要这份素材。先保留完整原件与候选，列清差异，不能把丢组的副本当作无损另存或通过局部返工。静音轨上的引用仍算挂轨。

- 授权按工程秒和声部核对。听审可以带前字，不能因此改前字。末尾要回到原值，先看恢复点是否落在获准范围内。非线性曲线的局部影响若无法核实，保留原线。不要整条改线型绕过检查。
- 线性自动化同时查新增、删改的点与两侧实际受影响的区间，允许在右端点接回旧值。音高控件的锚点和相对点都须在半开窗内。音素槽、Retake 和谱音按整颗音符的改前、改后时值核对。共用组的不同引用都要查，静音也保留。
- 核对结果只描述保存字段。合成会牵动邻字，仍要同条件复查前后气口、咬字及接力。单字窗无法承载需要的动作时，先试窗内能解决的另一种唱法。要扩大原始授权时再问。

预检检查歌曲内通往目标、所选版与基线的目录及显式关联，核对文件身份和内容。旧工程无法解析时只能核对原文件和字节摘要。移出 `output/歌名` 后无法自动发现任意上层的自定义定稿索引。确认实际歌目录，写前若有人换过文件就重查。

原来的试唱、选段、技术复核与人声锁无需改写。**仅当旧返工或旧混音交接引用了批准前的键**，用 `review.py --production --history 旧索引.json` 或 `review.py --studio --history 旧工作室.json` 核对历史。回放仍核实原轮锁、材料和范围，但无法证明旧确认文字没变；不返回下一步操作键，不可与 `--check-edit` 合用。继续制作前核实实际原件和确认，另建新轮，不把历史标识直接替换成新标识。
