"""Replay fixed setter raw values, official getter responses and C history."""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def bits(v):return struct.unpack('<I',struct.pack('<f',v))[0]
def raw_value(v):return struct.unpack('<f',struct.pack('<I',v))[0]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'counts':{'setter':0,'history':0,'official_getters':0},
       'limits':['Attached selected first Note, fixed full/sparse/empty inputs only; empty-array starts already empty, no clearing-nonempty proof.',
                 'No public typed C attribute API, invalid tags/NaN/OOM/temporary or real pending state coverage.',
                 'Session completion/dirty stamp and undo replay, not per-callback notification trace, repaint or audio.']}
    def check(label,ok):r['checks'].append({'label':label,'passed':bool(ok)});assert ok,label
    def read(path,digest=None):
        path=Path(path).resolve();actual=sha(path)
        if digest:check('hash '+str(path),actual==digest)
        r['inputs'].append({'path':str(path),'sha256':actual});return json.loads(path.read_bytes().rstrip(b'\0'))
    def attrs(v):return {k:value for k,value in v['noteAttributes'].items() if k not in ('note','typed')}
    def canon(raw):
        numeric=('rTone','rIntonation','dF0VbrMod','expValueX','expValueY','cTimeDispersion','cPhraseTailDispersion','cPitchDispersion')
        result={k:raw_value(v) for k,v in zip(numeric,raw['overrideBits']) if not math.isnan(raw_value(v))}
        result.update({k:bool(raw[k]) for k in ('muted','evenSyllableDuration')})
        result.update({k:raw[k] for k in ('languageOverride','phonesetOverride')})
        result['phonemes']=[{k:raw_value(v) for k,v in zip(('leftOffset','position','activity','strength'),row) if not math.isnan(raw_value(v))} for row in raw['phonemes']]
        return result
    try:
        live=read(a.live);matrix=live.get('matrix','basic');check('known matrix',matrix in ('basic','clear','bounds','reject','coercions'))
        statuses={'basic':'passed_fixed_attribute_setter_matrix','clear':'passed_attribute_nonempty_clear_matrix','bounds':'passed_attribute_numeric_matrix','reject':'passed_attribute_rejection_matrix','coercions':'passed_attribute_coercion_matrix'}
        check('closed setter matrix',live['status']==statuses[matrix] and live['mode']=='setter' and live['restored'] and not live['pending_remote_completion'])
        r['matrix']=matrix
        if matrix=='clear':r['limits'][0]='Selected attached Note: real2->0 clear, missing array preservation and undo/redo. No bounds/NaN/type/temporary proof.'
        if matrix=='bounds':
            r['limits']=['Selected attached Note, fixed finite values and canonical positive quiet NaN only; no sNaN, payloads, live infinity, subnormal/rounding, invalid tags or temporary state proof.',
                         'Native getter bits retain NaN strength; existing bridge JSON reports encoding failure. No wire contract change or per-observer callback trace.']
        if matrix=='reject':r['limits']=['Seven actual Lua root/arity rejections inside official pcall; all-before/all-after model/history snapshots only.',
                                      'No direct invalid MinGW thunk call, pending/foreign self, malformed native Var, coercion or per-observer callback proof.']
        if matrix=='coercions':r['limits']=['Fixed NUMBER/BOOL/STRING/VOID field conversions and nonarray/mixed/filtered phonemes on one attached Note.',
                                         'No arbitrary String grammar, malformed native tag/pointee, pending/temporary, per-observer callback or audio proof.']
        check('controller checks passed',all(row['passed'] for row in live['checks']))
        sources=[read(row['path'],row['sha256']) for row in live['inputs']]
        readgate=next(v for v in sources if v.get('status')=='passed_raw_attribute_read_baseline')
        check('separate read gate',all(row['passed'] for row in readgate['checks']))
        for row in readgate['inputs']:check('retained read evidence '+row['path'],sha(row['path'])==row['sha256'])
        readreport=next(v for v in sources if v.get('status')=='passed_attribute_read_baseline')
        check('original file admitted',live['original']==readreport['original']==live['file_expected'] and live['creation_filetime']==readreport['creation_filetime'])
        original=live['original'];model=live['baseline'];expected_steps=['baseline'];expected_wires=[canon(original)]
        plan=[('sparse','sparse',False),('full','full',False),('empty-object','empty-object',False),('empty-array','empty-array',False),('explicit-sparse','sparse',True)] if matrix=='basic' else []
        bylabel={row['label']:row for row in live['steps']}
        check('unique labels',len(bylabel)==len(live['steps']))
        states={}
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();check('image authority',hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        for step in live['steps']:
            q=read(step['request'],step['request_sha256']);v=read(step['output'],step['output_sha256']);states[step['label']]=(q,v)
            check(step['label']+' native terminal',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check(step['label']+' valid actual GUI',v['snapshotValid'] and v['guiBefore']==v['guiAfter']!=v['worker'] and v['pid']==live['pid'] and all(v[k]==0 for k in ('setupStatus','status','cleanupStatus')))
            check(step['label']+' loaded ranges',len(q['ranges'])==len(v['loadedByteChecks']))
            for e,actual in zip(q['ranges'],v['loadedByteChecks']):
                raw=bytes.fromhex(e['hex']);start=e['address']-0x140000000
                check(step['label']+' original '+e['label'],image[start:start+len(raw)]==raw and actual['match'] and actual['actualHex']==e['hex'])
            for side in ('before','after'):
                s=v[side];check(step['label']+' typed '+side,s['noteAttributes']['note']==s['noteAttributes']['typed']!=0)
                check(step['label']+' current retained '+side,s['current']==states['baseline'][1]['before']['current'])
        def compare(label,s,wanted,wanted_model):
            check(label+' exact raw attributes',attrs(s)==wanted)
            def projection(model):
                result=copy.deepcopy(model)
                for tr in result:
                    for ref in tr['refs']:
                        if 'musicalScaleRaw' in ref:ref['musicalScaleRaw']={k:v for k,v in ref['musicalScaleRaw'].items() if k not in ('model','typed')}
                return result
            check(label+' full captured model',projection(s['tracks'])==projection(wanted_model))
        compare('baseline before',states['baseline'][1]['before'],original,model);compare('baseline after',states['baseline'][1]['after'],original,model)
        if matrix=='coercions':
            admitted=next(v for v in sources if v.get('status')=='passed_raw_attribute_coercion_admission')
            check('independently admitted fixed coercions',all(v['passed'] for v in admitted['checks']))
            for row in admitted['inputs']:check('coercion retained '+row['path'],sha(row['path'])==row['sha256'])
            converted=copy.deepcopy(original);converted.update(overrideBits=[bits(v) for v in (-7.,1.,-.625,0.,9.,0.,2.75,.5)],muted=1,evenSyllableDuration=0,
                languageOverride='42',phonesetOverride='',phonemes=[[bits(v) for v in row]+[0] for row in ((-2.,1.,.25,0.),(.375,1.,0.,-1.))])
            seeded=copy.deepcopy(original);seeded.update(overrideBits=[bits(v) for v in (.125,-.25,.375,-.5,.625,-.75,.875,1.25)],muted=1,evenSyllableDuration=0,
                languageOverride='mandarin',phonesetOverride='xsampa',phonemes=[[bits(v) for v in row]+[0] for row in ((-.125,.25,.5,-.75),(.375,.625,.875,1.))])
            mixed=copy.deepcopy(seeded);mixed['phonemes']=[[0x7fc00000]*3+[bits(1.),0]]
            filtered=copy.deepcopy(seeded);filtered['phonemes']=[]
            converted_model=copy.deepcopy(model);seed_model=copy.deepcopy(model)
            for target_model,text in ((converted_model,'42'),(seed_model,'mandarin')):
                for track in target_model:
                    for ref in track['refs']:
                        if ref['uuid']==live['target_uuid']:ref['notes'][0]['language']=text
            transitions=[('typed-coercions','attribute-write','typed-coercions',original,converted,model,converted_model,0,1),
                         ('typed-undo','undo',None,converted,original,converted_model,model,1,0),
                         ('typed-redo','redo',None,original,converted,model,converted_model,0,1),
                         ('typed-undo-again','undo',None,converted,original,converted_model,model,1,0),
                         ('seed-full','attribute-write','full',original,seeded,model,seed_model,0,1),
                         ('nonarray-preserves','attribute-write','nonarray-phonemes',seeded,seeded,seed_model,seed_model,1,1),
                         ('mixed','attribute-write','mixed-phonemes',seeded,mixed,seed_model,seed_model,1,2),
                         ('mixed-undo','undo',None,mixed,seeded,seed_model,seed_model,2,1),
                         ('mixed-redo','redo',None,seeded,mixed,seed_model,seed_model,1,2),
                         ('mixed-undo-again','undo',None,mixed,seeded,seed_model,seed_model,2,1),
                         ('filtered','attribute-write','filtered-phonemes',seeded,filtered,seed_model,seed_model,1,2),
                         ('filtered-undo','undo',None,filtered,seeded,seed_model,seed_model,2,1),
                         ('filtered-redo','redo',None,seeded,filtered,seed_model,seed_model,1,2),
                         ('filtered-undo-again','undo',None,filtered,seeded,seed_model,seed_model,2,1),
                         ('seed-undo','undo',None,seeded,original,seed_model,model,1,0)]
            for label,action,mode,before,wanted,before_model,after_model,bc,ac in transitions:
                expected_steps.append(label);q,v=states[label];check(label+' fixed action',q['action']==action and q.get('attributeInput')==mode and not q['explicit'])
                compare(label+' before',v['before'],before,before_model);compare(label+' after',v['after'],wanted,after_model)
                check(label+' cursor and dirty',[v['before']['history']['cursor'],v['after']['history']['cursor']]==[bc,ac] and v['after']['history']['stampMismatch']==(ac!=0))
                if mode:
                    info=v['attributeWrite'];check(label+' actual VOID/GUI',info['called'] and info['resultTag']==0x1415C0CC0 and info['status']==info['finishStatus']==0 and info['gui']==v['guiBefore'])
                    keys,strings={'typed-coercions':(21,5),'full':(21,2),'nonarray-phonemes':(1,0),'mixed-phonemes':(2,0),'filtered-phonemes':(1,0)}[mode]
                    check(label+' own refs and input lifetime',[info[k] for k in ('keysCreated','keysReleased','stringsCreated','stringsReleased')]==[keys,keys,strings,strings] and info['inputUnchanged'] and info['inputPoisoned'])
                    check(label+' implicit completion',info['implicitSessionOwned'] and not info['activeAfter'] and info['commitsAfter']-info['commitsBefore']==2)
                    r['counts']['setter']+=1
                else:r['counts']['history']+=1
                if mode=='nonarray-phonemes':check('nonarray keeps complete history',v['before']['history']==v['after']['history'])
                expected_wires.append(canon(wanted))
        if matrix=='reject':
            static=next(v for v in sources if v.get('status')=='passed_attribute_rejection_static')
            check('independent rejection static gate',all(row['passed'] for row in static['checks']))
            for row in static['inputs']:check('rejection static retained '+row['path'],sha(row['path'])==row['sha256'])
            for mode in ('capability','reject'):
                expected_steps.append(mode);q,v=states[mode]
                check(mode+' fixed action',q['action']=='attribute-reject' and q['rejectionMode']==mode and not q['explicit'])
                compare(mode+' before',v['before'],original,model);compare(mode+' after',v['after'],original,model)
                check(mode+' exact captured preservation',v['before']==v['after'])
                check(mode+' clean history',v['after']['history']['count']==v['after']['history']['cursor']==0 and not v['after']['history']['stampMismatch'])
                info=v['attributeRejection'];check(mode+' native eval/finish',info['status']==info['finishStatus']==0 and not info['activeAfter'] and info['gui']==v['guiBefore'] and info['commitsAfter']-info['commitsBefore']==1)
                check(mode+' retained source',info['mode']==mode and info['luaOutput']==q['luaOutput'] and 'local REJECT='+('true' if mode=='reject' else 'false') in info['source'] and "pcall(c[2])" in info['source'])
                step=bylabel[mode];path=Path(step['lua_output']);check(mode+' raw Lua output hash',sha(path)==step['lua_sha256'] and path==Path(q['luaOutput']))
                r['inputs'].append({'path':str(path),'sha256':sha(path)})
                decoded=[]
                for line in path.read_bytes().decode('utf-8').splitlines():
                    fields=line.split('\t');check(mode+' raw field count',len(fields)==7)
                    decoded.append([*fields[:2],*[bytes.fromhex(s).decode('utf-8') for s in fields[2:]]])
                check(mode+' decoded retention',decoded==step['lua_rows'])
                check(mode+' complete order',[row[0] for row in decoded]==(['capability'] if mode=='capability' else ['capability','arity0','arity2','nil','false','true','number','string','continued']))
                check(mode+' capability succeeded',decoded[0]==['capability','true','string','nil','nil','nil','pcall/io/open/target'])
                if mode=='reject':
                    for row in decoded[1:-1]:
                        check(row[0]+' actual invocation error',row[1:5]==['false','table','InvocationError','setAttributes'])
                        # The observed host locale is Chinese; retain exact UTF-8.
                        message={'arity0':'预期 1 个参数，实际得到 0 个。','arity2':'预期 1 个参数，实际得到 2 个。'}.get(row[0],'无效的输入类型。')
                        check(row[0]+' exact localized text',row[5]==message and row[6]=='InvocationError in setAttributes: '+message)
                    check('Lua continued after seven errors',decoded[-1]==['continued','true','string','nil','nil','nil','all seven caught'])
                    r['rejected']=7
        if matrix=='bounds':
            numeric_gate=next(v for v in sources if v.get('status')=='passed_raw_numeric_attribute_input_admission')
            check('numeric input independently admitted',all(row['passed'] for row in numeric_gate['checks']))
            for row in numeric_gate['inputs']:check('numeric admission frozen '+row['path'],sha(row['path'])==row['sha256'])
            finite=copy.deepcopy(original)
            finite.update(overrideBits=[bits(v) for v in (-2.25,2.5,-3.75,3.5,-4.25,4.5,-5.75,5.5)],muted=1,evenSyllableDuration=0,
                          languageOverride='mandarin',phonesetOverride='xsampa',phonemes=[[bits(v) for v in row]+[0] for row in ((-2.5,0.,1.,-1.),(2.5,1.,0.,1.))])
            numeric_model=copy.deepcopy(model)
            for track in numeric_model:
                for ref in track['refs']:
                    if ref['uuid']==live['target_uuid']:ref['notes'][0]['language']='mandarin'
            nan=copy.deepcopy(finite);nan.update(overrideBits=[0x7fc00000]*8,phonemes=[[0x7fc00000]*4+[0] for _ in range(2)])
            def native_value(node):
                tag=node['tag']
                if tag==0x1415C1000:
                    number=struct.unpack('<d',struct.pack('<Q',node['bits']))[0]
                    if math.isnan(number):
                        check('canonical native getter NaN bits',node['bits']==0x7ff8000000000000);return 'qNaN'
                    return number
                if tag==0x1415C3930:
                    check('native getter boolean byte',node['boolean'] in (0,1));return bool(node['boolean'])
                if tag==0x1415C3A50:return node['text']
                if tag==0x1415C0E50:return [native_value(child) for child in node['elements']]
                check('native getter dictionary tag',tag==0x1415C38B0)
                keys=[entry['key'] for entry in node['entries']];check('unique native getter keys',len(set(keys))==len(keys))
                return {entry['key']:native_value(entry['value']) for entry in node['entries']}
            transitions=[('finite-clamps','attribute-write','finite-bounds',original,finite,model,numeric_model,0,1),
                         ('quiet-nan-reset','attribute-write','quiet-nan',finite,nan,numeric_model,numeric_model,1,2),
                         ('nan-undo','undo',None,nan,finite,numeric_model,numeric_model,2,1),
                         ('nan-redo','redo',None,finite,nan,numeric_model,numeric_model,1,2),
                         ('nan-undo-again','undo',None,nan,finite,numeric_model,numeric_model,2,1),
                         ('finite-undo','undo',None,finite,original,numeric_model,model,1,0)]
            r['native_getters']=0
            for label,action,mode,before,wanted,before_model,after_model,bc,ac in transitions:
                expected_steps.append(label);q,v=states[label];check(label+' action/input',q['action']==action and not q['explicit'] and q.get('attributeInput')==mode)
                compare(label+' before',v['before'],before,before_model);compare(label+' after',v['after'],wanted,after_model)
                check(label+' history cursor',[v['before']['history']['cursor'],v['after']['history']['cursor']]==[bc,ac]);check(label+' dirty',v['after']['history']['stampMismatch']==(ac!=0))
                if mode:
                    info=v['attributeWrite'];check(label+' native VOID/cleanup/GUI',info['called'] and info['resultTag']==0x1415C0CC0 and info['status']==info['finishStatus']==info['getterStatus']==info['getterCleanupStatus']==0 and info['gui']==v['guiBefore'])
                    check(label+' GUI invalid exception masked',bool(info['mxcsr']&128))
                    check(label+' own input refs',[info['keysCreated'],info['keysReleased'],info['stringsCreated'],info['stringsReleased']]==[21,21,2,2] and info['inputUnchanged'] and info['inputPoisoned'])
                    check(label+' implicit finish',info['implicitSessionOwned'] and not info['activeAfter'] and info['commitsAfter']-info['commitsBefore']==2)
                    getter_expected=canon(wanted)
                    if mode=='quiet-nan':getter_expected['phonemes']=[{'strength':'qNaN'},{'strength':'qNaN'}]
                    check(label+' actual native getter output',native_value(info['officialNativeResult'])==getter_expected)
                    r['counts']['setter']+=1;r['native_getters']+=1
                else:r['counts']['history']+=1
                expected_wires.append({'error':{'code':-32603,'message':'result encoding failed'}} if wanted==nan else canon(wanted))
            check('two native getters',r['native_getters']==2)
        if matrix=='clear':
            seeded=copy.deepcopy(original)
            seeded.update(overrideBits=[bits(v) for v in (.125,-.25,.375,-.5,.625,-.75,.875,1.25)],muted=1,evenSyllableDuration=0,
                          languageOverride='mandarin',phonesetOverride='xsampa',phonemes=[[bits(v) for v in row]+[0] for row in ((-.125,.25,.5,-.75),(.375,.625,.875,1.))])
            seed_model=copy.deepcopy(model)
            for track in seed_model:
                for ref in track['refs']:
                    if ref['uuid']==live['target_uuid']:ref['notes'][0]['language']='mandarin'
            cleared=copy.deepcopy(seeded);cleared['phonemes']=[]
            check('nonempty independent precondition',len(seeded['phonemes'])==2)
            transitions=[('seed-nonempty','attribute-write','full',original,seeded,model,seed_model,0,1),
                         ('missing-array-preserves','attribute-write','empty-object',seeded,seeded,seed_model,seed_model,1,1),
                         ('clear-nonempty','attribute-write','empty-array',seeded,cleared,seed_model,seed_model,1,2),
                         ('clear-undo','undo',None,cleared,seeded,seed_model,seed_model,2,1),
                         ('clear-redo','redo',None,seeded,cleared,seed_model,seed_model,1,2),
                         ('clear-undo-again','undo',None,cleared,seeded,seed_model,seed_model,2,1),
                         ('seed-undo','undo',None,seeded,original,seed_model,model,1,0)]
            for label,action,mode,before,wanted,before_model,after_model,bc,ac in transitions:
                expected_steps.append(label);q,v=states[label];check(label+' exact action/input',q['action']==action and not q['explicit'] and q.get('attributeInput')==mode)
                compare(label+' before',v['before'],before,before_model);compare(label+' after',v['after'],wanted,after_model)
                check(label+' actual cursor',[v['before']['history']['cursor'],v['after']['history']['cursor']]==[bc,ac])
                check(label+' dirty stamp',v['after']['history']['stampMismatch']==(ac!=0))
                if mode is not None:
                    info=v['attributeWrite'];check(label+' official VOID',info['called'] and info['resultTag']==0x1415C0CC0 and info['status']==info['finishStatus']==0 and info['gui']==v['guiBefore'])
                    check(label+' own key/String cleanup',[info['keysCreated'],info['keysReleased'],info['stringsCreated'],info['stringsReleased']]==([21,21,2,2] if mode=='full' else [0,0,0,0] if mode=='empty-object' else [1,1,0,0]))
                    check(label+' borrowed lifetime',info['inputUnchanged'] and info['inputPoisoned'])
                    check(label+' session completion',info['implicitSessionOwned'] and not info['activeAfter'] and info['commitsAfter']-info['commitsBefore']==2)
                    r['counts']['setter']+=1
                else:r['counts']['history']+=1
                if label=='missing-array-preserves':check('missing array preserves complete history',v['before']['history']==v['after']['history'])
                if label=='clear-nonempty':check('raw physical count2 to0',len(v['before']['noteAttributes']['phonemes'])==2 and v['after']['noteAttributes']['phonemes']==[])
                expected_wires.append(canon(wanted))
        for label,mode,explicit in plan:
            wanted=copy.deepcopy(original);wanted_model=copy.deepcopy(model)
            if mode=='sparse':wanted['overrideBits'][0]=bits(.125)
            elif mode=='full':
                wanted.update(overrideBits=[bits(v) for v in (.125,-.25,.375,-.5,.625,-.75,.875,1.25)],muted=1,evenSyllableDuration=0,
                              languageOverride='mandarin',phonesetOverride='xsampa',phonemes=[[bits(v) for v in row]+[0] for row in ((-.125,.25,.5,-.75),(.375,.625,.875,1.))])
                for tr in wanted_model:
                    for ref in tr['refs']:
                        if ref['uuid']==live['target_uuid']:ref['notes'][0]['language']='mandarin'
            elif mode=='empty-array':wanted['phonemes']=[]
            expected_steps.append(label);q,v=states[label];check(label+' exact action',q['action']=='attribute-write' and q['attributeInput']==mode and q['explicit']==explicit)
            compare(label+' before',v['before'],original,model);compare(label+' after',v['after'],wanted,wanted_model)
            info=v['attributeWrite'];check(label+' VOID/finish',info['called'] and info['resultTag']==0x1415C0CC0 and info['status']==info['finishStatus']==0 and info['gui']==v['guiBefore'])
            check(label+' borrowed input/own references',info['inputUnchanged'] and info['inputPoisoned'] and info['keysCreated']==info['keysReleased'] and info['stringsCreated']==info['stringsReleased'])
            check(label+' session ownership',info['implicitSessionOwned']==(not explicit) and info['activeAfter']==explicit and info['commitsAfter']-info['commitsBefore']==(1 if explicit else 2))
            changed=wanted!=original
            check(label+' history increment',v['after']['history']['cursor']==v['before']['history']['cursor']+int(changed))
            check(label+' dirty stamp',v['after']['history']['stampMismatch'] is changed)
            r['counts']['setter']+=1;expected_wires.append(canon(wanted))
            if not changed:continue
            for action,suffix,expected,expected_model in [('undo','undo',original,model),('redo','redo',wanted,wanted_model),('undo','undo-again',original,model)]:
                name=label+'-'+suffix;expected_steps.append(name);q,v=states[name]
                check(name+' actual C history',q['action']==action);compare(name,v['after'],expected,expected_model)
                check(name+' cursor',v['after']['history']['cursor']==v['before']['history']['cursor']+(-1 if action=='undo' else 1))
                r['counts']['history']+=1;expected_wires.append(canon(expected))
        expected_steps.append('final-restored');check('complete step order',[s['label'] for s in live['steps']]==expected_steps)
        q,final=states['final-restored'];compare('final reopened',final['after'],original,model)
        check('restored clean history',final['after']['history']['count']==final['after']['history']['cursor']==0 and final['after']['history']['stampMismatch'] is False)
        wires=[];opens=0;encoding_errors=0
        for row in live['calls']:
            request=row['request'];frame=json.loads(row['response'])
            expected_error=matrix=='bounds' and request['method']=='bridge.call' and request['params']['method']=='getAttributes' and frame.get('error')=={'code':-32603,'message':'result encoding failed'}
            check('RPC raw envelope',row['http_status']==200 and frame.get('id')==request['id'] and ('error' not in frame or expected_error))
            if request['method']=='bridge.call' and request['params']['method']=='getAttributes':
                wires.append({'error':frame['error']} if expected_error else frame['result']);encoding_errors+=int(expected_error)
            if request['method']=='ui.open_project':opens+=1;check('only exact disposable reopen',Path(request['params']['path']).resolve()==Path(final['after']['path']).resolve())
        check('all official getters in order',wires==expected_wires);r['counts']['official_getters']=len(wires)
        expected_counts={'basic':{'setter':5,'history':9,'official_getters':15},'clear':{'setter':3,'history':4,'official_getters':8},'bounds':{'setter':2,'history':4,'official_getters':7},'reject':{'setter':0,'history':0,'official_getters':1},'coercions':{'setter':5,'history':10,'official_getters':16}}[matrix]
        check('one native project reopen',opens==1);check('counts',r['counts']==expected_counts)
        check('classified wire encoding errors',encoding_errors==(2 if matrix=='bounds' else 0));r['wire_encoding_errors']=encoding_errors
        r['status']={'basic':'passed_raw_fixed_attribute_setter_matrix','clear':'passed_raw_attribute_nonempty_clear_matrix','bounds':'passed_raw_attribute_numeric_matrix','reject':'passed_raw_attribute_rejection_matrix','coercions':'passed_raw_attribute_coercion_matrix'}[matrix]
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']}))


if __name__=='__main__':main()
