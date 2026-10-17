# REVERSE ENGINEERING TOOLCHAIN

## OVERVIEW
Maintains reverse engineering scripts, memory carvers, Capstone-based disassemblers, and domain format inspectors for Synthesizer V Studio 2 Pro.

## WHERE TO LOOK
| Task | Script / Path | Notes |
| --- | --- | --- |
| Linear disassembly of VA | `disas_function.py` | Takes `--at <VA>=<name>`, decodes RIP-relative LEAs & strings |
| Analyze C++ registration helpers | `analyze_core_helpers.py` | Disassembles & verifies 5 core primitives |
| Extract 21 hidden APIs | `extract_all_21_hidden_apis.py` | Maps C entries, invokers, and arg counts to JSON |
| Extract full class hierarchy | `extract_full_class_hierarchy.py` | Maps 11 classes, methods, vtables, and direct C entries |
| Scan closure vtables (699 tables) | `scan_vtables.py`, `trace_closure_tables.py` | Locates clone-thunks and vtable entries |
| Memory dump & PE reconstruction | `memdump.ps1`, `carve_pe_from_dump.py` | MiniDumpWriteDump capture & PE section alignment |
| Dynamic Frida hooks | `frida_hook_probe.py` | Runtime interceptor for events and methods |
| Voice transaction chain capture | `voice_tx_probe.py` | Hooks set_database_desc/setVoice/undo chain; memory-buffer + stop-flag, no File API (cwd trap) |
| Acoustic slot bit probe | `voice_bits_probe.py` | Raw U32 bits at ref+0xF0/F4/170/18C around an RPC set; NaN-default fidelity check |
| Domain format inspection | `inspect_pe.py`, `inspect_dnni.py`, `inspect_svp.py` | Parsers for headers, chunks, and JSON models |
| Audio recording loopback | `wasapi_recorder.py` | Non-intrusive WASAPI loopback audio & F0 extractor |

## CONVENTIONS
- **CLI Encoding**: Always run Python scripts with `python -X utf8 <script>.py` to handle UTF-8 console and JSON streams on Windows.
- **Output Destination**: Extraction and disassembly scripts output JSON artifacts directly into `../captures/` or `captures/`.

## ANTI-PATTERNS
- **Never invoke Ghidra headless decompiler on the full unpacked PE**: The section gap (`0x1411fac0c`) causes `decompile.exe` CFG simplification to spin indefinitely at 100% CPU. Use `disas_function.py`.
- **Never hardcode dynamic base adjustments**: Use the fixed constant `BASE = 0x140000000`.
- **Never mutate unpacked PE headers manually**: Use `carve_pe_from_dump.py` or `fix_pe_rawptrs.py` to maintain section alignment.
