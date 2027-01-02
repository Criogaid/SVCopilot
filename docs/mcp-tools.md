# MCP 工具参考

工具在 `tools/list` 里的描述只保留选择和调用所需的要点。本文件保存每个工具的完整行为说明：各节正文是 2026-12-21 精简描述前的原文，“新增”小节补充此后加入的参数。

## 接入方式

服务端在 Synthesizer V 进程里，地址 `http://127.0.0.1:28765/mcp`。客户端优先接 stdio 代理 `tools/sv_mcp_proxy.py`（仅标准库）：

- 宿主没开或重启时，代理仍是在线的 MCP 服务器。`initialize` 与 `tools/list` 先问宿主，宿主不在时用本机缓存（`%LOCALAPPDATA%\sv2-mcp\tools.json`，每次连上宿主时刷新），再不行用仓库里的 `tools/sv_mcp_snapshot.json`。工具调用在宿主不在时返回 `isError`，说明要先打开 Synthesizer V；宿主起来后不必重连。
- 直连 HTTP 时，Claude Code 在启动时连不上就把服务器标为失败；HTTP 调用在既无回复也无进度时 5 分钟即超时，而 `sv_extract_notes` 最长等 600 秒。stdio 的空闲超时是 30 分钟。
- 每个工具调用等宿主回复的上限：`sv_eval` 1800 秒，`sv_render` 360 秒，`sv_open_project` 和 `sv_synth_changes` 300 秒，`sv_add_audio_track` 180 秒，`sv_extract_notes` 为 `timeoutSeconds`（默认 600）+ 60 秒，其余 180 秒。超时只说明代理不再等，宿主可能仍在执行；先用 `sv_host_info` 或 `sv_render` 的 `status` 核对再重试。
- 工具或描述有变化时，用 `python -X utf8 tools/sv_mcp_proxy.py --write-snapshot [--url URL]` 从运行中的服务端重新生成快照；离线测试核对快照与服务端一致。

### 多个宿主

本机可同时运行多个 SV2（类似 ADB 管理多台设备）。每个宿主监听 28765 起第一个空闲端口，并在 `%LOCALAPPDATA%\sv2-mcp\instances\<pid>.json` 登记 pid、端口和启动者 `owner`：`user` 是用户自己打开的，`agent` 是 `tools/host_session.py` 启动的。代理据此选择目标，并加两个本地工具：

- `sv_instances`：列出各宿主的 pid、端口、`owner`、版本、工程（文件名与未保存标记）、窗口状态，以及本会话的调用发往哪个（`selected`）。
- `sv_select_instance {pid}`：把本会话之后的调用发往该宿主，直到它退出。

从未绑定时，有且仅有一个宿主才自动选中。之后同时核对 `pid`、`port`、`startedAt`、`owner`，不跟随其他宿主。每次转发前先用 `sv_host_info` 核实端点（最长 10 秒）；探测超时只拒绝本次调用。登记消失、身份变更或端点明确不符时，代理持续拒绝转发，**即使只剩一个宿主也要重新选择**。先 `sv_instances` 核对工程与启动者，再 `sv_select_instance {pid}`。工具清单和列举不会代替选定。设了 `SVMCP_URL` 或 `--url` 时只直连固定地址，没有这两个工具，也不提供实例绑定。

用户打开的宿主可以在用户请求涉及它时直接编辑和保存，但不要关闭它；试验另起专用宿主，一项任务内反复复用同一个（`host_session.use_instance(pid)`），任务结束再关。宿主只能正常退出（`host_session.stop_host`），强关会让宿主丢失在线授权，用户必须重新登录。

**跨步骤复用**：`python -X utf8 -m tools.host start PIDFILE` 同时创建数字 PIDFILE 与身份记录 `PIDFILE.json`，两份一起保留。用 `Session(PIDFILE, LOG)` 连接，结束时运行 `python -X utf8 -m tools.host stop PIDFILE`。同一路径的启停互斥。声库就绪超时或未能正常退出时保留完整记录，按提示核对窗口；不要手造或修改 PID 文件。升级前仍在运行、只有旧版数字记录的任务，请先用启动它的原版本正常退出或在该窗口自行处理，再用新版启动。已退出的旧记录仍可清理。

**脚本调用**：独立 Python 上下文必须先 `host_session.use_instance(pid)` 或 `start_host()` 才能直接调用 `rpc` / `call_tool`，不再默认投向 28765。`Session` 固定自己的目标，不改变脚本默认宿主。向线程池提交直接调用时，每个任务单独用 `pool.submit(copy_context().run, call_tool, ...)`（`contextvars.copy_context`），不能让工作线程猜目标。临时导出只回收本次取得的进程，不按发现的 PID 文件接管其他导出。绑定证明的是实例，不是工程内容，编辑前仍需核对路径与预览。

开发时 Claude Code 使用仓库根目录的 `.mcp.json`，Antigravity 使用 `.agents/plugins/sv2/mcp_config.json`，Codex 使用 `.codex/config.toml`，三份都包含 `sv2` 和逆向分析用的 `ida`（需本机装有 IDA）。Pi 使用不入库的 `.pi/mcp.json`，内容相同。调音工作区 `tuning/` 另有自己的 `.mcp.json`、`.codex/config.toml` 和 `.pi/mcp.json`，只启用 `sv2`；Claude Code 和 Codex 会叠加上层配置，所以那里明确关掉了 `ida`。agy 也会加载上层插件，但没有按目录禁用的办法，在 `tuning/` 里仍会看到 `ida`。其他客户端把命令写成 `uv run --script <仓库>/tools/sv_mcp_proxy.py`，没有 `uv` 时用 `python` 直接运行该脚本。

## `initialize` 的 `instructions`

服务端在 `initialize` 结果里给出几行使用约定：坐标系、撤销、按名字或 UUID 定位、`sv_eval` 的调声和轨道混音范围、编辑后的合成延迟、用 `sv_synth_changes` 查音频变化、只用 `sv_save_project` 保存。客户端可以把它放进模型的系统提示；Claude Code 会截断超过 4,096 字符的部分，所以保持简短。原文见 `server/src/sv_mcp.c` 的 `MCP_INSTRUCTIONS`。

## 工具注解

`tools/list` 为每个工具给出 `annotations`。`openWorldHint` 都是 `false`（只作用于本机这一个宿主）。Claude Code 会把 `readOnlyHint` 为真的调用与其他只读调用并行执行；`idempotentHint` 为真的调用，在 HTTP 连接中断后可能被重发一次，所以只标在重复执行结果相同的工具上。

| 工具 | 只读 | 破坏性 | 幂等 |
|---|---|---|---|
| `sv_host_info`、`sv_project_overview`、`sv_list_singers`、`sv_phoneme_timing`、`sv_synth_changes`（基准只在服务端内存里）、代理的 `sv_instances` | 是 | 否 | 是 |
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


## `sv_eval`

**撤销状态。** `SVMCP.undoState` 是本次 Lua 执行前由 UI 线程读取的 `{position, mark}`，无法核实时为 `nil`。`position` 是当前撤销位置，`mark` 是事务标记的十进制字符串；两者都不是撤销命令。无需新参数，不改变工具列表、返回信封和脚本原有的返回值。见[批量预览约定](sv-lua-api.md#execution-contract)。

**新增：`file`。** 与 `source` 二选一：绝对路径下的 UTF-8 Lua 文件（必须是合法 UTF-8，开头的 BOM 会去掉，最大 16 MiB，不能含 NUL）。可与 `args` 同用，让脚本不必先读进上下文再整段粘贴。服务端在宿主外读文件，脚本的报错位置仍以 `source:行号` 显示。

**新增：报错提示。** 过滤开启时，脚本调用了不存在或被隐藏的方法（“attempt to call a nil value (method 'X')”），报错后面会附上白名单里名字相近的方法，最多 5 个；没有相近的就提示查看 `docs/sv-lua-api.md`。提示只从开放的方法里挑。

`sv_eval` 的工具说明如下。

Run Lua inside Synthesizer V's script engine and return the script's return value as JSON. Pass source (Lua text) or file (absolute path of a UTF-8 .lua file), and optionally args, an object the script reads as SVMCP.args. Edit notes, lyrics, phonemes, pitch controls, parameter curves, voice settings, tracks, groups, tempo and selection. Read computed pitch/phonemes. On vocal and audio tracks use Track:getMixer() for getGainDecibel/setGainDecibel, getPan/setPan, isMuted/setMuted and isSolo/setSolo. Spatial effects, EQ and compression are always unavailable. Playback only offers getStatus/getPlayhead. The script can modify the project and read or write files. Do not use SV:setTimeout or *Async callbacks. SVMCP helpers: readJson/writeJson, track/group/refs/indexOf, setVocalModeInherited/getVocalModeInherited, pitchFrames, beats/toBeats/toSeconds/fromSeconds. See docs/sv-lua-api.md.

**轨道混音**　人声轨、伴奏轨和含两种引用的轨道均可读写增益、声像、静音、独奏。空间音效、均衡器、压缩永久禁用，普通脚本和隔离探针都不能获取或写入效果参数。保留原工程已有的处理，滤镜不会主动旁路它们。`sv_synth_changes` 仅比较混音前的合成缓存。用 `sv_render` 检查推子和声像，另存重开后再核静音与独奏。见[轨道控制](sv-lua-api.md)。


## `sv_list_singers`

List installed local Synthesizer V singers (voicebanks) with the vocal-mode names each one supports (the keys valid in setVoice vocalModeParams; null if unavailable) and each track's effective bound database. Read-only. catalog is "ready" when the host's voicebank list was read and at least one voicebank in it is ready. Right after the host starts it can be "scanning" (a voicebank scan is rebuilding the list), "busy" (another thread holds the list) or "empty" (no ready voicebank yet; the host fills the list a moment after start), and installed is then empty or incomplete, so retry for a few seconds until it is "ready". notReady counts installed voicebanks left out because their database is not ready yet; while it is above 0, a singer you expect may still appear, so poll until it is listed.


## `sv_set_singer`

Change the singer (voice database) on a 1-based trackIndex (and optional 1-based groupIndex, default 1 = main group) with undo support. Pass singer="" on an extra group to clear its override and inherit the track's main singer. Optionally set languageOverride (e.g. "mandarin", "english", "japanese", or "").


## `sv_vocal_mode_inheritance`

Read or set whether groups inherit the track's vocal modes (the project file's vocalModeInherited). Lua getVoice/setVoice cannot see or clear this flag: a group whose own vocalModeParams were written by setVoice still inherits and its own modes are ignored until inherited=false. Pass trackIndex alone to list every group of the track (groupIndex is 1-based, 1 = main group, same order as Track:getGroupReference); add groupIndex to read one group; add inherited to set it as one undo step.


## `sv_extract_notes`

Convert the singing in an audio track into notes with Synthesizer V's own Voice-to-MIDI (Edit > Extract Notes from Audio), as its "Voice-to-MIDI Conversion" dialog would with these settings, then wait until the host adds the result: a new track whose group is named after the audio file, placed at the audio's time offset. trackIndex is the 1-based index of an audio track (use a clean vocal stem for usable notes). language: auto (default), japanese, english or mandarin. sensitivity 0-100 is the dialog's Note Detection Sensitivity (default 80). roundPitch and lyrics are its "Round pitch to the nearest semitone" and "Phonetic lyrics transcription" switches (default false). Transfer pitch and multi-threading follow the settings last saved in that dialog. The host's window is busy while it converts (about 45 s for a 4.5-minute stem). The host places the notes as if the audio started at the project start, so this tool moves the new groups later by the audio's offset. timeoutSeconds (default 600) bounds the wait. Returns {tracks:[{trackIndex, trackName, groups:[{name, notes, offsetSeconds}]}], audioOffsetSeconds}.


## `sv_phoneme_timing`

Read where each phoneme of a group starts and ends as Synthesizer V synthesized it (the duration model's output, the boundaries the piano roll's phoneme timing view shows). Lua getPhonemesForGroup and getComputedAttributesForGroup return the same phonemes without their timing. Read-only. groupIndex is 1-based, 1 = main group, same order as Track:getGroupReference. Returns notes in the group's order, each with onset and duration (group-local blicks, as Note:getOnset/getDuration), start and end (seconds on the project timeline; these are the synthesizer's frame times, so they can differ by a few milliseconds from TimeAxis:getSecondsFromBlick of the same position, for example 4.335 against 4.333333) and phonemes [{symbol, start, end}] in seconds; a consonant before the note starts before the note's start, and the last phoneme runs until the next note's first phoneme or the note's end. Times are rounded to microseconds. phonemes is null for a note the host has not computed yet and pending counts those notes; computed is false when the group has no synthesis result yet (then notes is empty and pending is 0), and phonemes is empty while the group has no singer. Retry until computed is true, pending is 0 and notes has one entry per note of the group, and read again after any edit. Like Lua getPhonemesForGroup, it reads each note's first syllable only. Pass trackIndex and optional groupIndex (default 1), or groups instead (1..256 targets, at most 1048576 notes total). A batch returns {groups:[...]} in request order from one UI dispatch. An invalid target fails the batch. After edits use sv_render waitSynthesis first.

**新增：`range`。** `[起, 止]`，工程时间轴秒数，单组和 `groups` 都能带。只返回这段时间内出声的音符：音符本身或它的任一音素与范围有重叠就算，所以起点落在下一个字的辅音里时，那个字也会返回；整个音符连同全部音素一起返回，不裁切。每个音符多一个 `index`（组内序号，从 1 起，与 `group:getNote(index)` 相同），每组多一个 `noteCount`（组内音符总数）。`pending` 只计返回的音符，不能说明范围外是否算完。


## `sv_synth_changes`

Compare the audio the host has synthesized before and after an edit, without exporting. It reads the audio the host itself would play or export for each group, before the mixer.

- `{"action":"mark"}` waits for synthesis to finish (up to 180 s) and remembers the current audio of every group as the baseline. Returns `{marked, groupsWithSound, soundSeconds, notReady}`; `soundSeconds` adds up all groups. A later `mark` replaces the baseline.
- `{"action":"compare"}` waits the same way and lists what differs from the baseline: `{changed, changedSeconds, groups, notReady}`. The baseline stays, so compares after several edits report their combined effect; call `mark` again to start from the current state.

Each entry of `groups` has `trackIndex`, `trackName`, `groupIndex` (1-based, 1 = main group, as `Track:getGroupReference`), `status` and `segments`. `status` is `changed`, `added` (not in the baseline) or `removed` (indices and name as they were at the mark). Groups are matched by their reference, not by position, so inserting or removing other groups does not confuse them. A moved group is `changed` over both its old and its new place.

Each segment covers adjacent changed 0.1 s slots (gaps up to 0.2 s are bridged):

| Field | Meaning |
|---|---|
| `start`, `end` | project seconds, as `TimeAxis:getSecondsFromBlick` |
| `spectrumDeltaDb.max`, `.at` | the largest spectrum difference of a single slot and the second where that slot starts: root mean square over 21 third-octave bands from 100 Hz to 10 kHz of the level difference in dB; parts more than 40 dB below the louder slot count as equal |
| `spectrumDeltaDb.over3Db` | `[start, end]` ranges inside the segment where that difference is at least 3 dB |
| `levelDb.before`, `.after` | mean level of the group over the segment before the mixer, `null` for silence; with choir stems, the sum of the stems (about 1 dB above the exported level in one check), so rely on the difference |
| `bandsDeltaDb` | level change per band, after minus before; the same bands as `tools.audio.changes`; absent when one side is silent |

How to read it:

- **Nothing listed**: the samples are identical, so the edit did not reach the audio (or synthesis was undone to the same result).
- **A long segment with a short `over3Db`**: the host synthesizes a whole phrase again after an edit. Checked on 2.3.1.0 with AVER AI 2: raising one note by two semitones renewed 11.5–16.5 s, `max` was 12.11 dB, and `over3Db` was only 12.9–13.3 s, that note.
- **A segment with an empty `over3Db`**: new samples with nearly the same sound. Undoing that edit left the phrase different in every sample, with `max` 0.92 dB and all levels within 0.01 dB. Small edits can also stay under 3 dB, so compare `max` and the levels with such a renewal before calling an edit ineffective. The numbers do not say whether a difference can be heard.

Not covered: the mixer (fader, pan, mute, effects) and how groups sound together. For those, export and use `tools.audio.changes`. `levelDb` is per group before the mixer's pan law: a centred mono export of that group measured 3.01 dB higher.

`notReady` lists groups with audio the host had not synthesized (`seconds` per group); those parts are left out of the comparison. Opening a project drops the baseline, and `compare` returns an error until `mark` is called again.

## `sv_save_project`

Save the open project through Synthesizer V's own File > Save. Without path it saves to the project's current file (fails if the project was never saved). With path (absolute, ending in .svp, in an existing folder) it saves there and the project then points at that file, like Save As; an existing file other than the current one is replaced only with overwrite=true. Returns {path, savedAs}. If the host writes nothing it may show its own "Save Failed" message, and the project keeps its previous path. Saving to another directory rebases relative audio track paths to keep pointing to the same media; files are not copied. Saving is refused while a render uses a temporary channel count.


## `sv_add_audio_track`

Import an audio file (for example a backing track) as a new audio track at the end of the open project, through Synthesizer V's own File > Import Audio, as one undo step. path is an absolute path to an existing file in a format the host reads (WAV, FLAC, OGG, AIFF, MP3, ...). The audio starts at the project start; move it afterwards with sv_eval (the track's main group reference, getGroupReference(1):setTimeOffset). Returns {trackIndex, trackName, path}, plus convertedFrom and a note where they apply.

Files the host handles badly are decoded to a 32-bit float WAV first, and the track uses that WAV (`path`; `convertedFrom` is the requested file). WAV, FLAC, AIFF and Ogg Vorbis are imported as they are: exports of them matched the original from the start and from mid-song.

| Source | What 2.3.1.0 does with it | What the tool does |
| --- | --- | --- |
| `.mp3` | Keeps the encoder delay that the file's LAME tag says to skip (39 ms late in the test file); an export starting mid-song (`range`) lands 1 to 221 ms off, by a different amount for each start | Decodes it and skips the tagged delay |
| `.wma` `.wmv` `.asf` `.wm` | A WMA test file crashed the host | Decodes it with Windows Media Foundation |
| `.m4a` `.mp4` `.aac` `.webm` | Has no reader for them | Decodes them with Windows Media Foundation and skips the delay named in the MP4 edit list. Opus in `.webm` needs a decoder that Windows may not have |
| `.ogg` `.opus` holding Opus | Imports `.ogg` as a silent track and refuses `.opus` | Refuses both and says why; convert to WAV or FLAC first |

- The WAV keeps the source's sample rate and channel count and is written beside the source as NAME.wav. An existing file is never replaced: an identical one is reused, otherwise the copy is named NAME (2).wav and so on. When the import fails, a WAV created by that call is deleted. Keep the WAV, because the project refers to it.
- `note` appears when the source does not state its encoder delay (an MP3 without a LAME tag, raw AAC, some M4A, WMA, WebM). The start may then be some tens of ms off; compare it with the vocal and correct it with setTimeOffset.
- This applies only to this tool. Files that the user imports in the host's own window stay as they are, and the host's own "Convert to WAV" is not used: it keeps the encoder delay, writes 16-bit and pads the end with silence.


## `sv_open_project`

Open a .svp project file in Synthesizer V in place of the open project, through the host's own File > Open Recent. path is an absolute path to an existing .svp file. It first waits (up to 180 s) until the host has finished synthesizing the open project: opening during synthesis can leave edited groups with their old audio in the new project's exports. If the open project has unsaved changes the call fails unless discardChanges=true (save first with sv_save_project to keep them). When loading finds groups where more than 10% of the notes overlap the next note or end at most 1/32 note before it, the host asks how to handle them; noteCleanup answers for the user: "keep" (default) leaves the notes as in the file, "clean" lets the host make each such note end where the next starts and remove a note starting together with the next (the project then counts as unsaved), "ask" shows the host's question. Projects the user opens in the host themselves are always loaded as with "keep", without the question. When answered, the result adds noteCleanup {answer, groups, note}. When the host asks a question in its window (a Synthesizer V Studio 1 file, or noteCleanup="ask") the call waits up to 60 s for the user to answer it there, and fails at once if it is cancelled; while the host shows such a window the call is refused. Returns {path, discardedChanges}; the opened project counts as saved unless cleaned. A Synthesizer V Studio 1 file is converted after the host asks, opens untitled, and adds converted=true and a note.


## `sv_render`

**新增：`wait`。** 只与 `start` 同用。为 `true` 时，导出开始后像 `wait` 一样等待，再把那时的状态以 `status` 键并入 `start` 的结果，一次调用完成导出；读状态失败时 `status` 是说明文字。

**新增：`wait` 的 `timeoutSeconds`，以及等待期间的查询和中止。** `wait` 和 `start` 带 `wait=true` 可传 `timeoutSeconds`（整数 1–300，默认 300）。到时间导出还没结束时照常返回当时的状态（`state` 为 `waiting` 或 `rendering`），不算错误，再调用 `wait` 接着等，不需要反复查 `status`。等待导出或合成时，`status`、`abort` 和 `sv_host_info` 立即返回，其他工具排到等待结束后执行。

原文：

Export audio files with the project's render settings, as the Render panel's "Export to Files" does (Lua cannot render). The settings (destination folder, file name, format, sample rate, which tracks or the mix) come from the host's Render panel and are saved with the project. action "start" begins the export and returns {files, overwriting} at once; existing output files are replaced only with overwrite=true. With "start", destination (an existing absolute folder) and filename (no folder or extension) first replace the project's export folder and file name, as typing them into the panel does; they stay set. mixdown (boolean) and tracks (track names) choose for this export only whether the mix is written and which tracks get a file of their own (<filename>_<track>.wav; start returns the exact paths); all files come from the same synthesis. Optional channels (1 or 2), sampleRate (44100, 48000 or 96000 Hz) and bitDepth (16, 24 or 32) override only this export. Wait for idle before saving or changing settings, since the engine reads channels throughout the export. range [start, end] (seconds from the start of the timeline, as TimeAxis:getSecondsFromBlick gives them) exports only that part, so each file starts at start; it is cut to the end of the project's content, start returns the seconds used as range, and a short range is written much faster than the whole song (the host still finishes all pending synthesis first). "status" returns {state: idle|waiting|rendering, progress: 0..1|null, synthesisJobs, lastExport: {files: [{path, written}], aborted}|null} ("waiting" means the host still synthesizes before writing; synthesisJobs counts pending synthesis jobs, export or not). "waitSynthesis" waits for 500 ms of zero jobs after edits (optional timeoutSeconds 1..300, default 180), returns {ready:true,synthesisJobs:0,waitedMs} or errors on timeout or unknown count. It does not export. "wait" blocks until the export ends (at most 300 s) and then returns the status. "abort" stops a running export, as the panel's Abort button.
