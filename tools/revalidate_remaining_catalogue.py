"""Capture the remaining catalogue's authoritative registrations and closures.

Static capture only. It deliberately does not open dialogs, run callbacks,
access the clipboard, or execute mutations. Actual bridge acceptance is separate.
"""
import hashlib
import json
from pathlib import Path
import re

from annotate_lock_imports_ida import identity
from audit_c_abi_ida import capture_functions
from extract_nested_bindings_ida import REGISTRARS
from extract_structured_bindings_ida import capture as extract

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261020/remaining-catalogue'


def verify_global_absence(extracted,name,image):
    assert name=='SV.pitch2freq'
    row=extracted['absent_methods'][name]
    assert row['registrar_va']=='0x140bcf0b0' and name not in extracted['methods']
    assert extracted['methods']['SV.pitch2Freq']['table']=='0x141599f00'
    raw=Path(image).read_bytes();a=int(row['registrar_va'],16);b=int(row['registrar_end'],16)
    assert bytes.fromhex(row['registrar_hex'])==raw[a-0x140000000:b-0x140000000]
    assert set(row['registered_names'])=={n for n in extracted['methods'] if n.startswith('SV.')}
    return row


def capture(db,output):
    image,idb=identity(db);out=Path(output).resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    roots={**REGISTRARS,'SV':0x140BCF0B0,'WidgetValue':0x140B94330}
    extract(db,out/'registrations',roots)
    registrations=json.loads((out/'registrations/registrations.json').read_bytes())
    pending=[];tables=json.loads((ROOT/'captures/thunk-tables.json').read_bytes())
    for line in (ROOT/'docs/SDK_ACCEPTANCE.md').read_text(encoding='utf8').splitlines():
        if line.startswith('| `') and ('待核证' in line or '待复用' in line):
            name=re.match(r'\| `([^`]+)`',line)[1]
            if name in tables:pending.append(name)
    methods=registrations['methods'];targets={'register_'+n:v for n,v in roots.items()};vtables={};bindings={}
    # Selection aliases must be justified by the class registrar calling both
    # shared registration routines (inline for ArrangementSelectionState).
    targets['wrap_nested']=0x140BCE860
    for name in pending+['SV.scaleTypes','SV.scaleNotes','Project.addNoteGroup','Automation.simplify','SV.showInputBoxAsync']:
        if name=='SV.pitch2freq':continue
        table=tables.get(name)
        candidates=[name] if name in methods else [n for n,r in methods.items()
            if n.rsplit('.',1)[1]==name.rsplit('.',1)[1] and table and int(r['table'],16)==int(table,16)]
        assert len(candidates)==1,(name,candidates)
        canonical=candidates[0];r=methods[canonical];label=canonical.replace('.','_')
        if table:assert int(table,16)==int(r['table'],16),name
        targets[label+'_invoker']=int(r['invoker'],16);targets[label+'_body']=int(r['body'],16)
        vtables[int(r['table'],16)]=3
        bindings[name]={'canonical':canonical,'table':r['table'],'arity':r['arity'],
            'body':r['body'],'body_is_invoker':r['body_is_invoker'],
            'inheritance_path':('BCED70 -> B9EDD0/B9DDE0' if name.startswith('ArrangementSelectionState.') else
                                'B9C6A0 -> B9EDD0/B9DDE0') if canonical!=name else None}
    capture_functions(db,out/'functions',targets,vtables)
    body=json.loads((out/'functions/register_SV.json').read_bytes())
    registrations['absent_methods']={'SV.pitch2freq':{'registrar_va':body['va'],
        'registrar_end':body['end_va'],'registrar_hex':body['bytes_hex'],
        'registered_names':sorted(n for n in methods if n.startswith('SV.'))}}
    verify_global_absence(registrations,'SV.pitch2freq',image)
    registrations.update(status='captured_remaining_catalogue_static',bindings=bindings,
        tool_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        limits=['Registration/closure/argc and complete native BODY bytes only; domain behavior/history/notification remains separately scoped.',
                'Dialog/widget/callback/clipboard/async bodies are static only; no new UI or external-state operations.'])
    (out/'registrations.json').write_text(json.dumps(registrations,indent=2)+'\n',encoding='utf8')
    (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    return {'status':registrations['status'],'pending':len(pending),'bindings':len(bindings),'functions':len(targets),'tables':len(vtables)}
