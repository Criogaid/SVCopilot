# SV1

In-process Streamable HTTP MCP server (`http://127.0.0.1:28761/mcp`), offline verification tools, and Japanese vocal production skills for **Synthesizer V Studio Pro / Flat 1.11.0b1** on Windows x64.

Host automation runs without mouse or keyboard simulation: the startup Auto Recovery prompt, JUCE `AlertWindow` async dialogs, all 10 Lua `SV:show*` dialog methods, and the crashing `NoteGroup:getParameter("rapIntonation")` call (1.11.0b1 use-after-free) are blocked.

## Requirements

- Windows x64
- Synthesizer V Studio Pro / Flat `1.11.0b1` (`synthv-flat.exe` launcher + `synthv-studio.mz` engine)
- x64 MinGW-w64 `gcc` (to build `server/dwmapi.dll`, `menu_fix/menu_fix.dll`, and offline test binaries)
- Python 3.12+ (standard library only for `tools/` and offline tests)
- Optional: `gsudo` when copying DLLs into a protected `Program Files` directory via `tools.host_session.install_dll`

## Build and Install

```powershell
cmd /c "cd server && build.bat"
```

This builds:
- `server/dwmapi.dll` (DWM forwarding proxy hosting the MCP server on `127.0.0.1:28761/mcp`)
- `server/build/synthv-flat.exe` (offline fake host)
- `server/build/test_synth_wait.exe` (synthesis idle-window unit tests)

Close any running Synthesizer V instance, copy `server/dwmapi.dll` into the same directory as `synthv-flat.exe`, and launch Synthesizer V. Configure your MCP client with `.mcp.json` or directly at:

```text
http://127.0.0.1:28761/mcp
```

Set `SVMCP_HOST_EXE` to override the default host executable path (`C:\Program Files\Synthesizer V Studio Flat\synthv-flat.exe`) for `tools/host_session.py`, `tools/probe.py`, and the live verification scripts.

专用宿主如果由启动器另开引擎进程，`tools/host_session.py` 会先核对进程名和引擎路径，确认 `synthv-studio.mz` 与本次启动器位于同一目录后才登记退出时使用的 PID。

## MCP Tools

| Tool | Description |
|---|---|
| `sv_host_info` | Read-only host PID, UI thread ID, executable path, product version, image base, window state (`enabled`, `minimized`, `otherWindows`), project `{fileName, modified}`, and loaded `plugins` (`[{name, ok, error?}]`). |
| `sv_project_overview` | Read-only open project path and per-track summary (`name`, `groups`, `notes`, `displayOrder`, `instrumental`, resolved `audioPath`, `audioExists`). |
| `sv_check_project` | Read-only project lint reporting warnings and infos (missing audio, overlapping groups, range left at beat 0, ignored group vocal modes, missing singers, off-step modes, multi-phrase groups, default names, `pitchDelta`). |
| `sv_eval` | Execute Lua in the host UI thread with optional `args` exposed as `SVMCP.args` and `SVMCP` helpers (`track`, `group`, `refs`, `indexOf`, `beats`, `toBeats`, `toSeconds`, `fromSeconds`, `readJson`, `writeJson`, `encodeJson`, `decodeJson`, `getVocalModeInherited`, `setVocalModeInherited`). Disables host dialog APIs and `NoteGroup:getParameter("rapIntonation")`. |
| `sv_list_singers` | Read-only list of installed voicebanks, supported `vocalModes` names, catalog readiness (`ready`, `scanning`, `busy`, `empty`, `unreadable`), `notReady` count, and each track's bound database. |
| `sv_set_singer` | Undoable singer binding on a 1-based `trackIndex` (and optional `groupIndex`, default `1`). Rejects `languageOverride` values that differ from a voicebank's native language on `1.11.0b1`. |
| `sv_vocal_mode_inheritance` | Read or set a group reference's `vocalModeInherited` flag (undoable). |
| `sv_extract_pitch` | Queue Edit > Extract Pitch from Audio (command `0x3A0C`) on the host's note editor. |
| `sv_reset_pitch` | Run Edit > Reset Pitch under Instant Mode (command `0x3A06`) on the note editor's current group. |
| `sv_phoneme_timing` | Read-only single or batch (1–256 groups) phoneme timing in project seconds. Prefers explicit `note:getPhonemes()`, falls back to host G2P results, and weights slots by `attributes.dur` (default `1.0`). |
| `sv_save_project` | Save or Save As through the host's save path (`overwrite` required when replacing another file); relocates relative audio references across directories. |
| `sv_add_audio_track` | Import an audio file as a new audio track at the end of the project (one undo step). |
| `sv_open_project` | Open a `.svp` file after waiting for synthesis to settle (requires `discardChanges=true` when the open project is modified). |
| `sv_render` | Full-song export (`start`, `status`, `wait`, `waitSynthesis`, `abort`) with optional per-export `channels`, `sampleRate`, `bitDepth`, `mixdown`, and `tracks` overrides. |

## Plugins (`plugins/*.dll`) and menu behavior (`menu_fix/menu_fix.dll`)

`server/dwmapi.dll` loads any `*.dll` placed under `<host_dir>\plugins\` once on the host UI thread after the `1.11.0b1` image is unpacked and verified. Plugins may optionally export `sv_plugin_init(const SvPluginContext* ctx)` (`server/src/sv_plugin.h`, ABI version `1`) returning `NULL` on success or a static UTF-8 error string to unload the DLL. Load status is reported in `sv_host_info.plugins`.

通过远程桌面（RDP）启动时，即使宿主没有调用窗口相关的 DWM 接口，加载器也会在启动后的 30 秒内查找可见的带标题窗口，并在界面线程上初始化插件。无需先连接 MCP 或查询 `sv_host_info`。多个入口共用一次加载检查。

[音符提取插件](audio2score/README.md)在 SV1 原来的“从音频提取音符”窗口使用离线模型。把同一次构建生成的 `audio2score/audio2score.dll` 和 `audio2score/audio2score_v2.dnni` 一起放入 Flat 的 `plugins` 目录，保留原版模型。多段音频分别写入人声轨，保留时间偏移。只有构建需要读取本机 SV2 的模型，使用插件时无需安装或启动 SV2。

The menu plugin targets the verified Flat `1.11.0b1` engine (`synthv-studio.mz`) and its embedded JUCE 7.0.4. Opening a menu with a press and releasing over a menu item should leave the menu open. A second click selects the item. The guard also protects against transient focus changes while the editor stays in the foreground. The plugin uses RTTI-preserving shadow vtables on live objects and leaves the host image untouched.

While a top-level menu is open, moving or dragging across the menu bar keeps that menu open. Click another heading to switch directly. Clicking the active heading closes it. The original JUCE hit test and menu opening code still handle the click, and navigation within a popup or submenu is unchanged.

When the main editor is the only top-level JUCE component, the verified Flat theme uses JUCE's built-in parent-component layout for editor menus. This avoids creating separate Windows peers for the popup and its shadows. Menus stay within the editor, with JUCE's own scrolling and submenu positioning. Explicit parents and menus targeting other windows keep their original layout.

```powershell
cmd /c "cd menu_fix && build.bat"
```

Copy `menu_fix/menu_fix.dll` to `<host_dir>\plugins\menu_fix.dll` (while Synthesizer V is closed) and launch Synthesizer V.

To diagnose a real click, close Flat and run `python -X utf8 menu_fix/tests/live_verify.py --manual`. Use only the dedicated test window. Try opening the track-header voicebank selector and choosing a different voice. Open File, hover over Edit, then click Edit. Press Enter in the terminal when done. The script installs the local build, enables an in-memory trace for that instance, prints up to 4096 records, and closes the test host. The standard startup check does not exercise menus.

The trace groups callbacks by menu number. `result` is the JUCE modal result (zero on dismissal, nonzero for a selection). `callers` lists host return addresses relative to the image base. For mouse and timer callbacks, `.in` records state before the guard and `.out` records state after JUCE returns, before the guard's final adjustments. The low bits of `detail` mean clear pressed state (1), refresh focus on entry or set pressed state on return (2), and adjust creation time on return (4). The plugin records no text or cursor coordinates and writes no trace file.

## Verification

Offline tests (no Synthesizer V host required):

```powershell
server\build\test_synth_wait.exe
menu_fix\build\test_menu_guard.exe
python -X utf8 -m unittest discover -s menu_fix/tests -p "test_*.py"
python -X utf8 server/tests/test_mcp.py
python -X utf8 -m unittest discover -s tools/tests -p "test_*.py"
```

Live host checks (run sequentially with no external Synthesizer V instance running):

```powershell
python -X utf8 menu_fix/tests/live_verify.py
python -X utf8 server/tests/live_check.py
python -X utf8 -m tools.probe tools/tests/probe_smoke.lua
python -X utf8 tools/tests/live_skills.py
```

Other CLI utilities:
- `python -X utf8 -m tools.host_window <out.png>`: read-only offscreen `PrintWindow` screenshot and extra-window check for the running MCP host.
- `python -X utf8 -m tools.phrase_capture <groups.json> <phones.json>`: capture phoneme timing from the active dedicated host.
- `python -X utf8 -m tools.phrase_review <job.json> [--plot <track> <out.svg|png>]`: compare A/A2/B 48 kHz 24-bit stereo renders against timing and intent.

Set `SVMCP_CRASH_DIR` to an existing directory to record unhandled exception summaries (`.txt`) and minidumps (`.dmp`). `tools/host_session.py` defaults to `output/crash/`.

## Layout

| Path | Contents |
|---|---|
| `server/` | In-process MCP server (C and embedded Lua), build script, fake host, and offline/live checks. |
| `menu_fix/` | `menu_fix.dll` plugin fixing JUCE 7.0.4 `PopupMenu` auto-click bug (loaded by `dwmapi.dll` from `plugins/`), build script, and offline/live tests. |
| `audio2score/` | SV1 音符提取插件、原版与新版模型的对照工具及实机测试。 |
| `tools/` | Dedicated host lifecycle (`host_session.py`), isolated Lua runner (`probe.py`), window capture (`host_window.py`), phrase audio/timing/review utilities, and unit/live tests. |
| `.agents/skills/` | `sv-*` skills and scripts for Japanese vocal production, cover preparation, lyrics, phoneme timing, expression, pitch editing, project build/edit, render review, and critique. |

## License

Released under the [MIT License](LICENSE). Bundled `yyjson` in `server/third_party/yyjson/` is licensed under the MIT License (`server/third_party/yyjson/LICENSE`).
