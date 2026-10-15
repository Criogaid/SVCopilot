---
name: sv2-re-fault-localization
description: Diagnose, capture, and pinpoint crashes, access violations, and MSVC C++ exceptions (0xE06D7363) inside the Synthesizer V host process using in-process Vectored Exception Handlers (VEH) and raw stack unwinding. Use when a host call silently terminates, crashes, or raises unhandled exceptions.
---

# Host Crash Diagnostics & In-Process Exception Unwinding Methodology

Use this methodology when an injected call, script execution, or API invocation causes Synthesizer V Studio 2 Pro to crash silently, exit unexpectedly, or raise unhandled exceptions.

## 1. Exception Code Taxonomy

Inside the host process, exceptions primarily fall into two categories:

| Exception Code | Hex | Meaning | Root Cause Patterns |
|---|---|---|---|
| `EXCEPTION_ACCESS_VIOLATION` | `0xC0000005` | Read/Write to invalid address | Uninitialized heap pointers, dereferencing `NULL`, or jumping to unmapped vtables. |
| `MSVC_CPP_EXCEPTION` | `0xE06D7363` | `throw` in host C++ or Lua | Input validation failure, unhandled Lua script error, or out-of-bounds container access. |

## 2. In-Process VEH (Vectored Exception Handler) Pattern

Standard Frida `Process.setExceptionHandler` often fails to report exceptions occurring within native C++ calls. Install an in-process VEH via `kernel32!AddVectoredExceptionHandler` to intercept exceptions before any SEH frame unwinds:

```javascript
const faults = [];
function rp(p){ try { return p.readPointer(); } catch(e){ return null; } }

const VEH = new NativeCallback(function (info) {
  try {
    const er = rp(info); // PEXCEPTION_RECORD
    if (!er) return 0;
    const code = er.readU32();
    
    const ctx = rp(info.add(8)); // PCONTEXT
    const rip = ctx ? rp(ctx.add(0xF8)) : null; // x64 Rip
    const rsp = ctx ? rp(ctx.add(0x98)) : null; // x64 Rsp
    
    // Stack Scan: find all return addresses landing in the engine image [0x140000000, 0x142000000)
    let callStack = [];
    if (rsp) {
      for (let i = 0; i < 200; i++) {
        const v = rp(rsp.add(i * 8));
        if (v && v.compare(ptr('0x140000000')) >= 0 && v.compare(ptr('0x142000000')) < 0) {
          callStack.push(v.toString(16));
        }
      }
    }
    
    faults.push({
      code: '0x' + code.toString(16),
      rip: rip ? rip.toString(16) : null,
      callStack: callStack.slice(0, 20)
    });
  } catch (e) {}
  return 0; // EXCEPTION_CONTINUE_SEARCH
}, 'uint', ['pointer']);

const AddVEH = new NativeFunction(
  Process.getModuleByName('kernel32.dll').getExportByName('AddVectoredExceptionHandler'),
  'pointer', ['uint', 'pointer']
);
AddVEH(1, VEH); // First handler
```

## 3. Dissecting MSVC C++ Exceptions (`0xE06D7363`)

When code is `0xE06D7363`, inspect `EXCEPTION_RECORD.ExceptionInformation`:
- `info[0]`: Magic constant (`0x19930520`)
- `info[1]`: Pointer to thrown C++ object
- `info[2]`: Pointer to `ThrowInfo` structure

To extract the demangled exception type name from `ThrowInfo`:
```javascript
const throwInfo = rp(er.add(0x20).add(8)); // ExceptionInformation[2]
if (throwInfo) {
  // CatchableTypeArray RVA at +0x0C
  const ctaRVA = throwInfo.add(0x0C).readU32();
  const ctaPtr = ptr('0x140000000').add(ctaRVA);
  const firstTypeRVA = ctaPtr.add(4).readU32();
  const typePtr = ptr('0x140000000').add(firstTypeRVA);
  const descRVA = typePtr.add(4).readU32();
  const typeDesc = ptr('0x140000000').add(descRVA);
  const typeName = typeDesc.add(0x10).readCString();
  console.log("C++ Exception Type:", typeName);
}
```

## 4. Reconstructing the Execution Failure Chain

Once the call stack addresses are logged:
1. Deduplicate consecutive identical addresses to identify caller frames.
2. Disassemble backwards from the top caller frame:
   ```bash
   python -X utf8 tools/disas_function.py captures/synthv-unpacked-fixed.exe --at <CallerVA>=faulting_frame --out captures/f-fault.json
   ```
3. Locate the condition immediately preceding the call:
   - Check if an `unwrap` failed (e.g. `test rax, rax; je error_label`).
   - Check if a pointer was dereferenced before validation.
   - Check if an argument index was out of bounds.

## 5. Common Root Causes in Synthesizer V

- **Dirty Heap Memory in Host Objects**:
  `host_operator_new` (`0x1409e5710`) does not zero memory. Structs with optional fields (like `env + 0x78` observer) must be explicitly cleared with `writePointer(ptr(0))`.
- **Thread Affinity Violations**:
  Calling methods that access the JUCE GUI hierarchy or the document `UndoManager` from a worker thread results in unhandled C++ exceptions.
- **Unwrapped Type Key Mismatches**:
  Passing an unwrapped raw object to an invoker expecting a handle (or vice versa) triggers the throwing unwrap helper `0x140a0b710`.

## Complete Runnable Examples

### Example A: Capture Exception Code, Thrown Object, and RTTI Name in One Command
```bash
python -X utf8 - <<'EOF'
import frida, time, json
pid = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes() if p.name == "synthv-studio.exe"][0]
s = frida.attach(pid)
sc = s.create_script(r"""
function rp(p){ try { return p.readPointer(); } catch(e){ return null; } }
const captured = [];
const VEH = new NativeCallback(function (info) {
  try {
    const er = rp(info);
    const code = er ? er.readU32() : 0;
    if (code === 0xE06D7363) {
      const throwInfo = rp(er.add(0x20).add(8));
      const ctaRVA = throwInfo.add(0x0C).readU32();
      const ctaPtr = ptr('0x140000000').add(ctaRVA);
      const firstTypeRVA = ctaPtr.add(4).readU32();
      const typePtr = ptr('0x140000000').add(firstTypeRVA);
      const descRVA = typePtr.add(4).readU32();
      const typeDesc = ptr('0x140000000').add(descRVA);
      const typeName = typeDesc.add(0x10).readCString();
      captured.push({code: '0x' + code.toString(16), type: typeName});
    }
  } catch (e) { captured.push({err: '' + e}); }
  return 0;
}, 'uint', ['pointer']);
const AddVEH = new NativeFunction(
  Process.findModuleByName('kernel32.dll').getExportByName('AddVectoredExceptionHandler'),
  'pointer', ['uint', 'pointer']
);
AddVEH(1, VEH);
rpc.exports = { getCaptured: function() { return captured; } };
""")
sc.load()
time.sleep(2)
print("[*] Captured exceptions:", sc.exports_sync.get_captured())
s.detach()
EOF
```

### Example B: Unwind Engine Call Stack on Exception
```bash
python -X utf8 - <<'EOF'
import frida, time, json
pid = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes() if p.name == "synthv-studio.exe"][0]
s = frida.attach(pid)
sc = s.create_script(r"""
function rp(p){ try { return p.readPointer(); } catch(e){ return null; } }
let stackFrames = [];
const VEH = new NativeCallback(function (info) {
  try {
    const ctx = rp(info.add(8));
    const rsp = ctx ? rp(ctx.add(0x98)) : null; // x64 RSP
    if (rsp) {
      for (let i = 0; i < 150; i++) {
        const v = rp(rsp.add(i * 8));
        // Filter for return addresses landing inside the engine executable image
        if (v && v.compare(ptr('0x140000000')) >= 0 && v.compare(ptr('0x142000000')) < 0) {
          stackFrames.push(v.toString(16));
        }
      }
    }
  } catch(e) {}
  return 0;
}, 'uint', ['pointer']);
const AddVEH = new NativeFunction(
  Process.findModuleByName('kernel32.dll').getExportByName('AddVectoredExceptionHandler'),
  'pointer', ['uint', 'pointer']
);
AddVEH(1, VEH);
rpc.exports = { getFrames: function() { return stackFrames; } };
""")
sc.load()
time.sleep(2)
frames = sc.exports_sync.get_frames()
# Deduplicate preserving order
seen = set()
clean_frames = [f for f in frames if not (f in seen or seen.add(f))]
print("[*] Unwound Engine Call Stack Frames:")
for idx, f in enumerate(clean_frames):
    print(f"  [{idx:02d}] 0x{f}")
s.detach()
EOF
```


## 7. Worked Case: Intermittent Startup Null-Deref (0x140b59cd6)

Symptom: a Frida script adding a `NoteGroupReference` crashed the host on roughly half of the
runs against a *freshly launched* host, always as `frida.TransportError: the connection is closed`
at `sc.load()`. The full dissection, in the order the steps were actually taken:

### Step 1 — Capture the fault before the channel dies

For a plain access violation, `Process.setExceptionHandler` lives long enough to emit one message;
no VEH needed:

```javascript
Process.setExceptionHandler(function (d) {
  send({fault: d.type, pc: d.context.pc.toString(),
        mem: d.memory ? [d.memory.operation, d.memory.address.toString()] : null,
        bt: Thread.backtrace(d.context, Backtracer.FUZZY).slice(0, 10).map(String)});
  return false; // let it die; the data is already out
});
```

Result: `access-violation`, pc `0x140b59cd6`, memory `['read', '0x270']`.

**Read the faulting address like this**: a read at a small constant like `0x270` means the base
register itself was NULL — a large-but-wrong heap pointer would produce a 0x...7ffb-style or
random-looking address instead. So somewhere a NULL `this` reached `mov rax, [rcx + 0x270]`.

### Step 2 — Recover the function start from pc

Disassembling exactly at the pc fails (it can land mid-instruction). Walk back to the `int3`
padding boundary instead:

```python
data = open('captures/synthv-unpacked-fixed.exe','rb').read()
off = 0x140b59cd6 - 0x140000000
s = off
while not (data[s-1] == 0xCC and data[s] != 0xCC):
    s -= 1
print(hex(0x140000000 + s))   # -> 0x140b59cb0
```

The function then reads `mov rax, [rcx + 0x270]; mov rdi, [rax + 0x200]; ...` with rcx == NULL:
the method was **invoked on a NULL object**. The crash site is the symptom; the cause is whoever
passed NULL — always walk one frame up.

### Step 3 — Find the caller and verify it statically (never trust FUZZY backtraces)

Backtrace frame #1 was `0x140a8153e`; the deeper frames were garbage (FUZZY unwinding guesses).
Recover that function the same way and read the instructions before the call site:

```asm
cmp  r15d, dword ptr [r14 + 0x3c]   ; r15d = computed sibling index, [r14+0x3c] = count
jae  0x140a81533                    ; index out of range ->
mov  rsi, [rax + rcx*8]             ;   sibling = items[index]  (items at +0x30)
jmp  ...
0x140a81533:
xor  r14d, r14d                     ;   fallback path sets the item pointer to NULL
mov  rcx, rsi
call 0x140b59cb0                    ; <-- crashes: callee gets the NULL item as this
```

Interpretation: this is a UI-tree listener reacting to the newly added group reference. It looks
up the per-track lane UI item in a sibling array; the computed index fell past the count, the
fallback produced NULL, and the listener method dereferenced it. Working hypothesis: the host
has not built that lane item yet (asynchronous arrangement UI construction).

### Step 4 — Falsify the cheap hypothesis first (threading)

Before accepting "async UI", kill the obvious alternative: dispatch the exact same Lua call onto
the GUI thread via `sv_run_on_main_thread`. Identical fault at the identical pc => thread
affinity is NOT the cause. One experiment, one eliminated theory — do this before building any
timing workaround, or you will ship a sleep for a race you never had.

### Step 5 — Bracket the timing empirically

Each probe needs a *fresh* host (kill, relaunch, wait N seconds, run the call once); a warm host
carries no timing information:

```bash
for d in 15 25; do
  powershell -NoProfile -Command "Stop-Process -Name synthv-studio -Force; Start-Sleep 3"
  python -X utf8 probe.py $d   # waits $d s after launch, then runs addGroupReference once
done
```

Observed: ~8–10 s after launch -> crash; 15 s, 25 s, 45 s -> clean. So the threshold lies between
10 s and 15 s on this machine. CPU% never settles during warm-up (one core stays busy), so there
is no passive readiness signal to poll — only process age is meaningful.

### Step 6 — Turn the bracket into a deterministic gate

```python
def host_age_s():
    cmd = "((Get-Date) - (Get-Process synthv-studio | Select-Object -First 1).StartTime).TotalSeconds"
    out = subprocess.run(["powershell","-NoProfile","-Command",cmd],
                         capture_output=True, text=True).stdout.strip()
    return float(out) if out else 0.0
```

Wait until `host_age_s() >= HOST_WARMUP_S` (threshold 10–15 s + margin => 20 s). A host that was
already running passes instantly — the gate is free on warm hosts. Implemented in
`sdk/tests/verify_parity.py` (`ensure_host_running`).

### Transferable lessons

- `read of 0x270` == NULL base register; find who supplied it, one frame up.
- FUZZY backtraces: trust frame #1, verify the rest statically before acting on them.
- The bounds-check pattern `cmp idx, [obj+0x3c]; jae fallback; xor reg,reg` is the host's standard
  "index out of range yields NULL" idiom — when you see it, the caller fed a stale/bad index.
- Timing bugs need fresh-process probes; repeated probes on one warm process only measure noise.
