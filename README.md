# SV1

面向 Windows x64 的 **Synthesizer V Studio Pro / Flat 1.11.0b1**。宿主内的 `dwmapi.dll` 提供 14 个 MCP 工具。项目自带的 stdio 代理再提供两个实例管理工具，可以在打开软件前先连接客户端。

宿主自动化不模拟键鼠。加载器拦截启动恢复询问和 JUCE 异步弹窗。Lua 禁用 10 个 `SV:show*` 对话框方法和会导致本版宿主崩溃的 `NoteGroup:getParameter("rapIntonation")`。

## 构建与安装

需要 x64 MinGW-w64 GCC、Python 3.12 或更高版本，以及 `synthv-flat.exe` 和 `synthv-studio.mz` 所在的 Flat 安装目录。Python 工具和离线测试只依赖标准库。

```powershell
cmd /c "cd server && build.bat"
python -B -X utf8 server/tests/test_mcp.py
python -B -X utf8 -c "from tools.host_session import install_dll; print(install_dll('server/dwmapi.dll'))"
```

生成 `server/dwmapi.dll`、离线假宿主 `server/build/synthv-flat.exe` 和合成等待测试 `server/build/test_synth_wait.exe`。安装默认目标为 `C:\Program Files\Synthesizer V Studio Flat\dwmapi.dll`，可通过环境变量 `SVMCP_HOST_EXE` 指定另一份 `synthv-flat.exe` 的绝对路径。受保护的安装目录需要写权限，工具支持用 `gsudo` 完成复制。

安装器先在目标目录准备并校验新文件，再把旧 DLL 改名留作回滚，切换失败时恢复旧文件。已打开的宿主继续运行原来加载的版本，**新启动的实例才会使用新 DLL**。旧版宿主没有实例登记，需要正常关闭并重新打开一次。手动安装时先退出 Flat，再把 `server/dwmapi.dll` 复制到主程序目录。

## 连接 MCP

- 支持项目 `.mcp.json` 的客户端可使用仓库配置。其他客户端以 stdio 运行 `python -B -X utf8 <仓库绝对路径>/tools/sv_mcp_proxy.py`。Pi 使用项目自己的 `.pi/mcp.json`，修改后在现有会话执行 `/reload`。
- 代理在宿主未启动时仍能响应握手和工具清单请求。离线清单来自本地缓存或仓库的 `tools/sv_mcp_snapshot.json`。实际编辑、读取和导出需要运行中的宿主。工具变更后，可用 `python -B -X utf8 tools/sv_mcp_proxy.py --write-snapshot --url http://127.0.0.1:28761/mcp` 从对应版本的服务更新快照，离线测试会核对内容。
- 保留 Streamable HTTP 直连地址 `http://127.0.0.1:28761/mcp`。首个实例优先占用该端口，端口被占用时由 Windows 分配另一个空闲端口。环境变量 `SVMCP_PORT` 可为单个新宿主指定端口，设为 `0` 让系统分配。代理使用 `--url` 或 `SVMCP_URL` 固定地址时不做实例选择，只提供宿主工具。
- `initialize.instructions` 给出坐标、撤销、等待合成和保存约定。工具清单附带只读、破坏性和幂等性标记。超时只代表客户端停止等待，遇到编辑、另存或导出超时先核实工程或导出状态，勿直接重发。

### 多实例

`sv_instances` 列出引擎进程号、端口、启动者、工程、窗口及当前选择。首次调用时只有一个宿主会自动选定它，多个宿主时先调用 `sv_select_instance` 并传入 `{"pid":12345}`。后续调用保持在同一实例。**目标退出后必须重新选择**，即使只剩一个宿主也不会把请求自动转给它。代理保持连接，无须重启客户端。

实例在 `%LOCALAPPDATA%\sv1-mcp\instances\` 登记。代理把选定的 PID 随请求发给宿主，端口被其他进程接手时，接收请求的新版 DLL 会在执行前核对 PID，不符返回 HTTP 409。直接连接 HTTP 的调用方也可发送 `X-SV1-Pid` 请求头。省略该头的客户端仍按指定地址访问。

`owner=user` 表示用户打开的窗口。试验使用 `tools.host_session.start_host()` 单独启动 `owner=agent` 的实例，启动器和引擎通过本次启动的标识关联。脚本可用 `use_instance(pid)` 指定引擎，省略 PID 时要求恰有一个已登记实例。退出试验使用 `stop_host(process)`，只操作已经核对归属的进程。

## 工具参考

| 工具 | SV1 行为 |
|---|---|
| `sv_host_info` | 进程、可执行文件、版本、端口、启动者、窗口、工程文件与修改标记、`plugins` 加载结果。 |
| `sv_project_overview` | 按工程索引返回音轨、显示顺序、组数、音符数，以及音频轨的实际路径与文件状态。 |
| `sv_check_project` | 只读检查音频、歌手、组范围、声线模式、分句和参数曲线，返回警告和提示。 |
| `sv_eval` | 在界面线程运行 Lua。用 `source` 传源码或用 `file` 传绝对路径，二选一，另可传对象 `args`。 |
| `sv_list_singers` | 列出已安装歌手、可用声线模式和轨道绑定。刚启动时等待 `catalog=ready`，`notReady` 大于零时列表可能还不全。 |
| `sv_set_singer` | 可撤销地设置轨道或组的歌手。额外组可用空字符串恢复继承。本版本只接受声库原生语言或空的 `languageOverride`。 |
| `sv_vocal_mode_inheritance` | 列出或设置组是否继承轨道声线。组自己的声线模式只在 `inherited=false` 时生效。 |
| `sv_extract_pitch` | 排队执行当前音符编辑器的“从音频提取音高”，返回 `started` 时可能仍在处理。 |
| `sv_reset_pitch` | 在 Instant Mode 下重置当前组音高，可撤销。 |
| `sv_phoneme_timing` | 读取单组或 1–256 组。按显式音素或宿主 G2P 结果及 `attributes.dur` 权重估算时间，未设权重按 1.0。检查 `computed`、`pending`。 |
| `sv_save_project` | 保存或按绝对 `.svp` 路径另存。跨目录重算音频引用，覆盖其他文件需 `overwrite=true`。 |
| `sv_add_audio_track` | 从绝对路径导入音频到末尾新轨道，可一次撤销。 |
| `sv_open_project` | 等待合成完成后打开 `.svp`。有未保存更改时拒绝，除非明确指定 `discardChanges=true`。 |
| `sv_render` | 按工程设置导出整首，支持混音、按轨导出、临时格式、等待、查询状态和中止。 |

### 复用 Lua 脚本

```json
{"file":"E:/work/check.lua","args":{"track":"Lead"}}
```

文件使用 UTF-8，可带 BOM，最大 16 MiB。脚本通过 `SVMCP.args.track` 读参数。调用不存在的方法时，会从当前 SV1 对象可用的方法里提示相近名称。脚本可写工程和本地文件，只运行可信脚本。调用结束后脚本环境销毁，不能使用异步回调或 `SV:setTimeout`。

轨道和组索引从 1 开始。用 `SVMCP.track` 和 `SVMCP.group` 按名称定位，`refs` 和 `indexOf` 对照引用。编辑前调用一次 `SV:getProject():newUndoRecord()`。脚本还可用 `readJson/writeJson`、`encodeJson/decodeJson`、`beats/toBeats/toSeconds/fromSeconds` 和 `getVocalModeInherited/setVocalModeInherited`。本版的声线模式用组内 `vocalMode_<Mode>` 参数层设置。

### 导出和等待

```json
{"action":"start","destination":"E:/renders","filename":"take1","mixdown":true,"tracks":["Lead"],"wait":true}
```

`start` 最多等 60 秒让合成任务清零。默认启动后返回 `files` 和 `overwriting`。使用 `wait=true` 再等最多 300 秒，返回时附带 `status`。核对 `status.state` 为 `idle`、`lastExport.aborted` 为假，且目标文件均已写出。仍在导出时可继续 `wait`。等待中其他请求可读状态或用 `abort` 中止，不能同时开始另一轮导出。单独的 `waitSynthesis` 只等待合成连续 500 毫秒空闲，默认超时 180 秒，可设 1–300 秒。

`destination` 和 `filename` 会保留在工程中。混音、轨道、声道、采样率、位深的覆盖仅用于本次导出。临时格式生效期间先等到空闲再保存。本版只接受整首导出。

### 曲线检查

`sv_check_project` 会提示四类值得复核的情况。它们只用于判断是否需要听回放，不会改动工程。

- `loudness_lowered` 检查没有其他轨音符同时发声的乐句，组响度偏移为负或音符中点的平均响度不高于 −1.5 dB 时提示。
- `notewise_points` 在至少 8 个音符的组中，某条曲线的点数不少于音符数且覆盖至少 80% 的音符时提示。
- `repeated_shape` 使用相同的组长和点数门槛，若同一形状至少重复 5 次，且占有点音符的 60% 以上，则提示复核。
- `params_in_lockstep` 检查两条曲线是否在相近时间内多次同向或反向起伏。每个点只参与一次配对。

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

## 验证

先构建服务和 `menu_fix`，再运行离线测试。

```powershell
server\build\test_synth_wait.exe
menu_fix\build\test_menu_guard.exe
python -X utf8 -m unittest discover -s menu_fix/tests -p "test_*.py"
python -X utf8 server/tests/test_mcp.py
python -X utf8 -m unittest discover -s tools/tests -p "test_*.py"
python -B -X utf8 -m unittest discover -s audio2score/tests -p "test_*.py"
```

以下实机检查请逐个运行。完整验收脚本会检查没有其他 Flat 实例，部分脚本会更新安装目录下的 DLL。

```powershell
python -X utf8 menu_fix/tests/live_verify.py
python -X utf8 server/tests/live_check.py
python -X utf8 -m tools.probe tools/tests/probe_smoke.lua
python -X utf8 tools/tests/live_skills.py
```

其他命令行工具

- `python -X utf8 -m tools.host_window <out.png> [--pid PID]` 只截取指定宿主窗口，核对是否有其他窗口。
- `python -X utf8 -m tools.phrase_capture <groups.json> <phones.json> [--pid PID]` 按已采集的分组清单读取音素时间。多个实例时用引擎 PID 指定目标。
- `python -X utf8 -m tools.phrase_review <job.json> [--plot <track> <out.svg|png>]` 对照两次基线和改动后的 48 kHz、24 位立体声导出。

Set `SVMCP_CRASH_DIR` to an existing directory to record unhandled exception summaries (`.txt`) and minidumps (`.dmp`). `tools/host_session.py` defaults to `output/crash/`.

## Layout

| Path | Contents |
|---|---|
| `server/` | In-process MCP server (C and embedded Lua), build script, fake host, and offline/live checks. |
| `menu_fix/` | `menu_fix.dll` plugin fixing JUCE 7.0.4 `PopupMenu` auto-click bug (loaded by `dwmapi.dll` from `plugins/`), build script, and offline/live tests. |
| `audio2score/` | SV1 音符提取插件、原版与新版模型的对照工具及实机测试。 |
| `tools/` | stdio 代理、实例发现、工具快照、专用宿主生命周期、脚本试验、窗口截图、乐句检查与测试。 |
| `.agents/skills/` | `sv-*` skills and scripts for Japanese vocal production, cover preparation, lyrics, phoneme timing, expression, pitch editing, project build/edit, render review, and critique. |

## License

Released under the [MIT License](LICENSE). Bundled `yyjson` in `server/third_party/yyjson/` is licensed under the MIT License (`server/third_party/yyjson/LICENSE`).
