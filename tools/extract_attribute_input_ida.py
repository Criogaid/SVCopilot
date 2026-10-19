"""Capture bounded native attribute input conversion/RTTI through IDA MCP."""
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
    index = {'input_sha256': sha(image), 'idb_path': str(idb), 'tool_sha256': sha(Path(__file__)), 'functions': [], 'data': []}
    for label, va in (('arrayAccess', 0x1407FDE60), ('stringCopy', 0x1407FDA00),
                      ('doubleRead', 0x1407FD810), ('boolRead', 0x1407FD950),
                      ('attributeBuilder', 0x140BCCCE0), ('arrayCopy', 0x1407330E0)):
        function = db.functions.get_at(va)
        assert function and function.start_ea == va and function.end_ea - va < 32768
        code = db.bytes.get_bytes_at(va, function.end_ea - va)
        assert code == raw[va - 0x140000000:function.end_ea - 0x140000000]
        path = out / (label + '.json')
        path.write_text(json.dumps({'va': hex(va), 'end_va': hex(function.end_ea), 'bytes_hex': code.hex(),
            'disassembly': db.functions.get_disassembly(function)}, indent=2) + '\n', encoding='utf-8')
        index['functions'].append({'label': label, 'path': str(path), 'sha256': sha(path)})
    for va, size in ((0x1415C0E50, 112), (0x1415C3930, 112), (0x1415C1000, 112),
                     (0x1415C3A50, 112), (0x1415C6040, 32), (0x14163F280, 24),
                     (0x1418C2258, 80), (0x1418C5708, 80)):
        code = db.bytes.get_bytes_at(va, size)
        assert code == raw[va - 0x140000000:va - 0x140000000 + size]
        index['data'].append({'va': hex(va), 'bytes_hex': code.hex()})
    (out / 'index.json').write_text(json.dumps(index, indent=2) + '\n', encoding='utf-8')
    return {'functions': len(index['functions']), 'data': len(index['data'])}
