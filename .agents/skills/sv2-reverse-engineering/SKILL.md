---
name: sv2-reverse-engineering
description: Reverse-engineer Synthesizer V Studio 2 Pro internal binary, C++ vtables, method invokers, or calling conventions from the unpacked PE image. Use when locating native engine function VAs or inspecting host structures.
---

# Synthesizer V Studio 2 Reverse Engineering Workflow

Use this workflow to locate, disassemble, and analyze C++ virtual tables, closure invokers, and native business functions inside Synthesizer V Studio 2 Pro (build 131585, x86_64).

## Binary Conventions & Ground Truth

- **Fixed Base Address**: `0x140000000`. The binary has NO ASLR (`IMAGE_DLLCHARACTERISTICS_DYNAMIC_BASE` disabled). Every virtual address (VA) is constant across all instances and runs.
- **Analysis Target**: Analyze `captures/synthv-unpacked-fixed.exe`: file offset equals RVA, and RVA equals VA minus `0x140000000`. The installed `synthv-studio.exe` is packed.
- **Authoritative Database**: Use IDA MCP with `captures/synthv-unpacked-fixed.exe.i64`. Inherited names/types and function bounds need evidence; check actual caller registers and PE runtime-function boundaries when they conflict. See [artifact verification](../../../docs/ARTIFACT_VERIFICATION.md) and the RTTI boundary correction in [C ABI revalidation](../../../docs/C_ABI_REVALIDATION.md).
- **Avoid Full Ghidra Headless Decompile**: Section alignment gaps cause Ghidra's CFG simplification to hang in an infinite loop. Use linear Capstone scripts in `tools/`.

## Disassembly Toolchain

Use the authoritative IDA database for host xrefs, decompilation and durable
annotations. Save and verify annotation batches. Capstone scripts below provide
bounded instruction analysis against the original bytes. For small artifacts
such as DLLs, the REA MCP server is another option; see `sv2-rea-mcp`.

Disassemble any function by fixed VA:
```bash
python -X utf8 tools/disas_function.py captures/synthv-unpacked-fixed.exe --at <VA>=<func_name> --out captures/f-<name>.json
```
Example:
```bash
python -X utf8 tools/disas_function.py captures/synthv-unpacked-fixed.exe --at 0x140bbc310=note_setPitch --out captures/f-nsp.json
```

## Internal Architecture & Calling Conventions

### 1. Method Binding Entry (24 bytes / 0x18)
Every Lua/script-exposed method is registered via a 24-byte struct:
- `+0x00`: `Identifier*` (interned name from `0x140eee270`)
- `+0x08`: `MethodClosureVtable*` (closure vtable pointer)
- `+0x10`: `void* closure_payload` (shared per-class payload instance)

### 2. Closure Vtable Slots
- `slot 0 (+0x00)`: clone / copy closure
- `slot 1 (+0x08)`: destructor
- `slot 2 (+0x10)`: **Invoker thunk** (e.g. `0x140bbc310` for `Note.setPitch`)

### 3. Core Engine Helper VAs
- `0x140805450`: `juce::String` constructor from narrow bytes (safe for ASCII method names, not UTF-8 input).
- `0x1408059A0`: byte-preserving UTF-8 String constructor; `0x140709960`: String reference release. See artifact ledger §18.17.
- Native STRING vars require a host-allocated reference-counted buffer, not a borrowed C string. `sv_thunk_invoke` owns argument conversion on the main thread.
- `0x140eee270`: `IdentifierPool::intern` (binary search symbol table with atomic refcount)
- `0x140bcb9e0`: Common arity validator (`format: "_ argument(s) expected, got _."`)
- `SV_VA_DYNAMIC_CAST` (`0x140a0b4f0`): Win64 `void*(object, int vf_delta, sourceTD*, targetTD*, int is_reference)`. R8 is source, R9 target; flag0 returns NULL for a valid object's type mismatch and does not make stale/invalid RTTI safe. Wrapper casts use `SV_TD_JEFUHNTJ` source → `SV_TD_MIDUYS` target. Raw-model lookup is the separate `SV_VA_BINDING_UNWRAP` path; follow `sv_thunk_probe_wrapper` and the central declarations in `sdk/backend/live/sv_layout.h`.
- `0x1409e5710`: `host_operator_new(size_t size)`
- `0x1409e598c`: `host_operator_delete(void* ptr)`
- `0x140f08af0`: Meyer's Singleton TLS accessor

### 4. Global Anchor Root
- `0x14191CB80`: Top-level document tree root.
  `hdr = [0x14191CB80]; node = [hdr + 8]; doc = [node + 0x28]; project = [doc + 0x2718];`
- `0x14191CD28`: ProductRegistry pointer (historical name `Application`). Its +0xA8/+0xB4 container holds 280-byte product records; it is not an installed-voice list. The separate VoiceDbManager at slot `0x14191CC38` owns local version objects; verified enumeration selects initialized preferred versions under its lock. Neither an empty registry/manager nor project bindings prove installation or activation. Follow [voice management](../sv2-voice-management/SKILL.md) and current inventory evidence in `docs/PROGRESS.md`; do not invoke authentication/cache operations as getters.
