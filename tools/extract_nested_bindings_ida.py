"""Capture and reconcile the build131585 NestedObject registration branches.

Run capture(db, NEW_directory) through authoritative IDA MCP. This is static
evidence, not a live-method or metadata undo acceptance test. In particular,
the generic index closure must not be confused with the Ref-specific override.
"""
import hashlib
import json
from pathlib import Path
import re

from annotate_lock_imports_ida import identity
from audit_c_abi_ida import capture_functions
from extract_structured_bindings_ida import capture as registrations

ROOT = Path(__file__).resolve().parents[1]
REGISTRARS = {
    'NestedObject': 0x140BC2C90, 'ScriptableNestedObject': 0x140BC22C0,
    'ArrangementView': 0x140B95EE0, 'CoordinateSystem': 0x140B99540,
    'MainEditorView': 0x140B972F0, 'PlaybackControl': 0x140B956F0,
    'Project': 0x140BA1590, 'TimeAxis': 0x140BA3C50,
    'TrackInnerSelectionState': 0x140B9C6A0,
    'Note': 0x140BC0060, 'NoteGroup': 0x140BB2B40,
    'NoteGroupReference': 0x140BAF4C0, 'Automation': 0x140BB9B90,
    'PitchControlPoint': 0x140BB6DF0, 'PitchControlCurve': 0x140BB5940,
    'Track': 0x140BAA920, 'TrackMixer': 0x140BA7DD0, 'RetakeList': 0x140BB3BD0,
    'SelectionStateBase': 0x140B9EDD0, 'GroupSelection': 0x140B9DDE0,
}
NO_INDEX = frozenset(('ArrangementSelectionState', 'ArrangementView',
    'CoordinateSystem', 'MainEditorView', 'PlaybackControl', 'Project',
    'TimeAxis', 'TrackInnerSelectionState'))
FIX_INDEX = frozenset(('RetakeList', 'TrackMixer', 'ScriptableNestedObject'))
SHARED_TABLES = {
    'getParent': 0x14159BA10, 'isMemoryManaged': 0x14159BD58,
    'getIndexInParent': 0x14159A210, 'refIndex': 0x14159BF88,
    'getScriptData': 0x14159A490, 'setScriptData': 0x14159B4F8,
    'removeScriptData': 0x14159AED0, 'clearScriptData': 0x141599138,
    'getScriptDataKeys': 0x14159AE60, 'hasScriptData': 0x14159A970,
}


def compact(instruction):
    return re.sub(r'\s+', ' ', instruction.split(';', 1)[0]).strip()


def verify_absence(extracted, name, image):
    """Replay the bounded negative proof before permitting catalogue removal."""
    cls, method = name.split('.')
    assert cls in NO_INDEX and method == 'getIndexInParent'
    proof = extracted['absent_methods'][name]
    raw = Path(image).read_bytes()
    for row in proof['functions']:
        va, end = int(row['va'], 16), int(row['end_va'], 16)
        assert bytes.fromhex(row['bytes_hex']) == raw[va-0x140000000:end-0x140000000]
    assert proof['include_index'] == 0 and proof['override_registered'] is False
    assert proof['base_call_va'] in ('0x140bced70', hex(REGISTRARS.get(cls, 0)+0x17)) or cls in ('ArrangementView',)
    # The extractor records a zeroing instruction followed by only RCX/RDX
    # moves before the direct call; verify its exact bytes, not decompiler types.
    flag = proof['flag_instruction']
    assert bytes.fromhex(flag['bytes_hex']) == b'\x45\x33\xc0'
    a = int(flag['va'], 16)
    assert raw[a-0x140000000:a-0x140000000+3] == b'\x45\x33\xc0'
    call = int(proof['base_call_va'], 16)
    assert raw[call-0x140000000] == 0xe8
    assert call+5+int.from_bytes(raw[call-0x140000000+1:call-0x140000000+5], 'little', signed=True) == REGISTRARS['NestedObject']
    return proof


def capture(db, output):
    import ida_bytes
    import idautils
    import idc
    image, idb = identity(db)
    out = Path(output).resolve()
    assert out.is_relative_to(ROOT/'captures') and not out.exists()
    out.mkdir(parents=True)
    targets = {'register_'+k: v for k,v in REGISTRARS.items()}
    targets['wrap_nested'] = 0x140BCE860
    for name, va in SHARED_TABLES.items():
        invoker = ida_bytes.get_qword(va+16)
        targets[name+'_closure'] = invoker
        calls = [idc.get_operand_value(e,0) for e in idautils.FuncItems(invoker) if idc.print_insn_mnem(e)=='call']
        assert len(calls)==1
        targets[name+'_body'] = calls[0]
    for name, va in {'set30':0x1407A42B0, 'set40':0x1407A5450,
                     'remove30':0x1407A44E0, 'remove40':0x1407A5680,
                     'clear30':0x1407A4850, 'clear40':0x1407A5870,
                     'keys':0x1407A46D0}.items():
        targets['metadata_'+name] = va
    capture_functions(db,out/'functions',targets,{v:3 for v in SHARED_TABLES.values()})
    registrations(db,out/'direct',REGISTRARS)
    direct = json.loads((out/'direct/registrations.json').read_bytes())
    assert all(x['bytes_equal_flat_rva'] for x in json.loads((out/'functions/index.json').read_bytes())['functions'])
    def function(label):
        return json.loads((out/'functions'/(label+'.json')).read_bytes())
    def flag(label, call):
        row=function(label); ins=row['instructions']; i=next(i for i,x in enumerate(ins) if int(x['ea'],16)==call)
        candidates=[x for x in ins[max(0,i-4):i] if compact(x['text']) in ('xor r8d, r8d','mov r8b, 1')]
        assert len(candidates)==1
        r=candidates[0]; a=int(r['ea'],16)
        return {'va':r['ea'],'text':compact(r['text']),'bytes_hex':ida_bytes.get_bytes(a,idc.get_item_size(a)).hex()}
    # Base conditional, all concrete registrar opt-ins, and the wrapper's
    # inline selection/view/fallback cases are retained as complete functions.
    flags={}
    for cls in REGISTRARS.keys()-{'NestedObject','ScriptableNestedObject','SelectionStateBase','GroupSelection'}:
        calls=[e for e in idautils.FuncItems(REGISTRARS[cls]) if idc.print_insn_mnem(e)=='call' and idc.get_operand_value(e,0)==REGISTRARS['NestedObject']]
        assert len(calls)==1
        flags[cls]={'base_call_va':hex(calls[0]),'flag_instruction':flag('register_'+cls,calls[0])}
    flags['ArrangementSelectionState']={'base_call_va':'0x140bced70','flag_instruction':flag('wrap_nested',0x140BCED70)}
    absent={}
    for cls in sorted(NO_INDEX):
        labels = ['register_NestedObject','register_ScriptableNestedObject']
        labels += ['wrap_nested','register_SelectionStateBase','register_GroupSelection'] if cls=='ArrangementSelectionState' else ['register_'+cls]
        if cls=='TrackInnerSelectionState':labels+=['register_SelectionStateBase','register_GroupSelection']
        assert cls+'.getIndexInParent' not in direct['methods']
        assert flags[cls]['flag_instruction']['text']=='xor r8d, r8d'
        absent[cls+'.getIndexInParent']={**flags[cls],'include_index':0,'override_registered':False,
            'functions':[{k:function(label)[k] for k in ('label','va','end_va','bytes_hex')} for label in labels]}
    generic=direct['methods']['NestedObject.getIndexInParent']
    assert generic['table']=='0x14159a210' and generic['arity']==0
    for cls in FIX_INDEX:
        if cls!='ScriptableNestedObject':assert flags[cls]['flag_instruction']['text']=='mov r8b, 1'
        direct['methods'][cls+'.getIndexInParent']={**generic,'inherited_from':'NestedObject',
            'registration_path':flags.get(cls,{'base_call_va':'0x140bcefbc','flag_instruction':flag('wrap_nested',0x140BCEFBC)})}
    direct.update(status='passed_nested_registration_static',absent_methods=absent,registration_flags=flags,
        static_index=str(out/'functions/index.json'),extractor_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        limits=['Static registration and BODY semantics only; no new live metadata mutation or history proof.',
                'ScriptData registration is conditional on two RTTI scriptable bases; catalogue aliases do not prove receiver membership.',
                'ScriptableNestedObject is an abstract catalogue alias of the generic NestedObject fallback, not a separately registered concrete class.'])
    for name in absent:verify_absence(direct,name,image)
    (out/'registrations.json').write_text(json.dumps(direct,indent=2)+'\n',encoding='utf8')
    return {'status':direct['status'],'absent':sorted(absent),'corrections':sorted(c+'.getIndexInParent' for c in FIX_INDEX),'functions':len(targets)}
