"""Extract only Track embedded-child destruction from the authoritative IDB."""
from pathlib import Path
import hashlib
import json


def capture(db):
    import ida_bytes
    import ida_funcs
    import ida_lines
    import ida_loader
    import ida_nalt
    import idautils
    import idc

    root = Path(__file__).resolve().parents[1]
    image = root / 'captures/synthv-unpacked-fixed.exe'
    raw = image.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    assert digest == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3'
    assert Path(db.path).resolve() == image.resolve() and db.sha256 == digest
    assert ida_nalt.get_imagebase() == 0x140000000
    out = root / 'captures/revalidation-20261020/track-weak-lifetime/static-v1'
    assert not out.exists()
    out.mkdir(parents=True)
    index = {'input_sha256': digest, 'idb_path': ida_loader.get_path(ida_loader.PATH_TYPE_IDB),
             'extractor_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
             'functions': [], 'tables': [], 'limits': ['Static complete function evidence; no live lifetime acceptance.']}
    for label, address in [('mainRefDtor', 0x14076B3E0), ('mainGroupDtor', 0x14076DE10), ('mixerDtor', 0x14076DC30)]:
        function = ida_funcs.get_func(address)
        assert function and function.start_ea == address
        value = ida_bytes.get_bytes(address, function.end_ea - address)
        assert value == raw[address - 0x140000000:function.end_ea - 0x140000000]
        body = {'label': label, 'va': hex(address), 'end_va': hex(function.end_ea),
                'bytes_equal_flat_rva': True, 'bytes_hex': value.hex(), 'inherited_type': idc.get_type(address),
                'instructions': [{'ea': hex(ea), 'text': ida_lines.tag_remove(ida_lines.generate_disasm_line(ea, 0) or '')}
                                 for ea in idautils.FuncItems(address)],
                'pseudocode': db.pseudocode.get_text(address)}
        (out / (label + '.json')).write_text(json.dumps(body, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
        index['functions'].append({'label': label, 'va': hex(address), 'bytes_equal_flat_rva': True})
    (out / 'index.json').write_text(json.dumps(index, ensure_ascii=False, indent=2) + '\n', encoding='utf8')
    return index
