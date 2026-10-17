"""Batch-resolve method tables for all catalogued thunks.

For every entry in captures/native-methods-complete.json, resolves the
method-closure table base via the verified chain:
  thunk VA -> xref from its trampoline fn -> .rdata qword slot -> slot - 0x10
Writes captures/thunk-tables.json (name -> table VA).

Usage: python -X utf8 .agent-tools/build_thunk_tables.py
Requires a running IDA MCP instance on captures/synthv-unpacked-fixed.exe.
"""
import json, os, sys, urllib.request

CATALOG = os.path.join(os.path.dirname(__file__), '..', 'captures', 'native-methods-complete.json')
OUT = os.path.join(os.path.dirname(__file__), '..', 'captures', 'thunk-tables.json')

CODE = r'''
import json, idautils, ida_funcs, ida_bytes
cat_path = r"%s"
out_path = r"%s"
d = json.load(open(cat_path, encoding='utf8'))
result = {}
stats = {'tramp': 0, 'slot': 0, 'direct': 0, 'miss': 0}
for cls, methods in d['methods'].items():
    for name, info in methods.items():
        thunk = int(info['thunk'], 16)
        full = cls + '.' + name
        tramp = None
        for x in idautils.XrefsTo(thunk, 0):
            f = ida_funcs.get_func(x.frm)
            if f and f.start_ea != thunk:
                tramp = f.start_ea
                break
        tbl = None
        mode = 'miss'
        if tramp:
            stats['tramp'] += 1
            for ea in range(0x141400000, 0x141920000, 8):
                if ida_bytes.get_qword(ea) == tramp:
                    tbl = ea - 0x10
                    mode = 'slot'
                    break
        if tbl is None:
            # direct form: thunk referenced from .rdata without trampoline
            for ea in range(0x141400000, 0x141920000, 8):
                if ida_bytes.get_qword(ea) == thunk:
                    tbl = ea - 0x10
                    mode = 'direct'
                    break
        if tbl is None:
            stats['miss'] += 1
        else:
            stats[mode if mode in stats else 'slot'] = stats.get(mode, 0) + (0 if mode=='miss' else 1) - (1 if mode=='slot' and tramp else 0)
            result[full] = hex(tbl)
print(json.dumps({'stats': stats, 'count': len(result)}))
json.dump(result, open(out_path, 'w', encoding='utf8'), indent=1, ensure_ascii=False)
''' % (os.path.abspath(CATALOG), os.path.abspath(OUT))

body = json.dumps({"code": CODE, "timeout": 1200}).encode()
req = urllib.request.Request("http://127.0.0.1:13337/mcp", data=body, headers={"Content-Type": "application/json"})
# The IDA MCP is not HTTP; invoke via the mcp tool instead. This script is run by the agent.
print("Use via agent: the generated IDA python code is embedded; call through ida_execute_python.")
