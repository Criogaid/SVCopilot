# IN-PROCESS MCP ADAPTER

## OVERVIEW
Owns the Windows `dwmapi.dll` system-API forwarder and in-process transport/lifecycle adapter. Host business behavior belongs to the SDK, not this entry point.

## WHERE TO LOOK
| Task | Path | Notes |
| --- | --- | --- |
| Adapter entry point | `src/main.c` | DWM forwarding, DllMain, GUI-thread dispatch, VEH and RPC server |
| Active export definitions | `dwmapi.def` | System forwarders and SDK exports; `version.def` is not used by the build |
| Build | `build.bat` | Separately compiles the C++ SDK slice, then links the C adapter into `dwmapi.dll` |
| Deploy | `deploy.bat` | Copies the DLL to its configured installation directory; does not restart the host |
| Crash-log regression | `tests/test_crash_log.c` | Synthetic VEH invocations, isolated from the real host |
| SDK dispatch | `../sdk/backend/live/sv_rpc_legacy.c`, `../sdk/backend/live/bridge.c` | Business RPC and bridge routing |
| Lifecycle procedure | `../.agents/skills/sv2-adapter-lifecycle/SKILL.md` | DLL locking, detached spawning and native project loading |

## CONVENTIONS
- `build.bat` links `../sdk/backend/live/`, `../sdk/core/` and vendored yyjson. Never link the offline mock into the deployed adapter.
- Preserve DWM export names and forwarding signatures against the real System32 DLL. Do not use the obsolete version-DLL export list as a template.
- Host processes are disposable only when explicitly established as test hosts. Resolve the exact process before stopping it; do not kill every process by image name.
- Rebuild before deployment: `deploy.bat` builds only when the local DLL is missing, so an existing DLL can be stale. Handle the loaded-DLL lock using the lifecycle procedure, restart, and verify installed/local SHA256 equality before claiming live coverage.
- `../tools/host_ctl.py start` launches detached; `waitrpc` checks RPC availability, not completed GUI/project warm-up.
- Load disposable projects through RPC `ui.open_project`. The native implementation replaces the project without saving or prompting and resets bridge handles; it must not target unsaved user state.
- The loopback listener and message trampoline are transport boundaries. Keep host offsets and business mutations in the live SDK; named host constants belong in `../sdk/backend/live/sv_layout.h`.
- VEH output distinguishes the handler's own stack from unvalidated stack candidates. It is not a recovered exception unwind. Preserve per-code latching, failed-write recovery and `EXCEPTION_CONTINUE_SEARCH` behavior.

## VERIFICATION
Run the root SDK build first. From the repository root in Git Bash:

```bash
MSYS2_ARG_CONV_EXCL='*' cmd.exe /c "cd adapter && build.bat"
# Only after resolving the installed DLL lock and protecting host state:
MSYS2_ARG_CONV_EXCL='*' cmd.exe /c "cd adapter && deploy.bat"
```

`../sdk/tests/run_native_regressions.py` extracts the actual VEH handler into a disposable test executable and exercises it without loading the adapter into Synthesizer V. Use the dedicated SDK live runners after deployment; compilation alone does not verify dispatch or undo.

## ANTI-PATTERNS
- Do not use `sv_send_drop_file`, `ui.drop_file` or desktop-input scripts as a fallback for project loading; their presence in old code is not workflow approval.
- Do not invoke `diag.fault` on the working host: it deliberately causes an access violation.
- Do not broaden an exception filter to swallow unrelated host exceptions or equate an RPC disconnect with a proven crash.
