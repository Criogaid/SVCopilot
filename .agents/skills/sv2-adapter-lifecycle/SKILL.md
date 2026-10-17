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
# Compile SDK static libraries and run offline unit verification
cd E:/Github/SV2/sdk && ./build_sdk.bat && cd ..

# Compile in-process dwmapi.dll
cd E:/Github/SV2/adapter && ./build.bat && cd ..
```

Output files:
- `adapter/dwmapi.dll`: In-process DLL containing event forwarder, RPC dispatcher, and C ABI exports.
- `sdk/lib/libsv_live.a`: Static library linking directly to 0x140000000 host routines.
- `sdk/lib/libsv_mock.a`: Standalone offline mock library for local development.

## 2. Windows NTFS Locked DLL Hot-Replacement

When `synthv-studio.exe` is running, `C:\Program Files\Synthesizer V Studio 2 Pro\dwmapi.dll` is locked and direct overwriting fails with `Access is denied`.

**NTFS Atomic Renaming Pattern**:
Windows prohibits overwriting an open file, but **allows renaming/moving it within the same filesystem volume**:
```powershell
powershell -NoProfile -Command "
Move-Item -Path 'C:\Program Files\Synthesizer V Studio 2 Pro\dwmapi.dll' -Destination 'C:\Program Files\Synthesizer V Studio 2 Pro\dwmapi.dll.old' -Force
Copy-Item -Path 'E:\Github\SV2\adapter\dwmapi.dll' -Destination 'C:\Program Files\Synthesizer V Studio 2 Pro\dwmapi.dll' -Force
Stop-Process -Name synthv-studio -Force -ErrorAction SilentlyContinue
Start-Sleep -Seconds 2
Remove-Item -Path 'C:\Program Files\Synthesizer V Studio 2 Pro\dwmapi.dll.old' -Force -ErrorAction SilentlyContinue
"
```

## 3. Host Process Lifecycle & Detached Spawning

When launching `synthv-studio.exe` from a script, Windows will terminate child processes when the parent shell closes unless detached process flags are set:

```python
import subprocess, os

exe = r"C:\Program Files\Synthesizer V Studio 2 Pro\synthv-studio.exe"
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
```bash
# Start host in detached mode
python -X utf8 tools/host_ctl.py start

# Block until adapter RPC port 28765 answers session.status
python -X utf8 tools/host_ctl.py waitrpc 60
```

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
void sv_run_on_main_thread(void (*cb)(void*), void* param);
```

- Dispatches via `SendMessageTimeoutW(hWnd, WM_SV_MAIN_THREAD_DISPATCH, &ctx, 0, SMTO_NORMAL, 5000, &res)`.
- If the window is uninitialized or destroyed, falls back to inline execution with timeout guard.
- Verify status online via JSON-RPC `{"method": "session.diag"}` -> `mainThreadDispatch: true`.
