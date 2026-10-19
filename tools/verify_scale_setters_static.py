"""Replay scale setter inputs/store/notification and parser paths from bytes."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from capstone.x86_const import X86_OP_MEM,X86_OP_IMM

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/group-scale-setters-v1'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'ranges':[],'limits':['Valid typed object/String input only. No native invalid root object, standalone parser ABI or notification/undo proof from static absence.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def read(p):r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(Path(p).read_bytes())
    try:
        raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();index=read(BATCH/'static-v1/index.json');md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True;fs={};ops={}
        check('original image',hashlib.sha256(raw).hexdigest()==index['input_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3');check('extractor source',sha(ROOT/'tools/extract_scale_setters_ida.py')==index['tool_sha256'])
        for row in index['functions']:
            f=read(row['path']);va=int(f['va'],16);code=bytes.fromhex(f['bytes_hex']);check(row['label']+' frozen hash',sha(row['path'])==row['sha256']);check(row['label']+' complete original',len(code)==int(f['end_va'],16)-va and code==raw[va-0x140000000:va-0x140000000+len(code)])
            fs[row['label']]={i.address:i for i in md.disasm(code,va)};ops[row['label']]={a:(i.mnemonic,i.op_str) for a,i in fs[row['label']].items()};r['ranges'].append({'label':row['label'],'address':va,'hex':code.hex()})
        for row in index['data']:
            va=int(row['va'],16);code=bytes.fromhex(row['bytes_hex']);check('original table '+hex(va),code==raw[va-0x140000000:va-0x140000000+len(code)]);r['ranges'].append({'label':hex(va),'address':va,'hex':code.hex()})
        check('actual closure slot2',struct.unpack_from('<Q',raw,0x1599628+16)[0]==0x140B8CB70)
        check('closure adjusts+8 then calls BODY',('add','rcx, 8') in ops['closure'].values() and ('call','0x140bb1460') in ops['closure'].values())
        for va,m,s in ((0x140BB1717,'cmp','byte ptr [rax + 0xa], 0'),(0x140BB17A6,'cmp','byte ptr [rcx + 0xa], 0'),
                       (0x140BB17CD,'mov','r8, qword ptr [rax + 0x28]'),(0x140BB17D5,'call','r8'),(0x140BB187A,'mov','r8, qword ptr [rax + 0x28]'),(0x140BB1882,'call','r8'),
                       (0x140BB18B2,'lock inc','dword ptr [rax]'),(0x140BB18B9,'call','0x140c54dd0'),(0x140BB18D2,'lock inc','dword ptr [rax]'),(0x140BB18D9,'call','0x140c54c40'),
                       (0x140BB18E9,'mov','qword ptr [rbx + 0x298], rax'),(0x140BB18F0,'mov','ecx, 0x18'),(0x140BB190E,'xor','r8d, r8d'),(0x140BB1917,'call','0x140d9b120')):
            check('setter '+hex(va),ops['setter'][va]==(m,s))
        calls={i.operands[0].imm for i in fs['setter'].values() if i.mnemonic=='call' and i.operands[0].type==X86_OP_IMM}
        check('no BODY prepare/commit/newUndo direct call',not calls.intersection({0x140C109B0,0x140C104F0,0x140D9A9F0,0x140F48F30}))
        check('no BODY pending member check',not any(o.type==X86_OP_MEM and o.mem.disp==0x2C0 for i in fs['setter'].values() for o in i.operands))
        old=read(ROOT/'captures/revalidation-20261018/group-scale-v1/static-replay-v3/report.json');roots=read(ROOT/'captures/revalidation-20261018/group-roots-v1/static-replay-v1/report.json')
        check('existing scale static gate',old['status']=='passed_static_group_scale_binding_and_schema' and all(v['passed'] for v in old['checks']))
        check('root static gate',all(v['passed'] for v in roots['checks']));r['type_names']=[v['name'] for v in old['type_names']];r['root_names']=['C','C#','D','D#','E','F','F#','G','G#','A','A#','B']
        for gate in (old,roots):
            for row in gate['inputs']:check('retained parser/enum gate '+row['path'],sha(row['path'])==row['sha256'])
        for label in ('typeParser','rootParser'):check(label+' has fallback zero',any(i.mnemonic=='xor' and i.op_str in ('eax, eax','ebx, ebx') for i in fs[label].values()))
        r['status']='passed_scale_setter_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks'])}))
if __name__=='__main__':main()
