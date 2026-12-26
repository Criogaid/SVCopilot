"""Locate and verify version-dependent constants in the native host modules and shared layout.

Workflow:
  - By default, launches an owned blank SynthV host via tools/host_session.py, reads its image and locates:
      * sv_lua.c: PE timestamp/size, LuaEnv ctor/vtable/dtor/run + bytes, App singleton/vtable, Document vtable.
      * sv_layout.h: shared document/project and track layout, cross-checked at save and render sites.
      * sv_host_string.c: empty String text, String::fromUTF8, operator delete and bytes.
      * sv_voice.c: ~DBInfo, NoteGroupReference resolve/set DB,
        reference edit/undo path (begin/notify/end edit, vtable, newUndoRecord), vocalModeInherited offset,
        VoiceDbManager slot/vtable, DBVersion::populateDBInfo + bytes, DBVersion vocal-mode name
        getter (vtable slot, StringArray field offset) + bytes.
      * sv_project.c: Document::save, the recovery-folder getter,
        the project's file field; the Import Audio worker, the audio app getter (+ format manager field)
        and findFormatForFileExtension; the Open Recent file loader, and the saved-mark store in
        Document::save (+ undo history and saved-mark offsets); the loader's question about short
        silences and overlapping notes, its call site, its closure (vtable, call, delete, group count)
        and the answer handler; the two .mp3 checks before the question about converting to WAV.
      * sv_render.c: the Render panel's call sites (export button, start and its failure cleanup, abort,
        progress timer), the engine's wait for synthesis (the synthesizer's pending-job count), with the
        engine, project and synthesizer offsets and every callee they pin, and the host's output-file listers.
      * sv_synth.c: the playback source's loop over synthesized blocks (locks, unit and cache offsets, ready check,
        block fetch and release), the cache's block states, and the unit and cache constructors.
  - With --image <path>, runs offline against an existing RVA-aligned memory dump (omitting live
    App/Document heap discovery).
  - With --write, rewrites changed constants only in their owning files,
    rebuilds server/dwmapi.dll,
    and runs server/tests/test_mcp.py and (unless --image is set) server/tests/live_check.py.

Usage:
  python -X utf8 tools/reverify_host.py
  python -X utf8 tools/reverify_host.py --save-image %TEMP%\\sv_image.bin
  python -X utf8 tools/reverify_host.py --image %TEMP%\\sv_image.bin
  python -X utf8 tools/reverify_host.py --write
"""
import argparse
import bisect
import ctypes
import re
import struct
import subprocess
import sys
import time
from ctypes import wintypes
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LUA_SOURCE = ROOT / "server" / "src" / "sv_lua.c"
VOICE_SOURCE = ROOT / "server" / "src" / "sv_voice.c"
PROJECT_SOURCE = ROOT / "server" / "src" / "sv_project.c"
RENDER_SOURCE = ROOT / "server" / "src" / "sv_render.c"
SYNTH_SOURCE = ROOT / "server" / "src" / "sv_synth.c"
STRING_SOURCE = ROOT / "server" / "src" / "sv_host_string.c"
LAYOUT_SOURCE = ROOT / "server" / "src" / "sv_layout.h"

if __package__:
    from .host_session import start_host, stop_host
else:
    from host_session import start_host, stop_host

PROCESS_VM_READ = 0x0010
PROCESS_QUERY_INFORMATION = 0x0400
PAGE = 0x1000
SECTION_WRITABLE = 0x80000000
USER_ADDRESS_LIMIT = 0x7FFFFFFFFFFF

# Anchor offsets used to recognize the live Document object (Document -> ScriptManager -> Document).
DOCUMENT_FIELD_SCRIPT_MANAGER = 0x6F8
MANAGER_FIELD_DOCUMENT = 0x18

kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.ReadProcessMemory.argtypes = [
    wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p,
    ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t),
]


def read_mem(process, address, size):
    buf = ctypes.create_string_buffer(size)
    done = ctypes.c_size_t()
    ok = kernel32.ReadProcessMemory(process, address, buf, size, ctypes.byref(done))
    return buf.raw if ok and done.value == size else None


def dump_image(process, base):
    header = read_mem(process, base, PAGE)
    if header is None:
        raise RuntimeError("failed to read PE header from host process")
    pe = struct.unpack_from("<I", header, 0x3C)[0]
    size = struct.unpack_from("<I", header, pe + 0x50)[0]
    image = bytearray(size)
    unreadable = 0
    for offset in range(0, size, PAGE):
        page = read_mem(process, base + offset, PAGE)
        if page is None:
            unreadable += 1
        else:
            image[offset:offset + PAGE] = page
    return bytes(image), unreadable


class ImageIndex:
    def __init__(self, image):
        self.image = image
        pe = struct.unpack_from("<I", image, 0x3C)[0]
        opt = pe + 24
        self.timestamp = struct.unpack_from("<I", image, pe + 8)[0]
        self.image_base, = struct.unpack_from("<Q", image, opt + 24)
        self.size_of_image = struct.unpack_from("<I", image, opt + 56)[0]
        pdata_rva, pdata_size = struct.unpack_from("<II", image, opt + 112 + 8 * 3)
        self.functions = sorted(
            e for e in (struct.unpack_from("<III", image, pdata_rva + 12 * i) for i in range(pdata_size // 12))
            if e[0]
        )
        self.starts = [e[0] for e in self.functions]

        num_sec = struct.unpack_from("<H", image, pe + 6)[0]
        opt_size = struct.unpack_from("<H", image, pe + 20)[0]
        sec_off = opt + opt_size
        self.text_va = 0x1000
        self.text_end = len(image)
        self.writable = []
        for i in range(num_sec):
            s = sec_off + i * 40
            name = image[s:s + 8].rstrip(b"\0").decode("ascii", "replace")
            vsize, vaddr = struct.unpack_from("<II", image, s + 8)
            chars = struct.unpack_from("<I", image, s + 36)[0]
            if name == ".text":
                self.text_va, self.text_end = vaddr, min(vaddr + vsize, len(image))
            if chars & SECTION_WRITABLE:
                self.writable.append((vaddr, min(vsize, len(image) - vaddr)))

    def fn_bounds(self, rva):
        i = bisect.bisect_right(self.starts, rva) - 1
        if i >= 0 and self.functions[i][0] <= rva < self.functions[i][1]:
            return self.functions[i][0], self.functions[i][1]
        return None

    def find_exact_strings(self, text):
        needle = b"\x00" + text.encode("utf-8") + b"\x00"
        return [m.start() + 1 for m in re.finditer(re.escape(needle), self.image)]

    def find_rip_refs(self, target_rva, prefix=None, start=None, end=None):
        lo = self.text_va if start is None else start
        hi = self.text_end if end is None else end
        refs = []
        if prefix is not None:
            pos = self.image.find(prefix, lo, hi)
            while pos >= 0:
                if pos + 7 + struct.unpack_from("<i", self.image, pos + 3)[0] == target_rva:
                    refs.append(pos)
                pos = self.image.find(prefix, pos + 1, hi)
            return refs
        chunk = self.image[lo:hi]
        for m in re.finditer(b"[\x48\x4c][\x8d\x8b][\x05\x0d\x15\x1d\x25\x2d\x35\x3d]", chunk):
            pos = lo + m.start()
            if pos + 7 + struct.unpack_from("<i", self.image, pos + 3)[0] == target_rva:
                refs.append(pos)
        return refs

    def find_calls_in(self, fn_start, fn_end):
        calls = []
        pos = fn_start
        while True:
            p = self.image.find(b"\xe8", pos, fn_end - 4)
            if p == -1:
                break
            target = p + 5 + struct.unpack_from("<i", self.image, p + 1)[0]
            if self.text_va <= target < self.text_end and self.fn_bounds(target) and self.fn_bounds(target)[0] == target:
                calls.append((p, target))
            pos = p + 1
        return calls

    def find_callers(self, target_rva, start=None, end=None):
        lo = self.text_va if start is None else start
        hi = self.text_end if end is None else end
        hits = []
        pos = lo
        while True:
            p = self.image.find(b"\xe8", pos, hi - 4)
            if p == -1:
                break
            if p + 5 + struct.unpack_from("<i", self.image, p + 1)[0] == target_rva:
                bounds = self.fn_bounds(p)
                hits.append((p, bounds[0] if bounds else None))
            pos = p + 1
        return hits

    def qword_rva(self, rva):
        return struct.unpack_from("<Q", self.image, rva)[0] - self.image_base


def locate_lua_constants(idx):
    sv_refs = []
    for s_rva in idx.find_exact_strings("SV"):
        for ref in idx.find_rip_refs(s_rva, prefix=b"\x4c\x8d\x05"):
            sv_refs.append(ref)
    if len(sv_refs) != 1:
        raise RuntimeError(f"expected 1 lea r8 ref to \"SV\", found {len(sv_refs)}")
    ctor = idx.fn_bounds(sv_refs[0])[0]
    store = re.search(rb"\x48\x8d\x05(....)\x48\x89\x06", idx.image[ctor:ctor + 0x60], re.S)
    if not store:
        raise RuntimeError("LuaEnv ctor missing expected vtable store")
    lea_off = store.start()
    vtable = ctor + lea_off + 7 + struct.unpack("<i", store.group(1))[0]
    dtor = idx.qword_rva(vtable)
    run = idx.qword_rva(vtable + 9 * 8)
    return {
        "HOST_PE_TIMESTAMP": idx.timestamp,
        "HOST_SIZE_OF_IMAGE": idx.size_of_image,
        "RVA_LUA_ENV_CTOR": ctor,
        "CTOR_VTABLE_LEA_OFFSET": lea_off,
        "RVA_LUA_ENV_VTABLE": vtable,
        "RVA_LUA_ENV_DTOR": dtor,
        "RVA_LUA_ENV_RUN": run,
        "BYTES_CTOR": idx.image[ctor:ctor + 20],
        "BYTES_RUN": idx.image[run:run + 30],
        "BYTES_DTOR": idx.image[dtor:dtor + 16],
    }


def locate_voice_constants(idx):
    found = {}
    problems = []

    # 1. DBInfo deserializer: unique function referencing both "languageOverride" and "backendType" (smaller than NoteGroupRef serializer).
    lo_fns = {idx.fn_bounds(r)[0] for s in idx.find_exact_strings("languageOverride") for r in idx.find_rip_refs(s) if idx.fn_bounds(r)}
    bt_fns = {idx.fn_bounds(r)[0] for s in idx.find_exact_strings("backendType") for r in idx.find_rip_refs(s) if idx.fn_bounds(r)}
    db_fns = sorted(lo_fns & bt_fns, key=lambda f: idx.fn_bounds(f)[1] - f)
    if not db_fns:
        return found, ["could not locate DBInfo serializer/deserializer via languageOverride+backendType"]

    db_deser = db_fns[0]
    deser_s, deser_e = idx.fn_bounds(db_deser)
    # Empty string text pointer appears right before storing 4+ consecutive empty slots in db_deser.
    # Specifically look for `lea r12, [rip+empty_text]` (4c 8d 25 ...) or `lea r*, [rip+empty_holder]` followed by lock xadd.
    empty_holder = None
    m_holder = re.search(rb"\x48\x83\xc1\xf0\x48\x8d[\x05\x0d\x15\x1d\x25\x2d\x35\x3d](....)", idx.image[deser_s:deser_e], re.S)
    if m_holder:
        instr = deser_s + m_holder.start() + 4
        empty_holder = instr + 7 + struct.unpack("<i", m_holder.group(1))[0]
        found["RVA_EMPTY_STRING_TEXT"] = empty_holder + 0x10
    else:
        problems.append("RVA_EMPTY_STRING_TEXT not found in DBInfo deserializer")

    # ~DBInfo is the penultimate call in db_deser (right before __security_check_cookie).
    deser_calls = idx.find_calls_in(deser_s, deser_e)
    db_dtor = None
    for _, tgt in reversed(deser_calls):
        # Verify ~DBInfo references empty_holder and releases 5 slots (+0x20, +0x18, +0x10, +0x08, +0x00).
        ts, te = idx.fn_bounds(tgt)
        body = idx.image[ts:te]
        if empty_holder and idx.find_rip_refs(empty_holder, start=ts, end=te) and b"\x48\x8b\x49\x20" in body:
            db_dtor = tgt
            found["RVA_DB_INFO_DTOR"] = db_dtor
            found["BYTES_DB_DTOR"] = idx.image[db_dtor:db_dtor + 16]
            break
    if db_dtor is None:
        return found, problems + ["RVA_DB_INFO_DTOR not found"]

    # 2. NoteGroupReference:setVoice -> resolves DBInfo, fetches VoiceDbManager singleton, and calls lookupVersion.
    setvoice_fns = sorted({idx.fn_bounds(r)[0] for s in idx.find_exact_strings("setVoice") for r in idx.find_rip_refs(s) if idx.fn_bounds(r)},
                          key=lambda f: idx.fn_bounds(f)[1] - f, reverse=True)
    resolve_db = mgr_get = None
    for sv_fn in setvoice_fns:
        s, e = idx.fn_bounds(sv_fn)
        calls = idx.find_calls_in(s, e)
        dtor_pos = [p for p, t in calls if t == db_dtor]
        if not dtor_pos:
            continue
        # Right before dtor_pos[0], look for a pair of adjacent calls: resolve_db(ref, out), then VoiceDbManager::getInstance().
        before = [(p, t) for p, t in calls if dtor_pos[0] - 0x160 <= p < dtor_pos[0]]
        for i in range(len(before) - 1):
            p1, t1 = before[i]
            p2, t2 = before[i + 1]
            if 5 <= p2 - p1 <= 16:
                t1_s, t1_e = idx.fn_bounds(t1)
                # resolve_db recurses on itself for mainRef inheritance!
                if any(ct == t1 for _, ct in idx.find_calls_in(t1_s, t1_e)):
                    resolve_db, mgr_get = t1, t2
                    break
        if resolve_db:
            break

    if resolve_db:
        found["RVA_REF_RESOLVE_DB"] = resolve_db
        found["BYTES_RESOLVE_DB"] = idx.image[resolve_db:resolve_db + 16]
        # setDatabase sits right after resolveDatabase and tail-jumps (`e9 rel32`) to db_dtor.
        res_s, res_e = idx.fn_bounds(resolve_db)
        for fn_s, fn_e, _ in idx.functions:
            if res_e <= fn_s <= res_e + 0x2000:
                tail = idx.image[fn_e - 8:fn_e]
                j = tail.find(b"\xe9")
                if j >= 0:
                    j_rva = fn_e - 8 + j
                    if j_rva + 5 + struct.unpack_from("<i", idx.image, j_rva + 1)[0] == db_dtor:
                        found["RVA_REF_SET_DB"] = fn_s
                        found["BYTES_SET_DB"] = idx.image[fn_s:fn_s + 16]
                        break
    if "RVA_REF_RESOLVE_DB" not in found:
        problems.append("RVA_REF_RESOLVE_DB not found")
    if "RVA_REF_SET_DB" not in found:
        problems.append("RVA_REF_SET_DB not found")

    # 3. VoiceDbManager singleton slot & vtable from mgr_get.
    if mgr_get:
        ms, me = idx.fn_bounds(mgr_get)
        m_slot = re.search(rb"\x48\x8b\x05(....)\x48\x85\xc0", idx.image[ms:me], re.S)
        if m_slot:
            instr = ms + m_slot.start()
            slot_rva = instr + 7 + struct.unpack("<i", m_slot.group(1))[0]
            found["RVA_VOICE_DB_MANAGER_SLOT"] = slot_rva
            # Creator is the direct call inside mgr_get; its vtable store `lea rax, [rip+vt]; mov [rdi], rax` gives vtable.
            for _, ct in idx.find_calls_in(ms, me):
                cs, ce = idx.fn_bounds(ct)
                m_vt = re.search(rb"\x48\x8d\x05(....)\x48\x89\x07", idx.image[cs:ce], re.S)
                if m_vt:
                    vt_instr = cs + m_vt.start()
                    found["RVA_VOICE_DB_MANAGER_VTABLE"] = vt_instr + 7 + struct.unpack("<i", m_vt.group(1))[0]
                    break
    if "RVA_VOICE_DB_MANAGER_SLOT" not in found:
        problems.append("RVA_VOICE_DB_MANAGER_SLOT not found")
    if "RVA_VOICE_DB_MANAGER_VTABLE" not in found:
        problems.append("RVA_VOICE_DB_MANAGER_VTABLE not found")

    # 3b. The voicebank scan getInstance runs before publishing the manager: on entry it sets the manager's scanning
    #     flag (`lea rsi, [rcx+disp32]; mov [rbp+..], rsi; mov byte [rsi+disp8], 1`). sv_list_singers reports it.
    if mgr_get:
        ms, me = idx.fn_bounds(mgr_get)
        # getInstance's creator is a direct call inside mgr_get; the scan is a direct call inside the creator.
        callees = [ct for _, ct in idx.find_calls_in(ms, me)]
        callees += [t for ct in list(callees) if idx.fn_bounds(ct) for _, t in idx.find_calls_in(*idx.fn_bounds(ct))]
        for ct in callees:
            m_scan = re.compile(rb"\x48\x8d\xb1(....)\x48\x89\x75.\xc6\x46(.)\x01", re.S).search(idx.image, ct, ct + 0x60)
            if m_scan:
                found["RVA_DB_SCAN_FLAG_SITE"] = m_scan.start()
                found["BYTES_DB_SCAN_FLAG_SITE"] = m_scan.group(0)
                found["DB_MANAGER_FIELD_SCANNING"] = struct.unpack("<i", m_scan.group(1))[0] + m_scan.group(2)[0]
                break
    if "RVA_DB_SCAN_FLAG_SITE" not in found:
        problems.append("RVA_DB_SCAN_FLAG_SITE not found (voicebank scan called by VoiceDbManager::getInstance)")

    # 4. DBVersion::populateDBInfo: function calling vtable slots +0x10, +0x28, +0x60 on rbx and reading [rcx+0x18].
    for fn_s, fn_e, _ in idx.functions:
        if 0x160 <= fn_e - fn_s <= 0x220:
            body = idx.image[fn_s:fn_e]
            if (b"\x48\x8b\x41\x18" in body and b"\xff\x50\x10" in body
                    and b"\xff\x50\x28" in body and b"\xff\x50\x60" in body):
                found["RVA_DB_VERSION_POPULATE_DB"] = fn_s
                found["BYTES_POPULATE_DB"] = idx.image[fn_s:fn_s + 16]
                break
    if "RVA_DB_VERSION_POPULATE_DB" not in found:
        problems.append("RVA_DB_VERSION_POPULATE_DB not found")

    # 5. String::fromUTF8(out, utf8, len): unique small function allocating `((len+4)&~3)+0x17` with `xchg [rax], r9d; mov [rax+8], rbx; add rax, 0x10`.
    pat_utf8 = re.compile(rb"\x49\x8d\x58\x04.{0,12}\x48\x83\xe3\xfc.{0,16}\x48\x8d\x4b\x17", re.S)
    m_utf8 = pat_utf8.search(idx.image, idx.text_va, idx.text_end)
    if m_utf8:
        b = idx.fn_bounds(m_utf8.start())
        if b:
            found["RVA_STRING_FROM_UTF8"] = b[0]
            found["BYTES_STRING_UTF8"] = idx.image[b[0]:b[0] + 16]
    if "RVA_STRING_FROM_UTF8" not in found:
        problems.append("RVA_STRING_FROM_UTF8 not found")

    # 6. Group-reference edit/undo path used by Lua setVoice (largest "setVoice" function):
    #    beginRefEdit(track, idx) bumps an edit depth and allocates a 0x210-byte reference snapshot,
    #    notifyChange(ref, 1) follows `mov dl, 1`, endRefEdit(track, idx, -1, 1) follows `mov r9b, 1`.
    sv_fn = setvoice_fns[0] if setvoice_fns else None
    begin_edit = notify = end_edit = None
    if sv_fn:
        s, e = idx.fn_bounds(sv_fn)
        for _, t in idx.find_calls_in(s, e):
            ts, te = idx.fn_bounds(t)
            if re.match(rb".{0,24}\xff\x81..\x00\x00", idx.image[ts:ts + 0x30], re.S) and b"\xb9\x10\x02\x00\x00" in idx.image[ts:te]:
                begin_edit = t
                break
        body = idx.image[s:e]
        m_notify = re.search(rb"\xb2\x01[\x48\x49]\x8b[\xc0-\xff]\xe8(....)", body, re.S)
        if m_notify:
            call_rva = s + m_notify.end() - 5
            notify = call_rva + 5 + struct.unpack("<i", m_notify.group(1))[0]
        for m_end in re.finditer(rb"\x41\xb1\x01.{0,12}?\xe8(....)", body, re.S):
            call_rva = s + m_end.end() - 5
            target = call_rva + 5 + struct.unpack("<i", m_end.group(1))[0]
            tb = idx.fn_bounds(target)
            if notify and tb and tb[0] == target and any(ct == notify for _, ct in idx.find_calls_in(*tb)):
                end_edit = target
                break
    for name, bytes_name, rva in (("RVA_TRACK_BEGIN_REF_EDIT", "BYTES_BEGIN_REF_EDIT", begin_edit),
                                  ("RVA_REF_NOTIFY_CHANGE", "BYTES_NOTIFY_CHANGE", notify),
                                  ("RVA_TRACK_END_REF_EDIT", "BYTES_END_REF_EDIT", end_edit)):
        if rva is None:
            problems.append(f"{name} not found")
        else:
            found[name] = rva
            found[bytes_name] = idx.image[rva:rva + 16]

    # 7. NoteGroupReference vtable: the snapshot copy constructor called by beginRefEdit stores it first
    #    (`lea rax, [rip+vt]; mov [rcx], rax`). Slot +0x40 forwards newUndoRecord up the parent chain.
    if begin_edit:
        bs, be = idx.fn_bounds(begin_edit)
        alloc = idx.image.find(b"\xb9\x10\x02\x00\x00", bs, be)
        after = [t for p, t in idx.find_calls_in(bs, be) if alloc >= 0 and p >= alloc + 5]
        for t in after:
            cs, ce = idx.fn_bounds(t)
            m_vt = re.search(rb"\x48\x8d\x05(....)\x48\x89\x01", idx.image[cs:cs + 0x80], re.S)
            if m_vt:
                vt = cs + m_vt.start() + 7 + struct.unpack("<i", m_vt.group(1))[0]
                found["RVA_REF_VTABLE"] = vt
                undo = idx.qword_rva(vt + 0x40)
                found["RVA_REF_NEW_UNDO_RECORD"] = undo
                found["BYTES_NEW_UNDO_RECORD"] = idx.image[undo:undo + 16]
                break
    if "RVA_REF_VTABLE" not in found:
        problems.append("RVA_REF_VTABLE / RVA_REF_NEW_UNDO_RECORD not found")

    # 8. vocalModeInherited byte offset inside NoteGroupReference = voice struct offset (ref serializer:
    #    `lea rdx, [r13+disp32]` right before calling the voice serializer) + byte read before the key.
    inh_refs = [r for s_ in idx.find_exact_strings("vocalModeInherited") for r in idx.find_rip_refs(s_)]
    for r in inh_refs:
        m_byte = None
        for m_byte in re.finditer(rb"\x41\x0f\xb6\x45(.)", idx.image[r - 0x40:r], re.S):
            pass
        if not m_byte:
            continue
        voice_ser = idx.fn_bounds(r)[0]
        for p, caller in idx.find_callers(voice_ser):
            m_off = re.search(rb"\x49\x8d\x95(....)", idx.image[p - 16:p], re.S)
            if caller and m_off and any(idx.fn_bounds(x) and idx.fn_bounds(x)[0] == caller
                                        for s_ in idx.find_exact_strings("blickOffset") for x in idx.find_rip_refs(s_)):
                found["REF_FIELD_MODE_INHERITED"] = struct.unpack("<i", m_off.group(1))[0] + m_byte.group(1)[0]
                break
        if "REF_FIELD_MODE_INHERITED" in found:
            break
    if "REF_FIELD_MODE_INHERITED" not in found:
        problems.append("REF_FIELD_MODE_INHERITED not found")

    # 9. DB version vocal-mode name getter. The Voice panel refresh (references "Vocal Mode") calls
    #    `mov rax,[rsi]; lea rdx,[rbp+d8]; mov rcx,rsi; call [rax+slot]` on the looked-up version; the
    #    implementation copies a StringArray member (`mov r8d,[rcx+count]; mov rdx,[rcx+data]; ... call copy`).
    #    A sibling slot right before it is another StringArray getter of the same shape.
    slot = None
    for s_ in idx.find_exact_strings("Vocal Mode"):
        for r in idx.find_rip_refs(s_):
            b = idx.fn_bounds(r)
            m_slot = b and re.search(rb"\x48\x8b\x06\x48\x8d\x55.\x48\x8b\xce\xff\x50(.)", idx.image[b[0]:b[1]], re.S)
            if m_slot:
                slot = m_slot.group(1)[0]
                break
        if slot is not None:
            break
    getter_pat = re.compile(rb"\x40\x53\x48\x83\xec\x20\x33\xc0\x48\x8b\xda\x48\x89\x02\x48\x89\x42\x08"
                            rb"\x44\x8b\x41(.)\x48\x8b\x51(.)\x48\x8b\xcb\xe8", re.S)
    getters = {m.start(): m for m in getter_pat.finditer(idx.image, idx.text_va, idx.text_end)}
    for g, m in getters.items() if slot is not None else ():
        needle = struct.pack("<Q", idx.image_base + g)
        pos = idx.image.find(needle)
        while pos >= 0:
            vt = pos - slot
            if (pos % 8 == 0 and idx.qword_rva(pos - 8) in getters
                    and not idx.text_va <= idx.qword_rva(vt - 8) < idx.text_end
                    and all(idx.text_va <= idx.qword_rva(q) < idx.text_end for q in range(vt, pos, 8))):
                break
            pos = idx.image.find(needle, pos + 1)
        if pos >= 0 and m.group(1)[0] == m.group(2)[0] + 0x0c:
            found["RVA_DB_VERSION_VOCAL_MODES"] = g
            found["BYTES_VOCAL_MODES"] = idx.image[g:m.end() - 1]
            found["DB_VERSION_SLOT_VOCAL_MODES"] = slot
            found["DB_VERSION_FIELD_VOCAL_MODES"] = m.group(2)[0]
            break
    if "RVA_DB_VERSION_VOCAL_MODES" not in found:
        problems.append("RVA_DB_VERSION_VOCAL_MODES not found")

    # 9. Synthesis results (sv_phoneme_timing), from the SV:getPhonemesForGroup binding: `add rcx, <results field>;
    #    call <group result>; ...; mov rdi, [rax+notes]; movsxd rax, [rax+notes+0xc]; ...; mov rcx, [rdi];
    #    cmp dword [rcx+<status>], 1; jne ...; lea rdx, [rbp+..]; call <per-note phoneme text>`.
    site_re = re.compile(rb"\x48\x81\xc1(....)\xe8(....)(?:(?!\xe8).){0,24}?\x48\x8b\x78(.)\x48\x63\x40(.)"
                         rb".{0,40}?\x48\x8b\x0f\x83\xb9(....)\x01", re.S)
    for s_rva in idx.find_exact_strings("getPhonemesForGroup"):
        for ref in idx.find_rip_refs(s_rva):
            bounds = idx.fn_bounds(ref)
            if not bounds:
                continue
            m_site = site_re.search(idx.image, ref, bounds[1])
            if not m_site or m_site.group(4)[0] != m_site.group(3)[0] + 0x0c:
                continue
            site = m_site.start()
            found["RVA_PHONEMES_BINDING_SITE"] = site
            found["BYTES_PHONEMES_BINDING_SITE"] = idx.image[site:m_site.end()]
            found["DOCUMENT_FIELD_SYNTH_RESULTS"] = struct.unpack("<i", m_site.group(1))[0]
            getter = site + 12 + struct.unpack("<i", m_site.group(2))[0]
            found["RVA_GROUP_RESULT"] = getter
            found["BYTES_GROUP_RESULT"] = idx.image[getter:getter + 40]
            found["GROUP_RESULT_FIELD_NOTES"] = m_site.group(3)[0]
            found["NOTE_RESULT_FIELD_STATUS"] = struct.unpack("<i", m_site.group(5))[0]
            m_call = re.compile(rb"\x48\x8d\x55.\xe8(....)", re.S).search(idx.image, m_site.end(), m_site.end() + 0x20)
            if m_call:
                helper = m_call.end() + struct.unpack("<i", m_call.group(1))[0]
                m_body = re.compile(rb"\x8b\x81(....)\x85\xc0\x0f\x8e....\x48\x8b\x81(....)\x48\x8b\x08"
                                    rb"\x48\x8b\x79(.)\x48\x63\x41(.)\x4c\x8d\x3c\xc7\x49\x3b\xff\x74", re.S
                                    ).search(idx.image, helper, helper + 0x80)
                if m_body and struct.unpack("<i", m_body.group(1))[0] == struct.unpack("<i", m_body.group(2))[0] + 0x0c:
                    found["RVA_NOTE_PHONEME_TEXT_BODY"] = m_body.start()
                    found["BYTES_NOTE_PHONEME_TEXT_BODY"] = m_body.group(0)
                    found["NOTE_RESULT_FIELD_SYLLABLES"] = struct.unpack("<i", m_body.group(2))[0]
                    found["SYLLABLE_FIELD_PHONEMES"] = m_body.group(3)[0]
            break
        if "RVA_PHONEMES_BINDING_SITE" in found:
            break
    for name in ("RVA_PHONEMES_BINDING_SITE", "RVA_NOTE_PHONEME_TEXT_BODY"):
        if name not in found:
            problems.append(f"{name} not found (SV:getPhonemesForGroup binding)")

    return found, problems


def find_application(process, base, idx, lua_offsets):
    def ptr(addr):
        d = read_mem(process, addr, 8) if addr and addr % 8 == 0 else None
        return struct.unpack("<Q", d)[0] if d else None

    def in_image(addr):
        return addr is not None and base <= addr < base + len(idx.image)

    win_arr_off = lua_offsets["APP_FIELD_WINDOWS"]
    win_cnt_off = lua_offsets["APP_FIELD_WINDOW_COUNT"]
    holder_win_off = lua_offsets["HOLDER_FIELD_WINDOW"]
    win_doc_off = lua_offsets["WINDOW_FIELD_DOCUMENT"]

    matches = set()
    for rva, size in idx.writable:
        for off in range(rva, rva + (size // 8) * 8, 8):
            app = struct.unpack_from("<Q", idx.image, off)[0]
            if not (0x10000 < app < USER_ADDRESS_LIMIT and app % 16 == 0 and not in_image(app)):
                continue
            head = read_mem(process, app, win_cnt_off + 4)
            if head is None or not in_image(struct.unpack_from("<Q", head, 0)[0]):
                continue
            count = struct.unpack_from("<i", head, win_cnt_off)[0]
            if not 1 <= count <= 64:
                continue
            arr = struct.unpack_from("<Q", head, win_arr_off)[0]
            holder = ptr(arr + 8 * (count - 1))
            window = ptr(holder + holder_win_off) if holder else None
            doc = ptr(window + win_doc_off) if window else None
            mgr = ptr(doc + DOCUMENT_FIELD_SCRIPT_MANAGER) if doc else None
            if not mgr or ptr(mgr + MANAGER_FIELD_DOCUMENT) != doc:
                continue
            doc_vt = ptr(doc)
            if in_image(doc_vt):
                matches.add((off, struct.unpack_from("<Q", head, 0)[0] - base, doc_vt - base))
    if len(matches) != 1:
        return {}, f"expected 1 application singleton, found {len(matches)}"
    inst, app_vt, doc_vt = matches.pop()
    return {"RVA_APP_INSTANCE": inst, "RVA_APP_VTABLE": app_vt, "RVA_DOCUMENT_VTABLE": doc_vt}, None


def locate_project_constants(idx):
    """sv_project.c: Document::save, the recovery-folder getter, operator delete and the project file field."""
    found, problems = {}, []
    msg = "Projects cannot be saved to the recovery folder. Please select another location."
    fns = {idx.fn_bounds(r)[0] for s_ in idx.find_exact_strings(msg) for r in idx.find_rip_refs(s_) if idx.fn_bounds(r)}
    if len(fns) != 1:
        return found, [f"Document::save not found (functions referencing the recovery-folder message: {len(fns)})"]
    save = fns.pop()
    ss, se = idx.fn_bounds(save)
    m_doc = re.search(rb"\x4c\x8b\xb9(....)", idx.image[ss:ss + 0x40], re.S)
    if not m_doc:
        return found, ["Document::save: no `mov r15, [rcx+DOCUMENT_FIELD_PROJECT]` in its prologue"]
    found["RVA_DOCUMENT_SAVE"] = save
    found["BYTES_DOCUMENT_SAVE"] = idx.image[save:ss + m_doc.end()]
    found["DOCUMENT_FIELD_PROJECT"] = struct.unpack("<i", m_doc.group(1))[0]
    m_file = re.search(rb"\x49\x8d\x8f(....)", idx.image[ss:se], re.S)
    if m_file:
        found["PROJECT_FIELD_FILE"] = struct.unpack("<i", m_file.group(1))[0]
    else:
        problems.append("PROJECT_FIELD_FILE not found (`lea rcx, [r15+disp32]` in Document::save)")
    calls = idx.find_calls_in(ss, se)
    recovery_fns = {idx.fn_bounds(r)[0] for s_ in idx.find_exact_strings("recovery")
                    for r in idx.find_rip_refs(s_) if idx.fn_bounds(r)}
    if calls and calls[0][1] in recovery_fns:
        rf = calls[0][1]
        found["RVA_RECOVERY_FOLDER"] = rf
        found["BYTES_RECOVERY_FOLDER"] = idx.image[rf:rf + 16]
    else:
        problems.append("RVA_RECOVERY_FOLDER not found (first call in Document::save, referencing \"recovery\")")
    # First String release: `lock xadd [rcx],eax; dec eax; cmp eax,r14d; jne +5; call operator delete`.
    m_free = re.search(rb"\xf0\x0f\xc1\x01\xff\xc8\x41\x3b\xc6\x75\x05\xe8(....)", idx.image[ss:se], re.S)
    if m_free:
        free_rva = ss + m_free.end() + struct.unpack("<i", m_free.group(1))[0]
        found["RVA_HOST_FREE"] = free_rva
        found["BYTES_HOST_FREE"] = idx.image[free_rva:free_rva + 5]
    else:
        problems.append("RVA_HOST_FREE not found (String release in Document::save)")
    audio_found, audio_problems = locate_audio_import_constants(idx, found.get("DOCUMENT_FIELD_PROJECT"))
    found.update(audio_found)
    open_found, open_problems = locate_open_constants(idx, ss, se)
    found.update(open_found)
    cleanup_found, cleanup_problems = locate_cleanup_constants(idx)
    found.update(cleanup_found)
    mp3_found, mp3_problems = locate_mp3_constants(idx)
    found.update(mp3_found)
    extract_found, extract_problems = locate_extract_constants(idx)
    found.update(extract_found)
    return found, problems + audio_problems + open_problems + cleanup_problems + mp3_problems + extract_problems


def locate_extract_constants(idx):
    """sv_project.c: Voice-to-MIDI (Extract Notes from Audio): the job start, the dialog closure's _Do_call that
    encodes the settings layout, the dialog's OK-handler defaults and sensitivity transform, and the audio-file getter
    that tells audio references from note references."""
    found, problems = {}, []
    # _Do_call copies the settings (int +0x20, flags +0x24/+0x25, String +0x28), then calls the job start with
    # closure+8 (Document), the selection's reference array and the copy.
    copy = re.compile(rb"\x44\x8b\x42\x20\x44\x89\x40.\x0f\xb6\x52\x24\x88\x50.\x41\x0f\xb6\x49\x25", re.S)
    sites = [m.start() for m in copy.finditer(idx.image)]
    calls = []
    for site in sites:
        b = idx.fn_bounds(site)
        if not b:
            continue
        m = re.compile(rb"\x49\x8b\x4a\x08\xe8(....)", re.S).search(idx.image, site, b[1])
        if m:
            calls.append((b[0], m.end(), m.end() + i32(m.group(1))))
    if len(calls) != 1:
        return found, [f"RVA_EXTRACT_NOTES_CALL not found (settings-copy sites calling with closure+8: {len(calls)})"]
    do_call, call_end, start = calls[0]
    found["RVA_EXTRACT_NOTES_CALL"] = do_call
    found["BYTES_EXTRACT_NOTES_CALL"] = idx.image[do_call:call_end]
    alloc = idx.image.find(b"\xb9\x18\x00\x00\x00", start, start + 0x40)
    if alloc < 0:
        problems.append("RVA_EXTRACT_NOTES: no 0x18-byte shared state allocation near its start")
    else:
        found["RVA_EXTRACT_NOTES"] = start
        found["BYTES_EXTRACT_NOTES"] = idx.image[start:alloc + 5]
    # The OK handler saves "audioTranscriptionLanguage" and starts the settings from two constants, 20 and flags 1/0.
    defaults = re.compile(rb"\x66\x0f\x6f\x05(....)\x0f\x11\x44\x24.\x66\x0f\x6f\x0d(....)\x0f\x11\x4c\x24."
                          rb"\xc7\x45.\x14\x00\x00\x00\x66\xc7\x45.\x01\x00", re.S)
    sens = re.compile(rb"\x49\x8b\x45\x10\xf2\x0f\x10\x88....\xf2\x0f\x5e\x0d(....)\xf2\x0f\x10\x05(....)\xf2\x0f\x5c\xc1"
                      rb"\xf2\x0f\x11\x44", re.S)
    hits = []
    for fs, fe in string_functions(idx, "audioTranscriptionLanguage"):
        d, t = defaults.search(idx.image, fs, fe), sens.search(idx.image, fs, fe)
        if d and t:
            hits.append((d, t))
    if len(hits) != 1:
        return found, problems + [f"Voice-to-MIDI OK handler not found (functions with its defaults: {len(hits)})"]
    d, t = hits[0]
    found["RVA_EXTRACT_DEFAULTS_SITE"] = d.start()
    found["BYTES_EXTRACT_DEFAULTS"] = idx.image[d.start():d.end()]
    found["RVA_EXTRACT_DEFAULTS_A"] = d.start(1) + 4 + i32(d.group(1))
    found["RVA_EXTRACT_DEFAULTS_B"] = d.start(2) + 4 + i32(d.group(2))
    found["RVA_EXTRACT_SENSITIVITY_SITE"] = t.start()
    found["BYTES_EXTRACT_SENSITIVITY"] = idx.image[t.start():t.end()]
    found["RVA_EXTRACT_PERCENT"] = t.start(1) + 4 + i32(t.group(1))
    found["RVA_EXTRACT_ONE"] = t.start(2) + 4 + i32(t.group(2))
    # The completion names the group after the reference's audio file: its first call taking the reference is the
    # getter that returns "" when `[ref+field]` (the audio source) is NULL.
    getters = set()
    for fs, fe in string_functions(idx, "Extracted From Audio"):
        for _, target in idx.find_calls_in(fs, fe):
            m = re.match(rb"(?:.{0,24}?)\x48\x83\xb9(....)\x00", idx.image[target:target + 0x20], re.S)
            if m:
                getters.add((target, i32(m.group(1)), target + m.end()))
    if len(getters) != 1:
        return found, problems + [f"RVA_REF_AUDIO_FILE not found (audio-source getters called by the completion: {len(getters)})"]
    getter, field, end = getters.pop()
    found["RVA_REF_AUDIO_FILE"] = getter
    found["BYTES_REF_AUDIO_FILE"] = idx.image[getter:end]
    found["REF_FIELD_AUDIO_SOURCE"] = field
    # The last call with this=audio source, out=File, arg=parent folder returns its resolved path.
    resolver = re.compile(rb"\x4c\x8b\xc0\x48\x8b\xd7\x48\x8b\xcb\xe8(....)", re.S)
    call = resolver.search(idx.image, getter, idx.fn_bounds(getter)[1])
    if call:
        target = call.end() + i32(call.group(1))
        load = re.compile(rb"\x48\x8b\x41(.)\x80\x38\x00", re.S).search(idx.image, target, target + 0x30)
        if load:
            found["RVA_AUDIO_PATH_RESOLVER"] = target
            found["AUDIO_SOURCE_FIELD_PATH"] = load.group(1)[0]
            found["BYTES_AUDIO_PATH_RESOLVER"] = idx.image[target:load.end()]
    if "RVA_AUDIO_PATH_RESOLVER" not in found:
        problems.append("Audio file path field not found in the reference's path resolver")
    return found, problems


def locate_cleanup_constants(idx):
    """sv_project.c: the loader's question about short silences and overlapping notes, its closure and handler."""
    found = {}
    fns = string_functions(idx, "The imported project contains many short silences and/or overlapping notes.")
    if len(fns) != 1:
        return found, [f"RVA_CLEANUP_QUESTION not found (functions referencing its message: {len(fns)})"]
    question = fns.pop()[0]
    m_arg = re.search(rb"\x4c\x8b\xf1", idx.image[question:question + 0x60])
    if not m_arg:
        return found, ["RVA_CLEANUP_QUESTION: no `mov r14, rcx` in its prologue"]
    found["RVA_CLEANUP_QUESTION"] = question
    found["BYTES_CLEANUP_QUESTION"] = idx.image[question:question + m_arg.end()]
    callers = idx.find_callers(question)
    if len(callers) != 1:
        return found, [f"RVA_CLEANUP_SITE not found (calls of the cleanup question: {len(callers)})"]
    call = callers[0][0]
    # The closure: `mov ecx,size; call operator new; mov rbx,rax; lea rax,[rip+vtable]; ...; lea rcx,[rsp+d8]; call`.
    builds = list(re.finditer(rb"\xb9.\x00\x00\x00\xe8....\x48\x8b\xd8\x48\x8d\x05(....)", idx.image[call - 0x80:call], re.S))
    if not builds or not re.fullmatch(rb"\x48\x8d\x4c\x24.", idx.image[call - 5:call], re.S):
        return found, ["RVA_CLEANUP_SITE: no closure construction before the cleanup question's call"]
    m = builds[-1]
    site = call - 0x80 + m.start()
    vtable = call - 0x80 + m.end() + i32(m.group(1))
    found["RVA_CLEANUP_SITE"] = site
    found["BYTES_CLEANUP_SITE"] = idx.image[site:call + 1]
    found["RVA_CLEANUP_CLOSURE_VTABLE"] = vtable
    do_call, delete = idx.qword_rva(vtable + 16), idx.qword_rva(vtable + 32)
    m_call = re.match(rb"\x8b\x12\x48\x83\xc1(.)\xe9(....)", idx.image[do_call:do_call + 11], re.S)
    if not m_call:
        return found, ["RVA_CLEANUP_CLOSURE_CALL: vtable slot 2 is not `mov edx,[rdx]; add rcx,n; jmp handler`"]
    found["RVA_CLEANUP_CLOSURE_CALL"] = do_call
    found["BYTES_CLEANUP_CLOSURE_CALL"] = m_call.group(0)
    found["RVA_CLEANUP_CLOSURE_DELETE"] = delete
    found["BYTES_CLEANUP_CLOSURE_DELETE"] = idx.image[delete:delete + 22]
    answer = do_call + 11 + i32(m_call.group(2))
    m_answer = re.compile(rb"\x85\xd2\x75.\x48\x8b\x09\xe9....\x83\xfa\x01\x0f\x85....\x48\x8b\x71\x08\x48\x63\x41(.)",
                          re.S).search(idx.image, answer, answer + 0x60)
    if not m_answer:
        return found, ["RVA_CLEANUP_ANSWER: no answer 0 / 1 branches at the start of the closure's handler"]
    found["RVA_CLEANUP_ANSWER"] = answer
    found["BYTES_CLEANUP_ANSWER"] = idx.image[answer:m_answer.end()]
    found["CLEANUP_CLOSURE_FIELD_GROUP_COUNT"] = m_call.group(1)[0] + m_answer.group(1)[0]
    return found, []


def locate_mp3_constants(idx):
    """sv_project.c: the two `.mp3` checks that lead to the question about converting the file to WAV."""
    found, problems = {}, []
    fns = string_functions(idx, "MP3 files do not support sample-exact seeking. Convert to WAV format?")
    if len(fns) != 1:
        return found, [f"MP3 question not found (functions referencing its message: {len(fns)})"]
    # `lea rdx,".mp3"; mov rcx,rbx | lea rcx,[rbp+d8]; call check; test al,al; je importUnchanged`, then the question.
    check = {"MP3_OPEN_SITE": rb"\x48\x8d\x15....\x48\x8b\xcb\xe8....\x84\xc0\x74",
             "MP3_CHOOSER_SITE": rb"\x48\x8d\x15....\x48\x8d\x4d.\xe8....\x84\xc0\x74"}
    callers = [c[0] for c in idx.find_callers(fns.pop()[0])]
    for name, pattern in check.items():
        sites = {m.start(): m.group(0) for call in callers
                 for m in re.compile(pattern, re.S).finditer(idx.image, idx.fn_bounds(call)[0], call)}
        if len(sites) == 1:
            (found["RVA_" + name], found["BYTES_" + name]), = sites.items()
        else:
            problems.append(f"RVA_{name} not found (matching .mp3 checks before the question's calls: {len(sites)})")
    return found, problems


def locate_open_constants(idx, save_start, save_end):
    """sv_project.c: the Open Recent file loader, and where Document::save stores the saved mark."""
    found, problems = {}, []
    # The Open Recent handler references the menu text and passes the loader to its lambda as `lea rax,[rip+fn]`.
    fns = {idx.fn_bounds(r) for s_ in idx.find_exact_strings("Open Recent") for r in idx.find_rip_refs(s_)
           if idx.fn_bounds(r)}
    loaders = set()
    for fs, fe in fns:
        for m in re.finditer(rb"\x48\x8d\x05(....)", idx.image[fs:fe], re.S):
            target = fs + m.end() + struct.unpack("<i", m.group(1))[0]
            if idx.text_va <= target < idx.text_end and (idx.fn_bounds(target) or (None,))[0] == target:
                loaders.add(target)
    if len(loaders) == 1:
        loader = loaders.pop()
        found["RVA_DOCUMENT_OPEN_FILE"] = loader
        found["BYTES_DOCUMENT_OPEN_FILE"] = idx.image[loader:loader + 29]
    else:
        problems.append(f"RVA_DOCUMENT_OPEN_FILE not found (functions passed by the \"Open Recent\" handler: {len(loaders)})")
    # mark = (next-1 < count && items[next-1]) ? items[next-1]->mark : 0; doc->savedMark = mark
    site = re.compile(rb"\x48\x63\x8e(....)\x8d\x41\xff\x3b\x86(....)\x73.\x48\x8b\x86(....)\x48\x8b\x54\xc8\xf8"
                      rb"\x48\x85\xd2\x74.\x48\x8b\x42(.)\xeb.\x49\x8b\xc5\x48\x89\x86(....)", re.S)
    hits = list(site.finditer(idx.image, save_start, save_end))
    if len(hits) == 1:
        m = hits[0]
        found["RVA_SAVED_MARK_SITE"] = m.start()
        found["BYTES_SAVED_MARK_SITE"] = m.group(0)
        found["DOCUMENT_FIELD_UNDO_NEXT"] = struct.unpack("<i", m.group(1))[0]
        found["DOCUMENT_FIELD_UNDO_COUNT"] = struct.unpack("<i", m.group(2))[0]
        found["DOCUMENT_FIELD_UNDO_ITEMS"] = struct.unpack("<i", m.group(3))[0]
        found["UNDO_ENTRY_FIELD_MARK"] = m.group(4)[0]
        found["DOCUMENT_FIELD_SAVED_MARK"] = struct.unpack("<i", m.group(5))[0]
    else:
        problems.append(f"RVA_SAVED_MARK_SITE not found (saved-mark stores in Document::save: {len(hits)})")
    return found, problems


def locate_audio_import_constants(idx, doc_field):
    """sv_project.c: the Import Audio worker, the audio app singleton getter and findFormatForFileExtension."""
    found, problems = {}, []
    if doc_field is None:
        return found, ["RVA_IMPORT_AUDIO not searched (DOCUMENT_FIELD_PROJECT unknown)"]
    # The worker takes a closure whose first field is the Document: `mov rax,[rcx]; mov rbx,[rax+project]` early on.
    marker = b"\x48\x8b\x01\x48\x8b\x98" + struct.pack("<i", doc_field)
    callers = {idx.fn_bounds(r) for s_ in idx.find_exact_strings(".mp3") for r in idx.find_rip_refs(s_) if idx.fn_bounds(r)}
    workers = {t for fs, fe in callers for _, t in idx.find_calls_in(fs, fe)
               if marker in idx.image[t:t + 0x20]}
    if len(workers) == 1:
        w = workers.pop()
        found["RVA_IMPORT_AUDIO"] = w
        found["BYTES_IMPORT_AUDIO"] = idx.image[w:idx.image.find(marker, w) + len(marker)]
    else:
        problems.append(f"RVA_IMPORT_AUDIO not found (callees of \".mp3\" checks reading the Document's project: {len(workers)})")
    # Format check: function referencing "The audio file format is not supported.". Its first call returns the audio
    # app singleton; `lea rcx,[app+disp8]; call findFormatForFileExtension` follows.
    fns = {idx.fn_bounds(r) for s_ in idx.find_exact_strings("The audio file format is not supported.")
           for r in idx.find_rip_refs(s_) if idx.fn_bounds(r)}
    if len(fns) != 1:
        return found, problems + [f"Import Audio format check not found (functions: {len(fns)})"]
    fs, fe = fns.pop()
    calls = idx.find_calls_in(fs, fe)
    m = re.search(rb"\x48\x8d[\x48-\x4b\x4d-\x4f](.)\xe8(....)", idx.image[fs:fe], re.S)
    if not calls or not m:
        return found, problems + ["RVA_AUDIO_APP / RVA_FIND_FORMAT_FOR_EXT not found in the Import Audio format check"]
    app = calls[0][1]
    rip = idx.image.find(b"\x48\x8b\x05", app, app + 0x40)   # first RIP-relative load of the singleton slot
    find_fmt = fs + m.end() + struct.unpack("<i", m.group(2))[0]
    found["RVA_AUDIO_APP"] = app
    found["BYTES_AUDIO_APP"] = idx.image[app:rip if rip > app else app + 15]
    found["AUDIO_APP_FIELD_FORMATS"] = m.group(1)[0]
    found["RVA_FIND_FORMAT_FOR_EXT"] = find_fmt
    found["BYTES_FIND_FORMAT_FOR_EXT"] = idx.image[find_fmt:find_fmt + 24]
    return found, problems


def i32(raw):
    return struct.unpack("<i", raw)[0]


def string_functions(idx, text):
    """Bounds of the functions whose code references the exact string."""
    return {idx.fn_bounds(r) for s_ in idx.find_exact_strings(text) for r in idx.find_rip_refs(s_) if idx.fn_bounds(r)}


def locate_render_constants(idx):
    """sv_render.c: the Render panel's export, start, failure, abort and progress sites, the engine's wait for
    synthesis, and the output-file listers."""
    found, problems = {}, []

    def one_site(label, text, pattern):
        """The single match in the functions referencing text, or anywhere in .text when text is None."""
        fns = string_functions(idx, text) if text else {(idx.text_va, idx.text_end)}
        hits = [m for fs, fe in fns for m in re.compile(pattern, re.S).finditer(idx.image, fs, fe)]
        if len(hits) != 1:
            where = f"in {len(fns)} functions referencing {text!r}" if text else "in .text"
            problems.append(f"{label} not found ({where}: {len(hits)} matches)")
            return None
        found[f"RVA_{label}"] = hits[0].start()
        found[f"BYTES_{label}"] = hits[0].group(0)
        return hits[0]

    def same(name, value):
        if name in found and found[name] != value:
            problems.append(f"{name}: sites disagree ({found[name]:#x} vs {value:#x})")
        found.setdefault(name, value)

    def double_at(m, group):
        return struct.unpack_from("<d", idx.image, m.end(group) + i32(m.group(group)))[0]

    def call_target(m, group):
        return m.end(group) + i32(m.group(group))

    # Export button: Document's project, then Document -> audio -> engine, busy check, project render folder check.
    m = one_site("DOC_PROJECT_SITE", "Choose render destination", rb"\x48\x8b\x81(....)\x48\x8b\xb8(....)")
    if m:
        found["DOCUMENT_FIELD_PROJECT"] = i32(m.group(2))
    m = one_site("ENGINE_SITE", "Choose render destination",
                 rb"\x49\x8b\x85(....)\x48\x8b\x98(....)\x48\x89\x5c\x24.\x48\x8b\x8b(....)\x0f\xb6\x81(....)"
                 rb"\x84\xc0\x0f\x85....\x48\x8b\x87(....)\x80\x38\x00")
    if m:
        found["DOCUMENT_FIELD_AUDIO"] = i32(m.group(2))
        found["AUDIO_FIELD_ENGINE"] = i32(m.group(3))
        same("ENGINE_FIELD_BUSY", i32(m.group(4)))
        found["PROJECT_FIELD_RENDER_DIR"] = i32(m.group(5))
        # With a folder set, the handler jumps to the existing-file check: its first call lists existing outputs.
        jne = idx.image[m.end():m.end() + 6]
        listers = []
        if jne[:2] == b"\x0f\x85":
            target = m.end() + 6 + i32(jne[2:])
            listers = [t for _, t in idx.find_calls_in(target, target + 0x20)][:1]
        if listers:
            existing = listers[0]
            fs, fe = idx.fn_bounds(existing)
            calls = idx.find_calls_in(fs, fe)
            tail = list(re.finditer(rb"\x48\x8d\x4c\x24(.)\xe8(....)\x48\x8b\x4c\x24\1", idx.image[fs:fe], re.S))
            if calls and tail and idx.image[fe - 5] == 0xE9:
                found["RVA_RENDER_LIST_EXISTING"] = found["RVA_EXISTING_HEAD"] = existing
                found["BYTES_EXISTING_HEAD"] = idx.image[existing:calls[0][0] + 5]
                found["RVA_RENDER_LIST_OUTPUTS"] = calls[0][1]
                t0 = fs + tail[-1].start()
                found["RVA_EXISTING_TAIL"] = t0
                found["BYTES_EXISTING_TAIL"] = idx.image[t0:fe]
                found["RVA_STRING_ARRAY_CLEAR"] = fs + tail[-1].end(2) + i32(tail[-1].group(2))
                same("RVA_HEAP_FREE", fe + i32(idx.image[fe - 4:fe]))
            else:
                problems.append("RVA_RENDER_LIST_EXISTING: unexpected shape (first call, String array clear, tail jump)")
        else:
            problems.append("RVA_RENDER_LIST_EXISTING not found (first call after the render folder check)")
    # Start: busy check, prepare, set pending and busy, store and set the synthesizer rate.
    m = one_site("START_SITE", "Failed to start bouncing.",
                 rb"\x48\x8b\x47\x08\x48\x8b\x98(....)\x0f\xb6\x83(....)\x84\xc0\x0f\x85....\x48\x8b\xcb\xe8(....)"
                 rb"\x84\xc0\x74.\xb9\x01\x00\x00\x00\x8b\xc1\x86\x83(....)\x86\x8b(....)\x48\x8b\x4b(.)"
                 rb"\x48\x8b\x81(....)\x48\x89\x83(....)\xf2\x0f\x10\x0d(....)\xe8(....)")
    if m:
        same("AUDIO_FIELD_ENGINE", i32(m.group(1)))
        same("ENGINE_FIELD_BUSY", i32(m.group(2)))
        found["RVA_RENDER_PREPARE"] = call_target(m, 3)
        found["ENGINE_FIELD_PENDING"] = i32(m.group(4))
        same("ENGINE_FIELD_BUSY", i32(m.group(5)))
        found["ENGINE_FIELD_SYNTH"] = m.group(6)[0]
        found["SYNTH_FIELD_RATE"] = i32(m.group(7))
        found["ENGINE_FIELD_SAVED_RATE"] = i32(m.group(8))
        if double_at(m, 9) != 1.0:
            problems.append(f"START_SITE: the start rate is {double_at(m, 9)}, sv_render.c assumes START_RATE 1.0")
        found["RVA_SYNTH_SET_RATE"] = call_target(m, 10)
    # Failure cleanup after prepare: clear the buffer array, release the writers and clear their array.
    m = one_site("FAIL_SITE", "Failed to start bouncing.",
                 rb"\x44\x89\xb3(....)\x83\xbb(....)\x00\x74.\x48\x8b\x8b(....)\xe8(....)\x4c\x89\xb3(....)"
                 rb"\x44\x89\xb3(....)\x48\x8d\x8b(....)\xe8(....)\x83\xbb(....)\x00\x74.\x48\x8b\x8b(....)\xe8(....)"
                 rb"\x4c\x89\xb3(....)\x44\x89\xb3(....)")
    if m:
        buffers, writers = i32(m.group(3)), i32(m.group(7))
        layout = [i32(m.group(g)) for g in (1, 2, 5, 6, 9, 10, 12, 13)]
        if layout != [buffers + 12, buffers + 8, buffers, buffers + 8, writers + 8, writers, writers, writers + 8]:
            problems.append("FAIL_SITE: array fields are not {data, int allocated, int used} as sv_render.c assumes")
        found["ENGINE_FIELD_BUFFERS"] = buffers
        found["ENGINE_FIELD_WRITERS"] = writers
        same("RVA_HEAP_FREE", call_target(m, 4))
        same("RVA_HEAP_FREE", call_target(m, 11))
        found["RVA_WRITER_ARRAY_CLEAR"] = call_target(m, 8)
    # Abort button: busy check, set abort, stop the bounce thread.
    m = one_site("ABORT_SITE", "Choose render destination",
                 rb"\x0f\xb6\x81(....)\x84\xc0\x74.\x41\xbc\x01\x00\x00\x00\x44\x86\xa1(....)\x48\x81\xc1(....)"
                 rb"\xf2\x0f\x10\x0d(....)\xe8(....)")
    if m:
        same("ENGINE_FIELD_BUSY", i32(m.group(1)))
        found["ENGINE_FIELD_ABORT"] = i32(m.group(2))
        found["ENGINE_FIELD_THREAD"] = i32(m.group(3))
        if double_at(m, 4) != 200.0:
            problems.append(f"ABORT_SITE: the wait is {double_at(m, 4)} ms, sv_render.c assumes ABORT_WAIT_MS 200.0")
        found["RVA_BOUNCE_THREAD_STOP"] = call_target(m, 5)
    # Progress timer (reached through a vtable, no string of its own): busy and not pending, then the source's
    # position / length through its vtable. The shape is distinctive enough to be unique in .text.
    m = one_site("PROGRESS_SITE", None,
                 rb"\x0f\xb6\x83(....)\x84\xc0\x74.\x0f\xb6\x83(....)\x84\xc0\x75.\x48\x8b\x43(.)\x48\x8d\x4b\3"
                 rb"\xff\x50(.)\x0f\x57\xf6\xf2\x48\x0f\x2a\xf0\x48\x8b\x43\3\x48\x8d\x4b\3\xff\x50(.)"
                 rb"\x0f\x57\xc9\xf2\x48\x0f\x2a\xc8")
    if m:
        same("ENGINE_FIELD_BUSY", i32(m.group(1)))
        same("ENGINE_FIELD_PENDING", i32(m.group(2)))
        found["ENGINE_FIELD_SOURCE"] = m.group(3)[0]
        found["SOURCE_SLOT_POSITION"] = m.group(4)[0]
        found["SOURCE_SLOT_LENGTH"] = m.group(5)[0]
    # The engine's time-slice callback (reached through a vtable, no string): with busy set and pending set, it calls
    # the synthesizer's pending-job count and keeps waiting while the count is positive.
    m = one_site("SYNTH_WAIT_SITE", None,
                 rb"\x0f\xb6\x81(....)\x84\xc0\x74.\x0f\xb6\x81(....)\x45\x33\xed\x84\xc0\x74.\x48\x8b\x49(.)"
                 rb"\xe8(....)\x85\xc0\x7f.")
    if m:
        same("ENGINE_FIELD_BUSY", i32(m.group(1)))
        same("ENGINE_FIELD_PENDING", i32(m.group(2)))
        same("ENGINE_FIELD_SYNTH", m.group(3)[0])
        found["RVA_SYNTH_PENDING"] = call_target(m, 4)
    # Which files an export writes: the output lister and prepare read the project (via the synthesizer) and test
    # its "export mix" flag, then each track's "render enabled" flag. sv_render_start overrides both for one start.
    def site_in(label, start, length, pattern):
        hits = list(re.compile(pattern, re.S).finditer(idx.image, start, start + length))
        if len(hits) != 1:
            problems.append(f"{label} not found ({len(hits)} matches after {start:#x})")
            return None
        found[f"RVA_{label}"] = hits[0].start()
        found[f"BYTES_{label}"] = hits[0].group(0)
        return hits[0]

    track_loop = (rb"\x39(.)(....)(?:\x0f\x8e....\x4c\x89\x74\x24.|\x7e.)\x45\x33\xf6\x3b\1\2(?:\x4c\x89\x7c\x24.)?"
                  rb"\x73.\x48\x8b\x86(....)\x49\x8b\x0c\x06\xeb\x02\x33\xc9\x80\x79(.)\x00(?:\x0f\x84..|\x74.)")
    outputs = found.get("RVA_RENDER_LIST_OUTPUTS")
    if outputs:
        m = site_in("OUTPUTS_MIX_SITE", outputs, 0x40,
                    rb"\x48\x8b\x41(.)\x4c\x8d\x25....\x48\x8b\xda\x4c\x8d\x2d....\x48\x8b\xe9\x48\x8b\xb0(....)"
                    rb"\x80\xbe(....)\x00")
        if m:
            same("ENGINE_FIELD_SYNTH", m.group(1)[0])
            found["SYNTH_FIELD_PROJECT"] = i32(m.group(2))
            found["PROJECT_FIELD_EXPORT_MIX"] = i32(m.group(3))
        m = site_in("OUTPUTS_TRACK_SITE", outputs, 0x200, track_loop)
        if m:
            found["PROJECT_FIELD_TRACK_COUNT"] = i32(m.group(2))
            found["PROJECT_FIELD_TRACK_ARRAY"] = i32(m.group(3))
            found["TRACK_FIELD_RENDER"] = m.group(4)[0]
    prepare = found.get("RVA_RENDER_PREPARE")
    if prepare:
        m = site_in("PREPARE_HEAD_SITE", prepare, 0x40, rb"\x48\x8b\xf9\x48\x8b\x41(.)\x48\x8b\xb0(....)")
        if m:
            same("ENGINE_FIELD_SYNTH", m.group(1)[0])
            same("SYNTH_FIELD_PROJECT", i32(m.group(2)))
        m = site_in("PREPARE_MIX_SITE", prepare, 0x300, rb"\x80\xbe(....)\x00\x74.")
        if m:
            same("PROJECT_FIELD_EXPORT_MIX", i32(m.group(1)))
        m = site_in("PREPARE_TRACK_SITE", prepare, 0x300, track_loop)
        if m:
            same("PROJECT_FIELD_TRACK_COUNT", i32(m.group(2)))
            same("PROJECT_FIELD_TRACK_ARRAY", i32(m.group(3)))
            same("TRACK_FIELD_RENDER", m.group(4)[0])
        m = site_in("PREPARE_RATE_SITE", prepare, 0x60, rb"\x8b\x86(....)\x89\x81....")
        if m:
            found["PROJECT_FIELD_SAMPLE_RATE"] = i32(m.group(1))
    # The WAV writer receives depth, channels (doubled for packed aspiration) and sample rate.
    m = one_site("WRITER_FORMAT_SITE", None,
                 rb"\x41\x8b\x96(....)\x48\x8b\x47(.)\x48\x8b\x88(....)\x8b\x81...."
                 rb"\x83\xf8\x01\x74.\x83\xf8\x03\x41\xb9\x01\x00\x00\x00\x75.\x41\xb9\x02\x00\x00\x00"
                 rb"\x44\x0f\xaf\x89(....)\x66\x41\x0f\x6e\x96(....)")
    if m:
        found["PROJECT_FIELD_BIT_DEPTH"] = i32(m.group(1))
        same("ENGINE_FIELD_SYNTH", m.group(2)[0])
        same("SYNTH_FIELD_PROJECT", i32(m.group(3)))
        found["PROJECT_FIELD_CHANNELS"] = i32(m.group(4))
        same("PROJECT_FIELD_SAMPLE_RATE", i32(m.group(5)))
    # The engine callback still reads channels after prepare, once for each block of audio.
    wait = found.get("RVA_SYNTH_WAIT_SITE")
    if wait:
        m = site_in("BLOCK_CHANNELS_SITE", wait, 0x300, rb"\x49\x8b\x46(.)\x48\x8b\x88(....)\x44\x8b\x99(....)")
        if m:
            same("ENGINE_FIELD_SYNTH", m.group(1)[0])
            same("SYNTH_FIELD_PROJECT", i32(m.group(2)))
            same("PROJECT_FIELD_CHANNELS", i32(m.group(3)))
    # The engine source (a juce PositionableAudioSource at engine +0x18): the engine constructor stores its block size
    # and sample rate from the synthesizer, then its final vtable. sv_render_start seeks it for a time range and swaps
    # a copy of that vtable whose total length slot returns the range end.
    m = one_site("SOURCE_VTABLE_SITE", None,
                 rb"\x8b\x82(....)\x89\x46\x10\x8b\x82(....)\x89\x46(.)\xc7\x46\x30....\x66\xc7\x46\x34..\x44\x88\x7e."
                 rb"(\x48\x8d\x05(....))\x48\x89\x06")
    if m:
        site = m.start(4)
        found["RVA_SOURCE_VTABLE_SITE"] = site
        found["BYTES_SOURCE_VTABLE_SITE"] = m.group(4)
        found["SOURCE_FIELD_RATE"] = m.group(3)[0]
        vtable = m.end(4) + i32(m.group(5))
        found["RVA_SOURCE_VTABLE"] = vtable
        slots = {"RVA_SOURCE_SET_POSITION": (0x20, 35), "RVA_SOURCE_GET_POSITION": (found.get("SOURCE_SLOT_POSITION", 0x28), 5),
                 "RVA_SOURCE_TOTAL_LENGTH": (found.get("SOURCE_SLOT_LENGTH", 0x30), 35),
                 "RVA_SOURCE_RELEASE": (0x10, 35)}
        for name, (slot, size) in slots.items():
            target = idx.qword_rva(vtable + slot)
            found[name] = target
            found["BYTES_" + name[4:]] = idx.image[target:target + size]
        found["SOURCE_SLOT_SET_POSITION"] = 0x20
        found["SOURCE_SLOT_RELEASE"] = 0x10
        if idx.image[found["RVA_SOURCE_GET_POSITION"]:found["RVA_SOURCE_GET_POSITION"] + 3] != b"\x48\x8b\x41":
            problems.append("RVA_SOURCE_GET_POSITION: not the field read sv_render.c expects")
        count = 0
        while idx.text_va <= idx.qword_rva(vtable + 8 * count) < idx.text_end:
            count += 1
        if count != 13:
            problems.append(f"SOURCE_VTABLE_SLOTS: the engine source vtable has {count} slots, sv_render.c copies 13")
    # The .svp writer reads the render folder and file name from the render settings (a struct inside the project)
    # right before writing each key: `mov rax, [r13+disp8]` ... `lea rax, [key]`. The file name field's distance
    # from the folder field carries over to the project's own field offsets.
    offsets = {}
    for key in ("destination", "filename"):
        reads = set()
        for s_ in idx.find_exact_strings(key):
            for ref in idx.find_rip_refs(s_, prefix=b"\x48\x8d\x05"):
                window = idx.image[max(ref - 0x50, 0):ref]
                last = [m for m in re.finditer(rb"\x49\x8b\x45(.)", window, re.S)]
                if last:
                    reads.add(last[-1].group(1)[0])
        offsets[key] = reads
    if len(offsets["destination"]) == 1 and len(offsets["filename"]) == 1 and "PROJECT_FIELD_RENDER_DIR" in found:
        delta = next(iter(offsets["filename"])) - next(iter(offsets["destination"]))
        found["PROJECT_FIELD_RENDER_NAME"] = found["PROJECT_FIELD_RENDER_DIR"] + delta
    else:
        problems.append(f"PROJECT_FIELD_RENDER_NAME not found (render settings writer reads: {offsets})")
    return found, problems


def locate_synth_constants(idx):
    """sv_synth.c: how the playback source reads synthesized blocks, and the constructors that fix the layout."""
    found, problems = {}, []

    def one_site(label, pattern):
        hits = list(re.compile(pattern, re.S).finditer(idx.image, idx.text_va, idx.text_end))
        if len(hits) != 1:
            problems.append(f"{label} not found (in .text: {len(hits)} matches)")
            return None
        found[f"RVA_{label}"] = hits[0].start()
        found[f"BYTES_{label}"] = hits[0].group(0)
        return hits[0]

    def expect(label, what, value, expected):
        if value != expected:
            problems.append(f"{label}: {what} is {value:#x}, sv_synth.c assumes {expected:#x}")

    # Lock the synthesizer, take and lock the track's entry; per unit: ready check, copy the shared pointer.
    m = one_site("BLOCK_SCAN_SITE",
                 rb"\x4c\x8b\x26\x49\x83\xc4(.)\x49\x8b\xcc\xff\x15....\x48\x8b\x06\x44\x39\x78(.)\x0f\x8e....\x76."
                 rb"\x48\x8b\x40(.)\x4a\x8b\x34\xf8\xeb\x03\x48\x8b\xf3\x48\x8b\xce\xff\x15....\x8b\xfb\x83\x7e(.)\x00"
                 rb"\x0f\x8e....\x4c\x8b\xf3\x90\x3b\x7e\4\x73\x08\x48\x8b\x46(.)\x49\x8b\x1c\x06\x8b\x95...."
                 rb"\x48\x8b\xcb\xe8(....)\x84\xc0\x0f\x84....\x48\x8b\x83(....)\x48\x85\xc0\x74\x04\xf0\xff\x40(.)"
                 rb"\x48\x8b\x83(....)\x48\x89\x44\x24.\x48\x8b\x83\7")
    if m:
        found["SYNTH_FIELD_LOCK"] = m.group(1)[0]
        found["SYNTH_FIELD_TRACK_COUNT"] = m.group(2)[0]
        found["SYNTH_FIELD_TRACKS"] = m.group(3)[0]
        found["ENTRY_FIELD_UNIT_COUNT"] = m.group(4)[0]
        found["ENTRY_FIELD_UNITS"] = m.group(5)[0]
        found["RVA_BLOCK_READY"] = m.end(6) + i32(m.group(6))
        found["UNIT_FIELD_CACHE_COUNTS"] = i32(m.group(7))
        found["CONTROL_FIELD_USES"] = m.group(8)[0]
        found["UNIT_FIELD_CACHE"] = i32(m.group(9))
    # Fetch the block, move it into a local buffer (channels, samples, data pointers, clear flag), free it.
    m = one_site("BLOCK_FETCH_SITE",
                 rb"\x44\x8b\xc7\x48\x8d\x54\x24(.)\x48\x8b\x0e\xe8(....)\x90\x4c\x8b\x4c\x24\1\x41\x8b\x01\x89\x45."
                 rb"\x41\x8b\x41(.)\x89\x45..{0,40}?\x41\x0f\xb6\x81(....).{0,80}?\x49\x8b\x41(.)\x48\x89\x45."
                 rb"\x49\xc7\x01\x00\x00\x00\x00.{0,40}?\x48\x8b\x4c\x24\1\x48\x85\xc9\x74\x06\xe8(....)")
    if m:
        found["RVA_BLOCK_FETCH"] = m.end(2) + i32(m.group(2))
        found["BLOCK_FIELD_SAMPLES"] = m.group(3)[0]
        found["BLOCK_FIELD_CLEAR"] = i32(m.group(4))
        found["BLOCK_FIELD_DATA"] = m.group(5)[0]
        found["RVA_BLOCK_FREE"] = m.end(6) + i32(m.group(6))
    # Wait while the block is being written. Everything is relative to a member object of the cache.
    m = one_site("BLOCK_STATE_SITE",
                 rb"\x49\x8d\x5f(.)\x48\x89\x5c\x24.\x89\x7c\x24.\x48\x8d\x4b(.)\xff\x15....\x3b\xbb(....)\x7d."
                 rb"\x0f\x1f\x00\x44\x8b\x83\3\x48\x8b\xcf\x41\x3b\xf8\x73.\x48\x8b\x83(....)\x48\x8b\x14\xf8\xeb\x03"
                 rb"\x48\x8b\xd6\x80\x7a(.)\x00\x74.\x48\x8d\x4b\2\xff\x15....\x48\x8d\x6b.")
    if m:
        member = m.group(1)[0]
        found["CACHE_FIELD_LOCK"] = member + m.group(2)[0]
        found["CACHE_FIELD_STATE_COUNT"] = member + i32(m.group(3))
        found["CACHE_FIELD_STATES"] = member + i32(m.group(4))
        found["STATE_FIELD_WRITING"] = m.group(5)[0]
        if "RVA_BLOCK_FETCH" in found:
            expect("BLOCK_STATE_SITE", "its function", (idx.fn_bounds(m.start()) or (0, 0))[0], found["RVA_BLOCK_FETCH"])
    # Cache constructor (samples per block, samples per second), unit constructor (cache pointer, reference).
    m = one_site("CACHE_FORMAT_SITE", rb"\x48\x89\x01\x45\x33\xf6\x4c\x89\x71.\x4c\x89\x71.\x89\x51(\x18)\x44\x89\x41(\x1c)")
    if m:
        found["CACHE_FIELD_LENGTH"] = m.group(1)[0]
        found["CACHE_FIELD_RATE"] = m.group(2)[0]
    m = one_site("UNIT_REF_SITE", rb"\x4c\x89\xbe(....)\x4c\x89\xbe(....)(?:\x4c\x89\xbe....){4}\x48\x89\x9e(....)")
    if m:
        found["UNIT_FIELD_REF"] = i32(m.group(3))
        if "UNIT_FIELD_CACHE" in found:
            expect("UNIT_REF_SITE", "the cache pointer", i32(m.group(1)), found["UNIT_FIELD_CACHE"])
            expect("UNIT_REF_SITE", "its control block", i32(m.group(2)), found["UNIT_FIELD_CACHE_COUNTS"])
    return found, problems


def parse_source_constants(text):
    values = {}
    for name, val in re.findall(r"#define\s+(\w+)\s+(0x[0-9a-fA-F]+)u?\b", text):
        if name in values:
            raise RuntimeError(f"duplicate definition of {name}")
        values[name] = int(val, 16)
    for name, body in re.findall(r"static const uint8_t\s+(BYTES_\w+)\[\]\s*=\s*\{(.*?)\};", text, re.S):
        if name in values:
            raise RuntimeError(f"duplicate definition of {name}")
        values[name] = bytes(int(item, 16) for item in re.findall(r"0x[0-9a-fA-F]{2}", body))
    return values


def group_constants(sources, discoveries):
    """Keep independent locator evidence, but update each definition in its one owning file."""
    owners = {}
    for path, values in sources.items():
        for name in values:
            if name in owners:
                raise RuntimeError(f"duplicate definition of {name}: {owners[name].name}, {path.name}")
            owners[name] = path

    # These moved out of their locator's file. Missing one side of a cross-check is not agreement.
    shared = {
        STRING_SOURCE: {
            VOICE_SOURCE: ("RVA_EMPTY_STRING_TEXT", "RVA_STRING_FROM_UTF8", "BYTES_STRING_UTF8"),
            PROJECT_SOURCE: ("RVA_HOST_FREE", "BYTES_HOST_FREE"),
        },
        LAYOUT_SOURCE: {
            PROJECT_SOURCE: ("DOCUMENT_FIELD_PROJECT",),
            RENDER_SOURCE: ("DOCUMENT_FIELD_PROJECT", "PROJECT_FIELD_TRACK_ARRAY", "PROJECT_FIELD_TRACK_COUNT"),
        },
    }
    for owner, rules in shared.items():
        for origin, names in rules.items():
            for name in names:
                if owners.get(name) != owner or name not in discoveries[origin]:
                    raise RuntimeError(f"{name}: expected definition in {owner.name} and evidence from {origin.name}")

    result = {path: {} for path in sources}
    for origin, values in discoveries.items():
        for name, value in values.items():
            owner = owners.get(name)
            if owner is None or (owner != origin and name not in shared.get(owner, {}).get(origin, ())):
                raise RuntimeError(f"{origin.name}: no matching definition for {name}")
            if name in result[owner] and result[owner][name] != value:
                raise RuntimeError(f"{name}: conflicting anchors at {origin.name}")
            result[owner][name] = value
    return result


def rewrite_constant(text, name, value):
    if isinstance(value, bytes):
        body = ",".join(f"0x{b:02x}" for b in value)
        updated, n = re.subn(rf"(static const uint8_t\s+{name}\[\]\s*=\s*\{{).*?(\}};)",
                             rf"\1\n    {body} \2", text, count=1, flags=re.S)
    else:
        width = 10 if name.startswith(("RVA_", "HOST_")) else 0
        fmt = f"{value:#0{width}x}" if width else f"{value:#x}"
        updated, n = re.subn(rf"(#define\s+{name}\s+)0x[0-9a-fA-F]+", lambda m: f"{m.group(1)}{fmt}", text, count=1)
    if n != 1:
        raise RuntimeError(f"failed to rewrite constant {name} (matches={n})")
    return updated


def show(val):
    return val.hex(" ") if isinstance(val, bytes) else f"{val:#x}"


def report_diff(label, current, found):
    changed = {}
    print(f"=== {label} ===")
    for name, val in found.items():
        if current[name] != val:
            changed[name] = val
            print(f"  CHANGED {name}: {show(current[name])} -> {show(val)}")
        else:
            print(f"  same    {name}: {show(val)}")
    return changed


def live_image(host, base, lua_cur, save_image=None):
    """Read the unmodified image of our own KEEP_HOST_CODE test host. Caller owns its lifetime."""
    proc = kernel32.OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION, False, host.pid)
    if not proc:
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        deadline = time.time() + 100
        while True:
            image, _ = dump_image(proc, base)
            idx = ImageIndex(image)
            app_found, problem = find_application(proc, base, idx, lua_cur)
            if app_found or time.time() > deadline:
                break
            time.sleep(3)
    finally:
        kernel32.CloseHandle(proc)
    if save_image:
        save_image.write_bytes(image)
        print(f"saved image to {save_image}")
    return idx, app_found, problem


def sources():
    paths = (LUA_SOURCE, VOICE_SOURCE, PROJECT_SOURCE, RENDER_SOURCE, SYNTH_SOURCE, STRING_SOURCE, LAYOUT_SOURCE)
    return {path: path.read_text(encoding="utf-8") for path in paths}


def compare(texts, idx, app_found, app_problem):
    lua_found = {**locate_lua_constants(idx), **app_found}
    voice_found, voice_problems = locate_voice_constants(idx)
    project_found, project_problems = locate_project_constants(idx)
    render_found, render_problems = locate_render_constants(idx)
    synth_found, synth_problems = locate_synth_constants(idx)
    problems = ([f"application singleton: {app_problem}"] if app_problem else []) + voice_problems + project_problems \
        + render_problems + synth_problems
    if problems:
        raise RuntimeError("\n".join(problems))

    current = {path: parse_source_constants(text) for path, text in texts.items()}
    found = group_constants(current, {
        LUA_SOURCE: lua_found, VOICE_SOURCE: voice_found, PROJECT_SOURCE: project_found,
        RENDER_SOURCE: render_found, SYNTH_SOURCE: synth_found,
    })
    changed = {}
    for path, values in found.items():
        diff = report_diff(path.relative_to(ROOT).as_posix(), current[path], values)
        if diff:
            changed[path] = diff
    return changed


def main():
    parser = argparse.ArgumentParser(description="Locate and verify SynthV native constants and shared layout.")
    parser.add_argument("--image", type=Path, help="Offline RVA-aligned memory dump to analyze instead of launching SynthV.")
    parser.add_argument("--save-image", type=Path, help="Save the dumped in-memory image to this path when launching SynthV.")
    parser.add_argument("--write", action="store_true", help="Write changed constants, rebuild dwmapi.dll, and run tests.")
    args = parser.parse_args()

    texts = sources()
    lua_cur = parse_source_constants(texts[LUA_SOURCE])
    if args.image:
        image = args.image.read_bytes()
        app_found, app_problem = {}, None
        idx = ImageIndex(image)
        print(f"offline image: {args.image} ({len(image)} bytes)")
    else:
        # Without this the DLL rewrites the import questions' call and branches at startup.
        host, info = start_host(extra_env={"SVMCP_KEEP_HOST_CODE": "1"})
        try:
            base = int(info["imageBase"], 16)
            time.sleep(10)
            idx, app_found, app_problem = live_image(host, base, lua_cur, args.save_image)
            print(f"host product version: {info['productVersion']}")
        finally:
            print("host exit code:", stop_host(host))

    changes = compare(texts, idx, app_found, app_problem)
    if not changes:
        print("All located constants match current sources.")
        return 0

    if not args.write:
        print("Differences found. Re-run with --write to update sources, rebuild, and verify.")
        return 1

    for path, diff in changes.items():
        for name, val in diff.items():
            texts[path] = rewrite_constant(texts[path], name, val)
    for path in changes:
        path.write_text(texts[path], encoding="utf-8", newline="\n")

    subprocess.run(["cmd.exe", "/c", "build.bat"], cwd=ROOT / "server", check=True)
    subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "server" / "tests" / "test_mcp.py")], check=True)
    if not args.image:
        subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "server" / "tests" / "live_check.py")], check=True)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except RuntimeError as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(1)
