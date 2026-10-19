"""Capture Note input guards and Lua error delivery through IDA MCP."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity, sha

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/note-attributes-v1'


def capture(db, output):
    image, idb = identity(db)
    raw = image.read_bytes()
    out = Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    index = {'input_sha256': sha(image), 'idb_path': str(idb),
             'tool_sha256': sha(Path(__file__)), 'functions': [], 'data': []}
    for label, va in (('setter', 0x140BBA3B0), ('luaInvocationError', 0x140B84D30),
                      ('luaError', 0x140E56A80), ('luaRuntimeError', 0x140E4DC80),
                      ('luaThrow', 0x140E4D820)):
        f = db.functions.get_at(va)
        assert f and f.start_ea == va and f.end_ea - va < 32768
        code = db.bytes.get_bytes_at(va, f.end_ea - va)
        assert code == raw[va - 0x140000000:f.end_ea - 0x140000000]
        path = out / (label + '.json')
        path.write_text(json.dumps({'va': hex(va), 'end_va': hex(f.end_ea),
                        'bytes_hex': code.hex(), 'disassembly': db.functions.get_disassembly(f)},
                        indent=2) + '\n', encoding='utf-8')
        index['functions'].append({'label': label, 'path': str(path), 'sha256': sha(path)})
    va = 0x1415974A0
    code = db.bytes.get_bytes_at(va, 16 * 8)
    assert code == raw[va - 0x140000000:va - 0x140000000 + len(code)]
    index['data'].append({'label': 'luaEnvVtable', 'va': hex(va), 'bytes_hex': code.hex()})
    for label,va,size in (('throwInfo',0x14187D038,16),('catchableTypes',0x14187D058,12),
                          ('catchableType',0x14187D070,28),('throwTypeDescriptor',0x1418C0FC8,40)):
        code=db.bytes.get_bytes_at(va,size)
        assert code==raw[va-0x140000000:va-0x140000000+size]
        index['data'].append({'label':label,'va':hex(va),'bytes_hex':code.hex()})
    (out / 'index.json').write_text(json.dumps(index, indent=2) + '\n', encoding='utf-8')
    return {'functions': len(index['functions']), 'data': len(index['data'])}
