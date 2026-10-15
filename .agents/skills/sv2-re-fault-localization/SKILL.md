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
