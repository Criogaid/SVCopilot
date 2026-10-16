# 会话状态快照 — 原生控制面收官（2026-10-16 门禁 6/6 全绿）

> 压缩/续接用。唯一权威是仓库文件，不是对话记忆。新会话先读：`docs/ARTIFACT_VERIFICATION.md`（校验台账）→ `docs/WORKLOG.md` 尾部 → 本文件。

## 任务
SVCopilot 控制面从 Lua 管道迁移到原生直调。**真机 6 门禁已全绿（两连跑）**，commit `36e2a7a`。

## 当前状态
- adapter/dwmapi.dll 已部署最新构建，宿主运行中，RPC 127.0.0.1:28765 正常
- 门禁覆盖：86/86 ABI · 原生 add+回读 · 边界校验 · UI 提交计数 · undo/redo 全往返 · 4 声库枚举+实时切换
- 全部证据链在台账 §12；主线程调度/内嵌主组两大根因已修复并记录

## 立即执行（下一步任务）
1. **SVCopilot 对账**：`C:\Users\Kripto\AppData\Roaming\Dreamtonics\Synthesizer V Studio 2\SVCopilot` 的 79 依赖 ↔ SDK 111 导出映射账本，标出缺口
2. 用 `captures/native-methods-complete.json`（368+246 方法）补 SDK 缺口方法（按 SVCopilot 实际依赖优先）
3. 管道桥逐方法替换为原生 RPC（每替换一个跑一次 verify_parity）

## 本会话确立的硬知识（§12 详录）
- **主线程调度**: 宿主全程只调 3 次 dwmapi（全闪屏期）→ 子类必死；正确机制 = 子类优先 + **WH_CALLWNDPROC 线程钩子兜底** + claim 恰好一次 + 1s×30 重试；`sv_run_on_main_thread` 返回 bool，失败上报 dispatchFailed
- **空工程布局**: track+0x608 数组 NULL；主组 = **track+0x3F0 内嵌 NGR**（虚表 0x14159CB38），target 在其 +0x200；+0x614 存储 count-1（读出+1）
- **Note ctor 0x140BEACD0 确证**（pitch 60@+100、NaN 表达参数、空串单例）
- **毒路径**: session.finish（自建 env vtable[15]）、session.eval 旧实现、frida Lua eval —— 全部崩宿主
- **原生核心 VA 族**（thunk 内解包后直调，尾部 undo 标志=1 保 Ctrl+Z）: addNote=0x140C12840、removeNote=0x140C12660、getNote=0x14070EB40、prepareUndo=0x140C109B0、markDirty=0x140BEAB20、commitUndo=0x140C104F0、Proj.removeTrack=0x140BEF3E0、TA.addTempo=0x140C07610
- **部署序列**: Stop-Process → sleep 3 → Move dwmapi.dll→.old → Copy → 删 .old；`host_ctl.py start` → `waitrpc`；宿主重启 = untitled 空工程
- **诊断 RPC**: diag.chain（链路裸值）、session.diag（mainThreadDispatch+dwmCalls 计数）、add_notes diagStatus/added
- crash.log（VEH）在 `%LOCALAPPDATA%\SVCopilot\runtime\`
- IDA MCP instance 会过期，重开 `captures/synthv-unpacked-fixed.exe`（.i64 58,859 函数已存盘）

## 行为规则（用户明确要求）
验明一条写一条（立即落台账）；多做笔记；调用工具前看清 schema；能用原生路径就不用 Lua/frida；批补丁必须原子脚本化（heredoc 半途 assert 失败 = 静默不落盘，已两次踩坑）。

## 未闭环（挂账）
session.eval 毒路径未修（暂无需求）；音频 IO 回调虚表槽位（台账 §11.2）；键级序列化 thunk 非静态可分（§11.1）。
