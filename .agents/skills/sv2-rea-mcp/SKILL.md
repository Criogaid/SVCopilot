---
name: sv2-rea-mcp
description: Drive the REA MCP server (170 reverse-engineering tools) for this project's artifacts — xref resolution, decompilation, string/procedure search, and persistent annotation. Use when hand-rolled Capstone scans feel slow, when a question needs a decompiler, or when annotating VAs durably across sessions.
---

# REA MCP Toolchain for SV2 Reverse Engineering

REA is an MCP server exposing a reverse-engineering workbench (native binaries, managed code,
Android, web). On Windows its native PE provider is **Ghidra** ("Windows Ghidra P0"): every query
imports the artifact into an ephemeral Ghidra project and serves results only after default
auto-analysis completes. Sessions are ephemeral; original executable bytes are never modified.

## When REA replaces hand-rolled scripts

| Our hand-rolled step (tools/) | REA equivalent | Notes |
|---|---|---|
| E8/E9 rel32 xref scan (`_xref` snippets) | `rea_xrefs`, `rea_procedure_callers`, `rea_find_xrefs_to_name` | Resolves direct calls AND data refs |
| vtable pointer scan | `rea_xrefs` on the VA | Includes analyzed data references |
| Linear Capstone disassembly (`tools/disas_function.py`) | `rea_procedure_assembly`, `rea_read_function_instructions` | Already function-bounded (no int3-splitting needed) |
| Reading disassembly to guess semantics | `rea_procedure_pseudo_code`, `rea_batch_decompile` | Actual decompilation — the big win |
| `tools/scan_vtables.py` etc. | `rea_search_strings`, `rea_search_procedures`, `rea_list_segments` | |
| Keeping findings in this repo's docs | `rea_set_addresses_names`, `rea_set_comment`, `rea_set_bookmark` | Persisted in the session database; export via `rea_export_evidence_bundle` |
| — | `rea_analyze_function`, `rea_get_call_graph`, `rea_trace_native_values` | Dossiers/call graphs we never had |

## Known limitation on THIS target (measured)

`captures/synthv-unpacked-fixed.exe` is a 98 MB image. Opened with `rea_open_binary` (succeeds,
PE x86_64 detected), the Ghidra backend then runs full auto-analysis, and **all queries time out
until it finishes** — after 2+ minutes the session still reported `analysis_activity:
"not_observed"`. This matches the repo's documented anti-pattern (Ghidra CFG simplification hangs
on this image's section alignment gaps). Treat full-image REA analysis as a background,
may-never-finish option; do not block a workflow on it.

Practical uses that do work:

1. **Small artifacts**: `adapter/dwmapi.dll`, `sdk/lib/sv_mock.dll`, single extracted modules —
   these analyze in seconds and give full xref/decompile power.
2. **Kicking off analysis in the background** while continuing with Capstone/Frida, then polling
   `rea_binary_session` for readiness and re-trying one cheap call (`rea_address_name`).

## Quick start

```
mcp({ connect: "rea" })
mcp({ tool: "rea_open_binary", args: { path: "E:/Github/SV2/adapter/dwmapi.dll" } })
mcp({ tool: "rea_procedure_callers", args: { procedure: "sv_project_undo" } })
mcp({ tool: "rea_batch_decompile", args: { addresses: ["0x140f4a640", "0x140f4a4b0"] } })
```

Session lifecycle: `rea_binary_session` reports target/provider/analysis status;
`rea_close_binary` drains and discards; `rea_export_evidence_bundle` persists annotations.

## Methodology fit

Use REA as the *decompiler tier* behind the same verification discipline the other skills
mandate: a decompiler claim (pseudo-code) is a hypothesis; the ground truth remains live-host
state verification (`sv2-native-api-parity` gate pattern) and RTTI/layout cross-validation
(`sv2-re-memory-layout`). Never promote a decompiled name into `sdk/backend/live/sv_live.c` without the
live-host roundtrip.
