# Goal: run Lua inside Synthesizer V Studio 2 Pro 2.3.0 through the in-process MCP server

Make the in-process MCP server able to run Lua inside Synthesizer V Studio 2 Pro 2.3.0, and expose that through one fixed read-only tool plus a developer-only eval tool that is off by default.

## Context

Repository: E:/Github/SV2, branch master. Start from the commit that added `mcp/` (65e4a9a) or later. The working tree also holds about 510 uncommitted deletions and 13 modified files from an earlier cleanup; leave them alone and never stage them.

User's decisions:
- Stop reimplementing the host's 275 script methods through native addresses. The product is a minimal DLL that hosts an MCP server inside the host process and hands Lua source to the host's own script engine.
- The AI-facing surface is a small set of fixed tools, each backed by Lua written and tested in this repository. Arbitrary Lua execution is a developer facility, not a default tool.
- Use Lua first. JavaScript may be added later; it is out of scope here.

The old `adapter/` and `sdk/` trees are reference material only; do not extend, link or delete them.

What exists and is verified:
- `mcp/server/src/sv_mcp.c`: dwmapi export forwarding, UI-thread dispatch (`ui_run`), and MCP over HTTP at http://127.0.0.1:28765/mcp (`initialize`, `ping`, `tools/list`, `tools/call`). Tools are entries in `g_tools`. It contains no host addresses.
- `mcp/server/build.bat` builds `mcp/server/dwmapi.dll` and the fake host `mcp/server/build/synthv-studio.exe`. `mcp/server/tests/test_mcp.py` is the offline check and passes.
- Live on 2.3.0: the DLL copied to `C:\Program Files\Synthesizer V Studio 2 Pro\dwmapi.dll` (no elevation needed) is loaded, the port answers about 1 s after launch, and `sv_host_info` returns productVersion 2.3.0.0 from the UI thread. That DLL is still installed. No host process was running when this file was written; recheck.
- Python environment: `.venv` (uv, Python 3.12, with frida, capstone, pefile, numpy). Run Python as `PYTHONUTF8=1 .venv/Scripts/python.exe -X utf8 ...`.

Facts that differ from the repository's AGENTS.md:
- 2.3.0 uses ASLR (observed image base 0x7ff73e100000). The rule "image base is fixed at 0x140000000, do not add rebasing" applies only to 2.2.1. Resolve every 2.3.0 location at runtime as image base plus RVA or by byte signature, and verify it before use.
- `captures/synthv-unpacked-fixed.exe` and its IDA database are 2.2.1 build 131585. There is no unpacked 2.3.0 image. The installed 2.3.0 executable is packed on disk; its code is only readable from a running process.

Known 2.2.1 reference for the script-environment path (use it to recognise the 2.3.0 equivalents, not as addresses):
- `sdk/backend/live/sv_cores.c` lines 153-400: `session_begin_gui`, `session_wire_gui`, `session_eval_gui`, `session_finish_gui`, `session_discard_gui`, and the observer.
- `sdk/backend/live/sv_layout.h` around lines 2135 and 3303-3403: `SV_VA_HOST_OPERATOR_NEW`, `SV_VA_LUA_ENV_CTOR`, `SV_VA_LUA_ENV_VTABLE`, `SV_ENV_SLOT_RUN_SOURCE` (9), `SV_ENV_SLOT_EVALUATE_VALUE` (10), `SV_ENV_SLOT_FINISH` (15), `SV_ENV_SLOT_RELEASE` (0), `SV_ENV_FIELD_DOCUMENT` (0x08), `SvHostLuaSourceFn`, `SvHostLuaEvaluateValueFn`.
- `.agents/skills/sv2-engine-lua-exec/SKILL.md` describes the verified 2.2.1 ABI and the assumptions that were disproved. Load it, plus `sv2-re-static-binding` and `sv2-re-fault-localization` when needed.
- Archived material outside the repository, machine-local: `E:/Github/SV2-archive-20261110` (for example `captures/pure-frida-2.3/` and `tools/rebuild_runtime_image_from_minidump.py`). It may save time; treat its claims as unverified.

IDA: the `mcp__ida` MCP server is available (call it from codemode); use it when it helps, as the user allowed.
- Its authoritative database `captures/synthv-unpacked-fixed.exe.i64` is 2.2.1. Use it to read the known script-environment functions and derive byte signatures or structural fingerprints for the 2.3.0 search.
- `C:\Program Files\Synthesizer V Studio 2 Pro\synthv-studio.exe.i64` exists next to the installed 2.3.0 executable. Its origin and quality are unknown, and it was built from the packed file; check what it actually contains before relying on it.
- For 2.3.0 code, a dump of the running process image (the DLL can read its own process, or use Frida from `.venv`) can be loaded into IDA as a separate database under `captures/`. Do not overwrite or re-analyse the 2.2.1 database, and save annotations you add.

Dead end, do not retry: the earlier 2.3.0 attempt tried to find an already active `lua_State` from outside the process with Frida and never obtained one. This goal constructs its own script environment in-process, as the 2.2.1 SDK did.

## Requirements

1. One internal function runs Lua source on the host UI thread in a script environment the DLL creates and releases, and returns the script's result as JSON text or the host's error message. It is the only code that touches host locations. The official `SV` API must be usable inside the source.
2. A Lua compile or runtime error must not crash the host or leave a half-built environment behind; the next call must work.
3. The function refuses to run, with a clear error, when the host is not a build whose locations were verified. Check the build identity and each resolved location (expected bytes or vtable identity) before the first call. Never call an unverified address.
4. Fixed tool `sv_project_overview`: no arguments, read-only. Returns the project file name and, per track, its name and the number of groups and notes. Its Lua lives in the repository and is passed to the internal function; the caller supplies no code.
5. Developer tool `sv_eval` taking `{ "source": string }`: listed and callable only when the environment variable `SV_MCP_ENABLE_EVAL=1` is set in the host process. When it is not set, the tool is absent from `tools/list` and a call to it is rejected. Its description must state that it runs unrestricted Lua with file access.
6. Keep it small: only the host locations this path needs, each with a comment stating what it is, how it is resolved, and that it was verified on 2.3.0. No per-method native bindings, no raw model field writes, no dependency on `sdk/` or `adapter/` beyond the vendored yyjson.
7. Extend `mcp/server/tests/test_mcp.py` only for behaviour the fake host can exercise: `sv_eval` is hidden and rejected by default, visible when the variable is set, and both Lua-backed tools are refused outside a verified host. Do not assert message strings.
8. Document in `mcp/server/README.md` (Chinese): what the DLL does, how to build, install and connect an MCP client, how to add a fixed tool, how to enable `sv_eval` and why it is off by default, the list of version-bound locations, and how to re-verify them after a host update.

## Host safety

- Never simulate mouse or keyboard input and never manipulate the foreground window.
- Launch the host with `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP`, keep the exact PID, and only ever terminate that PID. Never kill by image name. If a host you did not start is running, stop and report instead of touching it.
- Replace the installed DLL only while no host is running, and confirm installed and local SHA-256 match before a live run.
- Live writes go only to a byte copy of `Synthesizer V Studio 2 Pro - Sample Project.svp`, or to the blank project of a host you started. The source fixture must stay byte-identical.
- A refused connection or timeout is not proof of a crash; check the process exit code.

## Done when

All of these are observed on a live 2.3.0 host that you started, through the MCP endpoint:
- Without `SV_MCP_ENABLE_EVAL`: `tools/list` shows `sv_host_info` and `sv_project_overview` only, and `sv_project_overview` returns real data from the host's current project.
- With `SV_MCP_ENABLE_EVAL=1`: `sv_eval` with `return 7` returns 7; a source that raises an error returns `isError: true`, and a following `return 7` still succeeds.
- With `SV_MCP_ENABLE_EVAL=1`: one source makes an edit through the official API inside an undo record (for example adding a note to a new group on the blank project), and `sv_project_overview` then reflects the change.
- The host is still alive after these calls, then is terminated by exact PID, and the fixture SHA-256 is unchanged.
- `mcp/server/build.bat` and `mcp/server/tests/test_mcp.py` pass.

Commit each working milestone locally with explicit paths under `mcp/` only, following the repository commit convention. Do not push.

## If it cannot be done

Stop and report rather than widening scope if the 2.3.0 script-environment path cannot be located or verified, or if calling it crashes the host twice with the same cause. Report which locations were found and verified, which were not, the evidence, and the host exit code. Do not fall back to Frida-only control, to the named-pipe Lua bridge, or to the old 2.2.1 adapter.
