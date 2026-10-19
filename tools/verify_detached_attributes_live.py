"""Replay SDK-owned detached reads, attribute writes and transferred redo values."""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'
NUMERIC=('rTone','rIntonation','dF0VbrMod','expValueX','expValueY','cTimeDispersion','cPhraseTailDispersion','cPitchDispersion')


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def bits(v):return struct.unpack('<I',struct.pack('<f',v))[0]
def number(v):return struct.unpack('<f',struct.pack('<I',v))[0]
def attrs(v):return {k:x for k,x in v.items() if k not in ('note','typed')}


def model(value):
    value=copy.deepcopy(value)
    for tr in value:
        for ref in tr['refs']:
            if 'musicalScaleRaw' in ref:ref['musicalScaleRaw']={k:v for k,v in ref['musicalScaleRaw'].items() if k not in ('model','typed')}
    return value


def canon(raw):
    result={k:number(v) for k,v in zip(NUMERIC,raw['overrideBits']) if not math.isnan(number(v))}
    result.update({k:bool(raw[k]) for k in ('muted','evenSyllableDuration')});result.update({k:raw[k] for k in ('languageOverride','phonesetOverride')})
    result['phonemes']=[{k:number(v) for k,v in zip(('leftOffset','position','activity','strength'),p) if not math.isnan(number(v))} for p in raw['phonemes']];return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'counts':{'factory':0,'attribute_setter':0,'native_getter':0,'add':0,'history':0},
       'limits':['SDK owner scope/disposal and values, not individual heap-free/refcount tracing. Main group transfer on one sample copy; real pending/temporary state and observer/audio remain unverified.']}
    def check(label,ok):r['checks'].append({'label':label,'passed':bool(ok)});assert ok,label
    def read(path,digest=None):
        path=Path(path).resolve()
        if digest:check('retained '+str(path),sha(path)==digest)
        r['inputs'].append({'path':str(path),'sha256':sha(path)});return json.loads(path.read_bytes().rstrip(b'\0'))
    def decode(node):
        tag=node['tag']
        if tag==0x1415C1000:
            v=struct.unpack('<d',struct.pack('<Q',node['bits']))[0];check('finite native getter value',math.isfinite(v));return v
        if tag==0x1415C3930:check('native boolean byte',node['boolean'] in (0,1));return bool(node['boolean'])
        if tag==0x1415C3A50:return node['text']
        if tag==0x1415C0E50:return [decode(v) for v in node['elements']]
        check('native dictionary tag',tag==0x1415C38B0);entries=node['entries'];check('unique native dictionary keys',len({e['key'] for e in entries})==len(entries));return {e['key']:decode(e['value']) for e in entries}
    try:
        live=read(a.live);readonly=live['mode']=='read-only';check('closed detached matrix',live['matrix']=='detached' and live['status']==('passed_attribute_read_baseline' if readonly else 'passed_detached_attribute_transfer_matrix') and live['restored'] and not live['pending_remote_completion'] and all(v['passed'] for v in live['checks']))
        sources=[read(v['path'],v['sha256']) for v in live['inputs']]
        static=next(v for v in sources if v.get('status')=='passed_detached_attribute_static');check('static gate',all(v['passed'] for v in static['checks']))
        for row in static['inputs']:check('retained static '+row['path'],sha(row['path'])==row['sha256'])
        fixture=next(v for v in sources if 'library' in v and 'tracks' in v)
        library={g['uuid']:g for g in fixture['library']};base=live['baseline'];check('fixture track count',len(base)==len(fixture['tracks']))
        for ti,(actual,tr) in enumerate(zip(base,fixture['tracks'])):
            check('file track '+str(ti),actual['name']==tr.get('name','') and actual['index']==ti and len(actual['refs'])==1+len(tr['groups']))
            for ri,(ref,source) in enumerate(zip(actual['refs'],[tr['mainRef']]+tr['groups'])):
                group=tr['mainGroup'] if ri==0 else library[source['groupID']]
                wanted=[{'pitch':n['pitch'],'onset':n['onset'],'duration':n['duration'],'lyrics':n.get('lyrics',''),'phonemes':n.get('phonemes',''),'detune':n.get('detune',0),'language':n.get('attributes',{}).get('languageOverride','')} for n in group['notes']]
                check(f'file ref/notes {ti}/{ri}',ref['uuid']==group['uuid'] and ref['name']==group.get('name','') and ref['offset']==source.get('blickOffset',0) and ref['pitchOffset']==source.get('pitchOffset',0) and ref['notes']==wanted)
        check('sample main group empty',base[0]['refs'][0]['notes']==[])
        default=static['default_attributes'];full=copy.deepcopy(default);full.update(overrideBits=[bits(v) for v in (.125,-.25,.375,-.5,.625,-.75,.875,1.25)],muted=1,evenSyllableDuration=0,languageOverride='mandarin',phonesetOverride='xsampa',phonemes=[[bits(v) for v in p]+[0] for p in ((-.125,.25,.5,-.75),(.375,.625,.875,1.))])
        default_scalars=static['default_scalars'];configured_scalars={'pitch':64.,'onset':0,'duration':705600000,'lyrics':'detached-ABI','phonemes':'a','detune':0,'language':'mandarin','detached':True}
        added_model=copy.deepcopy(base);added_model[0]['refs'][0]['notes']=[{k:v for k,v in configured_scalars.items() if k!='detached'}]
        expected_labels=['baseline','factory-read','final'] if readonly else ['baseline','discard','attach','attach-undo','attach-undo-inspect','attach-redo','attach-redo-inspect','attach-undo-again','attach-undo-again-inspect','final-restored']
        check('exact terminal step order',[s['label'] for s in live['steps']]==expected_labels)
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();check('image identity',hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        states={}
        def compare(label,s,wanted):
            check(label+' all model fields',model(s['tracks'])==model(wanted));check(label+' original selected attrs',attrs(s['noteAttributes'])==live['original']);check(label+' current track',s['current']==states['baseline'][1]['before']['current'])
        def record(label,value,wanted,scalars,detached):
            check(label+' raw typed Note',value['raw']['note']==value['raw']['typed']!=0)
            check(label+' raw attributes',attrs(value['raw'])==wanted)
            check(label+' scalar getters',all(value[k]==v for k,v in scalars.items()))
            check(label+' provider/detached',value['detached']==detached and (value['provider']==0)==detached)
            check(label+' official owned getter',value['getterStatus']==value['getterCleanupStatus']==0 and decode(value['officialNativeResult'])==canon(wanted));r['counts']['native_getter']+=1
        for step in live['steps']:
            label=step['label'];q=read(step['request'],step['request_sha256']);v=read(step['output'],step['output_sha256']);states[label]=(q,v)
            check(label+' terminal driver',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check(label+' actual GUI/status',v['snapshotValid'] and v['pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker'] and all(v[k]==0 for k in ('setupStatus','status','cleanupStatus')))
            check(label+' loaded range count',len(q['ranges'])==len(v['loadedByteChecks']))
            for e,actual in zip(q['ranges'],v['loadedByteChecks']):
                code=bytes.fromhex(e['hex']);off=e['address']-0x140000000;check(label+' original loaded '+e['label'],image[off:off+len(code)]==code and actual['match'] and actual['actualHex']==e['hex'])
            before_added=label in ('attach-undo','attach-undo-again','attach-redo-inspect');after_added=label in ('attach','attach-redo','attach-redo-inspect')
            compare(label+' before',v['before'],added_model if before_added else base);compare(label+' after',v['after'],added_model if after_added else base)
            if q['action'] in ('undo','redo'):r['counts']['history']+=1;check(label+' C history cursor',[v['before']['history']['cursor'],v['after']['history']['cursor']]==([0,1] if q['action']=='redo' else [1,0]))
            if 'attributeDetached' not in v:continue
            info=v['attributeDetached'];mode=info['mode'];check(label+' mode',q['action']=='attribute-detached' and q['detachedMode']==mode)
            check(label+' session disposal/status',info['status']==info['endStatus']==info['resetStatus']==0 and info['gui']==v['guiBefore'] and info['envAfterReset']==info['envAfterEnd']==0 and not info['activeAfterEnd'])
            # Historical SDK counter also counts each newUndoRecord boundary;
            # five scalar configuration calls, optional add, and one finish.
            check(label+' SDK bookkeeping counter',info['commitsAfter']-info['commitsBefore']=={'discard':6,'attach':7}.get(mode,1))
            if mode in ('read','discard','attach'):
                r['counts']['factory']+=1;record(label+' default',info['default'],default,default_scalars,True)
                check(label+' owner pointer',info['factoryNote']==info['default']['raw']['note'])
                if mode!='read':
                    r['counts']['attribute_setter']+=1;record(label+' configured',info['configured'],full,configured_scalars,True)
                    check(label+' detached history remains',info['configured']['history']==info['default']['history'])
                    setter=info['setter'];check(label+' actual VOID and cleanup',setter['status']==setter['resultCleanupStatus']==0 and setter['resultTag']==0x1415C0CC0 and setter['inputUnchanged'] and setter['inputPoisoned'] and [setter[k] for k in ('keysCreated','keysReleased','stringsCreated','stringsReleased')]==[21,21,2,2])
                if mode=='attach':
                    r['counts']['add']+=1;check('actual C transfer',info['addStatus']==0 and [info['mainCountBefore'],info['mainCountAfter']]==[0,1]);record('attached',info['attached'],full,dict(configured_scalars,detached=False),False)
                    check('add creates history',info['attached']['history']['cursor']==info['attached']['history']['count']==1)
                else:
                    check(label+' no project mutation',{k:x for k,x in v['before'].items() if k!='sessionActive'}=={k:x for k,x in v['after'].items() if k!='sessionActive'} and info['mainCountBefore']==info['mainCountAfter']==0)
                check(label+' snapshot read rebuilt SDK session',v['after']['sessionActive'] is True)
            else:
                count=1 if label=='attach-redo-inspect' else 0;check(label+' main membership',info['mainCountBefore']==info['mainCountAfter']==count)
                if count:record('redo owned clone',info['observed'],full,dict(configured_scalars,detached=False),False)
                else:check(label+' no stale Note read','observed' not in info)
        expected={'factory':1,'attribute_setter':0,'native_getter':1,'add':0,'history':0} if readonly else {'factory':2,'attribute_setter':2,'native_getter':6,'add':1,'history':3}
        check('actual operation counts',r['counts']==expected)
        final=states[expected_labels[-1]][1]['after'];check('clean final history',final['history']['cursor']==final['history']['count']==0 and not final['history']['stampMismatch'])
        r['status']='passed_raw_detached_attribute_reads' if readonly else 'passed_raw_detached_attribute_transfer'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']}))


if __name__=='__main__':main()
