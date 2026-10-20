"""Replay original bracket instructions before calling a real pending edit."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from capstone import Cs,CS_ARCH_X86,CS_MODE_64

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--static',type=Path,default=BATCH/'pending-static-v1/index.json');a=p.parse_args();out=a.out.resolve()
    assert out.is_relative_to(ROOT/'captures') and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'ranges':[],
       'limits':['Effective two-input prepare and four-input commit; commit returns the sorted int32 index, discarded by current callers. Valid attached index0; no invalid index/nesting/reorder/allocation failure or exception guarantee. History effects require live readback.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def read(p):r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(Path(p).read_bytes())
    try:
        raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();index=read(a.static)
        check('authoritative image',hashlib.sha256(raw).hexdigest()==index['input_sha256']=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        check('extractor retained',sha(ROOT/'tools/extract_attribute_pending_ida.py')==index['tool_sha256'])
        md=Cs(CS_ARCH_X86,CS_MODE_64);fs={}
        for row in index['functions']:
            f=read(row['path']);va=int(f['va'],16);code=bytes.fromhex(f['bytes_hex'])
            check(row['label']+' hash',sha(row['path'])==row['sha256']);check(row['label']+' full original bytes',len(code)==int(f['end_va'],16)-va and code==raw[va-0x140000000:va-0x140000000+len(code)])
            fs[row['label']]={i.address:(i.mnemonic,i.op_str) for i in md.disasm(code,va)};r['ranges'].append({'label':row['label'],'address':va,'hex':code.hex()})
        def op(f,va,m,s):check(f+' '+hex(va),fs[f][va]==(m,s))
        for va,m,s in ((0x140C109C8,'movsxd','rsi, edx'),(0x140C109CB,'mov','rbp, rcx'),(0x140C109D1,'cmp','dword ptr [rcx + 0x2c0], 0'),
                       (0x140C10A46,'cmp','esi, dword ptr [rbp + 0x94]'),(0x140C10A4E,'mov','rax, qword ptr [rbp + 0x88]'),(0x140C10A55,'mov','rdi, qword ptr [rax + rsi*8]'),
                       (0x140C10A68,'mov','byte ptr [rdi + 0x118], 1'),(0x140C10A6F,'mov','rax, qword ptr [rdi + 0x70]'),(0x140C10A73,'mov','qword ptr [rdi + 0x120], rax'),
                       (0x140C10A7A,'mov','rax, qword ptr [rdi + 0x78]'),(0x140C10A7E,'mov','qword ptr [rdi + 0x128], rax'),(0x140C10A85,'inc','dword ptr [rbp + 0x2c0]'),
                       (0x140C10AB2,'mov','ecx, 0x138'),(0x140C10AC7,'call','0x140beacd0'),(0x140C10AE2,'mov','rdx, r14'),(0x140C10AE5,'mov','rcx, rbx'),
                       (0x140C10AE8,'call','0x140be9440'),(0x140C10AF5,'mov','qword ptr [r14 + 0x130], rbx')):op('prepare',va,m,s)
        for va,m,s in ((0x140C104F0,'mov','byte ptr [rsp + 0x20], r9b'),(0x140C104F5,'mov','dword ptr [rsp + 0x18], r8d'),
                       (0x140C1050D,'movsxd','rsi, edx'),(0x140C10510,'mov','r15, rcx'),(0x140C1055D,'mov','byte ptr [r13 + 0x118], 0'),
                       (0x140C1066D,'mov','r14, qword ptr [r13 + 0x130]'),(0x140C10674,'mov','qword ptr [r13 + 0x130], 0'),
                       (0x140C10686,'cmp','byte ptr [rbp + 0x60], 0'),(0x140C107A2,'call','qword ptr [rbp - 0x28]'),
                       (0x140C10978,'call','0x140d9b120'),(0x140C1097D,'sub','dword ptr [r15 + 0x2c0], 1')):op('commit',va,m,s)
        op('commit',0x140C10985,'mov','eax, r12d')
        check('record1 constructs and submits action even before diff suppression',any(v==('call','0x140be9440') for k,v in fs['commit'].items() if 0x140C10686<k<0x140C107A2))
        for va,m,s in ((0x140BBA55A,'cmp','dword ptr [rax + 0x2c0], 0'),(0x140BBA5E6,'call','0x140c109b0')):op('setter',va,m,s)
        op('getter',0x140BBE453,'lea','rcx, [rax + 0x80]');op('getter',0x140BBE45A,'call','0x140bccce0')
        r['status']='passed_attribute_pending_static'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks'])}))


if __name__=='__main__':main()
