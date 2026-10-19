"""Capture registry source and notification boundaries via IDA MCP, without host calls."""
from pathlib import Path
import json
from audit_c_abi_ida import capture_functions

ROOT = Path(__file__).resolve().parents[1]
TARGETS = {
    'managerRefreshNotification': 0x140718420,
    'downloadCompletion': 0x140AE9020,
    'productOperationCompletion': 0x140B033C0,
    'productSessionRestore': 0x140AF55F0,
    'productSessionDatePredicate': 0x140AF2640,
    'sessionPath': 0x140A8CCD0,
    'productRecordParse': 0x140AF5E80,
}


def capture(db, output):
    import ida_bytes
    import idautils
    import ida_funcs
    out = Path(output).resolve()
    result = capture_functions(db, out, TARGETS, {0x141592E80: 18, 0x14158F3B0: 8})
    rows = []
    for address in [0x140AA6FE0, 0x140AFCA20, 0x140AF55F0, 0x140718420]:
        refs = []
        for item in idautils.XrefsTo(address, 0):
            f = ida_funcs.get_func(item.frm)
            refs.append({'site': hex(item.frm), 'target': hex(item.to), 'type': int(item.type),
                         'code': bool(item.iscode), 'function': hex(f.start_ea) if f else None,
                         'site_hex': ida_bytes.get_bytes(item.frm, 8).hex()})
        rows.append({'va': hex(address), 'xrefs': refs})
    (out / 'xrefs.json').write_text(json.dumps(rows, indent=2) + '\n', encoding='utf-8')
    (out / 'extractor.py').write_bytes(Path(__file__).read_bytes())
    return {'output': str(out), 'functions': len(result['functions']), 'tables': result['tables']}


def capture_timer(db, output):
    import ida_bytes
    import struct
    out = Path(output).resolve()
    # Narrow windows exclude adjacent COL pointers and secondary tables. The
    # earlier broad windows are exploratory bytes, not a slot count contract.
    result = capture_functions(db, out, {'productRegistryTimer': 0x140AE6C80},
                               {0x141592E80: 2, 0x14158F3B0: 1})
    raw = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
    rows = []
    for address in (0x140718420, 0x140AE6C80):
        sites, offset = [], 0
        while True:
            offset = raw.find(struct.pack('<Q', address), offset)
            if offset < 0:
                break
            ea = 0x140000000 + offset
            body = ida_bytes.get_bytes(ea, 8)
            assert body == raw[offset:offset+8]
            sites.append({'va': hex(ea), 'hex': body.hex()})
            offset += 1
        rows.append({'target': hex(address), 'raw_pointer_sites': sites,
                     'limits': ['Raw pointer occurrence is not an IDA xref or primary-vtable boundary proof.']})
    (out / 'pointer-sites.json').write_text(json.dumps(rows, indent=2) + '\n', encoding='utf-8')
    (out / 'extractor.py').write_bytes(Path(__file__).read_bytes())
    return {'output': str(out), 'functions': len(result['functions']), 'pointer_sites': rows}


def capture_state_machine(db, output):
    out = Path(output).resolve()
    result = capture_functions(db, out, {'productRegistryStateStep': 0x140AE1570,
        'productSessionRefreshRequest': 0x140AE5E00}, {0x14158F160: 3})
    (out / 'extractor.py').write_bytes(Path(__file__).read_bytes())
    return {'output': str(out), 'functions': len(result['functions'])}


def capture_catalogue_publication(db, output):
    """Catalogue request/response publication, separate from local installation."""
    targets={'catalogueRequest':0x140AECA40,'cataloguePageRequest':0x1407318B0,
             'catalogueResponse':0x140731C80,'catalogueParse':0x140AF6900,
             'cataloguePublish':0x1407317E0,'registryRequestHeaders':0x140AF3FA0,
             'cataloguePageState':0x1407310F0,'catalogueResponseThunk':0x140735FD0}
    result=capture_functions(db,output,targets,{0x141592FA8:5})
    out=Path(output).resolve()
    (out/'extractor.py').write_bytes(Path(__file__).read_bytes())
    return {'output':str(out),'functions':len(result['functions'])}
