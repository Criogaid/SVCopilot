# HANDOFF — SV2 逆向工程会话交接（2026-10-13 13:00 前后）

> 目的：Pi 紧急重启后，新会话凭本文档 + WORKLOG + 项目记忆即可无损续做。
> 项目根：`E:/Github/SV2` · 宿主：Synthesizer V Studio 2 Pro 2.2.1 (131585)，可能仍在运行（PID 38692）

> **⚠ 2026-10-16 更新**：本文档为 2026-10-13 会话快照，部分 VA 已被后续全库校验修正（如 getScale=0x140bb1a60）。当前权威基准：
> 1. `captures/native-methods-complete.json` — 全量方法→C 入口（368/368 + extras，逐条验证）
> 2. `docs/ARTIFACT_VERIFICATION.md` — 全库校验台账（含 sv_live.c 56 条错位修复记录）
> 3. `captures/synthv-unpacked-fixed.exe.i64` — IDA 数据库（58,859 函数，已修复加载缺陷并命名）
> 4. `docs/WORKLOG.md` 尾部 — 最新会话记录；`captures/legacy/` — 已归档中间产物（见其 README）

> **Current implementation checkpoint:** gradual private C++17 adoption is approved;
> the public C ABI remains unchanged. Reference-offset transactions are the first
> migrated module, with mixed-build and bounded live undo/readback verification.
> Read [SESSION_STATE.md](SESSION_STATE.md) and artifact ledger section 18.20.
> The task-completion claims below are historical, not current acceptance evidence.

---

## 1. 任务状态（2026-10-18 全面收官）
| # | 任务 | 状态 |
|---|---|---|
| 1 | 运行探针导出 runtime API | ✅ 完成（零手工余量；Lua 报告 + JS 剪贴板均已存档） |
| 2 | 隐藏 API 差异报告 | ✅ 完成 → `docs/03-hidden-api-report.md` |
| 3 | 内存 dump + 镜像定位 | ✅ 完成（结论已入项目记忆 #3） |
| 4 | 反编译隐藏 API 绑定函数 | ✅ **完成**（helper 语义/注册原语/闭包虚表全量闭环，见 §3） |
| 5 | 全库 VA 与符号 100% 校验 | ✅ **完成**（58,859 函数、368 方法表、6 虚表结构全量比对，见 `ARTIFACT_VERIFICATION.md`） |
| 6 | 原生 C++ 通用调用器与多型结果 | ✅ **完成**（手造合成 Wrapper 脱离 GC 链，六型转换与 368 方法表零失配） |
| 7 | SVCopilot 控制面原生迁移 | ✅ **完成**（`NativeHttpBridge` 直连 `dwmapi.dll` 生产默认上线，stdio MCP 工具全通，门禁 6/6 全绿） |
## 2. 已固化的成果物（全部在仓库内）

### 文档
- `docs/REVERSE_ENGINEERING_MASTER_REPORT.md` — **逆向工程总纲与技术全景白皮书**（全会话终极大成总纲：基准事实、C++注册闭包架构、21隐藏API、dnni声学推断、音频管线、7大特权系统、Hook工程与全仓库索引）
- `docs/03-hidden-api-report.md` — 隐藏 API 权威清单（21 项，三层证据）
- `docs/HIDDEN_API_USAGE_GUIDE.md` — **隐藏 API 完整调用手册与类型编组指南**（面向 Lua 开发者，含全量可用代码示例、参数结构与 C++ 编组原理）
- `docs/HOOK_ENHANCEMENT_ARCHITECTURE.md` — **外挂 Hook 强化能力架构方案**（实测验证通过，含 Frida 探针、DLL 劫持方案、4 大超能力定义）
- `docs/NATIVE_IN_PROCESS_MCP_ARCHITECTURE.md` — **宿主内嵌原生 In-Process MCP 架构方案**（颠覆性单文件直连架构，微秒级延迟，零外部进程）
- `docs/MCP_BUSINESS_SPECIFICATION.md` — **原生 MCP 业务功能与全量工具全景规范**（选轨、查 100 歌手、换歌手等 18 个核心 MCP Tools 定义）
- `docs/IN_MEMORY_VS_FILE_ARCHITECTURE.md` — **纯内存对象架构 vs 本地文件方案深度剖析**（彻底废弃磁盘 I/O，确立 C++ 内存指针直调准则）
- `docs/PRIVILEGED_SUBSYSTEMS_MAP.md` — **特权未公开子系统全景图谱**（解密 7 大被官方沙箱完全封锁的核心子系统：AI扒谱、音频流式导出、AI Retakes、跨工程转换等）
- `docs/EXHAUSTIVE_CAPABILITY_INTERFACE_CATALOG.md` — **全量功能点与底层接口图谱总账**（无死角整理全部 11 个类、7 大特权子系统、9 大曲线、4 大效果器与全部内部命令）
- `docs/AI_ACOUSTICS_ANALYSIS_AND_MCP_INTEGRATION.md` — **AI 声学系统底层剖析与 MCP 增强落地指南**（拆解 5 阶推断管线，提炼 6 大高阶声学生产工具）
- `docs/DECOMPILED_PSEUDOCODE.md` — **核心业务函数反编译 C++ 伪代码参考**（1:1 纯净重构 6 大旗舰核心函数伪代码：F0 采样、音素属性、视口切轨切组、4 大效果器写入、走带状态机）
- `docs/DEEP_AI_ACOUSTIC_ENGINE_ARCHITECTURE.md` — **深度 AI 声学推断引擎内幕与 MCP 原生声学工程**（解密 VDB URI 体系、四联体 .dnni 模型、特征张量流与深层调度机制）
- `docs/AUDIO_PIPELINE_DEEP_DIVE.md` — **音频业务与底层音频流管线全景剖析**（气音分离解密、4 大 DSP 双缓冲无锁原子切换、伴奏分块流式解码、实时 PCM 零拷贝拦截与离线导出）
- `docs/SVCOPILOT_SUPERCHARGED_CAPABILITIES.md` — **SVCopilot 强化后全量新增能力全景矩阵**（全面对比强化前后的体验、编排、声学透视与音频出包四大维度跨代跃升）
- `docs/WORKLOG.md` — 全程工作日志（三段，含所有 VA/偏移数据）
- `README.md` — 项目总览（探针路径等）

### 工具（tools/，全部可复跑）
| 脚本 | 用途 |
|---|---|
| `memdump.ps1` | 免管理员全内存 dump（MiniDumpWriteDump P/Invoke，-Full） |
| `carve_pe_from_dump.py` | 从 dump 切出运行时 PE（节表改 file==RVA） |
| `locate_image_in_dump.py` | dump 内镜像段定位（MZ 签名 + 名字簇锚） |
| `rebuild_luareg.py` | minidump 解析（dbgcore 描述符滑动重同步）+ luaL_Reg 扫描 |
| `extract_lua_binding_tables.py` | 字符串簇提取（粗粒度，已被更精的工具取代） |
| `disas_registration.py` | capstone 反汇编注册函数，列成员清单 |
| `extract_bound_functions.py` | 抽 (API 名, 注册点 VA) 绑定表 |
| `disas_function.py` | 精确 VA 函数线性反汇编与调用分析 |
| `trace_closure_tables.py` | 静态闭包虚表与直挂实现抽取 |
| `scan_vtables.py` | 全二进制签名匹配定位 699 张闭包虚表 |
| `analyze_core_helpers.py` | 核心注册原语与绑定架构自动化验证 |
| `extract_hidden_api_signatures.py` | 4 大高价值隐藏 API C 入口与参数校验结构抽取 |
| `extract_all_21_hidden_apis.py` | 全量 21 个隐藏 API C 入口全景逆向规格抽取 |
| `set_svp_singer.py` | .svp 工程文件音轨歌手/声库修改与替换工具 |
| `frida_hook_probe.py` | 宿主实时 Frida 动态插桩探针（实测 4 大事件拦截） |
| `version_proxy/` | 生产级 `version.dll` 代理劫持工程（源码 + def + 19KB dll 产物） |
| `list_installed_singers.py` | 扫描本地声库元数据，提取 100 款歌手规格库 |
| `list_installed_singers.py` | 扫描本地声库元数据，提取 100 款歌手规格库 |
| `extract_exhaustive_catalog.py` | 逆向抽取全量类成员、特权子系统与参数字典总账 |

### 数据（captures/）
| 文件 | 内容 |
|---|---|
| `synthv-unpacked.exe` | **46.9MB 解壳可加载 PE**（file偏移==RVA，base 0x140000000）|
| `memdump/synthv-full.dmp` | 原始全内存 dump（581MB，可删可重采） |
| `image-map.json` | dump 内镜像段映射 |
| `luareg-pairs.json` | 154 对 luaL_Reg（stdlib 全量 + Direct2D），含 fn VA |
| `lua-bindings-full.json` | 5 注册器的 (名字→注册点VA) 绑定表 |
| `registration-disasm.json` | 同上的原始反汇编清单 |
| `deep-lua-probe-2026-10-13.json` | Lua 反射探针全量报告 |
| `deep-js-probe-2026-10-13.json` | Duktape 能力面（无 Promise/fetch/网络，结论否决 JS 通信） |
| `runtime-vs-docs.json` | 探针 vs 官方文档机器可读差异 |
| `rdata-binding-names.txt` | .rdata 名字簇 566 串 |
| `core-architecture.json` | 绑定系统 6 大核心函数与数据结构机器可读规范 |
| `core-helpers-disasm.json` | 352 条核心指令完整反汇编、调用与字符串解码 |
| `closure-tables.json` | 139 张类成员闭包表与实现指针 |
| `vtable-map.json` | 1225 个 clone-thunk、699 张表全量映射 |
| `hidden-api-decompiled.json` | 4 大隐藏 API 机器可读 C 入口 VA、invoker、错误消息与返回 schema |
| `all-21-hidden-apis-full.json` | 全量 21 个隐藏 API 完整规格与 C 入口元数据 |

## 3. 任务 4 成果与架构定性（已全部闭环）
- **全量 21 个隐藏 API C 入口与底层逻辑彻底闭环（纯逆向，零手工探针依赖）**：
  1. `MainEditorView:setCurrentGroup(groupRef)`：C 入口 `0x140b96010`（vtable 0x14159A650 slot 2 -> 0x140b91b30）。arity 1 且必须为 `NoteGroupReference`。取关联 Group，跨轨调用 `0x140a853b0` 切轨，调用 `0x140aa30d0` 聚焦。
  2. `MainEditorView:setCurrentTrack(track)`：C 入口 `0x140b964f0`（vtable 0x14159BB60 slot 2 -> 0x140b91a80）。arity 1 且必须为 `Track`。强校验当前工程（`can't set to a track outside of the current project.`），调用 `0x140a853b0` 切轨。
  3. `TrackMixer:getFxParams()`：C 入口 `0x140ba7750`（vtable 0x141599090 slot 2 -> 0x140b8e850）。arity 0。经 `0x140c56aa0` 返回 4 大效果器完整 Map (`room`, `postRoomEq`, `compressor`, `reverb`)。
  4. `TrackMixer:setFxParams(params)`：C 入口 `0x140ba42a0`（vtable 0x14159b5d8 slot 2 -> 0x140b8ed20）。arity 1。反向解构更新 DSP 参数。
  5. `PitchControlCurve/NoteGroup:setScale(table)` / `getScale()`：C 入口分别 `0x140bb1460` / `0x140bb1a60`（2026-10-16 修正）。解构 `{root, type}` 委托父 NoteGroup。
  6. `PitchControlPoint:isTemporary()`：C 入口 `0x140bb5e70`（vtable 0x14159BB28 slot 2 -> 0x140b8bdb0）。直接读 C++ 结构 offset +0x4c 标志返回 boolean。
  7. `Project:newUndoRecord()`：C 入口 `0x140ba1370`（vtable 0x141598c90 slot 2 -> 0x140b8f6c0）。Project 虚表槽 8 (+0x40) 向宿主 UndoManager 压入撤销历史点。
  8. `PlaybackControl:getStatus()`：C 入口 `0x140b95260`。读引擎 offset +0x90：0->`'playing'`, 3->`'looping'`, 其它->`'stopped'`。
  9. `PlaybackControl:getPlayhead()`：C 入口 `0x140b954d0`。调用 `0x140ab7910` 返回秒数 double (xmm0)。
  10. `PlaybackControl:play/pause/seek/loop`：C 入口 `0x140b94d60 等`。直接触发播放状态机。
  11. `SV:pitch2Freq(pitch)`：C 入口 `0x140b892d0`。SSE 浮点指令计算 $440.0 \times 2^{(pitch - 69.0) / 12.0}$。
  12. `SV:scaleTypes()` / `scaleNotes()`：C 入口 `0x140bc3910` / `0x140bc3610`。遍历内部向量返回可用调式与音名数组。
  13. `SV:create(name, ...)`：C 入口 `0x140bca680`。直接对接 `ObjectFactory` 支持 `VoiceInfo`, `Group`, `WidgetValue` 等 13 个类构造。
  - `0x140805450` constructs a String from narrow bytes, not UTF-8. Use `0x1408059A0` for byte-preserving UTF-8 input and `0x140709960` to release its reference (artifact ledger §18.17).
  - `0x140eee270` = `IdentifierPool::intern`（已排序符号池的二分查找 + 线程安全引用计数与插入）
  - `0x140f43900` = `ClassRegistry::registerMethod`（调用 0x140f2dc40 push 到 vector 并通过虚表槽 3 完成派发）
  - `0x140f2dc40` = 绑定条目 vector::push_back（固定 24 字节条目：`{Identifier*, ClosureVtable*, ClosurePayload*}`）
  - `0x140f360e0` = Lua userdata 闭包工厂（分配 0x40 字节 userdata，克隆闭包放置于 `+0x38`）
  - `0x140f08af0` = MSVC TLS 单例（Meyer's Singleton）结构
- **闭包表双形态发现**：
  - **形态 A（clone-thunk 族，699 张）**：slot 0 为五联签名自指 thunk，slot 2 为 cast/调用入口，slot 3 为混淆 RTTI 类型名，slot 4 为析构释放器，slot 5 为 payload 数据指针。例如 `setCurrentGroup` 闭包表位于 `0x14159A650`。
  - **形态 B（直挂族）**：slot 0 直接调用实现分发器（如 `0x140761330`）。
- **下一步优先级**：
  1. （应用侧）SVCopilot server（`%APPDATA%\Dreamtonics\...\SVCopilot`）直接消费确认的隐藏 API（setCurrentGroup, setScale, getFxParams 等），扩充 MCP 工具能力面。
  2. `VoiceInfo` / `Group` 等文档外新类的运行时实例交互验证。
## 4. 环境事实（避免重启后踩坑）

- **Ghidra 与 REA 实测坑**：Ghidra 12.1.4 已安装在 `C:\Users\Kripto\tools\ghidra_12.1.4_PUBLIC`，但**严禁直接全量分析 93MB 内存 dump PE**。因为 dump 镜像的节对齐间隙（0x1411fac0c）和混淆段会导致 Ghidra 的 `decompile.exe` 在数据流化简时陷入死循环（实测单核 CPU 100% 卡死 42 分钟无产出）。逆向应直接使用 Capstone 脚本（0.2 秒即出结果）；若须使用 Ghidra，必须先切出 50KB~500KB 微切片。
- dump 解析陷阱：Memory64List 描述符区有 dbgcore 堆残留，须 4 字节滑动重同步（`rebuild_luareg.py` 已实现）；主模块 15 段链在描述符区偏移 `0x4de54`、stride 16。
- 镜像在 dump 中连续：file `0xe3ff844` 起 0x2EE0000 字节 = 完整运行时镜像；`.text` 解壳后 18.8MB 真实代码。
- python 记得 `-X utf8`（脚本含中文，Windows 默认 GBK 会炸）。
- 探针部署在 `%APPDATA%\Dreamtonics\Synthesizer V Studio 2\scripts\SVCopilotProbes\`；Lua 报告输出到 `%LOCALAPPDATA%\SVCopilot\runtime\deep-lua-probe-result.json`。

## 5. 用户要求（会话内明示）

- 尽量纯逆向，不增加手工操作（宿主 GUI 点击由用户自行完成的部分已结束）
- 工具写成正式脚本，不要临时 bash
- 有效工作必须落档（WORKLOG + captures）
