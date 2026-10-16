# 会话状态快照 — 原生控制面收尾（2026-10-16 门禁突破点）

> 压缩/续接用。唯一权威是仓库文件，不是对话记忆。新会话先读：`docs/ARTIFACT_VERIFICATION.md`（校验台账）→ `docs/WORKLOG.md` 尾部 → 本文件。

## 任务
SVCopilot 控制面从 Lua 管道迁移到原生直调。当前阶段：**真机 6 门禁回归**（`sdk/tests/verify_parity.py`）。

## 当前状态（截至本文件写入）
- **门禁2 已打通**：`sv_add_notes` 原生写入（diagStatus=0, added=2）+ `sv_get_notes ref=-1` 主组回读（2 音符 pitch/onset/duration 往返正确）。全 6 门禁**尚未重跑**
- 宿主刚启动（untitled 恢复工程），adapter 已部署最新构建，RPC 127.0.0.1:28765 正常
- 工作区**未提交修改**：`sdk/src/sv_live.c`、`sdk/src/sv_rpc_dispatcher.c`（含 diag.chain 诊断 RPC + add_notes 状态码）、`sdk/include/sv_sdk.h`（SV_ERR_UNSUPPORTED=-6）、`sdk/tests/verify_parity.py`（门禁2改纯RPC+ref遍历(-1,0,1)）、`.agent-tools/`（补丁与诊断脚本）

## 立即执行
1. `python -X utf8 sdk/tests/verify_parity.py` 跑全 6 门禁（宿主已热）
2. 通过后：清掉 add_notes 响应里的 diag 字段（diag.chain 可留）、台账 §12 + WORKLOG 补记、`git commit`（fix(sdk): 原生核心接管+主组寻址）
3. 门禁3-6 若失败：用 add_notes 同款状态码法逐环定位；预期旧失败多为 ref 寻址（已支持 -1）

## 本会话确立的硬知识
- **ABI 规则**：Lua thunk 签名 = (closure_env*, result*, CallContext*)，**不可裸调**；裸调必须挖 thunk 反编译内的原生核心（模式：尾部多一个 undo 标志参数，宿主传 1 → Ctrl+Z parity）。已挖核心：NG.removeNote=0x140C12660、NG.addNote=0x140C12840(group,&note,-1,true)、Proj.removeTrack=0x140BEF3E0、Auto.add=0x140BE40C0、TA.addTempo=0x140C07610(结构体指针)、TA.removeTempo=0x140C07380、NG.getNote=0x14070EB40、Note ctor=0x140BEACD0(312字节,pitch默认60@+100)
- **结构偏移（全部真机/diag 验证）**：project 轨道数组+0xC0/计数+0xCC(裸读)；track 引用数组+0x608、计数+0x614(**存储=count-1,读出+1**)；**track+0x3F0=内嵌 NoteGroupReference(虚表0x14159CB38)，其+0x200=target 主组**（空工程无引用数组时走此路）；ref target=+0x200；group 音符数组+0x88/计数+0x94(裸读)；note pitch+0x64/detune+0x68/onset+0x70/duration+0x78/dirty+0x118/undo态+0x130
- **毒路径（禁止）**：frida 注入 Lua eval（杀宿主，已从 verify_parity 移除）、adapter 的 session.eval 旧实现（同样会崩，未修）
- **部署序列（文件锁）**：Stop-Process → sleep 3 → Move dwmapi.dll→.old → Copy 新件 → 删 .old；host_ctl.py start → waitrpc
- IDA MCP instance 会过期，`ida_open_database` 重开 `captures/synthv-unpacked-fixed.exe` 即可（.i64 58,859 函数，全部命名已存盘）

## 行为规则（用户明确要求）
验明一条写一条（立即落台账，不攒批）；多做笔记；调用工具前看清 schema；能用原生路径就不用 Lua/frida。

## 之后的路（门禁绿了以后）
SVCopilot 79 依赖 ↔ SDK 111 导出对账收尾 → 用 native-methods-complete.json 补 SDK 缺口方法 → 逐步替换管道桥。音频 IO 回调虚表槽位未闭环（台账 §11.2）。
