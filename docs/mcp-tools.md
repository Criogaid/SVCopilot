# MCP 工具参考

工具在 `tools/list` 里的描述只保留选择和调用所需的要点。本文件保存每个工具的完整行为说明：各节正文是 2026-12-21 精简描述前的原文，“新增”小节补充此后加入的参数。

## 接入方式

服务端在 Synthesizer V 进程里，地址 `http://127.0.0.1:28765/mcp`。客户端优先接 stdio 代理 `tools/sv_mcp_proxy.py`（仅标准库）：

- 宿主没开或重启时，代理仍是在线的 MCP 服务器。`initialize` 与 `tools/list` 先问宿主，宿主不在时用本机缓存（`%LOCALAPPDATA%\sv2-mcp\tools.json`，每次连上宿主时刷新），再不行用仓库里的 `tools/sv_mcp_snapshot.json`。工具调用在宿主不在时返回 `isError`，说明要先打开 Synthesizer V；宿主起来后不必重连。
- 直连 HTTP 时，Claude Code 在启动时连不上就把服务器标为失败；HTTP 调用在既无回复也无进度时 5 分钟即超时，而 `sv_extract_notes` 最长等 600 秒。stdio 的空闲超时是 30 分钟。
- 每个工具调用等宿主回复的上限：`sv_eval` 1800 秒，`sv_render` 360 秒，`sv_open_project` 300 秒，`sv_add_audio_track` 180 秒，`sv_extract_notes` 为 `timeoutSeconds`（默认 600）+ 60 秒，其余 180 秒。超时只说明代理不再等，宿主可能仍在执行；先用 `sv_host_info` 或 `sv_render` 的 `status` 核对再重试。
- 工具或描述有变化时，用 `python -X utf8 tools/sv_mcp_proxy.py --write-snapshot [--url URL]` 从运行中的服务端重新生成快照；离线测试核对快照与服务端一致。

### 多个宿主

本机可同时运行多个 SV2（类似 ADB 管理多台设备）。每个宿主监听 28765 起第一个空闲端口，并在 `%LOCALAPPDATA%\sv2-mcp\instances\<pid>.json` 登记 pid、端口和启动者 `owner`：`user` 是用户自己打开的，`agent` 是 `tools/host_session.py` 启动的。代理据此选择目标，并加两个本地工具：

- `sv_instances`：列出各宿主的 pid、端口、`owner`、版本、工程（文件名与未保存标记）、窗口状态，以及本会话的调用发往哪个（`selected`）。
- `sv_select_instance {pid}`：把本会话之后的调用发往该宿主，直到它退出。

选择规则：只有一个宿主时自动选中它，之后即使又开了别的宿主，也继续发往它。选中的宿主退出后，若只剩一个宿主就改用那一个，并在结果前加一句说明；还有多个时报错并列出它们。从没选过且有多个宿主时，调用报错并要求先选。设了 `SVMCP_URL` 或 `--url` 时只连那个地址，没有这两个工具。

用户打开的宿主可以在用户请求涉及它时直接编辑和保存，但不要关闭它；试验另起专用宿主，一项任务内反复复用同一个（`host_session.use_instance(pid)`），任务结束再关。宿主只能正常退出（`host_session.stop_host`），强关会让宿主丢失在线授权，用户必须重新登录。

Claude Code 使用仓库根目录的 `.mcp.json`，Antigravity 使用 `.agents/plugins/sv2/mcp_config.json`，两份都包含 `sv2` 和逆向分析用的 `ida`（需本机装有 IDA）。Pi 使用不入库的 `.pi/mcp.json`。其他客户端把命令写成 `uv run --script <仓库>/tools/sv_mcp_proxy.py`，没有 `uv` 时用 `python` 直接运行该脚本。

## `initialize` 的 `instructions`

服务端在 `initialize` 结果里给出几行使用约定：坐标系、撤销、按名字或 UUID 定位、`sv_eval` 只开放调音 API、编辑后先等合成、只用 `sv_save_project` 保存。客户端可以把它放进模型的系统提示；Claude Code 会截断超过 4,096 字符的部分，所以保持简短。原文见 `server/src/sv_mcp.c` 的 `MCP_INSTRUCTIONS`。

## 工具注解

`tools/list` 为每个工具给出 `annotations`。`openWorldHint` 都是 `false`（只作用于本机这一个宿主）。Claude Code 会把 `readOnlyHint` 为真的调用与其他只读调用并行执行；`idempotentHint` 为真的调用，在 HTTP 连接中断后可能被重发一次，所以只标在重复执行结果相同的工具上。

| 工具 | 只读 | 破坏性 | 幂等 |
|---|---|---|---|
| `sv_host_info`、`sv_project_overview`、`sv_check_project`、`sv_list_singers`、`sv_phoneme_timing`、代理的 `sv_instances` | 是 | 否 | 是 |
| 代理的 `sv_select_instance`（只改代理里的选择） | 否 | 否 | 是 |
| `sv_set_singer`、`sv_vocal_mode_inheritance` | 否 | 是 | 是 |
| `sv_eval`、`sv_save_project`、`sv_open_project`、`sv_render` | 否 | 是 | 否 |
| `sv_add_audio_track`、`sv_extract_notes` | 否 | 否（只新增轨道） | 否 |

结果只放在文本块里，不提供 `structuredContent`：客户端如何处理它没有文档说明，可能与文本重复进入上下文。

## `sv_host_info`

**新增：`port` 与 `owner`。** `port` 是本宿主实际监听的端口；`owner` 为 `agent` 表示由工具启动（环境变量 `SVMCP_OWNER=agent`），否则为 `user`。

原文：

Report the Synthesizer V host process this server runs inside: pid, UI thread id, executable path, product version, image base, window {enabled,minimized,otherWindows (count)} and project {fileName,modified}. Unknown window or project is null. Inline dialogs may not be detected. Read-only.


## `sv_project_overview`

Read the project open in Synthesizer V: its file name and, for each track, the name and the number of groups and notes, displayOrder (1-based), instrumental and, for audio tracks, resolved audioPath and audioExists (null if unknown). Tracks stay in 1-based project index order. Read-only.


## `sv_check_project`

**新增：曲线用法检查**（都是 `warning`）：

| code | 触发条件 |
|---|---|
| `loudness_lowered` | 没有别的轨同时在唱的组，组级 `paramLoudness` 为负，或 Loudness 曲线在各音符中点的平均值不高于 −1.5 dB。齐唱、和声按人数分配的负响度不报。响度用来塑造演唱，不是削波或导出电平的修法 |
| `notewise_points` | 组里至少 8 个音符，某个参数（loudness、tension、breathiness、voicing、gender、toneShift、vibratoEnv、pitchDelta）的点数不少于音符数，且 80% 以上的音符各自带点 |
| `repeated_shape` | 与 `notewise_points` 同样只看至少 8 个音符、该参数点数不少于音符数的组；音符内至少两个点才算一个形状。同一形状出现在至少 5 个音符上，且占带点音符的 60% 以上 |
| `params_in_lockstep` | 两个连续参数有至少 6 个点时间重合（误差 1/64 拍），且相邻点的变化 85% 以上同向或镜像 |

阈值在 `server/lua/check_project.lua` 开头。

原文：

Check the open project against a built-in list and return findings (severity warning or info). Warnings: missing or unverified audio files, groups whose ranges overlap, notes outside their group's range (not sung), a range left at beat 0, and groups that set their own vocal modes but still inherit the track's, and groups with notes but no singer on the group or its track. Infos: several phrases in one group (with the notes they break after), notes in a track's main group, unequal or off-step vocal-mode values, more than 3 modes, non-zero pan, default group names, pitchDelta use. Read-only.


## `sv_eval`

**新增：`file`。** 与 `source` 二选一：绝对路径下的 UTF-8 Lua 文件（必须是合法 UTF-8，开头的 BOM 会去掉，最大 16 MiB，不能含 NUL）。可与 `args` 同用，让脚本不必先读进上下文再整段粘贴。服务端在宿主外读文件，脚本的报错位置仍以 `source:行号` 显示。

**新增：报错提示。** 过滤开启时，脚本调用了不存在或被隐藏的方法（“attempt to call a nil value (method 'X')”），报错后面会附上白名单里名字相近的方法，最多 5 个；没有相近的就提示查看 `docs/sv-lua-api.md`。提示只从开放的方法里挑。

原文：

Run Lua source inside Synthesizer V's own script engine and return the value it returns as JSON. The SV scripting API is limited to tuning: notes, lyrics, phonemes, pitch controls, parameter curves, group voice settings, tracks, groups, tempo, selection and computed pitch/phonemes. The mixer only reports isMuted/isSolo and playback only getStatus/getPlayhead; mixer settings, playback control, view navigation and dialogs are not available. The script can modify the project and read or write files on this computer. The script environment is destroyed when the call returns, so callbacks such as SV:setTimeout must not be used. Optional args (an object) reaches the script as SVMCP.args, so a saved script can be reused with different inputs. The script also gets an SVMCP table: setVocalModeInherited/getVocalModeInherited, readJson/writeJson (exchange data files with outside tools), track/group (find by name), refs/indexOf, pitchFrames (the host's computed pitch on a grid aligned to project time 0) and beats/toBeats/toSeconds/fromSeconds. Replace a tempo mark by removing it before adding at the same position, including beat 0. See docs/sv-lua-api.md.


## `sv_list_singers`

List installed local Synthesizer V singers (voicebanks) with the vocal-mode names each one supports (the keys valid in setVoice vocalModeParams; null if unavailable) and each track's effective bound database. Read-only. catalog is "ready" when the host's voicebank list was read and at least one voicebank in it is ready. Right after the host starts it can be "scanning" (a voicebank scan is rebuilding the list), "busy" (another thread holds the list) or "empty" (no ready voicebank yet; the host fills the list a moment after start), and installed is then empty or incomplete, so retry for a few seconds until it is "ready". notReady counts installed voicebanks left out because their database is not ready yet; while it is above 0, a singer you expect may still appear, so poll until it is listed.


## `sv_set_singer`

Change the singer (voice database) on a 1-based trackIndex (and optional 1-based groupIndex, default 1 = main group) with undo support. Pass singer="" on an extra group to clear its override and inherit the track's main singer. Optionally set languageOverride (e.g. "mandarin", "english", "japanese", or "").


## `sv_vocal_mode_inheritance`

Read or set whether groups inherit the track's vocal modes (the project file's vocalModeInherited). Lua getVoice/setVoice cannot see or clear this flag: a group whose own vocalModeParams were written by setVoice still inherits and its own modes are ignored until inherited=false. Pass trackIndex alone to list every group of the track (groupIndex is 1-based, 1 = main group, same order as Track:getGroupReference); add groupIndex to read one group; add inherited to set it as one undo step.


## `sv_extract_notes`

Convert the singing in an audio track into notes with Synthesizer V's own Voice-to-MIDI (Edit > Extract Notes from Audio), as its "Voice-to-MIDI Conversion" dialog would with these settings, then wait until the host adds the result: a new track whose group is named after the audio file, placed at the audio's time offset. trackIndex is the 1-based index of an audio track (use a clean vocal stem for usable notes). language: auto (default), japanese, english or mandarin. sensitivity 0-100 is the dialog's Note Detection Sensitivity (default 80). roundPitch and lyrics are its "Round pitch to the nearest semitone" and "Phonetic lyrics transcription" switches (default false). Transfer pitch and multi-threading follow the settings last saved in that dialog. The host's window is busy while it converts (about 45 s for a 4.5-minute stem). The host places the notes as if the audio started at the project start, so this tool moves the new groups later by the audio's offset. timeoutSeconds (default 600) bounds the wait. Returns {tracks:[{trackIndex, trackName, groups:[{name, notes, offsetSeconds}]}], audioOffsetSeconds}.


## `sv_phoneme_timing`

Read where each phoneme of a group starts and ends as Synthesizer V synthesized it (the duration model's output, the boundaries the piano roll's phoneme timing view shows). Lua getPhonemesForGroup and getComputedAttributesForGroup return the same phonemes without their timing. Read-only. groupIndex is 1-based, 1 = main group, same order as Track:getGroupReference. Returns notes in the group's order, each with onset and duration (group-local blicks, as Note:getOnset/getDuration), start and end (seconds on the project timeline, as TimeAxis:getSecondsFromBlick of the project position) and phonemes [{symbol, start, end}] in seconds; a consonant before the note starts before the note's start, and the last phoneme runs until the next note's first phoneme or the note's end. Times are rounded to microseconds. phonemes is null for a note the host has not computed yet and pending counts those notes; computed is false when the group has no synthesis result yet (then notes is empty and pending is 0), and phonemes is empty while the group has no singer. Retry until computed is true, pending is 0 and notes has one entry per note of the group, and read again after any edit. Like Lua getPhonemesForGroup, it reads each note's first syllable only. Pass trackIndex and optional groupIndex (default 1), or groups alone (1..256 targets, at most 1048576 notes total). A batch returns {groups:[...]} in request order from one UI dispatch. An invalid target fails the batch. After edits use sv_render waitSynthesis first.


## `sv_save_project`

Save the open project through Synthesizer V's own File > Save. Without path it saves to the project's current file (fails if the project was never saved). With path (absolute, ending in .svp, in an existing folder) it saves there and the project then points at that file, like Save As; an existing file other than the current one is replaced only with overwrite=true. Returns {path, savedAs}. If the host writes nothing it may show its own "Save Failed" message, and the project keeps its previous path. Saving to another directory rebases relative audio track paths to keep pointing to the same media; files are not copied. Saving is refused while a render uses a temporary channel count.


## `sv_add_audio_track`

Import an audio file (for example a backing track) as a new audio track at the end of the open project, through Synthesizer V's own File > Import Audio, as one undo step. path is an absolute path to an existing file in a format the host reads (WAV, FLAC, OGG, AIFF, MP3, ...). The audio starts at the project start; move it afterwards with sv_eval (the track's main group reference, getGroupReference(1):setTimeOffset). Returns {trackIndex, trackName, path}, plus a note for MP3, which the host's menu would offer to convert to WAV for sample-exact alignment.


## `sv_open_project`

Open a .svp project file in Synthesizer V in place of the open project, through the host's own File > Open Recent. path is an absolute path to an existing .svp file. It first waits (up to 180 s) until the host has finished synthesizing the open project: opening during synthesis can leave edited groups with their old audio in the new project's exports. If the open project has unsaved changes the call fails unless discardChanges=true (save first with sv_save_project to keep them). When loading finds groups where more than 10% of the notes overlap the next note or end at most 1/32 note before it, the host asks how to handle them; noteCleanup answers for the user: "keep" (default) leaves the notes as in the file, "clean" lets the host make each such note end where the next starts and remove a note starting together with the next (the project then counts as unsaved), "ask" shows the host's question. When answered, the result adds noteCleanup {answer, groups, note}. When the host asks a question in its window (a Synthesizer V Studio 1 file, or noteCleanup="ask") the call waits up to 60 s for the user to answer it there, and fails at once if it is cancelled; while the host shows such a window the call is refused. Returns {path, discardedChanges}; the opened project counts as saved unless cleaned. A Synthesizer V Studio 1 file is converted after the host asks, opens untitled, and adds converted=true and a note.


## `sv_render`

**新增：`wait`。** 只与 `start` 同用。为 `true` 时，导出开始后像 `wait` 一样最多等 300 秒，再把那时的状态以 `status` 键并入 `start` 的结果，一次调用完成导出；读状态失败时 `status` 是说明文字。

原文：

Export audio files with the project's render settings, as the Render panel's "Export to Files" does (Lua cannot render). The settings (destination folder, file name, format, sample rate, which tracks or the mix) come from the host's Render panel and are saved with the project. action "start" begins the export and returns {files, overwriting} at once; existing output files are replaced only with overwrite=true. With "start", destination (an existing absolute folder) and filename (no folder or extension) first replace the project's export folder and file name, as typing them into the panel does; they stay set. mixdown (boolean) and tracks (track names) choose for this export only whether the mix is written and which tracks get a file of their own (<filename>_<track>.wav; start returns the exact paths); all files come from the same synthesis. Optional channels (1 or 2), sampleRate (44100, 48000 or 96000 Hz) and bitDepth (16, 24 or 32) override only this export. Wait for idle before saving or changing settings, since the engine reads channels throughout the export. range [start, end] (seconds from the start of the timeline, as TimeAxis:getSecondsFromBlick gives them) exports only that part, so each file starts at start; it is cut to the end of the project's content, start returns the seconds used as range, and a short range is written much faster than the whole song (the host still finishes all pending synthesis first). "status" returns {state: idle|waiting|rendering, progress: 0..1|null, synthesisJobs, lastExport: {files: [{path, written}], aborted}|null} ("waiting" means the host still synthesizes before writing; synthesisJobs counts pending synthesis jobs, export or not). "waitSynthesis" waits for 500 ms of zero jobs after edits (optional timeoutSeconds 1..300, default 180), returns {ready:true,synthesisJobs:0,waitedMs} or errors on timeout or unknown count. It does not export. "wait" blocks until the export ends (at most 300 s) and then returns the status. "abort" stops a running export, as the panel's Abort button.
