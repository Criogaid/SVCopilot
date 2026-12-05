"""Locate and verify version-dependent host constants for server/src/sv_lua.c and server/src/sv_voice.c.

Workflow:
  - By default, launches an owned blank SynthV host via tools/host_session.py (refusing if any
    other host is already listening), dumps the unpacked in-memory module image, and locates:
      * sv_lua.c: PE timestamp/size, LuaEnv ctor/vtable/dtor/run + bytes, App singleton/vtable, Document vtable.
      * sv_voice.c: empty String text, String::fromUTF8, ~DBInfo, NoteGroupReference resolve/set DB,
        VoiceDbManager slot/vtable, DBVersion::populateDBInfo + bytes.
  - With --image <path>, runs offline against an existing RVA-aligned memory dump (omitting live
    App/Document heap discovery).
  - With --write, rewrites changed constants in sv_lua.c / sv_voice.c, rebuilds server/dwmapi.dll,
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

sys.path.insert(0, str(ROOT / "tools"))
from host_session import start_host, stop_host  # noqa: E402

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


def parse_source_constants(text):
    values = {name: int(val, 16) for name, val in re.findall(r"#define\s+(\w+)\s+(0x[0-9a-fA-F]+)u?\b", text)}
    for name, body in re.findall(r"static const uint8_t\s+(BYTES_\w+)\[\]\s*=\s*\{(.*?)\};", text, re.S):
        values[name] = bytes(int(item, 16) for item in re.findall(r"0x[0-9a-fA-F]{2}", body))
    return values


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
        if name not in current:
            continue
        if current[name] != val:
            changed[name] = val
            print(f"  CHANGED {name}: {show(current[name])} -> {show(val)}")
        else:
            print(f"  same    {name}: {show(val)}")
    return changed


def main():
    parser = argparse.ArgumentParser(description="Locate and verify SynthV host constants for sv_lua.c and sv_voice.c.")
    parser.add_argument("--image", type=Path, help="Offline RVA-aligned memory dump to analyze instead of launching SynthV.")
    parser.add_argument("--save-image", type=Path, help="Save the dumped in-memory image to this path when launching SynthV.")
    parser.add_argument("--write", action="store_true", help="Write changed constants, rebuild dwmapi.dll, and run tests.")
    args = parser.parse_args()

    lua_text = LUA_SOURCE.read_text(encoding="utf-8")
    voice_text = VOICE_SOURCE.read_text(encoding="utf-8")
    lua_cur = parse_source_constants(lua_text)
    voice_cur = parse_source_constants(voice_text)

    app_found = {}
    app_problem = None
    if args.image:
        image = args.image.read_bytes()
        idx = ImageIndex(image)
        print(f"offline image: {args.image} ({len(image)} bytes)")
    else:
        host, info = start_host()
        try:
            base = int(info["imageBase"], 16)
            proc = kernel32.OpenProcess(PROCESS_VM_READ | PROCESS_QUERY_INFORMATION, False, host.pid)
            if not proc:
                raise ctypes.WinError(ctypes.get_last_error())
            time.sleep(10)
            image, _ = dump_image(proc, base)
            idx = ImageIndex(image)
            deadline = time.time() + 90
            while True:
                app_found, app_problem = find_application(proc, base, idx, lua_cur)
                if app_found or time.time() > deadline:
                    break
                time.sleep(3)
                image, _ = dump_image(proc, base)
                idx = ImageIndex(image)
            kernel32.CloseHandle(proc)
            if args.save_image:
                args.save_image.write_bytes(image)
                print(f"saved image to {args.save_image}")
            print(f"host product version: {info['productVersion']}")
        finally:
            print("host exit code:", stop_host(host))

    lua_found = {**locate_lua_constants(idx), **app_found}
    voice_found, voice_problems = locate_voice_constants(idx)

    lua_changed = report_diff("server/src/sv_lua.c", lua_cur, lua_found)
    voice_changed = report_diff("server/src/sv_voice.c", voice_cur, voice_found)

    problems = ([f"application singleton: {app_problem}"] if app_problem else []) + voice_problems
    if problems:
        print("PROBLEMS:")
        for p in problems:
            print("  -", p)
        return 1

    if not lua_changed and not voice_changed:
        print("All located constants match current sources.")
        return 0

    if not args.write:
        print("Differences found. Re-run with --write to update sources, rebuild, and verify.")
        return 1

    for name, val in lua_changed.items():
        lua_text = rewrite_constant(lua_text, name, val)
    for name, val in voice_changed.items():
        voice_text = rewrite_constant(voice_text, name, val)
    LUA_SOURCE.write_text(lua_text, encoding="utf-8", newline="\n")
    VOICE_SOURCE.write_text(voice_text, encoding="utf-8", newline="\n")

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
