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

## 5. Raw Object vs. Wrapper Distinction
- **Raw Object**: Internal C++ engine model without Lua binding metadata (e.g. `Track`, `Note`, `NoteGroup`).
- **Handle / Userdata**: 64-byte wrapper created by `0x140f360e0` containing closure vtables.
- **Universal unwrapping**: `0x140a0b4f0(obj, 0, typekeyA, typekeyB)` unwraps a handle to its underlying raw C++ pointer. If called on an already raw pointer, it returns the pointer unchanged.
