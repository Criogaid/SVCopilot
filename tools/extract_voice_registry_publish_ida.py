"""Bounded registry publication discovery and byte capture through IDA MCP only."""
import json
from pathlib import Path
from audit_c_abi_ida import capture_functions

ROOT = Path(__file__).resolve().parents[1]


def discover(db, output):
    import ida_bytes
    import ida_funcs
    import idautils
    import idc
    out = Path(output).resolve()
    assert not out.exists() and out.is_relative_to(ROOT/'captures')
    rows = []
    # This is a candidate search in the registry translation-unit range,
    # not proof that a matching displacement belongs to ProductRegistry.
    for start in idautils.Functions(0x140ADE000,0x140AFD400):
        for ea in idautils.FuncItems(start):
            text = idc.generate_disasm_line(ea,0) or ''
            if any(key in text.lower() for key in ('+0a8h]', '+0b8h]', '+0b4h]', '+0c4h]')):
                rows.append({'site':hex(ea),'function':hex(start),'text':text,
                             'hex':ida_bytes.get_bytes(ea,idc.get_item_size(ea)).hex()})
    out.mkdir(parents=True)
    (out/'candidates.json').write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
    (out/'extractor.py').write_bytes(Path(__file__).read_bytes())
    return {'candidates':len(rows),'functions':sorted({row['function'] for row in rows})}


def capture(db, output, targets):
    result = capture_functions(db,output,targets)
    out = Path(output).resolve()
    (out/'extractor.py').write_bytes(Path(__file__).read_bytes())
    return {'output':str(out),'functions':len(result['functions'])}


def capture_contracts(db, output):
    import hashlib
    import ida_bytes
    import idc
    out=Path(output).resolve()
    raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    assert not out.exists() and out.is_relative_to(ROOT/'captures') and hashlib.sha256(raw).hexdigest()==db.sha256
    rows=[]
    for site,want in ((0x140AF7316,'status'),(0x140AF785F,'id'),(0x140AF786A,'product'),
                      (0x140AF7875,'license_type'),(0x140AF7880,'valid_to')):
        va=idc.get_operand_value(site,1)
        body=want.encode()+b'\0'
        assert idc.print_insn_mnem(site)=='lea' and ida_bytes.get_bytes(va,len(body))==body==raw[va-0x140000000:va-0x140000000+len(body)]
        rows.append({'site':hex(site),'site_hex':ida_bytes.get_bytes(site,7).hex(),'va':hex(va),'value':want,'hex':body.hex()})
    out.mkdir(parents=True)
    (out/'literals.json').write_text(json.dumps({'input_sha256':db.sha256,'rows':rows},indent=2)+'\n',encoding='utf-8')
    (out/'extractor.py').write_bytes(Path(__file__).read_bytes())
    return {'literals':len(rows),'output':str(out)}


def capture_license_consumers(db, output):
    """Follow record license_type to note limits and warning text, statically."""
    import ida_bytes
    import idautils
    import idc
    targets = {'editorLicenseClass':0x140AFD180, 'voiceLimitView':0x140AA0C40,
               'trialWarningText':0x140CF8CE0, 'trialWarningTitle':0x140CF9190}
    result = capture_functions(db, output, targets)
    expected = {0x140AF7290:('trial','permanent'),
                0x140CF9190:('Voice Trial Expired','Voice Trial Limits','Editor Trial Limits')}
    raw = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    literals = []
    for function, values in expected.items():
        found = set()
        for ea in idautils.FuncItems(function):
            if idc.print_insn_mnem(ea) != 'lea':continue
            va = idc.get_operand_value(ea,1)
            if not 0x140000000 <= va < 0x140000000+len(raw):continue
            for value in values:
                body = value.encode()+b'\0'
                if ida_bytes.get_bytes(va,len(body)) != body:continue
                if raw[va-0x140000000:va-0x140000000+len(body)] != body:raise ValueError('Literal mismatch')
                found.add(value)
                literals.append(dict(site=hex(ea),site_hex=ida_bytes.get_bytes(ea,idc.get_item_size(ea)).hex(),
                                     va=hex(va),value=value,bytes_hex=body.hex()))
        if found != set(values):raise ValueError('Missing license consumer literal')
    out = Path(output)
    (out/'literals.json').write_text(json.dumps(literals,indent=2)+'\n',encoding='utf-8')
    (out/'extractor.py').write_bytes(Path(__file__).read_bytes())
    return {'functions':len(result['functions']),'literals':len(literals)}
