---
name: sv2-engine-lua-exec
description: Execute Lua scripts and snippets inside Synthesizer V Studio 2 Pro's native engine lua_State, construct transient IScriptEnvironment sessions, and avoid memory-corruption pitfalls. Use when running Lua automation or debugging engine-native script behavior.
---

# Engine-Native Lua Script Execution & Session Pitfall Guide

Use this workflow to safely run Lua source code directly within Synthesizer V Studio 2's embedded Lua interpreter (`lua_State` at `env + 0x80`) without manual GUI clicking.

## 1. Minimal Transient Environment Construction

To execute script code with full host API access (including `SV:create`, `SV:getProject`, `Note:setPitch`, etc.):

```javascript
// 1. Allocate and construct IScriptEnvironment (size: 0xB8 for Lua)
const fnNew  = new NativeFunction(ptr('0x1409e5710'), 'pointer', ['uint']);
const fnCtor = new NativeFunction(ptr('0x140b85860'), 'pointer', ['pointer']);
const env = fnNew(0xB8);
fnCtor(env);

// 2. Wire document tree root
function rp(p){ try { return p.readPointer(); } catch(e){ return null; } }
const hdr = rp(ptr('0x14191CB80'));
const node = hdr ? rp(hdr.add(8)) : null;
const doc = node ? rp(node.add(0x28)) : null;
env.add(8).writePointer(doc);

// 3. CRITICAL: Zero out the observer slot (+0x78)
// Host operator new does NOT zero memory. If env+0x78 contains leftover heap bytes,
// SV:finish() will treat it as an observer object and jump to [garbage + 8], crashing the host.
env.add(0x78).writePointer(ptr(0));

// 4. Compile & Run via vtable slot 9 (runScriptSource)
// Signature: run(env, const char** srcPtr, int* statusOut) — THREE arguments.
const src = Memory.allocAnsiString(luaSource);
const srcPtr = Memory.alloc(8);
srcPtr.writePointer(src);
const status = Memory.alloc(8); status.writeS32(0); // receives the script exit status
const fnRun = new NativeFunction(env.readPointer().add(9 * 8).readPointer(), 'void', ['pointer', 'pointer', 'pointer']);
fnRun(env, srcPtr, status);
// Always read back `status` (0 == clean). Omitting the 3rd argument leaves r8 undefined
// and crashes intermittently — see Pitfall D.
```

## 2. Key Pitfalls & Hard Lessons

### A. The Observer Garbage Pointer Crash
- `operator new(0xB8)` returns uninitialized heap memory.
- `0x140b82010 (finish_body)` checks `mov r8, [env + 0x78]; test r8, r8; jne call [rax + 8]`.
- If `env + 0x78` is not zeroed or given a valid vtable, calling `SV:finish()` triggers an access violation (`0xC0000005`) and terminates the host process immediately.
- **Rule**: Always explicitly write `ptr(0)` or a valid observer vtable at `env + 0x78`.

### B. UI Thread Requirement
- Engine mutations (`addGroupReference`, `commitUndo`, `newUndoRecord`) access thread-local state and the JUCE message queue.
- Running them on background worker threads causes SEH exception `0xE06D7363` (MSVC C++ exception).
- **Rule**: Always route script execution through `sv_run_on_main_thread`.

### C. Creating and Attaching Note Groups in an Empty Project
In an untitled/empty project, track 0 has 0 group references by default. To create a populated group:
```lua
local pr = SV:getProject()
local t = pr:getTrack(1)

-- 1. Create NoteGroup and populate notes
local ng = SV:create("NoteGroup")
local n1 = SV:create("Note")
n1:setPitch(60)
n1:setOnset(0)
n1:setDuration(705600000)
n1:setLyrics("Do")
ng:addNote(n1)

-- 2. Register group into Project library
pr:addNoteGroup(ng)

-- 3. Create Reference and bind to Track
local r = SV:create("NoteGroupReference")
r:setTarget(ng)
t:addGroupReference(r)

-- 4. Flush dirty flags & repaint
SV:finish()
```

### D. The run() Third-Argument Trap (intermittent crash)
- `run` at vtable slot 9 takes `(env, srcPtr, statusOut)`. Calling it with only two arguments does
  NOT fail immediately: the third register (`r8`) simply carries whatever garbage was left there,
  so the call works when `r8` happens to point at writable memory and crashes the host when it
  does not — a classic ~50% flaky failure that looks like a timing problem but is not.
- **Rule**: always allocate an 8-byte status buffer, zero it, and pass it. Read it back: 0 means
  the script ran to completion.

### E. Startup Warm-Up Before Mutating Project Structure
- The host builds its arrangement UI (per-track lane items) asynchronously after the RPC server is
  already answering. Calling `t:addGroupReference(r)` before that build finishes reaches a UI-tree
  listener that looks up the lane item past the end of its sibling array, gets NULL, and passes it
  as `this` — access violation reading `[NULL + 0x270]` at `0x140b59cd6` (see
  `sv2-re-fault-localization` for the full dissection).
- Observed on this machine: crashes when run <10 s after process start, clean from 15 s on.
  CPU% never settles during warm-up, so there is no passive readiness signal.
- **Rule**: gate on host process age, not on RPC availability:
```python
def host_age_s():
    cmd = "((Get-Date) - (Get-Process synthv-studio | Select-Object -First 1).StartTime).TotalSeconds"
    out = subprocess.run(["powershell","-NoProfile","-Command",cmd],
                         capture_output=True, text=True).stdout.strip()
    return float(out) if out else 0.0
```
  `sdk/tests/verify_parity.py` waits `HOST_WARMUP_S = 20` this way; an already-running host passes
  instantly because its age far exceeds the threshold.

## 3. Results Communication Channel

By convention, when communicating with external runners, scripts write their structured JSON outcome to:
`C:\Users\Kripto\AppData\Local\SVCopilot\runtime\eval-out.json`
```lua
local fh = io.open([[C:\Users\Kripto\AppData\Local\SVCopilot\runtime\eval-out.json]], "w")
fh:write('{"ok":true,"notesCount":', tostring(n), '}')
fh:close()
```
The caller reads back `eval-out.json` to inspect the execution result.
