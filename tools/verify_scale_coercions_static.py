"""Replay actual Var String slot widths/metadata and scale field consumers."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from capstone.x86_const import X86_OP_MEM
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/scale-coercions-v1'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'ranges':[],'limits':['Fixed typed root and8 valid field tags; no malformed root/value pointer, standalone formatter ABI or universal coercion/Unicode proof.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def read(p):r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(Path(p).read_bytes())
    try:
        raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();index=read(BATCH/'static-v1/index.json');md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True;fs={};ops={}
        check('original image',hashlib.sha256(raw).hexdigest()==index['input_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3');check('extractor source',sha(ROOT/'tools/extract_scale_coercions_ida.py')==index['tool_sha256'])
        for row in index['functions']:
            f=read(row['path']);va=int(f['va'],16);code=bytes.fromhex(f['bytes_hex']);check(row['label']+' frozen hash',sha(row['path'])==row['sha256']);check(row['label']+' original whole function',len(code)==int(f['end_va'],16)-va and code==raw[va-0x140000000:va-0x140000000+len(code)])
            fs[row['label']]={i.address:i for i in md.disasm(code,va)};ops[row['label']]={a:(i.mnemonic,i.op_str) for a,i in fs[row['label']].items()};r['ranges'].append({'label':row['label'],'address':va,'hex':code.hex()})
        check('eight distinct tag identities',len(index['tags'])==8 and len({v['va'] for v in index['tags']})==8)
        for row in index['tags']:
            va=int(row['va'],16);code=bytes.fromhex(row['bytes_hex']);check(row['label']+' original112',len(code)==112 and code==raw[va-0x140000000:va-0x140000000+112]);check(row['label']+' metadata0A is zero',code[10]==0)
            check(row['label']+' actual String slot28',struct.unpack_from('<Q',code,40)[0]==int(row['string_slot'],16)==int(next(v['va'] for v in [read(BATCH/'static-v1'/(row['label']+'String.json'))]),16));r['ranges'].append({'label':row['label']+'Tag','address':va,'hex':code.hex()})
        def op(label,va,m,s):check(label+' '+hex(va),ops[label][va]==(m,s))
        for label,va,m,s in (('NUMBERString',0x1407FD595,'mov','edx, dword ptr [rdx]'),('INT64String',0x1407FD6D5,'mov','rdx, qword ptr [rdx]'),
                              ('DOUBLEString',0x1407FD826,'movsd','xmm1, qword ptr [rdx]'),('BOOLString',0x1407FD930,'setne','dl'),('BOOLString',0x1407FD933,'add','edx, 0x30'),
                              ('STRINGString',0x1407FDA00,'mov','rax, qword ptr [rdx]'),('STRINGString',0x1407FDA16,'lock inc','dword ptr [rax]'),('VOIDString',0x1407FD487,'mov','qword ptr [rcx], rax'),
                              ('setter',0x140BB1717,'cmp','byte ptr [rax + 0xa], 0'),('setter',0x140BB17A6,'cmp','byte ptr [rcx + 0xa], 0'),
                              ('setter',0x140BB17D5,'call','r8'),('setter',0x140BB1882,'call','r8'),('setter',0x140BB18E9,'mov','qword ptr [rbx + 0x298], rax')):op(label,va,m,s)
        check('OBJECT reads low32 value',('mov','ecx, dword ptr [rdx]') in ops['OBJECTString'].values())
        check('OBJECT hex nibble iteration',any(m=='shr' and s=='ecx, 4' for m,s in ops['OBJECTString'].values()))
        def literals(label):
            result=[]
            for i in fs[label].values():
                if i.mnemonic!='lea' or len(i.operands)!=2:continue
                o=i.operands[1]
                if o.type!=X86_OP_MEM or i.reg_name(o.mem.base)!='rip':continue
                off=i.address+i.size+o.mem.disp-0x140000000;end=raw.find(b'\0',off,off+64)
                if end>off:
                    try:result.append(raw[off:end].decode('ascii'))
                    except UnicodeDecodeError:pass
            return result
        check('OBJECT fixed text prefix','Object 0x' in literals('OBJECTString'));check('ARRAY fixed literal','[Array]' in literals('ARRAYString'))
        check('VOID empty singleton',list(fs['VOIDString'].values())[0].address+list(fs['VOIDString'].values())[0].size+list(fs['VOIDString'].values())[0].operands[1].mem.disp==0x1418AD780 and raw[0x18AD780]==0)
        prior=read(ROOT/'captures/revalidation-20261018/group-scale-setters-v1/static-replay-v1/report.json');check('previous scale static gate',prior['status']=='passed_scale_setter_static' and all(v['passed'] for v in prior['checks']));r['type_names']=prior['type_names'];r['root_names']=prior['root_names']
        r['status']='passed_scale_coercion_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks'])}))
if __name__=='__main__':main()
