"""Capture complete native model functions through the authoritative IDA MCP.

Run capture(db, addresses, output) inside IDA. No host execution or IDB edits.
Addresses are requested evidence, not semantic names or automatically accepted
ABI signatures. Every function chunk must equal the original unpacked PE.
"""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
BASE = 0x140000000


def capture(db, addresses, output):
    import ida_bytes
    import ida_funcs
    import ida_hexrays
    import ida_lines
    import ida_loader
    import ida_name
    import ida_nalt
    import idautils
    import idc

    out = Path(output).resolve()
    assert out.is_relative_to(ROOT / 'captures')
    out.mkdir(parents=True, exist_ok=True)
    image = ROOT / 'captures/synthv-unpacked-fixed.exe'
    original = image.read_bytes()
    digest = hashlib.sha256(original).hexdigest()
    idb = Path(ida_loader.get_path(ida_loader.PATH_TYPE_IDB)).resolve()
    assert idb == (ROOT / 'captures/synthv-unpacked-fixed.exe.i64').resolve()
    assert ida_nalt.get_imagebase() == BASE and db.sha256 == digest
    records = []
    for address in dict.fromkeys(addresses):
        function = ida_funcs.get_func(address)
        if function is None or function.start_ea != address:
            records.append({'requested': hex(address), 'status': 'not_function_start',
                            'containing_function': hex(function.start_ea) if function else None})
            continue
        path = out / f'{address:#x}.json'
        if path.exists():
            prior = json.loads(path.read_text(encoding='utf-8'))
            assert prior['input_sha256'] == digest
            assert all(bytes.fromhex(row['bytes_hex']) == original[int(row['start'], 16)-BASE:int(row['end'], 16)-BASE]
                       for row in prior['chunks'])
            records.append({'requested': hex(address), 'path': path.relative_to(ROOT).as_posix(),
                            'status': 'existing_complete_capture', 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
            continue
        chunks = []
        for start, end in idautils.Chunks(address):
            data = ida_bytes.get_bytes(start, end-start)
            assert data == original[start-BASE:end-BASE], hex(start)
            chunks.append({'start': hex(start), 'end': hex(end), 'bytes_hex': data.hex(),
                           'bytes_equal_flat_rva': True})
        instructions, calls, refs = [], [], []
        for ea in idautils.FuncItems(address):
            if not ida_bytes.is_code(ida_bytes.get_full_flags(ea)):
                continue
            mnemonic = idc.print_insn_mnem(ea).lower()
            instructions.append({'ea': hex(ea), 'text': ida_lines.tag_remove(ida_lines.generate_disasm_line(ea, 0) or '')})
            if mnemonic in ('call', 'jmp'):
                for target in idautils.CodeRefsFrom(ea, 0):
                    callee = ida_funcs.get_func(target)
                    if callee and callee.start_ea == target and target != address:
                        calls.append({'site': hex(ea), 'target': hex(target), 'kind': mnemonic,
                                      'name': ida_name.get_name(target)})
            for target in idautils.DataRefsFrom(ea):
                refs.append({'site': hex(ea), 'target': hex(target), 'name': ida_name.get_name(target)})
        try:
            pseudocode = str(ida_hexrays.decompile(address))
            decompile_error = None
        except Exception as exc:
            pseudocode, decompile_error = None, str(exc)
        row = {'va': hex(address), 'end_va': hex(function.end_ea), 'name': ida_name.get_name(address),
               'idb_path': str(idb), 'input_sha256': digest, 'chunks': chunks,
               'instructions': instructions, 'direct_callees': calls, 'data_references': refs,
               'inherited_type_not_abi_proof': idc.get_type(address),
               'pseudocode': pseudocode, 'decompile_error': decompile_error,
               'scope': 'complete static function; all chunks match PE; no host execution'}
        path.write_text(json.dumps(row, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        records.append({'requested': hex(address), 'path': path.relative_to(ROOT).as_posix(),
                        'status': 'captured_complete_function', 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
                        'decompile_error': decompile_error})
    return {'idb_path': str(idb), 'input_sha256': digest, 'functions': records}
