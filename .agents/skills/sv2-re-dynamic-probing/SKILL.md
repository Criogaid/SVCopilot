---
name: sv2-re-dynamic-probing
description: Instrument running Synthesizer V processes, trace execution, sniff CallContext structures, and scan heap memory using Frida without human intervention. Use when capturing runtime argument layouts, verifying pointer chains, or inspecting live objects.
---

# Automated In-Process Dynamic Probing & Context Sniffing

Use this methodology to dynamically inspect the live Synthesizer V Studio 2 Pro host process, trace execution paths, capture CallContext parameter encodings, and verify heap structures in a fully unattended manner.

## 1. Zero-Human Frida Attachment Setup

Always attach to the active process dynamically by name or PID without stopping the host:
```python
import frida, time

pid = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes() if p.name == "synthv-studio.exe"][0]
session = frida.attach(pid)
```

## 2. CallContext Sniffing Template

The host engine passes parameters to closure invokers using a standard `CallContext` structure in register `R8`:
- `[R8 + 0x00]`: Pointer to target self object/wrapper
- `[R8 + 0x08]`: Pointer to `argv` array (elements typically 16 bytes each)
- `[R8 + 0x10]`: Integer argument count (`nargs`)

### Interceptor Script Template
```javascript
function rp(p){ try { return p.readPointer(); } catch(e){ return null; } }
function safeStr(p){
  try {
    const s = rp(p);
    return (s && s.compare(ptr('0x10000')) > 0) ? s.readUtf8String(80) : null;
  } catch(e){ return null; }
}

const targetVA = ptr('0x140bbc310'); // Example: Note.setPitch entry
Interceptor.attach(targetVA, {
  onEnter: function(args) {
    const selfObj = args[0]; // rcx
    const resultOut = args[1]; // rdx
    const ctx = args[2]; // r8 = CallContext*
    
    const selfWrapper = rp(ctx);
    const argv = rp(ctx.add(8));
    const nargs = ctx.add(0x10).readS32();
    
    // Dump argv values
    var argsDump = [];
    if (argv && nargs > 0) {
      for (let i = 0; i < Math.min(nargs, 8); i++) {
        // e.g. unpack integer or float
        const tag = rp(argv.add(i * 16));
        const val = argv.add(i * 16 + 8).readPointer();
        argsDump.push({idx: i, tag: tag?tag.toString():null, val: val?val.toString():null});
      }
    }
    
    send({
      target: targetVA.toString(),
      selfWrapper: selfWrapper ? selfWrapper.toString() : null,
      nargs: nargs,
      args: argsDump
    });
    this.resultOut = resultOut;
  },
  onLeave: function(rv) {
    if (this.resultOut) {
      const resVt = rp(this.resultOut);
      send({returnStatus: resVt ? resVt.toString() : null});
    }
  }
});
```

## 3. High-Performance Live Heap Scanning

To find live object instances by vtable pointer or signature without crashing:
```javascript
const targetVt = ptr('0x14159dcc0'); // Target vtable pattern
let matches = [];

Process.enumerateRanges('rw-').forEach(function(r) {
  // Skip huge mapped files or code segment
  if (r.size > 0x10000000) return;
  if (r.base.compare(ptr('0x140000000')) >= 0 && r.base.compare(ptr('0x142000000')) < 0) return;
  
  try {
    Memory.scanSync(r.base, r.size, targetVt.toMatchPattern()).forEach(function(m) {
      const obj = m.address;
      matches.push({address: obj.toString(), range: r.base.toString()});
    });
  } catch(e) {}
});

send({total: matches.length, matches: matches.slice(0, 20)});
```

## 4. UI-Thread Execution Guard
(guard section continues below)

Many host operations (e.g. `UndoManager`, GUI updates, `DocumentModel` sync) **will fault or throw if called from background worker threads**:
- Route calls through `sv_run_on_main_thread` in `dwmapi.dll`.
- Or hook an existing function that executes regularly on the host's UI thread (e.g. `sv_get_current_project` or JUCE message pump) to trigger one-shot probes safely inside the main thread's message loop.

## Complete Runnable Examples

### Example A: Capture CallContext & Intercept Method Invocations in One Command
```bash
python -X utf8 - <<'EOF'
import frida, time, json
pid = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes() if p.name == "synthv-studio.exe"][0]
s = frida.attach(pid)
sc = s.create_script(r"""
function rp(p){try{return p.readPointer();}catch(e){return null;}}
var log = [];
Interceptor.attach(ptr('0x140bbc310'), { // Note.setPitch entry
  onEnter: function(args) {
    if (log.length > 5) return;
    const selfObj = args[0];
    const resultOut = args[1];
    const ctx = args[2];
    log.push({
      rcx: selfObj.toString(),
      selfWrapper: rp(ctx) ? rp(ctx).toString() : null,
      nargs: ctx.add(0x10).readS32()
    });
  }
});
rpc.exports = { pull: function(){ var l = log; log = []; return l; } };
""")
sc.load()
time.sleep(1)
print("[*] Hook armed. Perform action or trigger RPC...")
time.sleep(2)
print("[*] Captured events:", sc.exports_sync.pull())
s.detach()
EOF
```

### Example B: Scan Live Heap for All Allocated Note Objects
```bash
python -X utf8 - <<'EOF'
import frida, time, json
pid = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes() if p.name == "synthv-studio.exe"][0]
s = frida.attach(pid)
sc = s.create_script(r"""
const noteVt = ptr('0x14159ccd0'); // Note closure table vtable
let matches = [];
Process.enumerateRanges('rw-').forEach(function(r) {
  if (r.size > 0x10000000) return;
  if (r.base.compare(ptr('0x140000000')) >= 0 && r.base.compare(ptr('0x142000000')) < 0) return;
  try {
    Memory.scanSync(r.base, r.size, noteVt.toMatchPattern()).forEach(function(m) {
      const obj = m.address;
      try {
        const pitch = obj.add(0x64).readS32();
        if (pitch >= 0 && pitch <= 127) {
          matches.push({addr: obj.toString(), pitch: pitch});
        }
      } catch(e){}
    });
  } catch(e){}
});
send({count: matches.length, sample: matches.slice(0, 5)});
""")
res = []
sc.on('message', lambda m,d: res.append(m.get('payload')))
sc.load(); time.sleep(1); s.detach()
print(json.dumps(res[0], indent=2))
EOF
```

### Example C: Execute One-Shot Probe on Host UI Thread via Hook Piggyback
```bash
python -X utf8 - <<'EOF'
import frida, time, json, socket
pid = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes() if p.name == "synthv-studio.exe"][0]
s = frida.attach(pid)
sc = s.create_script(r"""
let armed = false; const results = [];
const hookTarget = Process.findModuleByName('dwmapi.dll').getExportByName('sv_get_current_project');
Interceptor.attach(hookTarget, {
  onEnter: function() {
    if (!armed) return;
    armed = false;
    // Runs on Host UI Thread: safe to access GUI hierarchy and UndoManager
    results.push({uiThreadId: Process.getCurrentThreadId()});
  }
});
rpc.exports = { arm: function(){ armed = true; }, out: function(){ return results; } };
""")
sc.load()
sc.exports_sync.arm()
# Trigger RPC which calls sv_get_current_project on UI thread
soc = socket.create_connection(('127.0.0.1', 28765), timeout=5)
soc.sendall(json.dumps({'jsonrpc':'2.0','id':1,'method':'sv_get_project_info','params':{}}).encode())
soc.recv(65536)
soc.close()
time.sleep(0.5)
print("[*] Executed on UI thread:", sc.exports_sync.out())
s.detach()

## 5. Traps (verified failures, 2026-10-17)

- **File API runs in the target process**: `new File('captures/x.log')` in an
  injected script resolves relative paths against the HOST's CWD, not the
  repo. Buffer events in JS and pull via `rpc.exports` instead.
- **readUtf8String throws on embedded NUL**: C strings like `"Natalie 2\0"`
  raise `can't decode byte 0x00`. Scan bytes to the terminator manually
  (see tools/voice_tx_probe.py `readStr`). JUCE string slots here point
  DIRECTLY at UTF-8 text; empty strings share static `0x1418ad780`.
- **NaN marshals to null**: floats read as `0x7FC00000` come back as `null`
  through rpc.exports JSON - not an error. Read U32 bits to disambiguate.
- **HARDWARE watchpoints are crash-risk**: an exception handler must only
  handle its own breakpoint type+address and pass everything through;
  a swallow-all `return true` killed the host (and the host then wrote its
  in-memory state over the source .svp on crash). Software Interceptor hooks
  are the safe default; do not arm HW watchpoints without typed filters.
- **Keep Frida sessions single-owner**: a leftover probe process holding
  hooks on the same VA blocks re-attachment (`unable to intercept`).
EOF
```
