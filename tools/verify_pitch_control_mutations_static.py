"""Replay raw factory/ownership/transaction instructions, offline."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from extract_pitch_control_mutations_ida import ROOT,BATCH,METHODS

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'ranges':[],'limits':['Static contracts only; no live ownership, undo, pending or malformed input proof.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(p):p=Path(p);r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    def has(n,m,o):return any(i.mnemonic==m and i.op_str==o for i in fs[n])
    def call(n,ea):return has(n,'call',hex(ea))
    def lea(n,target):
        return any(i.mnemonic=='lea' and 'rip ' in i.op_str and i.address+i.size+struct.unpack('<i',i.bytes[-4:])[0]==target for i in fs[n])
    try:
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();index=load(BATCH/'static-v1/index.json');manifest=load(BATCH/'static-v1/functions/index.json')
        check('original image identity',hashlib.sha256(image).hexdigest()==index['input_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        check('current extractor',index['tool_sha256']==sha(ROOT/'tools/extract_pitch_control_mutations_ida.py'))
        fs={};md=Cs(CS_ARCH_X86,CS_MODE_64)
        for row in manifest['functions']:
            f=load(BATCH/'static-v1/functions'/(row['label']+'.json'));va=int(f['va'],16);b=bytes.fromhex(f['bytes_hex'])
            check('whole original '+row['label'],len(b)==int(f['end_va'],16)-va and b==image[va-0x140000000:va-0x140000000+len(b)])
            fs[row['label']]=list(md.disasm(b,va));r['ranges'].append({'label':row['label'],'address':va,'hex':b.hex()})
        for row in manifest['tables']:
            va=int(row['va'],16);b=bytes.fromhex(row['bytes_hex']);check('original table '+row['va'],b==image[va-0x140000000:va-0x140000000+len(b)])
            r['ranges'].append({'label':'table'+row['va'],'address':va,'hex':b.hex()})
        for name,(table,body) in METHODS.items():
            n=name.replace('.','_');check(name+' closure',has(n+'_closure','add','rcx, 8') and call(n+'_closure',body))
            check(name+' argc load',any(i.mnemonic=='mov' and '[r8 + 0x10]' in i.op_str for i in fs[n]))
        check('create inclusive arity1..2',has('SV_create','cmp','edi, 1') and has('SV_create','jge','0x140bca739') and has('SV_create','cmp','edi, 2') and has('SV_create','jle','0x140bca77b'))
        check('create owning optional arg copy',has('SV_create','mov','r8, qword ptr [rcx + 0x60]') and call('SV_create',0x140BCA890))
        f='factoryDispatch'
        for m,o in [('mov','qword ptr [rax + 0x40], rdi'),('mov','dword ptr [rax + 0x48], edi'),('mov','byte ptr [rax + 0x4c], 0'),('mov','qword ptr [rdx + 0x50], rcx'),('mov','qword ptr [rdx + 0x58], rdi')]:check('Point ctor '+o,has(f,m,o))
        check('Point96 and Curve112 allocations',has(f,'mov','ecx, 0x60') and has(f,'mov','ecx, 0x70') and call(f,0x140BEC860))
        check('Point complete/nested tables',lea(f,0x14159CD30) and lea(f,0x14159CDF0))
        check('factory wraps Nested+8',has(f,'lea','rbx, [rax + 8]') and has(f,'call','qword ptr [rax + 8]'))
        for m,o in [('mov','qword ptr [rcx + 0x40], rdx'),('mov','dword ptr [rcx + 0x48], edx'),('mov','byte ptr [rcx + 0x4c], dl'),('mov','qword ptr [rdi + 0x58], rdx')]:check('Curve ctor '+o,has('curveCtor',m,o))
        check('Curve sentinel allocator',has('curveCtor','mov','ecx, 0x30') and call('curveCtor',0x1409E5710))
        check('detached managed predicate',has('memoryManaged','cmp','qword ptr [rcx + 0x28], 0') and has('memoryManaged','sete','al'))
        check('wrapper constructs native handle',call('envWrap',0x14075F380))
        check('wrapper registers both concrete classes',call('envWrap',0x140BB6DF0) and call('envWrap',0x140BB5940))
        check('handle dtor tests managed before deleting',has('handleDtor','call','qword ptr [rax + 8]') and has('handleDtor','mov','edx, 1') and has('handleDtor','call','qword ptr [rax]'))
        check('add invokes distinct core',call('NoteGroup_addPitchControl',0x140C124E0))
        check('remove invokes distinct core',call('NoteGroup_removePitchControl',0x140C0E240))
        check('add consumes pointer',has('addCore','xor','ebp, ebp') and has('addCore','mov','qword ptr [rdi], rbp'))
        check('add posts and records action',call('addCore',0x140D9B120) and call('addCore',0x140773960))
        check('remove posts/records/removes',call('removeCore',0x140D9B120) and call('removeCore',0x140773960) and call('removeCore',0x1407744B0))
        check('prepare increments child2C4',has('prepare','inc','dword ptr [rbx + 0x2c4]'))
        check('commit decrements child2C4',has('commit','sub','dword ptr [r15 + 0x2c4], 1'))
        check('commit reorders after position change',call('commit',0x140775580) and call('commit',0x140775690))
        for n in ('PitchControlPoint_setPitch','PitchControlPoint_setPosition','PitchControlCurve_setPitch','PitchControlCurve_setPosition','PitchControlCurve_setPoints'):
            check(n+' own prepare/notify/commit',call(n,0x140C0E180) and call(n,0x140D9B120) and call(n,0x140C0DE30))
        r['status']='passed_pitch_control_factory_and_mutation_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'ranges':len(r['ranges'])}))
if __name__=='__main__':main()
