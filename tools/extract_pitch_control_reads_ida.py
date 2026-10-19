"""Capture bounded pitch-control read ABIs through IDA MCP, without host calls."""
from pathlib import Path
import hashlib
import json
from audit_c_abi_ida import capture_functions
from extract_structured_bindings_ida import capture as registrations

ROOT = Path(__file__).resolve().parents[1]
METHODS = {
    'NoteGroup.getNumPitchControls': (0x14159C308, 0x140BB0550),
    'NoteGroup.getPitchControl': (0x14159AA18, 0x140BB0780),
    'PitchControlPoint.getPitch': (0x14159B488, 0x140BB6720),
    'PitchControlPoint.getPosition': (0x141599DB0, 0x140BB6950),
    'PitchControlCurve.getPitch': (0x14159A890, 0x140BB5240),
    'PitchControlCurve.getPosition': (0x14159BA80, 0x140BB5470),
    'PitchControlCurve.getPoints': (0x14159A018, 0x140BB4790),
}


def capture(db, output):
    import ida_bytes
    import ida_funcs
    import idautils
    import idc
    out = Path(output).resolve()
    if out.exists() or not out.is_relative_to(ROOT / 'captures/revalidation-20261018/pitch-controls-v1'):
        raise ValueError('Use NEW pitch-controls evidence directory')
    out.mkdir(parents=True)
    registrations(db, out / 'registrations', {'NoteGroup': 0x140BB2B40,
                  'PitchControlPoint': 0x140BB6DF0, 'PitchControlCurve': 0x140BB5940})
    targets = {name.replace('.', '_'): body for name, (_, body) in METHODS.items()}
    for name, (table, _) in METHODS.items():
        targets[name.replace('.', '_') + '_closure'] = ida_bytes.get_qword(table + 16)
    targets['containerIndex'] = 0x14070EB40
    capture_functions(db, out / 'functions', targets, {table: 3 for table, _ in METHODS.values()})
    raw = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
    data = []
    for ea, length in ((0x1418ADFD8, 40), (0x1418AE000, 40)):
        body = ida_bytes.get_bytes(ea, length)
        assert body == raw[ea - 0x140000000:ea - 0x140000000 + length]
        data.append({'va': hex(ea), 'bytes_hex': body.hex()})
    report = {'tool_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'input_sha256': db.sha256, 'methods': {k: {'table': hex(t), 'body': hex(b)} for k, (t, b) in METHODS.items()},
              'data': data, 'limits': ['Static bytes/signatures, not live semantics or ownership proof.']}
    (out / 'index.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    return {'out': str(out), 'methods': len(METHODS), 'functions': len(targets)}
