"""Replay play/pause dependency instructions and preserve production red gate."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from capstone import Cs,CS_ARCH_X86,CS_MODE_64
from audit_c_abi_ida import without_comments
ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/playback-v1'
BASE=0x140000000
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_bytes())

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    out=p.parse_args().out.resolve();assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    result={'status':'incomplete','checks':[],'inputs':[],
            'limits':['Static signatures, loaded read-only dependencies and isolated old production failure. No repaired or actual live play/pause proof.']}
    def check(label,value):result['checks'].append({'label':label,'passed':bool(value)});assert value,label
    def retained(path):result['inputs'].append({'path':str(path),'sha256':sha(path)});return load(path)
    try:
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authority SHA',hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        md=Cs(CS_ARCH_X86,CS_MODE_64);instructions={}
        for phase,names in (('static-v1',('playBody','pauseBody','PLAYBACK_PLAY_NATIVE','PLAYBACK_PAUSE_NATIVE')),
                            ('static-v2',('pauseFallback',)),
                            ('transport-dependencies-static-v1',('nativeRootLookup','audioWrapperCtor','audioWrapperPrepare')),
                            ('transport-dependencies-static-v3',('streamSuspend','streamStop','streamResume','audioWrapperInit'))):
            for name in names:
                row=retained(BATCH/phase/(name+'.json'));start,end=int(row['va'],16),int(row['end_va'],16)
                raw=bytes.fromhex(row['bytes_hex']);check('whole original '+name,raw==image[start-BASE:end-BASE])
                instructions.update((i.address,i) for i in md.disasm(raw,start))
        def at(ea,mnemonic,operand):
            i=instructions[ea];check(hex(ea)+' '+mnemonic,i.mnemonic==mnemonic and i.op_str==operand)
        at(0x140AB6D5E,'mov','rcx, qword ptr [rcx + 0x28]')
        at(0x140AB6D67,'call','0x140d9a920')
        at(0x140AB6D8E,'mov','rcx, qword ptr [rax + 0x2718]')
        at(0x140AB6D9E,'mov','edx, dword ptr [rax + 0x22f8]')
        at(0x140AB6E21,'call','qword ptr [rax + 0x48]')
        at(0x140AB6E30,'cmp','ebx, dword ptr [rdi + 0xb8]')
        at(0x140AB6E3F,'movd','xmm1, dword ptr [rax + 0x14]')
        at(0x140AB6E48,'movd','xmm0, dword ptr [rdi + 0xb4]')
        at(0x140AB6E54,'divsd','xmm1, xmm0')
        at(0x140AB6E58,'call','0x140e6bc20')
        at(0x140AB6E67,'call','qword ptr [rax + 0x58]')
        at(0x140AB6E8B,'mov','r9d, dword ptr [rdi + 0xb8]')
        at(0x140AB6E95,'mov','rdx, rbx');at(0x140AB6E9B,'call','0x140e6bca0')
        at(0x140AB6ED0,'movd','xmm2, dword ptr [rdi + 0xb4]')
        at(0x140AB6EE3,'mov','edx, dword ptr [rdi + 0xb0]');at(0x140AB6EEC,'call','r8')
        at(0x140E5EE79,'movaps','xmm6, xmm2');at(0x140E5EEE5,'mulsd','xmm2, xmm6')
        at(0x140E5EEF3,'call','qword ptr [rax + 8]')
        at(0x140E6BC32,'movaps','xmm6, xmm1');at(0x140E6BC7F,'movsd','qword ptr [rbx + 0x18], xmm6')
        at(0x140D9A920,'mov','rax, qword ptr [rcx + 0x28]');at(0x140D9A92C,'jmp','0x140d9a920')
        at(0x140746774,'mov','dword ptr [rcx + 0x28], edx')
        at(0x140746777,'mov','dword ptr [rcx + 0x741a0], edx')
        for phase,table,slots in (('transport-dependencies-static-v1',0x141595D00,{9:0x140746770,10:0x140746700,11:0x140B52D50}),
                                  ('transport-dependencies-static-v3',0x1415B7E70,{1:0x140E5EE60})):
            index=retained(BATCH/phase/'index.json');row=next(t for t in index['tables'] if int(t['va'],16)==table)
            check('table prefix '+hex(table),bytes.fromhex(row['bytes_hex'])==image[table-BASE:table-BASE+len(bytes.fromhex(row['bytes_hex']))])
            for slot,method in slots.items():check('actual slot '+hex(table)+'/'+str(slot),int.from_bytes(image[table-BASE+slot*8:table-BASE+slot*8+8],'little')==method)
        replay=retained(BATCH/'transport-read-replay-v1/report.json')
        check('actual readonly replay',replay['status']=='passed_transport_dependency_raw_read_gate' and all(r['passed'] for r in replay['checks']) and replay['seeks']==0)
        for row in replay['inputs']:check('retained readonly '+row['path'],sha(row['path'])==row['sha256'])
        live=retained(BATCH/'transport-read-live-v1/report.json');check('actual29 ranges/3steps',live['range_count']==29 and len(live['steps'])==3 and live['pending_remote_completion'] is False and live['restored'])
        baseline=retained(live['steps'][0]['output'])['before']
        raw=baseline['playbackRead'];control=baseline['playbackTransport']
        check('actual resampling case',raw['rate']==48000 and control['outputRate']==44100 and control['outputBlock']==441 and control['wrapper']==0)
        check('actual root/behavior case',control['rootChain']==[raw['object'],baseline['history']['document']] and control['loop']==control['pauseBehavior']==0)
        red=retained(BATCH/'control-boundaries-before-v2/report.json')
        check('production red retained',red['status']=='failed_boundary_expectations' and red['exit_code']==1)
        check('red diagnostic exact',(BATCH/'control-boundaries-before-v2/stdout.log').read_text(encoding='utf-8').strip()=='Playback control production admission: 9 failures; 0 casts; 3 play/2 pause calls; 5 bad receivers; 7 caller reads')
        for row in red['sources']:check('red frozen '+row['path'],sha(BATCH/'control-boundaries-before-v2/sources'/row['path'])==row['sha256'])
        source=(ROOT/'sdk/backend/live/sv_live.c').read_text(encoding='utf-8')
        start=source.index('static void playback_play_main(');end=source.index('/* RV STATIC build131585 playback-v1/static-v1/seekBody',start)
        tokenize=lambda text:re.findall(r'\w+|[^\w\s]',without_comments(text))
        check('red same current production tokens',tokenize(source[start:end])==tokenize((BATCH/'control-boundaries-before-v2/playback_controls_under_test.c').read_text(encoding='utf-8')))
        failed=retained(BATCH/'control-boundaries-before-v1/report.json')
        check('initial fixture macro failure retained',failed['commands'][0]['exit']==1 and 'redefinition' in failed['commands'][0]['stderr'])
        result.update(status='passed_transport_static_readonly_red_gate_consumers_unfixed',functions=12)
    except Exception as exc:result.update(status='failed',failure=repr(exc));raise
    finally:(out/'report.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':result['status'],'checks':len(result['checks'])}))

if __name__=='__main__':main()
