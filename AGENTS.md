# SV2 开发规范（AGENTS.md）

本项目是 **Synthesizer V Studio 2 Pro**（当前已核对 `2.3.1.0`）的极简进程内 Streamable HTTP MCP 服务端，监听 `http://127.0.0.1:28765/mcp`，直接暴露 13 个工具：`sv_host_info`、`sv_project_overview`、`sv_check_project`、`sv_eval`、`sv_list_singers`、`sv_set_singer`、`sv_vocal_mode_inheritance`、`sv_phoneme_timing`、`sv_save_project`、`sv_open_project`、`sv_add_audio_track`、`sv_extract_notes`、`sv_render`。

## 1. 架构边界与反膨胀原则

- **技术栈约束**：仅使用 **C（MinGW x64）+ Lua（宿主内置引擎）+ Python 3（仅标准库）**。不引入 Node/TypeScript 客户端层、构建链或第三方运行时依赖。唯一例外是 `.pi/extensions/` 中由 Pi 直接加载的薄适配层：只用 Pi 自带的包，处理逻辑放在 `tools/` 的 Python 里。
- **能力优先走 `sv_eval`**：凡是官方 `SV.*` Lua API 已支持的能力（音符、歌词、音高控件、自动化曲线、选区、试听、轨道结构等），由 AI 通过 `sv_eval` 自由编写 Lua 脚本完成，**不要**为这些能力堆砌固定工具、planner、facade 或复杂信封。
- **新增固定工具的准入门槛**：仅当满足以下之一时才允许在 `server/` 中新增 MCP 工具：
  1. 官方 `SV.*` Lua API 确实未暴露该能力（例如 `sv_list_singers`、`sv_set_singer`、`sv_vocal_mode_inheritance`、`sv_phoneme_timing`、`sv_save_project`、`sv_open_project`、`sv_add_audio_track`、`sv_extract_notes`、`sv_render`）；
  2. 高频只读探针需要零脚本构造的稳定接口（例如 `sv_host_info`、`sv_project_overview`、`sv_check_project`）。

## 2. 模块职责

| 路径 | 职责与边界 |
|---|---|
| `server/src/sv_mcp.c` | `dwmapi.dll` 导出转发、宿主 UI 线程派发、本机 HTTP/JSON-RPC MCP 协议与工具分发（监听 28765 起第一个空闲端口，在 `%LOCALAPPDATA%\sv2-mcp\instances` 登记 pid、端口与启动者）；设置 `SVMCP_CRASH_DIR` 时记录宿主崩溃（异常摘要与小型转储）。**严禁出现任何宿主 RVA 或对象偏移**。 |
| `server/src/sv_lua.{h,c}` | 宿主 PE 版本核对、文档对象定位、Lua 环境构造/执行/销毁；向原生模块提供 `sv_host_verify`、`sv_host_base`、`sv_host_readable`、`sv_host_document`。 |
| `server/src/sv_voice.{h,c}` | 2.3.1.0 原生 `VoiceDbManager` 枚举（含各声库的声线模式名列表）、`NoteGroupReference` 5 字段 `DBInfo` 读写与 `vocalModeInherited` 读写（均带撤销），以及从宿主合成结果只读取出各音素的合成起止时间。 |
| `server/src/sv_project.{h,c}` | 2.3.1.0 原生保存、打开、音频导入与 Voice-to-MIDI。保存：调用宿主自己的 `Document::save`（菜单 File > Save）；另存时先像宿主的 Save As 回调一样替换工程的文件路径。拒绝恢复目录、非 `.svp` 与未授权覆盖，宿主没写出文件时恢复原路径。打开：调用菜单 Open Recent 的加载函数，按宿主自己的已保存标记判断未保存修改；宿主询问短停顿/重叠音符是否清理时，可把调用该询问的 `call` 改指向跳板钩子按 `noteCleanup` 代答，其余询问轮询等待用户在宿主窗口作答，宿主另有窗口未关时拒绝。导入：先用宿主的 `findFormatForFileExtension` 检查格式，经官方 Lua `newUndoRecord()` 开一步撤销，再调用菜单 Import Audio 的导入函数在末尾新建音频轨。Voice-to-MIDI：跳过对话框，用只含目标音频轨主引用的数组和对话框同款设置直接调用其确定按钮所调的转换入口，等宿主新建结果轨后按音频偏移后移新组。 |
| `server/src/sv_render.{h,c}` | 2.3.1.0 原生音频导出，重现 Render 面板“导出到文件”：按工程的渲染设置列出输出文件并检查已有文件，调用宿主导出准备函数后置引擎的等待/导出中标记，由宿主引擎自己完成写出；按时间范围导出时临时换掉引擎音频源虚表的总长度与 `releaseResources` 槽位并定位读位置，导出结束时由 `releaseResources` 槽位换回；另提供进度查询与中止。导出进行中 `sv_project` 拒绝打开工程。 |
| `server/lua/` | 构建时通过 `.incbin` 嵌入 DLL 的固定 Lua 脚本（修改后必须重新构建）。 |
| `server/tests/` | `test_mcp.py`（假宿主离线协议与拒访测试）、`live_check.py`（专用宿主实机验收）。 |
| `tools/` | `host_session.py` 管理专用宿主与 DLL 安装，`sv_instances.py` 列出运行中的宿主，`probe.py` 隔离试验，`host_window.py` 只读截图，`reverify_host.py` 核对升级。`sv_mcp_proxy.py` 是客户端接入用的 stdio 代理（宿主关闭时用 `sv_mcp_snapshot.json` 列出工具；多宿主时用 `sv_instances`/`sv_select_instance` 选定目标），`phrase_capture.py` 采集音素，`phrase_review.py` 离线核验乐句并按需出图，见 [docs/phrase-review.md](docs/phrase-review.md)。仅使用 Python 标准库。 |
| `.pi/extensions/` | Pi 项目扩展：`sv-audio.ts` 让当前模型直接听本地音频片段，`sv-curve.ts` 收集手绘唱法草图。都不写工程。用法见 [docs/phrase-review.md](docs/phrase-review.md)。 |
| `docs/sv-lua-api.md` | 面向 `sv_eval` 的官方 `SV.*` API 与坐标系速查；遇到新的宿主 API 实测约束时同步补充。 |
| `docs/mcp-tools.md` | 接入方式（stdio 代理）、工具注解与各工具的完整行为说明；工具描述只保留要点，细节写在这里。 |
| `docs/sv-tuning-guide.md` | 调教规则（分组、声线模式、组级参数、和声、发音）与自检清单，依据本地 `reference/`（不入库）中的参考工程统计。 |
| `.agents/` | `plugins/sv2/`（Antigravity 工作区 MCP 配置）与 `skills/sv2-host-upgrade/`（宿主升级适配技能）。本地 `.pi/mcp.json` 不入库。 |

## 3. 原生 C 与宿主互操作规范

- **版本与字节强校验**：任何原生宿主调用前必须经过 `sv_host_verify()`（PE `TimeDateStamp` + `SizeOfImage` + 关键函数前导字节）并用 `sv_host_readable()` 防护每次解引用；假宿主或未核对版本一律返回 `isError: true`，绝不猜测地址。
- **UI 线程与所有权纪律**：所有宿主对象读写与调用必须在 `ui_run()` 派发的 UI 线程内完成。调用原生函数前必须经反汇编确认对象布局与内存所有权（例如 `RVA_REF_SET_DB` 固定消耗调用方传入的 5 个 String；`RVA_REF_RESOLVE_DB` 返回的 `HostDbInfo` 由调用方调用 `RVA_DB_INFO_DTOR` 释放；访问 `VoiceDbManager` 必须持有 `TryEnterCriticalSection`；改分组引用字段必须走宿主自己的 `newUndoRecord` → `RVA_TRACK_BEGIN_REF_EDIT` → 写入 → `RVA_REF_NOTIFY_CHANGE` → `RVA_TRACK_END_REF_EDIT(undo=1)` 序列，且仅在轨道编辑深度为 0 时进入）。
- **参数校验**：工具入口必须校验 JSON 类型、未知键、数值范围与字符串 NUL 字节，非法参数在进入 UI 线程前即返回错误。
- **编译洁癖**：`server/build.bat` 开启 `-Wall -Wextra`，修改后必须零警告通过。
- **合规边界**：严格遵守 `COMPLIANCE.md`，仅做正版宿主互操作，不触碰或绕过授权/DRM/账号凭据，不分发商业声库。

## 4. `sv_eval` 脚本编写规范

For vocal performance design or expressive edits, follow [Vocal Performance](docs/vocal-performance.md) before choosing SV controls. Work at phrase scale even for a single syllable. A request to discuss an interpretation stops at the proposed performance.

编写发往 `sv_eval` 的 Lua 脚本时遵循 `docs/sv-lua-api.md`；涉及调教手法（分组、声线、参数、和声、发音）时遵循 `docs/sv-tuning-guide.md`：
- 严格区分 **group-local 坐标**与 `NoteGroupReference:getTimeOffset()` / `getPitchOffset()`；Lua 索引均为 1-based。
- 不要对轨道自带的 `main` 组调用 `addNote`；新建 `NoteGroup`、加入工程库并通过 `NoteGroupReference` 挂到轨道。
- 修改工程前调用一次 `SV:getProject():newUndoRecord()`，保证单次操作对应一步撤销。
- 仅返回可 JSON 编码的值（`nil`、布尔、有限数、UTF-8 字符串、纯数组或字符串键表）；禁止使用 `SV:setTimeout` 或 `*Async` 回调。
- 耗时计算放在宿主外完成，保持“一次读 → 外部算 → 一次写”。宿主与外部工具之间用 `SVMCP.writeJson` / `SVMCP.readJson` 交换 JSON 数据文件，不要由外部脚本生成 Lua 源码。
- 按名字定位轨道与组（`SVMCP.track` / `SVMCP.group`），编辑循环前先用 `SVMCP.refs` 收集引用，不要依赖跨编辑的 `getTrack(i)` / `getGroupReference(i)` 下标。
- 工程的唯一写入路径是宿主内 `sv_eval` 修改 + `sv_save_project` 保存；不要离线手写 `.svp` JSON。
- **调音禁区**：
  - 削波和导出电平不是演唱问题。不为防削波或“留余量”调低 Loudness 曲线、组级 `paramLoudness` 或轨道增益；导出触顶只报告，交给混音。
  - 默认不改。每处改动先写一句“听到的问题 → 歌手做了什么 → 期望听到的变化”，写不出就不改；已经唱到位的地方保留。
  - 学到的手法不是待用清单。先说出这一句听到的症状再选手法；把同一手法用到别的乐句前，逐句说明各自的理由。
  - 每轮只做一个能听出来的改动。改完运行 `sv_check_project`，曲线用法警告（`loudness_lowered`、`notewise_points`、`repeated_shape`、`params_in_lockstep`）要么给出演唱理由，要么撤回。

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
  - 一项任务只起一个专用宿主并反复复用：记下它的 pid，之后每步用 `host_session.use_instance(pid)` 连回去，不要每步启动再关闭。整项任务结束（或用户要求）时再用 `stop_host` 关闭。`tools.probe` 例外，它每次自起自关。
  - 只关闭自己用 `host_session.start_host` 启动并持有句柄的宿主，且只用 `stop_host` 正常退出。**绝不强关**（`terminate`、`taskkill /F`、按进程名查杀）：强关会让宿主丢失在线授权，用户必须重新登录。宿主不肯退出时留着它并告诉用户。
  - 更新 DLL 用 `host_session.install_dll`：运行中的宿主继续用旧版，新启动的宿主加载新版。不使用桌面 UI 自动化。
- Run unverified Lua API and effect parameter probes only with `python -X utf8 -m tools.probe FILE.lua` from the repo root. Do not run them via a connected `sv_eval` or a hand-written PID file, even on detached objects. The probe starts its own host, so it can run while the user has a host open.
- For uncertain UI state, capture only the SV2 window with `python -X utf8 -m tools.host_window NEW.png` and inspect the image before any edit. An enabled main window may contain an inline dialog. Never answer a recovery prompt on the user’s behalf.
- **文档与测试同步**：新增、删除或变更 MCP 工具时，必须同步更新 `server/tests/test_mcp.py`、`server/tests/live_check.py`、`README.md`、`server/README.md`、`docs/mcp-tools.md`，并重新生成 `tools/sv_mcp_snapshot.json`。

## 6. SynthV 版本升级

宿主升级或原生工具提示版本不匹配时，遵循 `.agents/skills/sv2-host-upgrade/SKILL.md`：先运行 `python -X utf8 tools/reverify_host.py` 核对差异，再通过 `--write` 或锚点反汇编完成适配与实机验收，最后更新本文件与 `server/README.md` 中的已核对版本号并删除临时镜像。
