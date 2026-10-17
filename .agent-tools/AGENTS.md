# .agent-tools 索引

可复用本地工具（git-ignored）。生成物输出到别处。

| 工具 | 用途 | 输入 | 依赖 | 副作用 |
|---|---|---|---|---|
| `patch_sv_live_abi.py` | sv_live.c Lua-thunk VA 批量替换为原生核心 VA | 无（内置映射表） | Python | 改写 sdk/src/sv_live.c |
| `instrument_add_notes.py` | 给 RPC add_notes 回调注入失败点状态码（diagStatus/added） | 无 | Python | 改写 sv_rpc_dispatcher.c（一次性，已应用） |
| `add_diag_chain.py` | 添加 diag.chain RPC（链路裸值 dump） | 无 | Python | 改写 sv_rpc_dispatcher.c（一次性，已应用） |
| `probe_live_structure.py` | 经 session.eval 探测宿主结构（**毒路径，勿用**，已被 diag.chain 取代） | Lua 片段 | Python, RPC | 可能杀宿主 |
| `check_adapter_log.ps1` | 查看 adapter.log 尾部 | 无 | PowerShell | 无 |
| `query_crash.ps1` | 读 crash.log（VEH 崩溃捕获） | 无 | PowerShell | 无 |

一次性补丁脚本（instrument/add_diag_chain）保留作改动记录，勿重复运行（会重复注入）。
