# Session state — gradual C++ adoption and reference-offset transactions

> 压缩/续接用。唯一权威是仓库文件，不是对话记忆。新会话先读：`docs/ARTIFACT_VERIFICATION.md`（校验台账）→ `docs/WORKLOG.md` 尾部 → 本文件。

## Active checkpoint (supersedes the historical completion claims below)

- Objective: finish Tasks 24–31 and the remaining Task32 diagnostic requirement
  after reading all todos. Task23's JSON behavior is verified and complete.
  Report only after all requested work is addressed. No Frida or recovery edits.
- JSON findings 1–6: fixed in `bc6779e` with strict yyjson parsing/writing and complete
  capacity errors. See `docs/BRIDGE_JSON.md` and artifact ledger §18.13.
- Verified offline: the initial regression suite failed 36 assertions before
  the fix; it now passes. SDK mock tests and the full adapter build pass.
  Existing mock/dispatcher warnings remain; this is not a zero-warning build.
- Task 35 VEH concurrency fix (`6291178`) is verified offline: local buffers, shared append,
  full-write checks and retryable failure latches. Initial tests failed 13
  assertions; corrected tests pass, including null/guarded stack addresses.
- Task 32 identified a concrete native string ownership defect. bridge and
  invoke.chain passed borrowed UTF-8 buffers as native Strings; the host retained
  those pointers and modified reference-count storage at chars-16.
- Shared `sv_thunk_invoke` now validates UTF-8, constructs real native Strings
  on the main thread and releases temporary references. The new production-
  invoker regression failed 16 assertions before the fix and passes afterwards.
- Correct UTF-8 ctor: 0x1408059A0; release: 0x140709960. The old 0x140805450
  label was wrong: that routine converts narrow bytes, not UTF-8 input.
- Latest deployed/local DLL SHA256 (C++ reference-offset transactions):
  `32f01dc140f51f994d27adb7b12fde913bc3edf6f33de74bc778b1476b594b23`.
- Controlled baseline PID 31304 (old DLL) reproduced request-27 getLyrics reset
  and C0000374. The retained process handle now confirms exit code 3221226356.
  Trace: `captures/bridge-live-31304-20261017T070546154091Z.json`.
- Corrected PID 12772 passed the entire 36-call suite; original lyrics remained
  unchanged, the newly created fixture was removed, and the host survived the
  10-second observation. Trace: `captures/bridge-live-12772-20261017T070837362441Z.json`.
- Capture limits: external debugger attach made PID 68184 exit 0xDEADC0DE before
  any business RPC. Do not repeat this route. User-authorized gsudo enabled
  temporary app-local WER. WER full dumps worked for a synthetic fixture but
  no host dump appeared. Both temporary registry keys were removed and absence
  verified; global WER settings and recovery files were untouched.
- Task23 is complete. Task32 now has validated startup exception handler frames,
  captured with CaptureStackBackTrace and checked against six IDA call sites.
  These benign C++ observations are not the still-missing fatal C0000374 unwind.
- One instrumented eac4074 baseline/PID77260 returned clone lyrics for the original
  note at request34, but remained alive. It was stopped without retry/cleanup.
  Corrected PID69536 then passed all36 calls, cleanup and10s alive observation.
  See ledger18.18 and captures/veh-{77260,69536}.log.
- Native boolean low-byte coverage and JSON hardening remain in place. SDK mock
  groups 1–12, native JSON/VEH/string regressions, three harness tests and adapter
  build pass. This is not a zero-warning build.
- Task24 is verified: both SDK name setters use GUI-thread native cores and
  exactly-once by-value String consumption. Regression28 failures ->0; PID13256
  passed39 name requests (Unicode/control/empty/bounds, undo/redo/restoration)
  plus all36 bridge calls with cleanup and10s survival. See ledger18.19.
- User approved gradual private C++17 adoption, retaining the public C ABI, RPC
  contracts, existing C modules and MinGW toolchain. First slice:
  `sdk/src/sv_ref_offsets.cpp`, with scoped implicit-session cleanup and explicit
  C-linkage declarations. No C++ runtime DLL dependency or host-exception safety
  is implied. See `sdk/AGENTS.md` and ledger18.20.
- Task26 reference-offset slice is verified: host thunk mutations, corrected
  int64 time/int32 pitch layout, fractional truncation, embedded main-ref indexing,
  strict RPC and C-caller/mixed-build regressions. PID71964 passed62 offset calls,
  39 name calls and36 bridge calls, with value restoration, bridge fixture cleanup,
  and10s survival per suite. All VEH deltas are empty. Undo history remains.
- SDK/mock/native regressions and adapter build pass. All140 DLL export names and
  imported DLL set are unchanged; a GCC C caller links to `libsv_live.a`. Existing
  C warnings remain. Final build uses separate SDK/adapter C++ object filenames.
- Next: remaining Task26 mixer flags/setters, then Tasks27–31. Task25 voice work
  is deferred by user decision; do not resume descriptor tracing now. Task26 still
  includes wrong-offset SDK lyrics setup and narrow-byte constructors; these are
  separate from the fixed thunk boundary. Task32's fatal-unwind gap remains open.
- Older failed-run fixtures were not cleaned from recovery. Current successful
  fixture cleanup does not retroactively clear them.
- Historical `verify_parity.py` results do not cover `bridge.*`.

## Historical snapshot (not current acceptance evidence)

## 任务
SVCopilot 控制面从 Lua 管道迁移到原生直调。**真机 6 门禁已全绿（两连跑）**，commit `36e2a7a`。

## 当前状态
- adapter/dwmapi.dll 已部署最新构建，宿主运行中，RPC 127.0.0.1:28765 正常
- 门禁覆盖：86/86 ABI · 原生 add+回读 · 边界校验 · UI 提交计数 · undo/redo 全往返 · 4 声库枚举+实时切换
- 全部证据链在台账 §12；主线程调度/内嵌主组两大根因已修复并记录

## 交付与收官状态（2026-10-18 全面收官）
0. ~~SDK A/B 层~~ ✅ 已收官（§17：分层 L0-L5 + 88%/95% 覆盖 + 门禁 6/6）
0.5 ~~C 层调用器全通~~ ✅（台账 §18.7）：手造合成 Wrapper 脱离 GC 链，三型六型直通，6 门禁无回退。
0.55 ~~调用器结果层完工~~ ✅（§18.8）：string/int64/array/double 全类型真机全通。
0.6 ~~368 全量注册~~ ✅（§18.9）：thunk-tables.json 368/368 + arity 363 全解析，零失配。
0.7 ~~SVCopilot 原生 transport 打通~~ ✅（§18.10）：dwmapi bridge.* 四 op + NativeHttpBridge + HostSession 端到端 PASS。
0.8 ~~生产环境默认上线与 MCP stdio 全链路实测~~ ✅（§18.11）：
  - 1-based Handle、自动连线会话、多态 `getIndexInParent` 分派修正（NestedObject `0x14159a210` vs NoteGroupReference `0x14159bf88`）。
  - SVCopilot 生产默认全面切换为 `NativeHttpBridge`。
  - stdio MCP 工具全流程实测通过（`sv_status`、`sv_read`、`sv_maintenance`）。
  - 200 循环 / 1000 次 RPC 高频压测（188.7 calls/s）零错误零泄漏零崩溃。
  - 自动化 6/6 门禁 100% 保持 PASS。
## 本会话确立的硬知识（§12 详录）
- **主线程调度**: 宿主全程只调 3 次 dwmapi（全闪屏期）→ 子类必死；正确机制 = 子类优先 + **WH_CALLWNDPROC 线程钩子兜底** + claim 恰好一次 + 1s×30 重试；`sv_run_on_main_thread` 返回 bool，失败上报 dispatchFailed
- **空工程布局**: track+0x608 数组 NULL；主组 = **track+0x3F0 内嵌 NGR**（虚表 0x14159CB38），target 在其 +0x200；+0x614 存储 count-1（读出+1）
- **Note ctor 0x140BEACD0 确证**（pitch 60@+100、NaN 表达参数、空串单例）
- **note+0x28 = 索引提供者（非父组！）**：其虚表 slot4(provider,note)→int；父组真源 = note 虚表 slot3 + RTTI unwrap；事务检查 group+704（0x2C0）。宿主 setPitch 核心序列指令级实证（台账 §14）
- **Note 变更管线**: 用 host_note_mutate_in_group（宿主精确序列）；裸写分支 host_note_mutate_bare。教训：手搓管线数组腐败症状 = arr0 缓冲交替 + 回读滞后一轮
- **毒路径**: session.finish（自建 env vtable[15]）、session.eval 旧实现、frida Lua eval —— 全部崩宿主
- **原生核心 VA 族**（thunk 内解包后直调，尾部 undo 标志=1 保 Ctrl+Z）: addNote=0x140C12840、removeNote=0x140C12660、getNote=0x14070EB40、prepareUndo=0x140C109B0、markDirty=0x140BEAB20、commitUndo=0x140C104F0、Proj.removeTrack=0x140BEF3E0、TA.addTempo=0x140C07610
- **部署序列**: Stop-Process → sleep 3 → Move dwmapi.dll→.old → Copy → 删 .old；`host_ctl.py start` → `waitrpc`；宿主重启 = untitled 空工程
- **诊断 RPC**: diag.chain（链路裸值）、session.diag（mainThreadDispatch+dwmCalls 计数）、add_notes diagStatus/added
- crash.log（VEH）在 `%LOCALAPPDATA%\SVCopilot\runtime\`
- IDA MCP instance 会过期，重开 `captures/synthv-unpacked-fixed.exe`（.i64 58,859 函数已存盘）

## 行为规则（用户明确要求）
验明一条写一条（立即落台账）；多做笔记；调用工具前看清 schema；能用原生路径就不用 Lua/frida；批补丁必须原子脚本化（heredoc 半途 assert 失败 = 静默不落盘，已两次踩坑）。

## 未闭环（挂账）
session.eval 已堵（fail-fast -32001，完整修复不做）；音频 IO 回调虚表槽位（台账 §11.2，无消费方暂缓）；键级序列化 thunk 非静态可分（§11.1）；真实工程端到端回归并入迁移主线（开工程三路线全堵，§13.2）；addNoteGroup/addGroupReference 已破译落地（§15，组入库核心 sub_140BF0200 勘明待用例）。
