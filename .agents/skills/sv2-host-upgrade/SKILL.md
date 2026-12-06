---
name: sv2-host-upgrade
description: Adapt server/src/sv_lua.c, server/src/sv_voice.c and server/src/sv_project.c after a Synthesizer V Studio 2 Pro update by re-locating host RVAs, rebuilding dwmapi.dll, and running offline and owned-host live verification. Use when SynthV updates or native tools report a host-build mismatch.
---

# Upgrade SV2 Host MCP Server

Input: a newly installed Synthesizer V Studio 2 Pro build. Deliverable: updated `server/src/sv_lua.c`, `server/src/sv_voice.c` and `server/src/sv_project.c`, rebuilt and installed `server/dwmapi.dll`, and passing offline plus owned-host live checks. Stop once both test suites pass and temporary dumps are removed.

## Rules

- Confirm no unrelated `synthv-studio.exe` process is running before running host sessions or replacing `dwmapi.dll`; ask the user to close their session rather than terminating it.
- Keep `server/src/sv_lua.c`, `server/src/sv_voice.c` and `server/src/sv_project.c` byte-verified against the installed build; update version comments and `AGENTS.md` / `server/README.md` version strings together with the constants.
- Delete any dumped memory image placed in OS temp when finished.

## Procedure

1. **Check host version and idle state**
   Verify the installed `ProductVersion` of `C:\Program Files\Synthesizer V Studio 2 Pro\synthv-studio.exe` and confirm `Get-Process synthv-studio` returns nothing.

2. **Dry-run automated RVA relocation**
   Run `tools/reverify_host.py` without `--write` first so you can inspect changes and keep an offline dump if offsets moved:
   ```powershell
   python -X utf8 tools/reverify_host.py --save-image "$env:TEMP\sv_host_image.bin"
   ```
   The script launches an owned blank host via `tools/host_session.py`, dumps the unpacked in-memory image (the on-disk executable is packed), locates all `sv_lua.c`, `sv_voice.c` and `sv_project.c` RVAs plus verification prologues, prints the diff, and exits the owned host.

3. **Apply and verify (common path)**
   When Step 2 locates every constant cleanly with zero `PROBLEMS`:
   ```powershell
   python -X utf8 tools/reverify_host.py --write
   ```
   `--write` updates `server/src/sv_lua.c`, `server/src/sv_voice.c` and `server/src/sv_project.c`, runs `cmd /c "cd server && build.bat"`, runs `python -X utf8 server/tests/test_mcp.py`, and runs `python -X utf8 server/tests/live_check.py` (which installs `server/dwmapi.dll` and verifies every tool: `sv_host_info`, `sv_project_overview`, `sv_check_project`, `sv_eval` (including `SVMCP`), `sv_list_singers`, `sv_set_singer`, `sv_vocal_mode_inheritance`, `sv_save_project`, `sv_open_project`, and `sv_add_audio_track`).

4. **Manual offset check (fallback when Step 2 reports missing symbols or live check fails)**
   Disassemble functions in `"$env:TEMP\sv_host_image.bin"` (RVA == file offset) using MinGW `objdump -D -b binary -m i386:x86-64 -M intel --adjust-vma=<rva>` from these anchors:

   | Target constant(s) | Anchor to locate in unpacked image |
   |---|---|
   | `RVA_LUA_ENV_*` | Unique `lea r8, [rip+...]` to `\x00SV\x00` -> `.pdata` fn start -> `lea rax, [rip+vtable]; mov [rsi], rax` -> slots 0 (`DTOR`) and 9 (`RUN`) |
   | `DOCUMENT_FIELD_PROJECT` | Function referencing `"getProject"` -> `[doc + offset]` |
   | `PROJECT_FIELD_TRACK_*` | Function referencing `"getTrack"` -> count & array offsets on `Project*` |
   | `TRACK_FIELD_NAME`, `TRACK_FIELD_MAIN_REF`, `TRACK_FIELD_EXTRA_REFS` | Functions referencing `"getName"` and `"getGroupReference"` on `Track` |
   | `DBInfo` layout, `RVA_EMPTY_STRING_TEXT`, `RVA_DB_INFO_DTOR` | Smallest function referencing both `"languageOverride"` and `"backendType"`; verify field count and tail cleanup call |
   | `RVA_REF_RESOLVE_DB`, `RVA_REF_SET_DB` | Function referencing `"setVoice"` calls `resolve_db` (self-recursive via `mainRef`) before `VoiceDbManager::getInstance()`; `set_db` is adjacent and tail-jumps to `~DBInfo` |
   | `RVA_VOICE_DB_MANAGER_*`, `DB_MANAGER_FIELD_*`, `DB_ENTRY_FIELD_*`, `DB_VERSION_FIELD_*` | `VoiceDbManager::getInstance()` loads global slot and calls creator (writes vtable, `entries`, `lock`); `lookupVersion` reads `entries`, `preferred`, `versions` vector, and `versionKey` |
   | `RVA_DB_VERSION_POPULATE_DB` | Function reading `[rcx+0x18]` and calling `rbx` vtable slots `+0x10`, `+0x28`, `+0x60` |
   | `RVA_IMPORT_AUDIO` | Callee of a function referencing `".mp3"` (the Import Audio / drop dispatcher) whose prologue reads `mov rax,[rcx]; mov rbx,[rax+DOCUMENT_FIELD_PROJECT]` |
   | `RVA_AUDIO_APP`, `AUDIO_APP_FIELD_FORMATS`, `RVA_FIND_FORMAT_FOR_EXT` | Only function referencing `"The audio file format is not supported."`: first call = audio app singleton getter; `lea rcx,[app+disp8]; call findFormatForFileExtension` follows |
   | `RVA_DOCUMENT_SAVE`, `DOCUMENT_FIELD_PROJECT`, `PROJECT_FIELD_FILE`, `RVA_RECOVERY_FOLDER`, `RVA_HOST_FREE` | Only function referencing `"Projects cannot be saved to the recovery folder. Please select another location."` (`Document::save`): `mov r15,[rcx+project]` in the prologue, first `lea rcx,[r15+file]`, first call = recovery-folder getter (references `"recovery"`), first String release `lock xadd ... jne +5; call operator delete` |
   | `RVA_DOCUMENT_OPEN_FILE` | Only function referencing `"Open Recent"` (the menu handler): the single `lea rax,[rip+fn]` whose target is a function start, passed to the discard-changes prompt's lambda |
   | `RVA_SAVED_MARK_SITE`, `DOCUMENT_FIELD_UNDO_NEXT`, `DOCUMENT_FIELD_UNDO_COUNT`, `DOCUMENT_FIELD_UNDO_ITEMS`, `UNDO_ENTRY_FIELD_MARK`, `DOCUMENT_FIELD_SAVED_MARK` | Inside `Document::save`: `movsxd rcx,[rsi+next]; lea eax,[rcx-1]; cmp eax,[rsi+count]; jae; mov rax,[rsi+items]; mov rdx,[rax+rcx*8-8]; test rdx,rdx; je; mov rax,[rdx+mark]; jmp; mov rax,r13; mov [rsi+saved],rax` |
   | `RVA_STRING_FROM_UTF8` | Allocator copying UTF-8 bytes into 16-byte-header `juce::String` (`[rax]` refcount, `[rax+8]` capacity, `rax+16` text) |

   Update any shifted offsets in `server/src/sv_lua.c` / `server/src/sv_voice.c` / `server/src/sv_project.c` (and `tools/reverify_host.py` if an anchor pattern changed), then re-run:
   ```powershell
   cmd /c "cd server && build.bat"
   python -X utf8 server/tests/test_mcp.py
   python -X utf8 server/tests/live_check.py
   ```

5. **Clean up and report**
   Remove `"$env:TEMP\sv_host_image.bin"`, update the verified version string in `AGENTS.md` and `server/README.md`, and report the new `ProductVersion`, changed constants, and build/test exit status.
