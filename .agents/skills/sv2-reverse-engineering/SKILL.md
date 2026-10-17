---
name: sv2-reverse-engineering
description: Reverse-engineer Synthesizer V Studio 2 Pro internal binary, C++ vtables, method invokers, or calling conventions from the unpacked PE image. Use when locating native engine function VAs or inspecting host structures.
---

# Synthesizer V Studio 2 Reverse Engineering Workflow

Use this workflow to locate, disassemble, and analyze C++ virtual tables, closure invokers, and native business functions inside Synthesizer V Studio 2 Pro (build 131585, x86_64).

## Binary Conventions & Ground Truth

- **Fixed Base Address**: `0x140000000`. The binary has NO ASLR (`IMAGE_DLLCHARACTERISTICS_DYNAMIC_BASE` disabled). Every virtual address (VA) is constant across all instances and runs.
- **Analysis Target**: Always analyze `captures/synthv-unpacked-fixed.exe` (46.9MB unpacked image, `file offset == RVA - 0x140000000`). The disk binary `synthv-studio.exe` is packed.
- **Avoid Full Ghidra Headless Decompile**: Section alignment gaps cause Ghidra's CFG simplification to hang in an infinite loop. Use linear Capstone scripts in `tools/`.

## Disassembly Toolchain

Interactive alternative: the REA MCP server (Ghidra-backed) offers xrefs, decompilation, and
persistent annotation — see `sv2-rea-mcp`. It works well on small artifacts (DLLs), but the full
98 MB unpacked image outlasts its auto-analysis window, so for the host image keep using the
Capstone scripts below.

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
- `0x140a0b4f0`: Universal `unwrap(wrapper, 0, typekeyA, typekeyB)`
- `0x1409e5710`: `host_operator_new(size_t size)`
- `0x1409e598c`: `host_operator_delete(void* ptr)`
- `0x140f08af0`: Meyer's Singleton TLS accessor

### 4. Global Anchor Root
- `0x14191CB80`: Top-level document tree root.
  `hdr = [0x14191CB80]; node = [hdr + 8]; doc = [node + 0x28]; project = [doc + 0x2718];`
- `0x14191CD28`: Top-level `Application` instance pointer.
  `app = [0x14191CD28]; installedVoices = [app + 0xa8]; voiceCount = [app + 0xb4];`
