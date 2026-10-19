"""Replay bounded seek notification instructions/RTTI/unwind evidence offline."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import struct
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from capstone.x86 import X86_OP_IMM,X86_OP_MEM,X86_REG_RIP
from audit_c_abi_ida import without_comments

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/playback-v1'
BASE=0x140000000

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path):return json.loads(Path(path).read_bytes())

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    out=p.parse_args().out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','checks':[],'inputs':[],
            'limits':['STATIC only. No new host calls, actual callback entry/exit, repaint completion or audio parity proof.']}
    def check(label,value):
        report['checks'].append({'label':label,'passed':bool(value)});assert value,label
    def retained(path):
        report['inputs'].append({'path':str(path),'sha256':sha(path)});return load(path)
    try:
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authoritative bytes',hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        md=Cs(CS_ARCH_X86,CS_MODE_64);md.detail=True
        instructions={};functions={}
        for phase in ('notification-static-v3','notification-static-v2','notification-event-fields-v1'):
            idx=retained(BATCH/phase/'index.json')
            check('IDA input '+phase,idx['input_sha256']==hashlib.sha256(image).hexdigest())
            for item in idx['functions']:
                row=retained(BATCH/phase/(item['label']+'.json'));start,end=int(row['va'],16),int(row['end_va'],16)
                code=bytes.fromhex(row['bytes_hex'])
                check('original whole bytes '+item['label'],code==image[start-BASE:end-BASE])
                functions[item['label']]=row
                decoded=list(md.disasm(code,start))
                check('bounded decode '+item['label'],bool(decoded) and decoded[-1].address+decoded[-1].size==end)
                instructions.update((i.address,i) for i in decoded)
            for table in idx['tables']:
                ea=int(table['va'],16);body=bytes.fromhex(table['bytes_hex'])
                check('original table prefix '+table['va'],body==image[ea-BASE:ea-BASE+len(body)])
        def at(ea,mnemonic,operands=None):
            i=instructions[ea]
            check(hex(ea)+' '+mnemonic,i.mnemonic==mnemonic and (operands is None or i.op_str==operands))
            return i
        def branch(ea,mnemonic,target):
            i=at(ea,mnemonic)
            check(hex(ea)+' target',i.operands[0].type==X86_OP_IMM and i.operands[0].imm==target)
        def rip(ea,register,target):
            i=at(ea,'lea');operand=i.operands[1]
            check(hex(ea)+' effective data address',i.reg_name(i.operands[0].reg)==register and operand.type==X86_OP_MEM and operand.mem.base==X86_REG_RIP and i.address+i.size+operand.mem.disp==target)
        event=retained(BATCH/'notification-static-v3/event-type.json')
        for region in event['regions']:
            ea=int(region['va'],16);body=bytes.fromhex(region['bytes_hex'])
            check('RTTI original '+region['label'],body==image[ea-BASE:ea-BASE+len(body)])
        locator=struct.unpack_from('<Q',image,0x158F890)[0]
        col=struct.unpack_from('<6I',image,locator-BASE)
        check('COL self/primary/type identity',col[0]==1 and col[1]==col[2]==0 and BASE+col[3]==int(event['descriptor'],16)==0x1418AEA90 and BASE+col[5]==locator)
        check('two bounded event slots',struct.unpack_from('<2Q',image,0x158F898)==(0x140722510,0x140F50CB0))
        rip(0x140B9510A,'rcx',0x14158F898)
        at(0x140B95114,'movsd','qword ptr [rax + 0x18], xmm6')
        at(0x140B95119,'mov','word ptr [rax + 0x20], 0x100')
        at(0x140B9511F,'xor','r8d, r8d');at(0x140B95122,'mov','rdx, rax');at(0x140B95125,'mov','rcx, rdi')
        branch(0x140B95128,'call',0x140D9B120)
        at(0x140D9B13C,'movzx','edi, r8b');at(0x140D9B140,'mov','rbx, rdx')
        branch(0x140D9B147,'call',0x140D9A550)
        at(0x140D9B15D,'mov','edx, 1');at(0x140D9B165,'call','qword ptr [rax]')
        at(0x140D9B1BC,'movzx','r8d, dil');at(0x140D9B1C0,'mov','rdx, rbx')
        branch(0x140D9B1C7,'call',0x140D99CE0)
        at(0x140D99D04,'movzx','ebx, r8b');at(0x140D99D08,'mov','r12, rdx')
        at(0x140D99D9B,'test','bl, bl');branch(0x140D99D9D,'jne',0x140D99F5A)
        # Each synchronous list loads callback slot1 and passes same event inR8.
        for start,method,call in ((0x140D99DA3,0x140D99DC6,0x140D99E04),
                                  (0x140D99E15,0x140D99E36,0x140D99E74),
                                  (0x140D99E85,0x140D99EA6,0x140D99EE4)):
            i=at(start,'mov');op=i.operands[1]
            check(hex(start)+' listener array',op.type==X86_OP_MEM and op.mem.base==X86_REG_RIP and i.address+i.size+op.mem.disp in (0x14191DB58,0x14191DB40,0x14191DB88))
            at(method,'mov','rbx, qword ptr [rax + 8]');at(call-10,'mov','r8, r12');at(call,'call','rbx')
        at(0x140D99EFF,'mov','rax, qword ptr [r12]');at(0x140D99F05,'mov','rcx, r12');at(0x140D99F08,'call','qword ptr [rax]')
        # Correct consumer saves component/event separately; seek type has tail call.
        at(0x140CCDDAF,'mov','rsi, rdx');at(0x140CCDDB9,'mov','rbx, rcx')
        rip(0x140CCDDB2,'r9',0x1418AEA90)
        branch(0x140CCDDCE,'call',0x140A0B4F0)
        at(0x140CCDDD3,'test','rax, rax');branch(0x140CCDDD6,'je',0x140CCDDF1)
        at(0x140CCDDD8,'mov','rcx, rbx');branch(0x140CCDDEC,'jmp',0x140CCDA90)
        at(0x140A7AE4F,'mov','rbp, rdx');at(0x140A7AF75,'cmp','byte ptr [rbp + 0x21], 0')
        # Consumer references are checked as numeric LEA destinations, not names.
        check('all9 event references captured',len(event['consumer_references'])==9)
        for ref in event['consumer_references']:rip(int(ref['site'],16),'r9',int(event['descriptor'],16))
        for row in event['runtime_functions']:
            pva,uva=int(row['pdata_va'],16)-BASE,int(row['unwind_va'],16)-BASE
            check('pdata bytes '+row['start'],bytes.fromhex(row['pdata_hex'])==image[pva:pva+12])
            unwind=bytes.fromhex(row['unwind_hex'])
            check('unwind bytes '+row['start'],unwind==image[uva:uva+len(unwind)] and unwind[0]>>3==row['flags'])
            if row['chain'] is not None:check('chain preserved '+row['start'],bool(row['flags']&4) and list(struct.unpack_from('<III',unwind,len(unwind)-12))==row['chain'])
        repair=retained(BATCH/'notification-boundaries-v1/report.json')
        check('old wrong merge retained',repair['before']['start']=='0x140ccdc30' and repair['before']['end']=='0x140ccdf75' and bytes.fromhex(repair['before']['bytes_hex'])==image[0xCCDC30:0xCCDF75])
        check('five independent roots',[row['flags'] for row in repair['functions']]==[0,0,0,0,2])
        correct=functions['eventConsumer_140ccdda0']
        check('correct consumer bounds',correct['va']=='0x140ccdda0' and correct['end_va']=='0x140ccded2')
        old=retained(BATCH/'notification-static-v1/eventConsumer_140ccdc30.json')
        decomp=lambda row:'\n'.join(row['pseudocode']) if isinstance(row['pseudocode'],list) else row['pseudocode']
        check('old decomp omission retained','CklzL3WkYksPLZdgZrl93Pai8YZCYS4K' not in decomp(old))
        check('corrected decomp agrees','sub_140CCDA90' in decomp(correct) and 'CklzL3WkYksPLZdgZrl93Pai8YZCYS4K' in decomp(correct))
        for relative in ('sdk/backend/live/sv_layout.h','sdk/backend/live/sv_live.c','sdk/backend/live/sv_scalar_setters.cpp'):
            tokens=lambda path:re.findall(r'\w+|[^\w\s]',without_comments(path.read_text(encoding='utf-8')))
            check('comment-only product change '+relative,tokens(ROOT/relative)==tokens(BATCH/'seek-live-final-sources-v1'/relative))
        report.update(status='passed_seek_notification_static_boundaries_callbacks_unobserved',functions=len(functions),references=len(event['consumer_references']),notification_callbacks_verified=False)
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:(out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'checks':len(report['checks']),'functions':len(functions)}))

if __name__=='__main__':main()
