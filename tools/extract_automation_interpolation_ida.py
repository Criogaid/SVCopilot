"""Capture scalar/vector Automation evaluation, mode getter and numeric ABI."""
import json
from pathlib import Path
from annotate_lock_imports_ida import identity,sha
from audit_c_abi_ida import capture_functions
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/automation-interpolation-v1'
METHODS={'Automation.get':(0x14159A768,0x140BB89A0),'Automation.getLinear':(0x141599D08,0x140BB85F0),'Automation.getInterpolationMethod':(0x14159A088,0x140BB8D50)}
def capture(db,output):
    import ida_bytes
    image,idb=identity(db);out=Path(output).resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    targets={n.replace('.','_'):b for n,(t,b) in METHODS.items()}
    targets.update({n.replace('.','_')+'_closure':ida_bytes.get_qword(t+16) for n,(t,b) in METHODS.items()})
    targets.update({'evaluateCore':0x140BE4CD0,'definitionCtor':0x140706CD0,'definitionDtor':0x1407070E0})
    tables={t:3 for t,b in METHODS.values()};tables[0x14191D7F0]=7  # DATA first56B definition record, not a callable table.
    capture_functions(db,out/'functions',targets,tables)
    # Arithmetic constants are RIP operands, not inherited named globals.
    import idautils,idc,struct
    constants=[]
    for ea in idautils.FuncItems(0x140BE4CD0):
        mnemonic=idc.print_insn_mnem(ea)
        if mnemonic not in ('movsd','movss','mulsd','mulss','divss','subss','comiss'):continue
        for va in idautils.DataRefsFrom(ea):
            size=8 if mnemonic.endswith('sd') else 4;b=ida_bytes.get_bytes(va,size)
            constants.append({'instruction':hex(ea),'mnemonic':mnemonic,'va':hex(va),'bytes_hex':b.hex(),'value':struct.unpack('<f' if size==4 else '<d',b)[0]})
    (out/'constants.json').write_text(json.dumps(constants,indent=2)+'\n',encoding='utf-8')
    r={'input_sha256':sha(image),'idb_path':str(idb),'tool_sha256':sha(Path(__file__)),
       'limits':['Static only; finite scalarINT64 queries, existing normal curves. No setters or raw model writes.']}
    (out/'index.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8');return {'functions':len(targets),'out':str(out)}
