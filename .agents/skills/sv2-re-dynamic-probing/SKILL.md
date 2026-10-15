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

Many host operations (e.g. `UndoManager`, GUI updates, `DocumentModel` sync) **will fault or throw if called from background worker threads**:
- Route calls through `sv_run_on_main_thread` in `dwmapi.dll`.
- Or hook an existing function that executes regularly on the host's UI thread (e.g. `sv_get_current_project` or JUCE message pump) to trigger one-shot probes safely inside the main thread's message loop.
