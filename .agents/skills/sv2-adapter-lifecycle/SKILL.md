---
name: sv2-adapter-lifecycle
description: Build, deploy, restart, and manage the in-process dwmapi.dll adapter and Synthesizer V host process with zero human intervention. Use when recompiling the adapter, replacing locked DLLs, or managing host lifecycle.
---

# In-Process Adapter Lifecycle & Zero-Human Host Automation

Use this workflow to build `dwmapi.dll`, deploy it into the Synthesizer V program files directory, manage host process execution, and ensure reliable IPC across restarts without human watching.

## 1. Building the Adapter & SDK

The live SDK is a mixed C/C++20 build using the existing MinGW GCC/G++ toolchain.
Use the build scripts: `.c` sources stay with GCC, while `sv_scalar_setters.cpp` is
compiled separately with G++ and linked behind the unchanged C ABI. The current
C++ slice adds no C++ runtime DLL imports. It does not catch host MSVC exceptions.

Always verify SDK mock tests before deploying:
```bash
# From the repository root in Git Bash; retain logs and actual exit codes.
MSYS2_ARG_CONV_EXCL='*' cmd.exe /c "cd sdk && build_sdk.bat"
MSYS2_ARG_CONV_EXCL='*' cmd.exe /c "cd adapter && build.bat"
```

Output files:
- `adapter/dwmapi.dll`: In-process DLL containing event forwarder, RPC dispatcher, and C ABI exports.
- `sdk/lib/libsv_live.a`: Static library linking directly to 0x140000000 host routines.
- `sdk/lib/libsv_mock.a`: Standalone offline mock library for local development.

## 2. Replace only an owned test host

Read `docs/SESSION_STATE.md`, then revalidate the current PID, executable path,
creation FILETIME, installed DLL hash and byte-exact disposable fixture. The
ledger alone does not prove that a process is still the same owner. Never stop
hosts by image name or manage an unowned user session.

Use [deploy_abi_read_fixes.py](../../../tools/deploy_abi_read_fixes.py) with the
exact `--pid`, prior `--owned-report`, successful `--sdk-log`/`--adapter-log`,
and a NEW `--out` below captures. It checks ownership and clean fixture state,
waits for the exact terminated host before replacing the locked DLL, launches
detached, opens a byte-exact sample copy internally, and checks content and
installed/local hashes. Keep real command exit codes as well as success logs.

A timeout or RPC disconnect is not process exit. Keep the existing pending
operation under observation; do not retry termination, reopen or redeploy over
it. The tool's resume/exited-owner modes require its explicit terminal and
ownership gates. Consult the tool before using those modes.

A completed `ui.open_project` response with SDK NOT_READY can precede a usable
document. Preserve that failure, inspect the specific GUI/document prerequisite,
then use `--resume-open-report <failed report>` on the same owned PID with the
same successful build logs and a new output directory. This mode first requires
a successful typed project read and rechecks process, DLL and fixture identity;
it performs one native open and readback without terminating, copying or spawning.
It rejects transport timeouts and other failures. Never resume an ambiguous call
or edit the old report to label it successful. Build131585 evidence:
`expanded-capabilities/bridge-deployment` and `bridge-open-resumed`.

For a startup timing investigation, `--startup-observation-seconds 30`
observes the newly spawned process for up to60 seconds before
the first SDK/RPC call. It records the interval, monitors that exact child and
never simulates input. `voice-properties-acceptance/deployment-v1` exercised
30 seconds successfully; this did not resolve the empty voice manager or
establish a logged-in account. The option is not a voice-readiness guarantee.

## 3. Host Process Lifecycle & Detached Spawning

Launch dedicated test hosts with both required creation flags. Resolve `exe`
from verified installation configuration or the owned process record:

```python
import subprocess, os

DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200
subprocess.Popen([exe], cwd=os.path.dirname(exe),
                 creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP,
                 close_fds=True)
```

Use `tools/host_ctl.py` for automated orchestration:
```bash
# Start host in detached mode
python -X utf8 tools/host_ctl.py start

# Block until adapter RPC port 28765 answers session.status
python -X utf8 tools/host_ctl.py waitrpc 60
```

`host_ctl.py start` launches detached but does not retain the child PID or an
ownership report. Do not infer test ownership from its launch message or RPC
response. For integration replacement, prefer the exact-owner deployment tool.
An RPC listener or `session.status` response alone does not prove GUI readiness.
Live `sv_init` checks the fixed image and complete unpacked-code fingerprint;
adapter startup retries for up to 15 seconds and does not start business RPC
after failure. `sv_is_ready` additionally completes a synchronous GUI callback.
These checks do not prove that a project, voice or acoustic result is ready.

## 3b. Zero-human project loading (internal method only)

Never take over the mouse or keyboard: `SendInput`, simulated clicks,
keystrokes, foreground-window manipulation and UI automation fallback are all
prohibited. `tools/ui_open_project.py` and out-of-process WM_DROPFILES do not
work anyway and must not be revived.

Load projects through the verified native path instead:

```
POST {"method":"ui.open_project","params":{"path":"E:/.../project.svp"}}
```

`sv_open_project` (sv_sdk.h) calls the host's own open routine
0x140A84EB0(document, owned UTF-8 String) on the GUI thread and returns the new
trackCount and fileName. It replaces the current project WITHOUT saving and
WITHOUT the unsaved-changes prompt, so it must only target disposable host
state (fresh test hosts). Non-`.svp`, missing or undecodable paths are rejected
before the host is touched. Bridge handles are reset because the replaced
project's objects die. The offline mock returns `SV_ERR_UNSUPPORTED`.

## 4. Main GUI Thread Dispatch (dwmapi.dll)

Host engine operations (undo, project mutations, view repaint) **must execute on the host UI thread**. `adapter/src/main.c` subclasses the host's main window (`JUCE_...` window class) and routes calls:

```c
bool sv_run_on_main_thread(void (*cb)(void*), void* param);
```

- Dispatch uses a registered token, window subclass or GUI-thread call hook,
  and a completion event. Missing dispatch returns false; it never falls back
  to executing a host callback on the worker thread.
- The 30-second deadline cancels only a callback that has not started. Once a
  callback starts, the caller waits for completion to preserve borrowed data.
  The return value reports callback completion; inspect its business result.
- Finish sessions after the last read that may lazily initialize one. Use
  [revalidate_live_readonly.py](../../../tools/revalidate_live_readonly.py) with
  exact ownership and a closed native reference to confirm inactive state,
  fixture/DLL hashes, no leftover probe and bounded process survival.

Evidence: build131585 `captures/revalidation-20261019/initialization` and the
current lifecycle/dispatch owners in `adapter/src/main.c`, `sv_cores.c` and
`sv_sdk.h`. Offline startup-failure tests and real foreign/host C calls cover
the stated admission/completion behavior; arbitrary host-busy/paint/audio or
other host builds remain outside that evidence.
