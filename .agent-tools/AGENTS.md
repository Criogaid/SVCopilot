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
| `native_exception/capture_exception.c` | External WinAPI debugger experiment; **do not attach to Synthesizer V** (PID 68184 exited during attach). | Exact PID, output prefix, timeout seconds | MinGW GCC, DbgHelp; build with `gcc -std=c11 -O2 -Wall -Wextra -Werror .agent-tools/native_exception/capture_exception.c -o .agent-tools/native_exception/capture_exception.exe -ldbghelp` | Attaches a debugger, pauses the target, writes full dumps; can perturb/terminate the target |
| `native_exception/test_capture_exception.py` | Isolated debugger regression: `python -X utf8 -m unittest discover -s .agent-tools/native_exception -p test_capture_exception.py` | None | Python, GCC, sibling `exception_target.c` | Builds/runs disposable test processes, deletes temporary dumps |
| `wer_scope.ps1` | Temporary app-local WER setup/cleanup: `gsudo --direct pwsh.exe -NoProfile -File .agent-tools/wer_scope.ps1 -Action Enable/Disable -Application synthv-studio.exe` | Action and application (`exception_target.exe` also allowed) | Elevated PowerShell 7; gsudo available locally | Creates/removes only its application key under HKLM LocalDumps, refuses existing/foreign settings; writes no global WER configuration |
| `save_host_veh.py` | `python -X utf8 .agent-tools/save_host_veh.py PID`; preserve exact existing VEH records | Exact positive PID | Python | Reads runtime crash.log, exclusively creates captures/veh-PID.log; no process attachment or mutation |
| `probe_wer.py` | WER self-check: `python -X utf8 .agent-tools/probe_wer.py` | First enable WER for `exception_target.exe`; compile sibling native target to `.agent-tools/native_exception/exception_target.exe` | Python, Windows WER | Raises synthetic exceptions only in its child, saves dump and JSON under `captures/wer-string-ownership`; disable WER afterwards |
| `build_capture_baseline.py` | `python -X utf8 .agent-tools/build_capture_baseline.py`; reconstruct eac4074 with only the current VEH observer for the bounded Task32 comparison | Git commit eac4074, current SvCrashVeh | Python, Git, MinGW GCC | Builds known-broken ABI to captures/baseline-native-unwind; refuses existing output, never deploys; not for normal host use |
| `compare_layout_assembly.py` | `python -X utf8 .agent-tools/compare_layout_assembly.py --baseline HEAD --out captures/layout-equivalence`; compare complete optimized assembly of live SDK/adapter translation units | Git commit and new output directory | Python, Git, MinGW GCC/G++ | Extracts a temporary source baseline; writes assembly/diffs/result JSON under the requested output; never deploys or attaches |

一次性补丁脚本（instrument/add_diag_chain）保留作改动记录，勿重复运行（会重复注入）。
