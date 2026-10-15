---
name: sv2-re-memory-layout
description: Reconstruct C++ class inheritance hierarchies, object memory layouts, and global ownership chains from the Synthesizer V binary and live memory. Use when locating object offsets, navigating document trees, or decoding internal containers.
---

# C++ Object Memory Layout & Hierarchy Reconstruction Methodology

Use this methodology when mapping out the internal fields, virtual table hierarchies, container structures, and multi-level pointer chains for any host object (e.g. Project, Track, NoteGroup, Note, Automation, Mixer, Playback, DocumentWindow).

## 1. Top-Down Navigation from Static Global Anchors

The Synthesizer V engine has no ASLR (base `0x140000000`). All global root structures reside at deterministic fixed virtual addresses:

```text
Document Ownership Chain:
[0x14191CB80] (Tree Root)
  └── +0x08 -> TreeNode
        └── +0x28 -> DocumentObject (0x4cb9fc50)
              ├── +0x0E8 -> PlaybackControl (inlined struct)
              └── +0x2718 -> ProjectObject (0x498e3210)
                    ├── +0x010 -> TimeAxis
                    ├── +0x038 -> UndoManager
                    ├── +0x0C0 -> TrackPtrsArray (void**)
                    ├── +0x0CC -> TrackCount (int32)
                    └── +0x178 -> FileName (juce::String*)

Application Ownership Chain:
[0x14191CD28] (Application Instance)
  ├── +0x98  -> NetworkAuthClient
  ├── +0xA8  -> InstalledVoiceArray (VoiceDescriptor**)
  └── +0xB4  -> InstalledVoiceCount (int32)

UI Window Ownership Chain:
0x140ac65c0() (getActiveMainWindow)
  └── +0x168 -> MainEditorView
        ├── +0x48  -> CurrentTrack
        └── +0x268 -> CurrentGroupRef
```

## 2. Reconstructing Object Offsets from Native Getters

When hunting for an unknown field offset inside a class:
1. Find any getter function for that property in `.rdata` (e.g. `getNumTracks`, `getPitch`, `getDuration`).
2. Disassemble the getter thunk and business function.
3. Observe the direct field access:
   - Scalar 32-bit: `mov eax, dword ptr [rcx + OFFSET]` -> field is at `+OFFSET` as `int32_t`.
   - Scalar 64-bit: `mov rax, qword ptr [rcx + OFFSET]` -> field is at `+OFFSET` as `int64_t` or pointer.
   - Boolean flag: `mov al, byte ptr [rcx + OFFSET]` -> field is at `+OFFSET` as `bool`.
   - String: `mov rax, qword ptr [rcx + OFFSET]` with subsequent string ctor or strlen -> `juce::String` at `+OFFSET`.

## 3. Dissecting Native Container Layouts

The host engine uses two primary container implementations:

### A. `juce::Array<T>` (16 bytes)
- `+0x00`: `T* data` (pointer to contiguous heap array)
- `+0x08`: `int32_t numAllocated` (capacity)
- `+0x0C`: `int32_t numUsed` (current element count)

### B. `std::vector<T>` (MSVC layout, 24 bytes)
- `+0x00`: `T* begin` (first element)
- `+0x08`: `T* end` (one past last element)
- `+0x10`: `T* capacity` (end of storage)
- Element count: `((uintptr_t)end - (uintptr_t)begin) / sizeof(T)`.

### C. `juce::String` (8 bytes)
- Points directly to the UTF-8 char buffer on the heap.
- **Header is stored at `text - 0x10`**:
  * `*(int32_t*)(text - 0x10)`: buffer size
  * `*(int32_t*)(text - 0x08)`: atomic reference count
- The empty string singleton is located at `0x1418ad780`.

## 4. Recovering Class RTTI from Vtables

To identify the true C++ class name of any virtual table:
```python
import struct
data = open('captures/synthv-unpacked-fixed.exe', 'rb').read()
BASE = 0x140000000

def get_class_name(vtable_va):
    off = vtable_va - BASE
    col_va = struct.unpack('<Q', data[off-8:off])[0] # CompleteObjectLocator
    col_off = col_va - BASE
    typedesc_rva = struct.unpack('<I', data[col_off+12:col_off+16])[0]
    name_off = typedesc_rva + 16
    end = data.find(b'\0', name_off)
    return data[name_off:end].decode(errors='ignore')
```
## Complete Runnable Examples

### Example A: Live Full Document Tree Walk (Doc -> Project -> Track -> Group -> Note)
```bash
python -X utf8 - <<'EOF'
import frida, time, json
pid = [p.pid for p in frida.enumerate_devices()[0].enumerate_processes() if p.name == "synthv-studio.exe"][0]
s = frida.attach(pid)
sc = s.create_script(r"""
function rp(p){try{return p.readPointer();}catch(e){return null;}}
const hdr = rp(ptr('0x14191CB80'));
const node = hdr ? rp(hdr.add(8)) : null;
const doc = node ? rp(node.add(0x28)) : null;
const proj = doc ? rp(doc.add(0x2718)) : null;
let info = {doc: doc?doc.toString():null, proj: proj?proj.toString():null};
if (proj) {
  info.trackCount = proj.add(0xCC).readS32();
  const arr = rp(proj.add(0xC0));
  const t0 = arr ? rp(arr) : null;
  info.t0 = t0 ? t0.toString() : null;
  if (t0) {
    info.refCount = t0.add(0x614).readS32();
    const refArr = rp(t0.add(0x608));
    const r0 = refArr ? rp(refArr) : null;
    info.r0 = r0 ? r0.toString() : null;
    if (r0) {
      const grp = rp(r0.add(0x200));
      info.grp = grp ? grp.toString() : null;
      if (grp) {
        info.noteCount = grp.add(0x94).readS32();
        const notesArr = rp(grp.add(0x88));
        const n0 = notesArr ? rp(notesArr) : null;
        info.n0 = n0 ? n0.toString() : null;
        if (n0) {
          info.n0_pitch = n0.add(0x64).readS32();
          info.n0_onset = n0.add(0x70).readS64().toString();
          info.n0_duration = n0.add(0x78).readS64().toString();
        }
      }
    }
  }
}
send(info);
""")
res = []
sc.on('message', lambda m,d: res.append(m.get('payload')))
sc.load(); time.sleep(1); s.detach()
print(json.dumps(res[0], indent=2))
EOF
```

### Example B: Recover Demangled C++ Class Name from Vtable in One Shot
```bash
python -X utf8 - <<'EOF'
import struct
data = open('captures/synthv-unpacked-fixed.exe', 'rb').read()
BASE = 0x140000000
for vt in [0x14158d768, 0x14159d918, 0x14159dcc0, 0x141592e80]:
    off = vt - BASE
    col_va = struct.unpack('<Q', data[off-8:off])[0]
    col_off = col_va - BASE
    typedesc_rva = struct.unpack('<I', data[col_off+12:col_off+16])[0]
    name_off = typedesc_rva + 16
    end = data.find(b'\0', name_off)
    print(f"Vtable {hex(vt)} -> Class: {data[name_off:end].decode(errors='ignore')}")
EOF
```

## 5. Raw Object vs. Wrapper Distinction
## 5. Raw Object vs. Wrapper Distinction
- **Raw Object**: Internal C++ engine model without Lua binding metadata (e.g. `Track`, `Note`, `NoteGroup`).
- **Handle / Userdata**: 64-byte wrapper created by `0x140f360e0` containing closure vtables.
- **Universal unwrapping**: `0x140a0b4f0(obj, 0, typekeyA, typekeyB)` unwraps a handle to its underlying raw C++ pointer. If called on an already raw pointer, it returns the pointer unchanged.
