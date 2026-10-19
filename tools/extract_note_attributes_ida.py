"""Capture selected Note attribute bodies and input metadata via IDA MCP."""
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
    for label, va in (('setAttributes', 0x140BBA3B0), ('getAttributes', 0x140BBE350),
                      ('setClosure', 0x140B8B0A0), ('getClosure', 0x140B8A910),
                      ('attributeBuilder', 0x140BCCCE0), ('noteNotify', 0x140BEA700)):
        function = db.functions.get_at(va)
        assert function and function.start_ea == va and function.end_ea - va < 32768
        code = db.bytes.get_bytes_at(va, function.end_ea - va)
        assert code == raw[va - 0x140000000:function.end_ea - 0x140000000]
        path = out / (label + '.json')
        path.write_text(json.dumps({'va': hex(va), 'end_va': hex(function.end_ea), 'bytes_hex': code.hex(),
            'disassembly': db.functions.get_disassembly(function), 'inherited_comment': db.functions.get_comment(function, True)}, indent=2) + '\n', encoding='utf-8')
        index['functions'].append({'label': label, 'path': str(path), 'sha256': sha(path)})
    for va, size in ((0x14159A2F0, 24), (0x14159B770, 24), (0x1415C3A50, 48), (0x1415C38B0, 48),
                     (0x1415C0F80, 48), (0x1415C0E50, 48), (0x1415C1000, 48),
                     (0x1415C3930, 48), (0x1415C0CC0, 48),
                     (0x1415EC6B0, 16), (0x1415EB1B8, 4), (0x1415EC0E8, 4)):
        code = db.bytes.get_bytes_at(va, size)
        assert code == raw[va - 0x140000000:va - 0x140000000 + size]
        index['data'].append({'va': hex(va), 'bytes_hex': code.hex()})
    (out / 'index.json').write_text(json.dumps(index, indent=2) + '\n', encoding='utf-8')
    return {'functions': len(index['functions']), 'data': len(index['data'])}
