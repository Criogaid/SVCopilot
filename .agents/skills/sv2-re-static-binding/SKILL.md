---
name: sv2-re-static-binding
description: Reverse-engineer host API registration tables, closure vtables, and parameter invokers from the unpacked Synthesizer V binary. Use when mapping a script-facing method name to its native C/C++ implementation, arity constraints, and parameter validation rules.
---

# Static API Binding & Invoker Reverse Engineering Methodology

Use this methodology when discovering how any host-exposed method (whether documented, internal, or hidden) is bound to the script engine, how its arguments are validated, and where its real C++ business logic resides.

## Architectural Model

Synthesizer V Studio 2 Pro binds C++ member functions to scripting environments (Lua/JS) via a standardized, uniform closure architecture:

```text
String Literal in .rdata (e.g. "setPitch")
  └── 0x140805450 (juce::String constructor)
       └── 0x140eee270 (IdentifierPool::intern) -> Identifier*
            └── 0x140f43900 (ClassRegistry::registerMethod)
                 └── std::vector<BindingEntry> (24 bytes per entry)
                      ├── +0x00: Identifier* name
                      ├── +0x08: MethodClosureVtable* vtable
                      └── +0x10: void* closure_payload
```

## Step-by-Step Reverse Engineering Procedure

### 1. Locate the Method Name in `.rdata`
Find the string literal in the binary and search for RIP-relative `lea rdx, [rip + ...]` referencing it:
```python
import struct
data = open('captures/synthv-unpacked-fixed.exe', 'rb').read()
BASE = 0x140000000
name_bytes = b"myMethodName\x00"
str_off = data.find(name_bytes)
str_va = BASE + str_off

# Search lea rdx, [rip + disp] targeting str_va
for i in range(len(data) - 7):
    if data[i] == 0x48 and data[i+1] == 0x8D and data[i+2] == 0x15: # lea rdx, [rip+disp]
        disp = struct.unpack('<i', data[i+3:i+7])[0]
        if (BASE + i + 7 + disp) == str_va:
            print("String referenced at VA:", hex(BASE + i))
```

### 2. Disassemble the Registration Function
From the reference point, disassemble backwards to find the function prologue:
```bash
python -X utf8 tools/disas_function.py captures/synthv-unpacked-fixed.exe --at <VA>=register_site --out captures/f-reg.json
```

Verify the registration pattern:
- `call 0x140805450`: Constructs `juce::String` from the C-string.
- `call 0x140eee270`: Interns string into global symbol table.
- `lea r8, [rip + closure_vtable]`: Loads closure vtable pointer (e.g. `0x14159xxxx`).
- `call 0x140f43900`: Pushes the 24-byte entry into the class's method vector.

### 3. Decompile the Invoker Thunk (Closure Vtable Slot 2)
The closure vtable at `+0x08` has a fixed layout:
- `slot 0 (+0x00)`: clone / copy constructor
- `slot 1 (+0x08)`: destructor
- `slot 2 (+0x10)`: **Invoker entry**

Read slot 2 (`[closure_vtable + 0x10]`) to find the invoker VA, then disassemble it:
```bash
python -X utf8 tools/disas_function.py captures/synthv-unpacked-fixed.exe --at <InvokerVA>=invoker_entry --out captures/f-inv.json
```

### 4. Analyze Invoker Responsibilities
The invoker thunk always executes three distinct phases:

1. **Arity Validation**:
   ```asm
   mov edi, dword ptr [r8 + 0x10]   ;実参个数 (nargs)
   cmp edi, EXPECTED_ARITY
   je .passed
   call 0x140bcb9e0                 ; formats: "_ argument(s) expected, got _."
   call qword ptr [env + 0x38]      ; reports error to script engine
   ```

2. **Self-Object Resolution & Type Checking**:
   ```asm
   mov rax, qword ptr [r8]          ; r8 is CallContext*, [r8] is self handle
   call [rax + 0x38]                ; invokes self vtable slot 7
   call 0x140a0b4f0                 ; unwrap(handle, 0, typekeyA, typekeyB)
   test rax, rax
   je .type_mismatch_error          ; raises "'Class' object expected"
   ```

3. **Argument Marshalling & Business Call**:
   Arguments are unpacked from `CallContext->argv` (`[r8 + 8]`):
   - Numbers: unpacked via host float/int unpackers (e.g. SSE scalar loads).
   - Strings: unwrapped as `juce::String*` with refcount adjustments.
   - Tables: traversed with key-lookup loops (`0x140eee270` for keys).
   - Values are bounds-checked (e.g. `cmp eax, 0x7f` for pitch `[0, 127]`).
   - The business routine is executed via virtual call (`payload->vtable[slot]`) or direct call.
   - Returns a `Result` struct at `[rdx]` (`0x1415c0cc0` for void, or type descriptor + value).

## Complete Runnable Examples

### Example A: Locate Method Registration from Method Name in One Command
```bash
python -X utf8 - <<'EOF'
import struct
data = open('captures/synthv-unpacked-fixed.exe', 'rb').read()
BASE = 0x140000000
name = b"setPitch\x00"
off = data.find(name)
str_va = BASE + off
print(f"[*] Found string at VA: {hex(str_va)}")

# Find all 'lea rdx, [rip + disp]' referencing str_va
for i in range(len(data) - 7):
    if data[i] == 0x48 and data[i+1] == 0x8D:
        disp = struct.unpack('<i', data[i+3:i+7])[0]
        va = BASE + i
        if va + 7 + disp == str_va:
            print(f"[*] Referenced by instruction at VA: {hex(va)}")
EOF
```

### Example B: Disassemble and Extract Calls/Strings in One Shot
```bash
# 1. Linear disassembly with Capstone to JSON
python -X utf8 tools/disas_function.py captures/synthv-unpacked-fixed.exe --at 0x140bbc310=note_setPitch --out captures/f-demo.json

# 2. Inspect extracted call targets and string literals immediately
python -X utf8 - <<'EOF'
import json
d = json.load(open('captures/f-demo.json', encoding='utf-8'))['note_setPitch']
print(f"Total instructions: {d['insn_count']}")
print("Top Calls:", d.get('call_target_counts', {}))
print("String Literals:")
for item in d.get('leas', []):
    if item.get('str'):
        print(f"  {item['site']} -> {item['str']}")
EOF
```

### Example C: Inspect Closure Vtable and Read Invoker (Slot 2) Directly
```bash
python -X utf8 - <<'EOF'
import struct
data = open('captures/synthv-unpacked-fixed.exe', 'rb').read()
BASE = 0x140000000
closure_vt = 0x141599d78 # Example closure vtable
slot2_va = struct.unpack('<Q', data[closure_vt - BASE + 16 : closure_vt - BASE + 24])[0]
print(f"[*] Closure vtable: {hex(closure_vt)} -> Slot 2 (Invoker): {hex(slot2_va)}")
EOF
```

## Deliverable Checklist
- [ ] Method name and interned symbol VA confirmed.
- [ ] Exact expected arity (argument count) extracted.
- [ ] Argument types and acceptable ranges identified.
- [ ] Underlying C++ business function VA or vtable slot mapped.
- [ ] Clean C ABI function prototype documented for SDK integration.
