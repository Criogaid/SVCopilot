"""Capture direct-thunk error/frame requirements; read-only authoritative IDA."""
import json
from pathlib import Path
import struct

from annotate_lock_imports_ida import identity, sha

ROOT = Path(__file__).resolve().parents[1]
BASE = 0x140000000


def capture(db, output):
    image, idb = identity(db)
    raw = image.read_bytes()
    out = Path(output).resolve()
    assert out.is_relative_to(ROOT / 'captures') and not out.exists()
    out.mkdir(parents=True)
    (out / 'extractor.py').write_bytes(Path(__file__).read_bytes())
    result = {'status': 'incomplete', 'image': str(image), 'image_sha256': sha(image),
              'idb': str(idb), 'tool_sha256': sha(Path(__file__)), 'functions': [], 'data': []}

    def data(label, rva, length):
        code = db.bytes.get_bytes_at(BASE + rva, length)
        assert code == raw[rva:rva + length], label
        result['data'].append({'label': label, 'va': hex(BASE + rva), 'bytes_hex': code.hex()})
        return code

    try:
        nt = struct.unpack_from('<I', raw, 0x3c)[0]
        assert raw[nt:nt + 4] == b'PE\0\0'
        assert struct.unpack_from('<H', raw, nt + 24)[0] == 0x20b
        pdata, size = struct.unpack_from('<II', raw, nt + 24 + 112 + 3 * 8)
        rows = [(offset, *struct.unpack_from('<III', raw, offset))
                for offset in range(pdata, pdata + size, 12)]
        entry, begin, end, unwind = next(row for row in rows if row[1] == 0xE4D760)
        data('rawProtectedRuntimeFunction', entry, 12)
        header = data('rawProtectedUnwindHeader', unwind, 4)
        assert header[0] & 7 == 1 and header[0] >> 3 == 3
        tail = unwind + 4 + ((header[2] + 1) // 2) * 4
        handler, info = struct.unpack_from('<II', raw, tail)
        data('rawProtectedUnwindAndHandler', unwind, tail + 8 - unwind)
        assert handler == 0xA0A514  # FH4 decoder, independently inspected in IDA.
        flags = raw[info]
        assert flags == 0x38
        unwind_map, try_map, ip_map = struct.unpack_from('<III', raw, info + 1)
        data('rawProtectedFuncInfo4', info, 13)
        # Same length/shift lookup used by this image's FH4 decoder A099D8.
        table = data('compressedIntegerTables', 0x1334008, 32)
        negative_lengths, shifts = struct.unpack('16b', table[:16]), table[16:]

        def unsigned(offset):
            index = raw[offset] & 15
            negative_length = negative_lengths[index]
            value = struct.unpack_from('<I', raw, offset - negative_length - 4)[0] >> shifts[index]
            return value, offset - negative_length

        count, cursor = unsigned(try_map)
        assert count == 1
        states = []
        for _ in range(3):
            value, cursor = unsigned(cursor)
            states.append(value)
        handlers = struct.unpack_from('<I', raw, cursor)[0]
        data('rawProtectedTryMap4', try_map, cursor + 4 - try_map)
        assert states == [0, 0, 1]
        count, cursor = unsigned(handlers)
        handler_flags = raw[cursor]
        cursor += 1
        assert count == 1 and handler_flags == 0x11  # adjectives and one relative continuation.
        adjectives, cursor = unsigned(cursor)
        catch = struct.unpack_from('<I', raw, cursor)[0]
        cursor += 4
        continuation, cursor = unsigned(cursor)
        data('rawProtectedHandlerMap4', handlers, cursor - handlers)
        assert adjectives == 0x40 and catch == 0x11D7E00
        assert begin + continuation == 0xE4D7D0
        result['raw_protected_eh'] = {
            'runtime_end': hex(BASE + end), 'handler': hex(BASE + handler),
            'unwind_map': hex(BASE + unwind_map), 'ip_map': hex(BASE + ip_map),
            'states': states, 'adjectives': adjectives, 'type_descriptor': None,
            'catch_funclet': hex(BASE + catch), 'continuation': hex(BASE + begin + continuation),
            'meaning': 'C++ catch-all; funclet changes zero status to -1. Not arbitrary SEH recovery.'}
        functions = {
            'pointGetPitch': 0x140BB6720, 'luaInvocationError': 0x140B84D30,
            'invocationTraceback': 0x140B84760, 'luaGetInfo': 0x140E55F00,
            'luaError': 0x140E56A80, 'luaRuntimeError': 0x140E4DC80,
            'luaThrow': 0x140E4D820, 'uncaughtAbort': 0x140A1B048,
            'rawProtected': 0x140E4D760, 'protectedCall': 0x140E4C120,
            'luaGetTop': 0x140E56BE0, 'luaSetTop': 0x140E56E80,
            'rawProtectedCatch': BASE + catch, 'frameInfoDecoder': 0x140A099D8,
            'luaPushCClosure': 0x140E55BF0, 'luaPushLightUserdata': 0x140E551F0,
            'luaToUserdata': 0x140E56860, 'luaIndexAddress': 0x140E55B20,
            'luaCallK': 0x140E54AD0, 'luaPCallK': 0x140E55D10,
            'luaCheckStack': 0x140E55A20, 'luaCallCore': 0x140E4C6C0,
            'luaProtectedCallCore': 0x140E54A70, 'luaNewCallInfo': 0x140E38400,
            'luaPostCall': 0x140E4CBC0,
        }
        for label, va in functions.items():
            f = db.functions.get_at(va)
            assert f and f.start_ea == va and f.end_ea - va < 32768
            code = db.bytes.get_bytes_at(va, f.end_ea - va)
            assert code == raw[va - BASE:f.end_ea - BASE], label
            path = out / (label + '.json')
            path.write_text(json.dumps({'va': hex(va), 'end_va': hex(f.end_ea),
                            'bytes_hex': code.hex(), 'disassembly': db.functions.get_disassembly(f),
                            'pseudocode': db.functions.get_pseudocode(f).to_text()}, indent=2) + '\n', encoding='utf-8')
            result['functions'].append({'label': label, 'path': str(path), 'sha256': sha(path)})
        data('luaEnvVtable', 0x15974A0, 16 * 8)
        result.update(status='passed_static_thunk_error_and_frame_capture', limits=[
            'No native execution, crash reproduction or product repair.',
            'Raw protected callback creates no Lua CallInfo frame. Invocation traceback requires a non-base preceding frame.',
            'Two nested Lua C frames are a proposed repair path, not a verified callable ABI or runtime result.'])
    finally:
        (out / 'report.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    return {'status': result['status']}
