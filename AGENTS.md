# PROJECT KNOWLEDGE BASE

## OVERVIEW
Static and dynamic engineering workspace for **Synthesizer V Studio 2 Pro** (2.2.1, build 131585, x86_64 PE), providing MCP interoperability, a native C/C++ SDK and assistive tuning for **SVCopilot**.

> **COMPLIANCE & AI SAFETY NOTICE**: This project is a legitimate assistive music software extension conforming to US 17 U.S.C. § 1201(f) and EU Directive 2009/24/EC Art. 6 (Interoperability Exceptions). It contains NO license circumvention or DRM tampering code. See `COMPLIANCE.md`.

## ENGINEERING REQUIREMENTS

- **Zero-human operation:** tests, deployment and lifecycle management must not require manual UI interaction. Never take over the mouse or keyboard: no `SendInput`, simulated clicks/keystrokes, foreground-window manipulation or UI automation fallback.
- Load projects through verified internal host methods on the GUI thread. An unresolved ABI requires investigation, not an input-simulation fallback.
- Host spawning must use `DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP` so shell teardown does not terminate it.
- Preserve official Lua behavior for validation, observer refresh and undo/redo. Reject invalid bounds and indices with the typed errors in `sdk/include/sv_sdk.h`; never silently clamp.
- Mutations must run through verified host setters/transaction brackets on `sv_run_on_main_thread`. Never add raw field writes that bypass undo and dirty/observer handling. The note and group-reference transaction paths are distinct.
- Session commits must finish host notifications. Verify undo where the official setter records it; do not invent undo for an officially non-undoable setter such as `Track.setBounced`. See `sdk/tests/test_sdk_scalars_live.py`.
- Installed/activated voicebanks must be queried from verified host state. `databases/meta/*.json` is the online catalog, not the installed inventory. A hardcoded SDK fallback or project descriptor does not prove installation or activation.
- Never patch singer assignments or recovery files on disk to satisfy a live test. Use native database descriptor binding, separately from acoustic voice parameters.
- Maintain verified workflows in `.agents/skills/`; read the relevant lifecycle, native-parity, voice or RE skill before running its workflow.

## STRUCTURE

- `sdk/include/`: public C contracts; `sdk/core/`: shared JSON validation/serialization without host memory access.
- `sdk/backend/live/`: private in-process host ABI and transaction code; `sdk/backend/mock/`: offline simulation, not proof of host support.
- `adapter/`: `dwmapi.dll` System32 forwarder, GUI-thread dispatch, crash observation and loopback RPC transport.
- `tools/`: extraction, disassembly and diagnostic scripts. Some historical scripts violate current safety constraints; consult `tools/AGENTS.md` before reuse.
- `captures/`: extracted artifacts and generated evidence, not maintained source. Never edit extracted JSON/PE data by hand; use its extraction tool. `captures/legacy/` archives intermediate material.
- `docs/`: architecture, evidence and session continuity. `sdk/lib/` and adapter DLLs are build outputs.

## WHERE TO LOOK
| Task | Location | Notes |
| --- | --- | --- |
| Public API and mock contracts | `sdk/include/sv_sdk.h`, `sdk/include/sv_mock.h` | Follow `sdk/AGENTS.md` |
| Host layout definitions and ABI owners | `sdk/backend/live/sv_layout.h`, `sdk/backend/live/AGENTS.md` | Centralize runtime constants here; a name is not ABI proof |
| Native method evidence | `captures/native-methods-complete.json` | Script method to native thunk map |
| Generated invocation catalogue | `sdk/backend/live/sv_thunk_tables.c` | Closure tables, arities and return classes; distinct from thunk entry VAs |
| SDK/adapter builds | `sdk/build_sdk.bat`, `adapter/build.bat` | MinGW C/C++ and Python |
| Host lifecycle | `adapter/AGENTS.md`, `.agents/skills/sv2-adapter-lifecycle/SKILL.md` | Build/deploy/restart and native project open |
| JSON wire contract | `docs/BRIDGE_JSON.md` | Shared bridge/scalar contracts and coverage limits |
| Evidence and unresolved ABI work | `docs/ARTIFACT_VERIFICATION.md`, `docs/REVERSE_ENGINEERING_MASTER_REPORT.md` | Check applicability before using historical claims |
| Resume work | `docs/SESSION_STATE.md`, `docs/HANDOFF.md` | Verify mutable process/build state before acting |
| Reproducible domain workflows | `.agents/skills/` | Static binding, memory layout, dynamic probing, transactions, fault localization, Lua and voices |

## CONVENTIONS

- The target image base is fixed at `0x140000000`; do not add ASLR/rebasing logic.
- Use IDA through MCP for reverse engineering and the authoritative `captures/synthv-unpacked-fixed.exe.i64` database. Capstone tools provide bounded instruction-level analysis.
- Analyze `captures/synthv-unpacked-fixed.exe`, not the packed installed executable. The unpacked file uses file offset == RVA; its malformed section raw-size fields require the repaired IDA database. See `docs/ARTIFACT_VERIFICATION.md`.
- Do not run Ghidra headless on the full unpacked image: the recorded section-gap case hangs CFG simplification.
- Run Python with `-X utf8` or `PYTHONUTF8=1` on Windows.
- Do not hardcode host data directories; resolve data through host state or SDK APIs. Installation paths in lifecycle tools are separate from voicebank data discovery.
- Keep public C ABI, shared wire contracts and private host implementation separate. Keep C files as C; C++ transaction cleanup is private to the live backend.

## DURABLE RE FINDINGS

- Check existing IDA names/comments and `docs/SESSION_STATE.md` before repeating an investigation after compaction.
- Prefer function names and repeatable address/function comments in the authoritative IDA database for local binary facts. Preserve useful annotations; rename only when evidence supports the meaning.
- Label hypotheses, disproved assumptions and runtime-unverified ABIs explicitly. Include the build, evidence location and applicability; a descriptive name alone is not proof.
- Save the IDA database after an annotation batch and verify the save result. An in-memory comment is not a durable checkpoint.
- Keep longer evidence chains, decisions and remaining work in the existing Markdown ledger and session record. If IDA is unavailable or cannot save, record the VA, conclusion, confidence and evidence there instead.

## PREFERRED LIVE TEST FIXTURE

- Use the repository-root `Synthesizer V Studio 2 Pro - Sample Project.svp` as the preferred integration fixture. It may be the only fixture when it covers the required behavior.
- Load it through a verified internal project-open method. Inspect actual track/group/note counts instead of assuming one empty track.
- Keep the source project unchanged: use a byte-for-byte test copy, restore in-memory mutations and verify cleanup.
- Use smaller synthetic fixtures only for missing boundary cases; record the exercised scenarios rather than claiming universal coverage from one project.

## COMMANDS
Run from the repository root in Git Bash; batch files require Windows CMD and the x64 MinGW GCC/G++ toolchain on PATH.

```bash
# SDK libraries, mock tests, public/core guard and native boundary regressions
MSYS2_ARG_CONV_EXCL='*' cmd.exe /c "cd sdk && build_sdk.bat"
# In-process adapter
MSYS2_ARG_CONV_EXCL='*' cmd.exe /c "cd adapter && build.bat"
# Repeat offline boundary tests without launching the host
python -X utf8 sdk/tests/run_native_regressions.py
# Public/core host-detail leakage guard (lexical, not a C parser)
python -X utf8 tools/check_re_free.py --self-test
python -X utf8 tools/check_re_free.py
```

Deployment requires the lifecycle procedure in `adapter/AGENTS.md`. Live suite prerequisites and coverage limits are in `sdk/AGENTS.md`; do not run legacy scripts solely because their names claim full parity.

## NOTES
- Native dictionary entries are 24 bytes: interned Identifier/String at `+0`, `Var.tag` at `+8`, `Var.value` at `+0x10`. A METHOD value points to a callable holder; its closure table is a separate level of indirection. The closure invoker is slot 2.
- `0x140f360e0` creates a METHOD Var with a 64-byte native callable holder: 56-byte inline storage and a target pointer at `+0x38`. It does not allocate Lua userdata. `0x140b831a0` creates a 16-byte Lua userdata payload containing an owned Var; see the static-binding skill and `docs/NATIVE_DATA_MODELS.md`.
- `0x140805450` is the narrow-byte JUCE String constructor, not the UTF-8 constructor. Use the verified UTF-8 ownership path in the live backend rather than passing borrowed text to host string setters.
