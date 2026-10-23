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
                 └── JuceArrayHeader<PropertyEntry> (24 bytes per entry)
                      ├── +0x00: interned Identifier/String name
                      ├── +0x08: Var.tag (METHOD = 0x1415c0dd0)
                      └── +0x10: Var.value -> NativeCallableHolder (64 bytes)
                           ├── +0x00: inline storage (56 bytes)
                           └── +0x38: target pointer -> method closure
                                ├── +0x00: closure operation table
                                └── +0x08: borrowed environment pointer
```

Build131585 correction: `0x140f360e0` constructs the METHOD Var and native
callable holder; its former `LuaUserdataFactory_alloc64` name was wrong.
`0x140f43900` forwards property insertion to `0x140f2dc40`, which copies the
key and complete Var. Actual Lua userdata creation is `0x140b831a0`:
`0x140e56b00(state,16)` followed by an owned Var move and `__gc=0x140b82b00`.
Complete-function byte evidence and lifetime models are indexed by
`docs/NATIVE_DATA_MODELS.md`. Do not infer these layouts from historical names.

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
- A closure table is installed in a callable target; its owning holder has the
  target pointer at `+0x38`. Follow the actual register flow into `0x140f360e0`.
- `call 0x140f43900`: Inserts a retained key and Var into the native property array.

### 3. Decompile the Invoker Thunk (Closure Vtable Slot 2)
The callable target has its closure operation table at `+0x00`:
- `slot 0 (+0x00)`: clone / copy constructor
- `slot 2 (+0x10)`: **Invoker entry**
- `slot 4 (+0x20)`: destroy target; flag distinguishes inline from allocated target

Other slots need their own consumers; slot 1 is not the deleting-destructor
slot. A PropertyEntry's `+0x08` is a Var type-operation table, not this table.

Read slot 2 (`[closure_vtable + 0x10]`) to find the invoker VA, then disassemble it:
```bash
python -X utf8 tools/disas_function.py captures/synthv-unpacked-fixed.exe --at <InvokerVA>=invoker_entry --out captures/f-inv.json
```

### 4. Analyze Invoker Responsibilities
Separate a direct call target from an indirect operand before naming a BODY.
`refreshSidePanel`'s `call [rax+40h]` is a virtual slot displacement, not BODY
address `0x40`; its business logic remains in the invoker. Verify the complete
slot-2 instructions and original bytes. The extractor records such inline
invokers explicitly. Arity recovery also needs the actual register flow:
`MOVSXD RBX, DWORD [context+10h]` followed by `CMP EBX`, or a harmless intervening
`LEA RCX, [...]`, must not become an unknown/default fixed count. See
`tools/extract_structured_bindings_ida.py` and the independent raw-byte checks in
`tools/verify_remaining_catalogue.py`.

Follow slot 2 into the BODY: the verified read closures adjust RCX by +8
before forwarding, so the two entry points have different first-argument
roles. Common model BODY phases are listed below; verify the selected method
rather than assuming every factory or closure follows this pattern.

1. **Arity Validation**: recover inclusive bounds from the BODY. Some methods
   accept a range, including `SV.create` and `Automation.remove`; the catalogue
   alone does not prove a fixed count. A fixed-count branch can look like:
   ```asm
   mov edi, dword ptr [r8 + 0x10]   ;実参个数 (nargs)
   cmp edi, EXPECTED_ARITY
   je .passed
   call 0x140bcb9e0                 ; formats: "_ argument(s) expected, got _."
   call qword ptr [env + 0x38]      ; reports error to script engine
   ```

2. **Self-Object Resolution & Type Checking**:
   ```asm
   mov rax, qword ptr [r8]          ; CallContext.self -> Var*
   lea rcx, [rax + 8]              ; address of Var.value
   mov rax, qword ptr [rax]         ; Var.tag is the conversion table
   mov rdx, [rax + 0x38]           ; getObject operation
   call rdx                       ; returns a reference-counted object
   ; SV_VA_DYNAMIC_CAST: (object, 0, sourceTD, targetTD, 0)
   ; wrapper: JEFUHNTJ source in R8 -> MIDUYS target in R9
   ; SV_VA_BINDING_UNWRAP separately resolves __ptr__ to raw NestedObject
   ; a second dynamic_cast selects the required raw model class
   test rax, rax
   je .type_mismatch_error          ; raises "'Class' object expected"
   ```
   This is the verified model-getter BODY pattern; follow the selected method's
   complete instructions. Flag0 handles a valid object's type mismatch, not
   invalid/stale RTTI. Types and function declarations are centralized in
   `sdk/backend/live/sv_layout.h`; see [C ABI revalidation](../../../docs/C_ABI_REVALIDATION.md).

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

### Example D: Correcting a Misidentified Native Entry Point (UndoManager undo/redo)

Real case: `sv_project_undo` called `0x140f48970`, reported `undone: true`, but the host never
rolled anything back. This is the full workflow that found the real functions — keep it as the
template whenever a suspected VA "succeeds without effect".

#### Step 0 — State the verification criterion first

A VA that returns success without observable effect is worse than one that crashes: nothing forces
you to look. Decide up front that the criterion is a **state change on the live host** (pitch
reverts after undo, reapplies after redo), never a returned `al`. Leaf functions frequently never
touch `al`, so the caller reads leftover garbage as `true` — exactly what happened here.

#### Step 1 — Direct xref scan (is it called directly at all?)

Scan the whole image for `E8/E9` rel32 branches targeting the VA:

```python
import struct
import numpy as np
data = open('captures/synthv-unpacked-fixed.exe','rb').read()
BASE = 0x140000000
arr = np.frombuffer(data, dtype=np.uint8)
cand = np.where((arr[:-4] == 0xE8) | (arr[:-4] == 0xE9))[0]
for t in (0x140f48970, 0x140f488a0):
    hits = [hex(BASE + int(i)) for i in cand
            if BASE + int(i) + 5 + struct.unpack_from('<i', data, int(i) + 1)[0] == t]
    print(hex(t), hits)   # -> both empty for 0x140f48970
```

No callers means the function is reached **virtually** (vtable slot) or the VA is simply wrong.
Either way, stop disassembling the callee — it cannot tell you which object it belongs to.

#### Step 2 — Pointer scan (which vtable, if any, holds it?)

Search the image for the VA as 8-byte little-endian; hits in `.rdata` are vtable slots:

```python
import struct
data = open('captures/synthv-unpacked-fixed.exe','rb').read()
for t in (0x140f48970, 0x140f488a0):
    pat = struct.pack('<Q', t); i = 0; hits = []
    while True:
        i = data.find(pat, i)
        if i < 0: break
        hits.append(hex(0x140000000 + i)); i += 1
    print(hex(t), hits)   # 0x140f48970 -> vtables 0x1415c7440 / 0x1415c7528
```

0x140f48970 did sit in two vtables — but of an **unrelated action-set class**. Dead end, and a
*proven* dead end: cheap scans eliminating wrong guesses are progress. The thunk shape confirms
it: `add rcx, -0x10; mov dl, 1; jmp ...` adjusts `this` to a different base subobject, which is
never what a plain `UndoManager::undo(manager)` call looks like.

In hindsight this dead end was avoidable in one step: run the pointer-scan hits through the RTTI
`vtable[-1]` classifier from `sv2-re-memory-layout` §4 — `0x1415c7440`/`0x1415c7528` have a
code pointer (not a COL) in front of them, i.e. they are interior slices of a thunk array, not
vtable starts at all. **Always classify pointer-scan hits before reasoning about class ownership.**

#### Step 3 — Trace a producer chain you already trust

Instead of guessing which object consumes undo, follow a chain that is known to *produce* undo
records end-to-end: `NoteGroup::commitUndo (0x140c104f0)`. Its disassembly shows it building a
0x2c0-byte note-snapshot action and handing it to `group->vtable[slot 7]`. Resolve that slot on a
live group (`*(void**)grp` = `0x14159dcc0`, slot 7 = `0x140d9b2b0`) and disassemble:

1. `0x140d9b2b0`: loads `project = [group + 0x28]`, tail-jumps to `[project_vt + 0x38]` (slot 7).
2. Project vtable slot 7 = `0x140d9aa40` (`Project::perform`): forwards the action to `[proj + 0x38]`.

That single chain proves two facts at once: **`proj + 0x38` is the juce::UndoManager**, and
**`0x140f48f30` is `UndoManager::perform`**.

#### Step 4 — Derive the object layout from perform's field accesses

`0x140f48f30` reads/writes a consistent set of offsets; read them off directly:

```text
UndoManager (at project + 0x38):
  +0x50  transactions array (ptr)
  +0x5c  transaction count
  +0x58  capacity
  +0x84  nextIndex (undo/redo cursor)
  +0x88  newTransaction flag
  +0x89  isInsideUndoRedoCall flag
```

Cross-check against `Project::newUndoRecord (0x140d9a9f0)`: it only writes `[mgr+0x88] = 1` and
swaps `[mgr+0x70]` — exactly a "start a new transaction on next action" flag flip. Consistent.

#### Step 5 — Scan the class's translation unit for the undo/redo pair

Member functions of one class cluster in one TU. Split the region around `perform` into
functions at `int3` padding and keep the ones that read `+0x84` and write `+0x89`:

```python
import capstone
data = open('captures/synthv-unpacked-fixed.exe','rb').read()
cs = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)
BASE = 0x140000000
lo, hi = 0x140f48000, 0x140f4c000
start, txt, seen = None, [], False
for i in cs.disasm(data[lo-BASE:hi-BASE], lo):
    if i.mnemonic == 'int3':
        start, seen = None, False; continue
    if start is None:
        start, txt = i.address, []
    txt.append(f"{i.mnemonic} {i.op_str}")
    if not seen and any('+ 0x84]' in t or '+ 0x89]' in t for t in txt):
        seen = True
        print(hex(start))
```

This prints 7 hits (perform, undo, redo, canUndo/canRedo, and two helpers). Disassemble each
short one and keep the pair that also sets the reentrancy flag via `lea r14, [mgr + 0x89]` /
`mov byte ptr [r14], 1` — a plain literal scan for `+0x89]` misses this, because the write goes
through the pre-computed pointer. Survivors: `0x140f4a4b0` and `0x140f4a640`.

#### Step 6 — Identify undo vs redo by control flow, not by name

Both take the manager in `rcx` and return `bool` in `al`:

- `0x140f4a640` = **undo**: iterates actions of transaction `[mgr+0x84]-1` **in reverse**, calls
  action vtable slot 1 (`undo`), then **decrements** `nextIndex`.
- `0x140f4a4b0` = **redo**: iterates **forward**, calls action vtable slot 2 (`perform`), then
  **increments** `nextIndex`.

Direction of iteration + inc/dec of the cursor is decisive; addresses carry no names.

#### Step 7 — Verify against live state, on the right thread

`set pitch 72 -> undo -> read back old value -> redo -> read back 72` — that roundtrip is the only
accepted proof (implemented as gate 5 of `sdk/tests/verify_parity.py`). Both calls must be
dispatched via `sv_run_on_main_thread`; called from the RPC thread they corrupt the transaction
stack silently.

#### Transferable lessons

- No direct xrefs + present in `.rdata` => vtable slot; the *object* passed in `rcx` decides
  whether it is your class's method. Never conclude from the VA alone.
- A `this`-adjusting thunk (`add rcx, -0x10`) always means the VA serves a secondary base of a
  different class.
- Derive layout from one function you trust, then use the layout offsets as a search key over
  the whole TU — that finds sibling methods without any symbol names.


## Deliverable Checklist
- [ ] Method name and interned symbol VA confirmed.
- [ ] Inclusive arity bounds extracted; fixed count only where proven.
- [ ] Argument types and acceptable ranges identified.
- [ ] Underlying C++ business function VA or vtable slot mapped.
- [ ] Clean C ABI function prototype documented for SDK integration.
