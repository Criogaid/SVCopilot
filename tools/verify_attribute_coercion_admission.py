"""Replay fixed coercion input tags, native conversions and array identities."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'
NUMBER=0x1415C0F80;BOOL=0x1415C3930;STRING=0x1415C3A50;VOID=0x1415C0CC0;DOUBLE=0x1415C1000;OBJECT=0x1415C38B0;ARRAY=0x1415C0E50
NUMERIC=('rTone','rIntonation','dF0VbrMod','expValueX','expValueY','cTimeDispersion','cPhraseTailDispersion','cPitchDispersion')
PHONEME=('leftOffset','position','activity','strength')


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def bits(v):return struct.unpack('<Q',struct.pack('<d',v))[0]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'counts':{'nodes':0,'numbers':0,'bools':0,'strings':0,'arrays':0},'limits':['Fixed native input admission only; not setter/undo or arbitrary coercion/array retention proof.']}
    def check(label,ok):r['checks'].append({'label':label,'passed':bool(ok)});assert ok,label
    def read(path,digest=None):
        path=Path(path).resolve()
        if digest:check('retained '+str(path),sha(path)==digest)
        r['inputs'].append({'path':str(path),'sha256':sha(path)});return json.loads(path.read_bytes().rstrip(b'\0'))
    try:
        live=read(a.live);check('closed exact matrix',live['matrix']=='coercions' and live['status']=='passed_coercion_attribute_input_admission' and live['restored'] and not live['pending_remote_completion'] and all(v['passed'] for v in live['checks']))
        sources=[read(v['path'],v['sha256']) for v in live['inputs']]
        build=next(v for v in sources if v.get('features')==['attribute-input-admission','attribute-write'])
        check('frozen build and failure cleanup',build['status']=='passed' and all(v['exit']==0 for v in build['commands']) and '11 modes,124 acquisition failures; failures=0' in build['commands'][1]['stdout'])
        for row in build['sources']+build['outputs']:check('frozen source/output '+row['path'],sha(row.get('snapshot',row['path']))==row['sha256'])
        gate=read(BATCH/'coercions-static-replay-v3/report.json');check('independent full filter static gate',gate['status']=='passed_attribute_coercions_static' and all(v['passed'] for v in gate['checks']))
        for row in gate['inputs']:check('retained static '+row['path'],sha(row['path'])==row['sha256'])
        raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('image authority',hashlib.sha256(raw).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        check('six terminal steps',[v['label'] for v in live['steps']]==['baseline','typed-coercions','nonarray-phonemes','mixed-phonemes','filtered-phonemes','final'])
        baseline=None
        for step in live['steps']:
            label=step['label'];q=read(step['request'],step['request_sha256']);v=read(step['output'],step['output_sha256'])
            check(label+' terminal unload',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check(label+' status and GUI',v['snapshotValid'] and all(v[k]==0 for k in ('setupStatus','status','cleanupStatus')) and v['guiBefore']==v['guiAfter']!=v['worker'] and v['pid']==live['pid'])
            check(label+' exact action',q['action']==('read' if label in ('baseline','final') else 'attributes'))
            check(label+' loaded range count',len(q['ranges'])==len(v['loadedByteChecks']))
            for e,actual in zip(q['ranges'],v['loadedByteChecks']):
                code=bytes.fromhex(e['hex']);off=e['address']-0x140000000
                check(label+' loaded original '+e['label'],raw[off:off+len(code)]==code and actual['match'] and actual['actualHex']==e['hex'])
            if baseline is None:baseline=v['before']
            check(label+' preserved snapshots',v['before']==v['after']==baseline)
            if label in ('baseline','final'):continue
            check(label+' mode',q['attributeInput']==label)
            info=v['attributeAdmission'];expected_refs={'typed-coercions':(21,21,5,5),'nonarray-phonemes':(1,1,0,0),'mixed-phonemes':(2,2,0,0),'filtered-phonemes':(1,1,0,0)}[label]
            check(label+' GUI and own cleanup',info['status']==0 and info['gui']==v['guiBefore'] and tuple(info[k] for k in ('keysCreated','keysReleased','stringsCreated','stringsReleased'))==expected_refs and info['borrowedInputUnchanged'] and info['borrowedInputPoisoned'])
            nodes=info['nodes'];check(label+' node indices',[n['index'] for n in nodes]==({'typed-coercions':[0,1,2],'mixed-phonemes':[0,1]}.get(label,[0])))
            for node in nodes:
                r['counts']['nodes']+=1;vt,refs,entries,cap,count=struct.unpack('<QQQii',bytes.fromhex(node['headerHex']))
                check(label+' borrowed typed dictionary',vt==0x1415C55F0 and refs==0 and entries!=0 and cap==13 and count==len(node['entries']) and node['address']==node['typed'])
                if label=='typed-coercions':
                    numeric=list(zip(NUMERIC,(NUMBER,BOOL,STRING,VOID,NUMBER,BOOL,STRING,DOUBLE),(0xfffffff9,1,None,0,9,0,None,bits(.5)),(-7.,1.,-.625,0.,9.,0.,2.75,.5))) if node['index']==0 else \
                            list(zip(PHONEME,(NUMBER,BOOL,STRING,VOID),(-2&0xffffffff,1,None,0),(-2.,1.,.25,0.))) if node['index']==1 else \
                            list(zip(PHONEME,(STRING,NUMBER,BOOL,DOUBLE),(None,2,0,bits(-2.)),(.375,2.,0.,-2.)))
                    expected={k:(tag,value,'number',answer) for k,tag,value,answer in numeric}
                    if node['index']==0:expected.update(muted=(STRING,None,'bool',1),evenSyllableDuration=(NUMBER,0,'bool',0),languageOverride=(NUMBER,42,'string','42'),phonesetOverride=(VOID,0,'string',''),phonemes=(ARRAY,None,'array',2))
                elif label=='nonarray-phonemes':expected={'phonemes':(BOOL,1,'bool',1)}
                elif label=='mixed-phonemes' and node['index']==1:expected={'strength':(NUMBER,2,'number',2.)}
                else:expected={'phonemes':(ARRAY,None,'array',2)}
                check(label+' exact unique keys',len(node['entries'])==len(expected) and {e['key'] for e in node['entries']}==set(expected))
                for e in node['entries']:
                    tag,value,kind,wanted=expected[e['key']];check(label+' input tag/value '+e['key'],e['tag']==tag and (e['value']!=0 if value is None else e['value']==value))
                    if kind=='number':r['counts']['numbers']+=1;check(label+' double conversion '+e['key'],e['nativeNumber']==wanted and e['nativeNumberBits']==bits(wanted))
                    elif kind=='bool':r['counts']['bools']+=1;check(label+' boolean conversion '+e['key'],e['nativeBool']==wanted)
                    elif kind=='string':r['counts']['strings']+=1;check(label+' owned converted String '+e['key'],e['nativeString']==wanted and e['returnIsOutput'] and not e['sameTextPointer'] and e['copyReleased'])
                    else:
                        r['counts']['arrays']+=1;vt,refs,pad,elements,cap,count=struct.unpack('<QIIQii',bytes.fromhex(e['arrayHex']))
                        check(label+' borrowed array identity',vt==0x1415C6048 and refs==pad==0 and elements!=0 and cap==count==wanted==2 and e['nativeArrayHeader']==e['expectedHeader']==e['arrayAddress']+16)
                        children=e['elements'];check(label+' two input elements',len(children)==2)
                        wanted_children=[(OBJECT,nodes[1]['address']),(OBJECT,nodes[2]['address'])] if label=='typed-coercions' else [(NUMBER,42),(OBJECT,nodes[1]['address'])] if label=='mixed-phonemes' else [(NUMBER,42),(VOID,0)]
                        check(label+' element tags/identities',[(c['tag'],c['value']) for c in children]==wanted_children)
        check('conversion counts',r['counts']=={'nodes':7,'numbers':17,'bools':3,'strings':2,'arrays':3})
        sessions=[json.loads(c['response'])['result'] for c in live['calls'] if c['request']['method']=='session.status']
        check('session unchanged',len(sessions)==2 and sessions[0]==sessions[1] and not sessions[0]['active'])
        r['status']='passed_raw_attribute_coercion_admission'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']}))


if __name__=='__main__':main()
