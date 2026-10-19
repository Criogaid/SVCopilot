"""Bounded Playback read/control admission via IDA MCP; never calls host."""
import json
import hashlib
from pathlib import Path
import re
from audit_c_abi_ida import capture_functions, without_comments


def capture(db, output):
    import ida_bytes
    import ida_funcs
    import idautils
    import idc
    root = Path(__file__).resolve().parents[1]
    catalog = json.loads((root/'captures/thunk-tables.json').read_bytes())
    layout = without_comments((root/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8'))
    targets, tables, methods = {}, {}, {}
    for method in ('getStatus', 'getPlayhead', 'play', 'pause', 'seek'):
        name = 'PlaybackControl.'+method; table = int(catalog[name],16); closure = ida_bytes.get_qword(table+16)
        items = list(idautils.FuncItems(closure))
        calls = [idc.get_operand_value(ea,0) for ea in items if idc.print_insn_mnem(ea) == 'call' and idc.get_operand_type(ea,0) == idc.o_near]
        adjust = [ea for ea in items if idc.print_insn_mnem(ea) == 'add' and idc.print_operand(ea,0) == 'rcx' and idc.get_operand_value(ea,1) == 8]
        assert len(calls) == len(adjust) == 1, name
        body = calls[0]; targets.update({method+'Closure': closure, method+'Body': body}); tables[table] = 3
        sites = []
        for xref in idautils.XrefsTo(table):
            function = ida_funcs.get_func(xref.frm)
            if function and idc.print_insn_mnem(xref.frm) == 'lea': sites.append({'site':hex(xref.frm),'function':hex(function.start_ea)})
        methods[name] = {'table':hex(table),'closure':hex(closure),'body':hex(body),'registration_candidates':sites}
    for key in ('PLAYBACK_PLAY_NATIVE', 'PLAYBACK_HEAD_NATIVE', 'PLAYBACK_PAUSE_NATIVE'):
        match = re.search(r'^#define\s+SV_VA_'+key+r'\s+(0x[0-9a-fA-F]+)',layout,re.M)
        assert match, key
        targets[key] = int(match.group(1),16)
    result = capture_functions(db, output, targets, tables)
    out = Path(output); (out/'methods.json').write_text(json.dumps(methods,indent=2)+'\n',encoding='utf-8')
    (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    sources = []
    for relative in ('sdk/backend/live/sv_live.c','sdk/backend/live/sv_access.c','sdk/backend/live/sv_internal.h',
                     'sdk/backend/live/sv_layout.h','sdk/backend/live/sv_scalar_setters.cpp','sdk/include/sv_sdk.h',
                     'sdk/tests/test_layout_semantics.c','sdk/tests/run_native_regressions.py',
                     'sdk/lib/libsv_live.a','adapter/dwmapi.dll'):
        source, target = root/relative, out/'sources'/relative
        target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(source.read_bytes())
        sources.append({'path':relative,'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
    (out/'sources/manifest.json').write_text(json.dumps(sources,indent=2)+'\n',encoding='utf-8')
    return {'functions':len(result['functions']), 'methods':methods}
