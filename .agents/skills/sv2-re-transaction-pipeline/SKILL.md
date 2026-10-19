---
name: sv2-re-transaction-pipeline
description: Reverse-engineer and implement host mutation pipelines with full undo transactions, dirty marking, and UI refresh parity in Synthesizer V. Use when upgrading raw memory mutations to legitimate host C++ function calls that support Ctrl+Z.
---

# Host Mutation Pipeline & Undo Transaction Methodology

Use this methodology when replacing raw memory field writes with legitimate, host-native function calls to ensure data validation, acoustic inference re-evaluation, UI view repainting, and `Ctrl+Z` undoability.

Current workspace constraints require the native WinAPI diagnostic transport on
an exactly owned test process. The historical Frida and raw-socket examples
below are not runnable workflows here. Reuse the maintained domain probes and
HTTP/RPC owners; see `docs/PROGRESS.md` for verified source and build scope.

## 1. The 6-Phase Host Mutation Protocol

Any state change in Synthesizer V Studio 2 Pro (pitch, onset, duration, lyrics, voice assignments, mixer parameters) must participate in the host's 6-phase transaction protocol:

```text
1. Pre-Check & Validation  ──> Reject invalid bounds before modifying state
2. Undo Preparation        ──> 0x140c109b0: Snapshots old values
3. Memory Field Mutation   ──> Updates field (scalar, string, or descriptor)
4. Observer Notification   ──> 0x140beab20: Dispatches change to AI model queue
5. Undo Commit             ──> 0x140c104f0: Pushes undo entry to UndoManager
6. History Checkpoint      ──> 0x140d9a9f0: Project::newUndoRecord anchors step
```

## 2. Reconstructing Function Call Parameters

When analyzing a setter thunk (e.g. from `captures/invoker-marshalling-full.json`):
1. **Locate `prepareUndo`**:
   Search for calls to `0x140c109b0`. It takes `(container_object, item_index)`.
2. **Locate `notifyDirty`**:
   Search for calls to `0x140beab20`. It takes `(modified_item)` and dispatches via `0x140d9b120` to registered listeners.
3. **Locate `commitUndo`**:
   Search for calls to `0x140c104f0`. It takes `(container_object, item_index, -1, 1)`.
4. **Locate `newUndoRecord`**:
   Search for virtual call `[project + 0x00] -> vtable[8]` (`+0x40`) or static `0x140d9a9f0`.

## 3. Safe Container Index Search Pattern

To avoid brittle virtual `indexOf` calls that risk unwrapping crashes on raw objects, search the container's verified array in pure C:

```c
int idx = -1;
int count = *(int32_t*)((uintptr_t)parentGroup + SV_GROUP_FIELD_NOTE_COUNT); // +0x94
uintptr_t* arr = *(uintptr_t**)((uintptr_t)parentGroup + SV_GROUP_FIELD_NOTE_ARRAY); // +0x88

if (arr && count > 0 && count < 100000 && is_valid_ptr(arr)) {
    for (int i = 0; i < count; i++) {
        if (arr[i] == (uintptr_t)item) {
            idx = i;
            break;
        }
    }
}
```

## 4. UI Repaint & Session Commit Synchronization

After the transaction is committed:
- Invoke the session finish routine (slot15 target `0x140b852e0`):
  * Sets `env + 0x90 = 1` (session dirty flag).
  * Calls `observer->vtable[1](observer, env)`. SDK's observer increments bookkeeping and deactivates; the official runner observer schedules environment completion, not a universal window invalidate. See `session-foundation-v1` and the engine Lua skill.
- Call `0x140d9a9f0(project)` to guarantee the undo history entry is anchored.

## 5. Verification Matrix
- **Data Validation Test**: Check the typed C error in `sv_sdk.h` (`SV_ERR_INVALID_ARG` is -3); JSON-RPC error codes are a separate wire contract. Rejected inputs must preserve model/history.
- **Forward Mutation Test**: Pass a valid parameter; verify the field updates and read-back confirms the new value.
- **Notification Test**: Verify the domain's official setter notification chain and readback/history. A `commits` counter increment proves session bookkeeping only.
- **Rollback Test**: do NOT rely on synthesized `Ctrl+Z` (`keybd_event`/`SendInput`) — observed to
  reach none of the hooked undo functions in this headless-launch context. Use the native path
  instead: `sv_project_undo`/`sv_project_redo` (`UndoManager::undo` `0x140f4a640` / `redo`
  `0x140f4a4b0`, dispatched on the GUI thread), then re-read and verify the value reverts to the
  pre-mutation baseline and reapplies after redo (gate 5 of `sdk/tests/verify_parity.py`).

## Complete Runnable Examples

### Example A: Direct Execution of Host 4-Function Mutation Pipeline on Live Host
```bash
python -X utf8 - <<'EOF'
import frida, time, json, socket
pid = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes() if p.name == "synthv-studio.exe"][0]
s = frida.attach(pid)
sc = s.create_script(r"""
let armed = false; const out = [];
function executeNativePipeline(targetNote, parentGroup, targetIdx, newPitch) {
  // 1. Prepare Undo Transaction (0x140c109b0)
  const fnPrepare = new NativeFunction(ptr('0x140c109b0'), 'void', ['pointer','int32']);
  fnPrepare(parentGroup, targetIdx);
  out.push('1. prepareUndo: ok');

  // 2. Perform Memory Field Mutation
  targetNote.add(0x64).writeS32(newPitch);
  out.push('2. field write: ok (' + newPitch + ')');

  // 3. Mark Note Dirty & Notify Model Observers (0x140beab20)
  const fnMarkDirty = new NativeFunction(ptr('0x140beab20'), 'void', ['pointer']);
  fnMarkDirty(targetNote);
  out.push('3. markDirty: ok');

  // 4. Commit Undo Entry to Project UndoManager (0x140c104f0)
  const fnCommit = new NativeFunction(ptr('0x140c104f0'), 'void', ['pointer','int32','int32','uint8']);
  fnCommit(parentGroup, targetIdx, -1, 1);
  out.push('4. commitUndo: ok');
}
// Armed via hook on UI thread:
const svc = Process.findModuleByName('dwmapi.dll').getExportByName('sv_get_current_project');
Interceptor.attach(svc, {
  onEnter: function() {
    if (!armed) return;
    armed = false;
    function rp(p){try{return p.readPointer();}catch(e){return null;}}
    const proj = rp(rp(rp(rp(ptr('0x14191CB80')).add(8)).add(0x28)).add(0x2718));
    const t0 = rp(rp(proj.add(0xC0)));
    const grp = rp(rp(rp(t0.add(0x608))).add(0x200));
    const note = rp(rp(grp.add(0x88)));
    executeNativePipeline(note, grp, 0, 75);
    // 5. Anchor history checkpoint (0x140d9a9f0)
    new NativeFunction(ptr('0x140d9a9f0'), 'void', ['pointer'])(proj);
    out.push('5. newUndoRecord: ok');
  }
});
rpc.exports = { arm: function(){ armed = true; }, out: function(){ return out; } };
""")
sc.load()
sc.exports_sync.arm()
soc = socket.create_connection(('127.0.0.1', 28765), timeout=5)
soc.sendall(json.dumps({'jsonrpc':'2.0','id':1,'method':'sv_get_project_info','params':{}}).encode())
soc.recv(65536); soc.close()
time.sleep(1)
print("[*] Pipeline Execution Result:\n", json.dumps(sc.exports_sync.out(), indent=2))
s.detach()
EOF
```

### Example B: Verify Data Validation Rejection & Acceptance via RPC
```bash
python -X utf8 - <<'EOF'
import socket, json
def rpc(method, params=None):
    s = socket.create_connection(('127.0.0.1', 28765), timeout=5)
    s.sendall(json.dumps({'jsonrpc':'2.0','id':1,'method':method,'params':params or {}}).encode())
    b = b''
    while True:
        chunk = s.recv(65536)
        if not chunk: break
        b += chunk
        if b'}' in b: break
    s.close()
    return json.loads(b.decode(errors='replace').split('\r\n\r\n')[-1])

print("1. Reject negative pitch:", rpc("sv_set_pitch", {"track": 0, "ref": 0, "note": 0, "pitch": -5.0}))
print("2. Reject pitch > 127:  ", rpc("sv_set_pitch", {"track": 0, "ref": 0, "note": 0, "pitch": 130.0}))
print("3. Accept valid pitch:  ", rpc("sv_set_pitch", {"track": 0, "ref": 0, "note": 0, "pitch": 65.0}))
print("4. Read back notes:     ", rpc("sv_get_notes", {"track": 0, "ref": 0, "max": 5}))
EOF
```
