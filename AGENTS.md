# SV2 开发规范（AGENTS.md）

本项目是 **Synthesizer V Studio 2 Pro**（当前已核对 `2.3.1.0`）的极简进程内 Streamable HTTP MCP 服务端，监听 `http://127.0.0.1:28765/mcp`，直接暴露 13 个工具：`sv_host_info`、`sv_project_overview`、`sv_eval`、`sv_list_singers`、`sv_set_singer`、`sv_vocal_mode_inheritance`、`sv_phoneme_timing`、`sv_synth_changes`、`sv_save_project`、`sv_open_project`、`sv_add_audio_track`、`sv_extract_notes`、`sv_render`。

## 从歌曲委托开始

调声、听感诊断、制作或交付任务先按[项目调声提示](.codex/tuning.md)分流。已随会话加载时直接沿用。只查本仓库的 [Skills](.agents/skills/)，按需读相应入口与参考。先对上用户说的版本、声部和工程秒，查保护项，再从歌词与音乐提出一种可被反例推翻的唱法。下面的构建和升级要求只适用于开发任务。

- 只问、研究、评价和验收都只读。默认不向模型输入音频，短听条件、声库校准限制和已听范围按项目提示处理。未试听时说明证据与待听处。
- 已获准的调声由 [sv-vocal-tuning](.agents/skills/sv-vocal-tuning/SKILL.md) 统一执行。旧歌不强制建档。有制作锁时先对照[实际文件和本轮范围](.agents/skills/sv2-production/references/record.md#写前检查与返工)。交给工具核验版本与测量，由调声师决定保留、试改或撤回。

## 1. 架构边界与反膨胀原则

- **技术栈约束**：仅使用 **C（MinGW x64）+ Lua（宿主内置引擎）+ Python 3（仅标准库）**。不引入 Node/TypeScript 客户端层、构建链或第三方运行时依赖。例外有两个：`.pi/extensions/` 中由 Pi 直接加载的薄适配层只用 Pi 自带的包，处理逻辑放在 `tools/` 的 Python 里；`tools/audio/` 的音频测量脚本用根目录 `.venv` 里的包，其他模块不得导入它们。
- **能力优先走 `sv_eval`**：凡是官方 `SV.*` Lua API 已支持的能力（音符、歌词、音高控件、自动化曲线、选区、试听、轨道结构等），由 AI 通过 `sv_eval` 自由编写 Lua 脚本完成，**不要**为这些能力堆砌固定工具、planner、facade 或复杂信封。
- **新增固定工具的准入门槛**：仅当满足以下之一时才允许在 `server/` 中新增 MCP 工具：
  1. 官方 `SV.*` Lua API 确实未暴露该能力（例如 `sv_list_singers`、`sv_set_singer`、`sv_vocal_mode_inheritance`、`sv_phoneme_timing`、`sv_synth_changes`、`sv_save_project`、`sv_open_project`、`sv_add_audio_track`、`sv_extract_notes`、`sv_render`）；
  2. 高频只读探针需要零脚本构造的稳定接口（例如 `sv_host_info`、`sv_project_overview`）。

## 2. 模块职责

| 路径 | 职责与边界 |
|---|---|
| `server/src/sv_mcp.c` | `dwmapi.dll` 导出转发、宿主 UI 线程派发、本机 HTTP/JSON-RPC MCP 协议与工具分发（监听 28765 起第一个空闲端口，在 `%LOCALAPPDATA%\sv2-mcp\instances` 登记 pid、端口与启动者）；设置 `SVMCP_CRASH_DIR` 时记录宿主崩溃（异常摘要与小型转储）。**严禁出现任何宿主 RVA 或对象偏移**。 |
| `server/src/sv_lua.{h,c}` | 宿主 PE 版本核对、文档对象定位、Lua 环境构造/执行/销毁；向原生模块提供 `sv_host_verify`、`sv_host_base`、`sv_host_readable`、`sv_host_document`。 |
| `server/src/sv_layout.h`、`sv_host_string.{h,c}` | 仅前者定义跨模块的 Document → Project、轨道数组与数量偏移；后者统一核对宿主空串、构造和释放入口，管理单个 juce::String 引用。升级时保留独立定位依据，共享定义只改在所有者处。见 [原生所有权表](server/README.md#原生所有权与依赖方向)。 |
| `server/src/sv_voice.{h,c}` | 2.3.1.0 原生 `VoiceDbManager` 枚举（含各声库的声线模式名列表）、`NoteGroupReference` 5 字段 `DBInfo` 读写与 `vocalModeInherited` 读写（均带撤销），以及从宿主合成结果只读取出各音素的合成起止时间。 |
| `server/src/sv_project.{h,c}` | 2.3.1.0 原生保存、打开、音频导入与 Voice-to-MIDI。保存：调用宿主自己的 `Document::save`（菜单 File > Save）；另存时先像宿主的 Save As 回调一样替换工程的文件路径。拒绝恢复目录、非 `.svp` 与未授权覆盖，宿主没写出文件时恢复原路径。打开：调用菜单 Open Recent 的加载函数，按宿主自己的已保存标记判断未保存修改；宿主询问短停顿/重叠音符是否清理时，由跳板钩子按 `noteCleanup` 代答，其余询问轮询等待用户在宿主窗口作答，宿主另有窗口未关时拒绝。导入：先用宿主的 `findFormatForFileExtension` 检查格式，经官方 Lua `newUndoRecord()` 开一步撤销，再调用菜单 Import Audio 的导入函数在末尾新建音频轨。Voice-to-MIDI：跳过对话框，用只含目标音频轨主引用的数组和对话框同款设置直接调用其确定按钮所调的转换入口，等宿主新建结果轨后按音频偏移后移新组。启动时（宿主建出首个窗口后）改写宿主的两处询问，让用户自己打开、导入的文件也保持原样：短停顿/重叠音符一律答“手动处理”，MP3 不转 WAV 直接导入；`SVMCP_KEEP_HOST_CODE` 存在时不改写。 |
| `server/src/sv_render.{h,c}` | 2.3.1.0 原生音频导出，重现 Render 面板“导出到文件”：按工程的渲染设置列出输出文件并检查已有文件，调用宿主导出准备函数后置引擎的等待/导出中标记，由宿主引擎自己完成写出；按时间范围导出时临时换掉引擎音频源虚表的总长度与 `releaseResources` 槽位并定位读位置，导出结束时由 `releaseResources` 槽位换回；另提供进度查询与中止。导出进行中 `sv_project` 拒绝打开工程。 |
| `server/src/sv_audio.{h,c}` | 把宿主处理不好的音频（MP3 定位偏移，WMA 会让宿主崩溃，M4A/AAC/WebM 宿主不支持）转成旁边的 32 位浮点 WAV，供 `sv_add_audio_track` 导入。不碰宿主，在 HTTP 线程运行；MP3 用 `server/third_party/dr_libs`，其余用按需加载的 Windows Media Foundation。用户自己在宿主窗口导入的文件不经过这里。 |
| `server/src/sv_synth.{h,c}` | 2.3.1.0 宿主内合成音频的变化比较：照宿主播放音频源的做法（合成器锁、轨道条目锁、就绪检查、复制缓存的共享指针、放锁后取块）按 0.5 秒一块只读取出各组已合成的音频，分批在 UI 线程复制，在 HTTP 线程算每 0.1 秒的哈希、电平与频段能量。只留这些摘要作基准，不保存也不返回采样；导出音频仍只走 `sv_render`。 |
| `server/lua/` | 构建时通过 `.incbin` 嵌入 DLL 的固定 Lua 脚本（修改后必须重新构建）。 |
| `server/tests/` | `test_mcp.py`（假宿主离线协议与拒访测试）、`live_check.py`（专用宿主实机验收）。 |
| `tools/` | `host_session.py` 管理专用宿主与 DLL 安装，`sv_instances.py` 列出运行中的宿主，`probe.py` 隔离试验，`host_window.py` 只读截图，`reverify_host.py` 核对升级。`sv_mcp_proxy.py` 是客户端接入用的 stdio 代理（宿主关闭时用 `sv_mcp_snapshot.json` 列出工具；多宿主时用 `sv_instances`/`sv_select_instance` 选定目标），`phrase_capture.py` 采集音素，`phrase_review.py` 离线测量两版乐句的差异并按需出图，见 [docs/phrase-review.md](docs/phrase-review.md)。`score.py` 从采集快照列出谱面事实，`harmony.py` 只读 `.svp`，对照主唱列出和声的音程、冲突、漏音、读音和收音，`phrasing.py` 只读 `.svp`，列出连唱过长的段、换气音、会被宿主丢掉的重叠音和会被切断的句尾，见 [docs/score-analysis.md](docs/score-analysis.md)。`host.py` 启停可跨步骤复用的专用宿主，`session.py` 在其中逐步操作工程并记日志。`voice_sweep.py` 让一位歌手用几十种设置唱同一句并导出，供 `tools/audio` 测声库反应。`project_diff.py` 只读比较两份 `.svp`，列出改动的字段和工程秒。`voice_levels.py` 只读列出各轨或各组实际用了多少张力、气声、响度和声线模式，以及手绘音高画了多少音、多深，供几版或参考工程并排比较。`project.py`（建谱、采集）、`arrange.py`、`cover_prep.py`、`slice_ust.py`、`kana.py`、`boundary.py`、`pitch.py`、`blind_pack.py` 是命令行工具，用 `python -X utf8 -m tools.<名字> --help` 查参数。仅使用 Python 标准库。第三方来源见 [tools/THIRD_PARTY.md](tools/THIRD_PARTY.md)。 |
| `tools/lua/` | 供 `sv_eval` 的 `file` 与 `args` 使用的脚本，参数写在各文件开头或由断言给出。`build.lua` 和 `capture.lua` 由 `project.py` 调用；其余为 `add_group.lua`（加分组）、`group_tails.lua`（延后分组结束位置，免得句尾被切断）、`notes.lua`（批量改音符）、`write_curve.lua`（整条替换参数曲线）、`expression.lua`（改一段曲线或组声线）、`perform.lua`（把整段唱法计划一步撤销写入多个组）、`voice_sweep.lua`（由 `voice_sweep.py` 调用，建出测声库用的轨道）、`bake.lua`（转档用音高）。 |
| `tools/audio/` | 两版音频的变化位置（`changes`）、交付前的重开、导出与新旧对照（`deliver`）、逐帧响度与亮度、CREPE 音高，干声特征（`voice_features`）、音色与共振峰（`voice_timbre`）、音高动作（`pitch_gesture`）、咬字与听感起点（`diction`）、整首逐字检查有没有漏字或变糊（`words`）、总混响度与人声伴奏比较（`mix_features`）、人声被伴奏盖住的程度（`masking`）、音高与伴奏合不合（`blend`）、瑕疵与换气的位置（`voice_events`）、声库对各参数的反应（`voice_response`）、一组设置的变化估算（`voice_estimate`）、从录音取和弦、调与音符草稿（`song_analysis`）、伴奏的音级热图、起音与速度（`backing_features`）、参考分离、主唱与和声拆分、对齐与音素识别（`reference_prep`），见 [docs/audio-analysis.md](docs/audio-analysis.md)。用根目录 `.venv` 运行，依赖见 `requirements.txt`。 |
| `.venv/`、`models/` | 本地分析共用的 Python 环境与模型权重（`models/torch` 作 `TORCH_HOME`，`models/phoneme-ctc` 为日语音素识别，`models/karaoke`、`models/game`、`models/m0tet` 供拆分主唱与转音符），不入库，权重来源见 [docs/audio-analysis.md](docs/audio-analysis.md#模型权重)。歌曲目录不另建环境。 |
| `.cache/` | CREPE 网络输出的缓存，由 `tools/audio/crepe_cache.py` 读写，不入库，可随时删除。 |
| `.pi/extensions/` | Pi 项目扩展：`sv-audio.ts` 让当前模型直接听本地音频片段，`sv-curve.ts` 收集手绘唱法草图。都不写工程。用法见 [docs/phrase-review.md](docs/phrase-review.md)。 |
| `docs/sv-lua-api.md` | 面向 `sv_eval` 的官方 `SV.*` API 与坐标系速查；遇到新的宿主 API 实测约束时同步补充。 |
| `docs/mcp-tools.md` | 接入方式（stdio 代理）、工具注解与各工具的完整行为说明；工具描述只保留要点，细节写在这里。 |
| `.agents/`、`.codex/` | `.agents/plugins/sv2/`（Antigravity 工作区 MCP 配置）；`.agents/skills/` 为调音技能，只写方法，共用脚本放 `tools/`，不在技能里另存一份；`.codex/` 为 Codex 项目配置与调音提示词。本地 `.pi/mcp.json` 不入库。 |

## 3. 原生 C 与宿主互操作规范

- **版本与字节强校验**：任何原生宿主调用前必须经过 `sv_host_verify()`（PE `TimeDateStamp` + `SizeOfImage` + 关键函数前导字节）并用 `sv_host_readable()` 防护每次解引用；假宿主或未核对版本一律返回 `isError: true`，绝不猜测地址。
- **UI 线程与所有权纪律**：所有宿主对象读写与调用必须在 `ui_run()` 派发的 UI 线程内完成。调用原生函数前必须经反汇编确认对象布局与内存所有权（例如 `RVA_REF_SET_DB` 固定消耗调用方传入的 5 个 String；`RVA_REF_RESOLVE_DB` 返回的 `HostDbInfo` 由调用方调用 `RVA_DB_INFO_DTOR` 释放；访问 `VoiceDbManager` 必须持有 `TryEnterCriticalSection`；改分组引用字段必须走宿主自己的 `newUndoRecord` → `RVA_TRACK_BEGIN_REF_EDIT` → 写入 → `RVA_REF_NOTIFY_CHANGE` → `RVA_TRACK_END_REF_EDIT(undo=1)` 序列，且仅在轨道编辑深度为 0 时进入）。
- **参数校验**：工具入口必须校验 JSON 类型、未知键、数值范围与字符串 NUL 字节，非法参数在进入 UI 线程前即返回错误。
- **编译洁癖**：`server/build.bat` 开启 `-Wall -Wextra`，修改后必须零警告通过。
- **合规边界**：严格遵守 `COMPLIANCE.md`，仅做正版宿主互操作，不触碰或绕过授权/DRM/账号凭据，不分发商业声库。

## 4. `sv_eval` 脚本编写规范

编写发往 `sv_eval` 的 Lua 脚本时遵循 `docs/sv-lua-api.md`：
- 严格区分 **group-local 坐标**与 `NoteGroupReference:getTimeOffset()` / `getPitchOffset()`；Lua 索引均为 1-based。
- 不要对轨道自带的 `main` 组调用 `addNote`；新建 `NoteGroup`、加入工程库并通过 `NoteGroupReference` 挂到轨道。
- 修改工程前调用一次 `SV:getProject():newUndoRecord()`，保证单次操作对应一步撤销。
- `notes.lua`、`expression.lua`、`perform.lua`、`bake.lua` 先预览，再将完整结果原样作为 `expected` 提交。撤销状态或目标有变化就重新读取；缺少 `SVMCP.undoState` 时不应用。撤销位置不能代替目标核对，也不能授予编辑权限。
- 仅返回可 JSON 编码的值（`nil`、布尔、有限数、UTF-8 字符串、纯数组或字符串键表）；禁止使用 `SV:setTimeout` 或 `*Async` 回调。
- 耗时计算放在宿主外完成，保持“一次读 → 外部算 → 一次写”。宿主与外部工具之间用 `SVMCP.writeJson` / `SVMCP.readJson` 交换 JSON 数据文件，不要由外部脚本生成 Lua 源码。
- 按名字定位轨道与组（`SVMCP.track` / `SVMCP.group`），编辑循环前先用 `SVMCP.refs` 收集引用，不要依赖跨编辑的 `getTrack(i)` / `getGroupReference(i)` 下标。
- 工程的唯一写入路径是宿主内 `sv_eval` 修改 + `sv_save_project` 保存；不要离线手写 `.svp` JSON。

## 5. 构建、测试与实机纪律

- **构建与离线检查**（每次改 `server/` 必跑）：
  ```powershell
  cmd /c "cd server && build.bat"
  python -X utf8 server/tests/test_mcp.py
  ```
- **实机验收**（改动涉及宿主 RVA、原生模块或工具协议时必跑；它另起专用宿主，可与用户已打开的宿主并存）：
  ```powershell
  python -X utf8 server/tests/live_check.py
  ```
- **多宿主与生命周期**：本机可同时运行多个宿主，每个监听 28765 起的空闲端口并登记启动者（`sv_instances` 列出，`owner` 为 `user` 或 `agent`）。
  - 用户打开的宿主（`owner: user`）在用户请求涉及它时可直接通过 MCP 读写、导出和保存工程；有多个宿主时先用 `sv_select_instance` 选定。不要关闭它，也不要替用户回答它的恢复询问。
  - 需要隔离的试验、验收或空白工程另起专用宿主（`tools/host_session.py`、`tools.probe`），不必等用户关闭自己的宿主。
  - 一项任务只起一个专用宿主并反复复用：用 `python -X utf8 -m tools.host start PIDFILE` 启动并记下 pid，之后每步用 `host_session.use_instance(pid)` 或 `tools.session.Session` 连回去，不要每步启动再关闭。整项任务结束（或用户要求）时再用 `tools.host stop PIDFILE` 关闭。`tools.probe` 例外，它每次自起自关；`tools.audio.deliver` 会另起一个宿主从零合成并导出，导完即关。
  - 只关闭自己用 `host_session.start_host` 或 `tools.host start` 启动的宿主，且只用 `stop_host` 或 `tools.host stop` 正常退出。**绝不强关**（`terminate`、`taskkill /F`、按进程名查杀）：强关会让宿主丢失在线授权，用户必须重新登录。宿主不肯退出时留着它并告诉用户。
  - 更新 DLL 用 `host_session.install_dll`：运行中的宿主继续用旧版，新启动的宿主加载新版。不使用桌面 UI 自动化。
- Run unverified Lua API probes only with `python -X utf8 -m tools.probe FILE.lua` from the repo root. Do not run them via a connected `sv_eval` or a hand-written PID file, even on detached objects. The probe starts its own host, so it can run while the user has a host open. Spatial effects, EQ and compression are permanently disabled in this workflow, including in isolated probes.
- For uncertain UI state, capture only the SV2 window with `python -X utf8 -m tools.host_window NEW.png` and inspect the image before any edit. An enabled main window may contain an inline dialog. Never answer a recovery prompt on the user’s behalf.
- **文档与测试同步**：新增、删除或变更 MCP 工具时，必须同步更新 `server/tests/test_mcp.py`、`server/tests/live_check.py`、`README.md`、`server/README.md`、`docs/mcp-tools.md`，并重新生成 `tools/sv_mcp_snapshot.json`。

## 6. SynthV 版本升级

宿主升级或原生工具提示版本不匹配时，先运行 `python -X utf8 tools/reverify_host.py` 核对差异，再通过 `--write` 完成适配与实机验收，有常量定位不到时按锚点反汇编（锚点表见 `git show 1927b5fb:.agents/skills/sv2-host-upgrade/SKILL.md`），最后更新本文件与 `server/README.md` 中的已核对版本号并删除临时镜像。
