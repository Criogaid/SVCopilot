# REVERSE ENGINEERING TOOLCHAIN

## OVERVIEW
Owns extraction, bounded disassembly, format inspection and diagnostic probes. Scripts here are not all safe production workflows; inspect their side effects before execution.

## WHERE TO LOOK
| Task | Script / Path | Notes |
| --- | --- | --- |
| Linear function disassembly | `disas_function.py` | Capstone; `--at VA=label`, `--max-bytes` and explicit `--out` |
| Registration/core analysis | `analyze_core_helpers.py`, `disas_registration.py` | Host helpers and API registration evidence |
| Hidden APIs and class hierarchy | `extract_all_21_hidden_apis.py`, `extract_full_class_hierarchy.py` | Extraction tools, not proof that every ABI is callable |
| Closure/vtable scans | `scan_vtables.py`, `trace_closure_tables.py` | Registration and closure relationships |
| Dump/PE reconstruction | `memdump.ps1`, `carve_pe_from_dump.py`, `fix_pe_rawptrs.py` | Preserve original input artifacts |
| Format inspection | `inspect_pe.py`, `inspect_dnni.py`, `inspect_svp.py` | Read binary/model/project formats |
| Host lifecycle | `host_ctl.py` | `start`, `waitrpc`, `status`; follows the adapter lifecycle skill |
| Transaction capture | `voice_tx_probe.py` | Frida hooks; bounded event buffer, `--pid`, `--out`, `--stop`, `--timeout` |
| Acoustic bit diagnostic | `voice_bits_probe.py` | Attaches Frida, binds track 0 to its current descriptor, writes tension, then undoes the acoustic write |
| Other dynamic probes | `frida_hook_probe.py`, `capture_callctx.py` | Inspect injected code and target assumptions before reuse |
| Loopback audio | `wasapi_recorder.py` | WASAPI recording and analysis |
| Public/core boundary guard | `check_re_free.py` | Read-only lexical scan and `--self-test` |

## CONVENTIONS
- Resolve relative script inputs/default outputs against the script's actual implementation. Several historical scripts assume a particular current directory; pass explicit output paths under `../captures/` when supported.
- Capstone tools require the unpacked image and Python `capstone`; live probes additionally require `frida` and an exact target process. Do not add attachment to ordinary regression workflows.
- Follow the relevant skills under `../.agents/skills/` for static binding, dynamic probing, fault localization and engine Lua execution before improvising a host call.
- Hardcoded probe layouts are diagnostic snapshots, not runtime SDK definitions. Recheck them against evidence and `../sdk/backend/live/sv_layout.h` before reuse.
- `voice_tx_probe.py` keeps events inside the target and pulls them through `rpc.exports`; injected relative file paths resolve against the host's working directory. Its string decoder is ASCII-limited, not a Unicode descriptor oracle.
- `voice_bits_probe.py` is mutating and prints observations rather than asserting them. It can leave undo history and does not guarantee cleanup after failure; it is not a substitute for `../sdk/tests/test_sdk_voices_live.py`.
- Only handle an instrumentation exception when it matches the probe's own exception type and address; pass unrelated exceptions through. Do not arm hardware watchpoints; use bounded software hooks and release probe sessions when done.

## COMMANDS
Example from the repository root, using a new output name rather than overwriting evidence:

```bash
python -X utf8 tools/disas_function.py captures/synthv-unpacked-fixed.exe --at 0x140805450=juce_string_narrow --max-bytes 512 --out captures/juce-string-narrow-inspection.json
```

## ANTI-PATTERNS
- Historical desktop-control scripts, including `open_project.py` and `ui_open_project.py`, are not approved loading workflows. Do not execute them; use native RPC `ui.open_project` through the lifecycle procedure.
- `set_svp_singer.py` patches singer assignments on disk, and `list_installed_singers.py` scans catalog data. Do not use either for live singer binding or installed-voice discovery.
- Do not manually repair extracted PE/JSON artifacts or promote guessed probe offsets into production constants as if they were verified.
