"""Replay sample/stream position ABI evidence; no host calls or IDB changes."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import capstone
from capstone.x86_const import X86_REG_RDX, X86_REG_EDX, X86_REG_DX, X86_REG_DL, X86_REG_DH

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/playback-v1'
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path):return json.loads(Path(path).read_bytes())
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','checks':[],'inputs':[],
            'limits':['Static signatures and scoped readonly identities; no new seek/play/pause/queue lifetime or undo proof.']}
    def check(label,passed):report['checks'].append({'label':label,'passed':bool(passed)});assert passed,label
    def retained(path):report['inputs'].append({'path':str(path),'sha256':sha(path)});return load(path)
    try:
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();base=0x140000000
        check('authoritative image SHA',hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        decoder=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64);decoder.detail=True
        bodies={};instructions={};tables={}
        for phase in ('control-sample-static-v1','control-source-static-v1','control-stream-static-v1','control-stream-static-v2','control-embedded-static-v1','control-embedded-static-v2'):
            index=retained(BATCH/phase/'index.json');check('IDA identity '+phase,index['input_sha256']==hashlib.sha256(image).hexdigest())
            for row in index['functions']:
                body=retained(BATCH/phase/(row['label']+'.json'));lo,hi=int(body['va'],16),int(body['end_va'],16)
                data=bytes.fromhex(body['bytes_hex']);check('whole body '+body['label'],data==image[lo-base:hi-base])
                bodies[body['label']]=body;instructions[body['label']]=list(decoder.disasm(data,lo))
            for table in index['tables']:
                start=int(table['va'],16);data=bytes.fromhex(table['bytes_hex'])
                check('bounded prefix '+table['va'],data==image[start-base:start-base+len(data)])
                tables[start]=[x[0] for x in struct.iter_unpack('<Q',data)]
        check('12 whole functions',len(bodies)==12)
        for table,slot,function in ((0x14158f778,4,0x140ab7210),(0x14158f778,5,0x140ab7200),
            (0x141595d00,4,0x140b52dd0),(0x141595860,4,0x140b3f120),(0x141595a48,4,0x140b455b0)):
            check('position slot '+hex(table)+'/'+str(slot),tables[table][slot]==function)
        rdx_aliases={X86_REG_RDX,X86_REG_EDX,X86_REG_DX,X86_REG_DL,X86_REG_DH}
        for label,site in (('samplePositionSet',0x140ab7227),('streamSetPosition',0x140b52dea)):
            body=instructions[label];first=next(i for i in body if i.mnemonic=='call')
            check(label+' first indirect slot4',first.address==site and first.op_str=='qword ptr [rax + 0x20]')
            check(label+' preserves incoming RDX until first call',not any(rdx_aliases.intersection(i.regs_access()[1]) for i in body if i.address<first.address))
        def has(label,mnemonic,operands):return any(i.mnemonic==mnemonic and i.op_str==operands for i in instructions[label])
        check('sample get qword',has('samplePositionGet','mov','rax, qword ptr [rcx + 0x10]'))
        check('sample set after source call',has('samplePositionSet','xchg','qword ptr [rbx + 0x10], rdi'))
        check('source ctor stores RDX',has('sampleInterfaceCtor','mov','qword ptr [rcx + 8], rdx'))
        check('audio setup source->stream',has('playbackAudioSetup','mov','qword ptr [rdi + 0x98], rbp'))
        check('audio setup source->wrapper',has('playbackAudioSetup','mov','qword ptr [rax + 8], rbp'))
        for displacement in ('0x74190','0xe8490'):
            check('stream embedded '+displacement,any(displacement in i.op_str for i in instructions['streamSetPosition']))
        check('stream signed divisor',has('streamSetPosition','movsxd','rcx, dword ptr [rbx + 0x10]') and has('streamSetPosition','idiv','rcx'))
        check('sourceReset consumes int64 RDX',has('sourceReset','xchg','qword ptr [rcx + 0x18], rdx'))
        check('positionReset consumes int64 RDX',has('positionReset','xchg','qword ptr [rcx + 8], rdx'))
        check('positionReset clears int32',has('positionReset','xchg','dword ptr [rcx + 0xa0], eax'))
        live=retained(BATCH/'control-stream-live-v1/report.json');replay=retained(BATCH/'control-stream-live-replay-v1/report.json')
        check('readonly terminal',live['status']=='passed' and not live['pending_remote_completion'] and len(live['steps'])==3)
        check('independent raw replay',replay['status']=='passed_raw_playback_read_replay' and not replay['pending'])
        for step in live['steps']:
            q=retained(step['request']);raw=retained(step['output'])
            check('request is read only',q['action']=='read' and q['playbackRead'] is True and len(q['ranges'])==31)
            for side in ('before','after'):
                head=raw[side]['playbackRead']
                check('stream/source identities '+step['label']+'/'+side,
                      head['sampleSource']==head['stream'] and head['streamVtable']==0x141595d00 and
                      head['sourceResetVtable']==0x141595860 and head['positionResetVtable']==0x141595a48)
                check('position static + observed methods',head['streamSetPositionMethod']==0x140b52dd0 and head['sourceResetMethod']==0x140b3f120 and head['positionResetMethod']==0x140b455b0)
                check('actual idle positions',head['streamBlockSize']==24000 and head['rate']==48000 and head['samplePosition']==head['streamPosition']==0 and head['rawStatus']==4)
        report.update(status='passed_static_position_pipeline_readonly_identities',whole_functions=len(bodies))
    finally:(out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'checks':len(report['checks'])}))

if __name__=='__main__':main()
