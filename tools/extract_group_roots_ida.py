"""Bounded IDA root-name initialization/parser/getter extraction, no mutation."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity, sha

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT / 'captures/revalidation-20261018/group-roots-v1'


def capture(db, output):
    image, idb = identity(db)
    out = Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    raw = image.read_bytes()
    report = {'input_sha256': sha(image), 'idb_path': str(idb), 'tool_sha256': sha(Path(__file__)), 'functions': [], 'data': []}
    for label, va in (('rootsInit', 0x1406F0120), ('vectorConstruct', 0x1407076B0),
                      ('rootFromString', 0x140C54C40), ('rootToString', 0x140C54D60), ('scaleDictionary', 0x140BCBC00)):
        function = db.functions.get_at(va)
        assert function and function.start_ea == va and function.end_ea - va < 8192
        code = db.bytes.get_bytes_at(va, function.end_ea - va)
        assert code == raw[va - 0x140000000:function.end_ea - 0x140000000]
        value = {'va': hex(va), 'end_va': hex(function.end_ea), 'bytes_hex': code.hex(),
                 'disassembly': db.functions.get_disassembly(function), 'inherited_comment': db.functions.get_comment(function, True)}
        path = out / (label + '.json')
        path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
        report['functions'].append({'label': label, 'path': str(path), 'sha256': sha(path)})
    for va, size in ((0x1415EC4D0, 32), (0x141930530, 24)):
        data = db.bytes.get_bytes_at(va, size)
        assert data == raw[va - 0x140000000:va - 0x140000000 + size]
        report['data'].append({'va': hex(va), 'bytes_hex': data.hex(), 'xrefs': [hex(x) for x in db.xrefs.data_refs_to_ea(va)]})
    (out / 'index.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    return {'functions': len(report['functions']), 'data': len(report['data'])}
