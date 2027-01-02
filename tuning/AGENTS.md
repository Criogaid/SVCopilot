# SV2 调音工作区（AGENTS.md）

本目录是独立的调音工作区，命令都从这里运行，歌曲放在 `output/<歌名>/`。MCP 服务本体在上一层；上一层 `AGENTS.md` 的架构、构建、测试、文档同步和升级要求只适用于开发任务。调音时不改 `../server/`、`../tools/`、`../docs/`，工具不够用就告诉用户缺什么。

## 从歌曲委托开始

调声、听感诊断、制作或交付任务先按[项目调声提示](.codex/tuning.md)分流。已随会话加载时直接沿用。只查本目录的 [Skills](.agents/skills/)，按需读相应入口与参考。先对上用户说的版本、声部和工程秒，查保护项，再从歌词与音乐提出一种可被反例推翻的唱法。

- 只问、研究、评价和验收都只读。默认不向模型输入音频，短听条件、声库校准限制和已听范围按项目提示处理。未试听时说明证据与待听处。
- 已获准的调声由 [sv-vocal-tuning](.agents/skills/sv-vocal-tuning/SKILL.md) 统一执行。旧歌不强制建档。有制作锁时先对照[实际文件和本轮范围](.agents/skills/sv2-production/references/record.md#写前检查与返工)。交给工具核验版本与测量，由调声师决定保留、试改或撤回。

## 宿主

- 用户打开的宿主（`owner: user`）在用户请求涉及它时可直接读写、导出和保存；有多个宿主时先用 `sv_select_instance` 选定。不要关闭它，也不要替用户回答它的恢复询问。
- 需要隔离的试验另起专用宿主，一项任务只起一个并反复复用：`python -X utf8 -m tools.host start PIDFILE`，之后用 `tools.session.Session` 连回去，全部做完再 `tools.host stop PIDFILE`。`tools.audio.deliver` 会另起一个宿主从零合成并导出，导完即关。
- 只关闭自己启动的宿主，只用 `tools.host stop` 正常退出。**绝不强关**（`terminate`、`taskkill /F`、按进程名查杀）：强关会让宿主丢失在线授权，用户必须重新登录。宿主不肯退出时留着它并告诉用户。
- 未核实的 Lua API 只用 `python -X utf8 -m tools.probe FILE.lua` 试，它自起自关一个空白宿主。空间音效、均衡器与压缩永久禁用，隔离试验也不例外。
- 窗口状态拿不准时先用 `python -X utf8 -m tools.host_window NEW.png` 截图查看，再决定是否编辑。

## `sv_eval` 脚本

编写发往 `sv_eval` 的 Lua 脚本时遵循 [docs/sv-lua-api.md](../docs/sv-lua-api.md)：
- 严格区分 **group-local 坐标**与 `NoteGroupReference:getTimeOffset()` / `getPitchOffset()`；Lua 索引均为 1-based。
- 不要对轨道自带的 `main` 组调用 `addNote`；新建 `NoteGroup`、加入工程库并通过 `NoteGroupReference` 挂到轨道。
- 修改工程前调用一次 `SV:getProject():newUndoRecord()`，保证单次操作对应一步撤销。
- `notes.lua`、`expression.lua`、`perform.lua`、`bake.lua` 先预览，再将完整结果原样作为 `expected` 提交。撤销状态或目标有变化就重新读取；缺少 `SVMCP.undoState` 时不应用。撤销位置不能代替目标核对，也不能授予编辑权限。
- 仅返回可 JSON 编码的值（`nil`、布尔、有限数、UTF-8 字符串、纯数组或字符串键表）；禁止使用 `SV:setTimeout` 或 `*Async` 回调。
- 耗时计算放在宿主外完成，保持“一次读 → 外部算 → 一次写”。宿主与外部工具之间用 `SVMCP.writeJson` / `SVMCP.readJson` 交换 JSON 数据文件，不要由外部脚本生成 Lua 源码。
- 按名字定位轨道与组（`SVMCP.track` / `SVMCP.group`），编辑循环前先用 `SVMCP.refs` 收集引用，不要依赖跨编辑的 `getTrack(i)` / `getGroupReference(i)` 下标。
- 工程的唯一写入路径是宿主内 `sv_eval` 修改 + `sv_save_project` 保存；不要离线手写 `.svp` JSON。

## 目录

技术栈是 Python 3 标准库加 Lua。例外有两个：`.pi/extensions/` 的薄适配层只用 Pi 自带的包，处理逻辑放在 `tools/` 的 Python 里；`tools/audio/` 用 `.venv` 里的包，其他模块不得导入它们。`tools/__init__.py` 让 `tools.host`、`tools.probe`、`tools.json_records` 等顶层模块在这里也能导入；不要在本目录新建与顶层 `tools/` 同名的模块。

| 路径 | 职责与边界 |
|---|---|
| `tools/` | `phrase_capture.py` 采集音素，`phrase_review.py` 离线测量两版乐句的差异并按需出图，见 [docs/phrase-review.md](docs/phrase-review.md)。`score.py` 从采集快照列出谱面事实，`harmony.py` 只读 `.svp`，对照主唱列出和声的音程、冲突、漏音、读音和收音，`phrasing.py` 只读 `.svp`，列出连唱过长的段、换气音、会被宿主丢掉的重叠音和会被切断的句尾，见 [docs/score-analysis.md](docs/score-analysis.md)。`session.py` 在专用宿主里逐步操作工程并记日志。`trial.py` 从同一基线把一句试成几种唱法，导出等响对照并列出声线参数的变化。`clean_renders.py` 列出或删除用过的试唱导出，默认只列清单。`voice_sweep.py` 让一位歌手用几十种设置唱同一句并导出，供 `tools/audio` 测声库反应。`project_diff.py` 只读比较两份 `.svp`，列出改动的字段和工程秒。`voice_levels.py` 只读列出各轨或各组实际用了多少张力、气声、响度和声线模式，以及手绘音高画了多少音、多深，供几版或参考工程并排比较。`project.py`（建谱、采集）、`arrange.py`、`cover_prep.py`、`slice_ust.py`、`kana.py`、`boundary.py`、`pitch.py`、`blind_pack.py` 是命令行工具，用 `python -X utf8 -m tools.<名字> --help` 查参数。仅使用 Python 标准库。第三方来源见 [tools/THIRD_PARTY.md](tools/THIRD_PARTY.md)。 |
| `tools/lua/` | 供 `sv_eval` 的 `file` 与 `args` 使用的脚本，参数写在各文件开头或由断言给出。`build.lua` 和 `capture.lua` 由 `project.py` 调用；其余为 `add_group.lua`（加分组）、`group_tails.lua`（延后分组结束位置，免得句尾被切断）、`notes.lua`（批量改音符）、`write_curve.lua`（整条替换参数曲线）、`expression.lua`（改一段曲线或组声线）、`perform.lua`（把整段唱法计划一步撤销写入多个组）、`voice_sweep.lua`（由 `voice_sweep.py` 调用，建出测声库用的轨道）、`bake.lua`（转档用音高）。 |
| `tools/audio/` | 两版音频的变化位置（`changes`）、交付前的重开、导出与新旧对照（`deliver`）、逐帧响度与亮度、CREPE 音高，干声特征（`voice_features`）、音色与共振峰（`voice_timbre`）、音高动作（`pitch_gesture`）、咬字与听感起点（`diction`）、整首逐字检查有没有漏字或变糊（`words`）、总混响度与人声伴奏比较（`mix_features`）、人声被伴奏盖住的程度（`masking`）、音高与伴奏合不合（`blend`）、瑕疵与换气的位置（`voice_events`）、声库对各参数的反应（`voice_response`）、一组设置的变化估算（`voice_estimate`）、从录音取和弦、调与音符草稿（`song_analysis`）、伴奏的音级热图、起音与速度（`backing_features`）、参考分离、主唱与和声拆分、对齐与音素识别（`reference_prep`），见 [docs/audio-analysis.md](docs/audio-analysis.md)。用 `.venv` 运行，依赖见 `requirements.txt`。 |
| `.agents/skills/`、`.codex/` | 调音技能，只写方法，共用脚本放 `tools/`，不在技能里另存一份；Codex 项目配置与调音提示词。 |
| `.pi/extensions/` | Pi 项目扩展：`sv-audio.ts` 让当前模型直接听本地音频片段，`sv-curve.ts` 收集手绘唱法草图。都不写工程。用法见 [docs/phrase-review.md](docs/phrase-review.md)。 |
| `.venv/`、`models/` | 本地分析共用的 Python 环境与模型权重（`models/torch` 作 `TORCH_HOME`，`models/phoneme-ctc` 为日语音素识别，`models/karaoke`、`models/game`、`models/m0tet` 供拆分主唱与转音符），不入库，权重来源见 [docs/audio-analysis.md](docs/audio-analysis.md#模型权重)。歌曲目录不另建环境。 |
| `.cache/` | CREPE 网络输出的缓存，由 `tools/audio/crepe_cache.py` 读写，不入库，可随时删除。 |
| `docs/` | 分析工具和制作流程的说明。宿主 API 与 MCP 工具说明在 [../docs/](../docs/sv-lua-api.md)。 |
| `output/`、`reference/` | 歌曲工程与参考素材，不入库。 |
