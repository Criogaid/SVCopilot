"""Independently replay file-backed reads inside a real host pending bracket."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct
from verify_detached_attributes_live import attrs,canon,model,bits

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'counts':{'prepare':0,'commit':0,'native_getter':0,'lua_rejection':0,'C_rejection':0},
       'limits':['Canonical attributes equal saved clone throughout; no proof of differing canonical-versus-snapshot attributes, arbitrary nested/GUI edit, allocation failure, exception unwind or observer/audio completion.',
                 'Historical case label empty-object is a Lua empty table, not a proven native DynamicObject; it is refused as invalid input before pending.']}
    def check(label,ok):r['checks'].append({'label':label,'passed':bool(ok)});assert ok,label
    def read(path,digest=None):
        path=Path(path).resolve()
        if digest:check('retained '+str(path),sha(path)==digest)
        r['inputs'].append({'path':str(path),'sha256':sha(path)});return json.loads(path.read_bytes().rstrip(b'\0'))
    def decode(node):
        tag=node['tag']
        if tag==0x1415C1000:
            value=struct.unpack('<d',struct.pack('<Q',node['bits']))[0];check('finite getter',math.isfinite(value));return value
        if tag==0x1415C3930:check('bool byte',node['boolean'] in (0,1));return bool(node['boolean'])
        if tag==0x1415C3A50:return node['text']
        if tag==0x1415C0E50:return [decode(v) for v in node['elements']]
        check('object tag',tag==0x1415C38B0);entries=node['entries'];check('unique keys',len({e['key'] for e in entries})==len(entries));return {e['key']:decode(e['value']) for e in entries}
    try:
        live=read(a.live);readonly=live['mode']=='read-only'
        check('closed pending matrix',live['matrix']=='pending' and live['status']==('passed_attribute_read_baseline' if readonly else 'passed_attribute_pending_rejection_matrix') and live['restored'] and not live['pending_remote_completion'] and all(v['passed'] for v in live['checks']))
        sources=[read(v['path'],v['sha256']) for v in live['inputs']]
        static=next(v for v in sources if v.get('status')=='passed_attribute_pending_static');check('static gate',len(static['checks'])==50 and all(v['passed'] for v in static['checks']))
        for row in static['inputs']:check('retained static '+row['path'],sha(row['path'])==row['sha256'])
        fixture=next(v for v in sources if 'library' in v and 'tracks' in v);library={g['uuid']:g for g in fixture['library']};base=live['baseline']
        check('file track count',len(base)==len(fixture['tracks']))
        selected=None
        for ti,(actual,tr) in enumerate(zip(base,fixture['tracks'])):
            check('file track '+str(ti),actual['name']==tr.get('name','') and actual['index']==ti and len(actual['refs'])==1+len(tr['groups']))
            for ri,(ref,source) in enumerate(zip(actual['refs'],[tr['mainRef']]+tr['groups'])):
                group=tr['mainGroup'] if ri==0 else library[source['groupID']]
                wanted=[{'pitch':n['pitch'],'onset':n['onset'],'duration':n['duration'],'lyrics':n.get('lyrics',''),'phonemes':n.get('phonemes',''),'detune':n.get('detune',0),'language':n.get('attributes',{}).get('languageOverride','')} for n in group['notes']]
                check(f'file ref/notes {ti}/{ri}',ref['uuid']==group['uuid'] and ref['name']==group.get('name','') and ref['offset']==source.get('blickOffset',0) and ref['pitchOffset']==source.get('pitchOffset',0) and ref['notes']==wanted)
                if group['notes'] and selected is None:selected=(ti,ri,group)
        ti,ri,group=selected;check('fixed Lua target independently matches fixture',ti==0 and ri==1 and group['uuid']=='56a3c470-ed6b-4797-aa5c-ae21aa352877' and live['target']=={'track':ti,'ref':ri})
        note=group['notes'][0];file_attrs=note.get('attributes',{});numeric=('rTone','rIntonation','dF0VbrMod','expValueX','expValueY','cTimeDispersion','cPhraseTailDispersion','cPitchDispersion')
        expected={'overrideBits':[bits(file_attrs[k]) if k in file_attrs else 0x7fc00000 for k in numeric],
                  'evenSyllableDuration':int(file_attrs.get('evenSyllableDuration',False)),'muted':int(file_attrs.get('muted',False)),
                  'languageOverride':file_attrs.get('languageOverride',''),'phonesetOverride':file_attrs.get('phonesetOverride',''),
                  'phonemes':[[bits(v[k]) if k in v else 0 if k=='strength' else 0x7fc00000 for k in ('leftOffset','position','activity','strength')]+[v.get('alt',0)] for v in file_attrs.get('phonemes',[])]}
        check('file attributes independent',live['original']==expected)
        labels=['baseline','pending-read','final'] if readonly else ['baseline','pending-reject','final-restored'];check('terminal step order',[s['label'] for s in live['steps']]==labels)
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();check('original image identity',hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        for step in live['steps']:
            label=step['label'];q=read(step['request'],step['request_sha256']);v=read(step['output'],step['output_sha256'])
            check(label+' terminal/unload',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check(label+' GUI/status',v['snapshotValid'] and v['pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker'] and all(v[k]==0 for k in ('setupStatus','status','cleanupStatus')))
            check(label+' target',q['attributeTarget']=={'track':0,'ref':1});check(label+' range count',len(q['ranges'])==len(v['loadedByteChecks']))
            for e,actual in zip(q['ranges'],v['loadedByteChecks']):
                code=bytes.fromhex(e['hex']);off=e['address']-0x140000000;check(label+' original loaded '+e['label'],image[off:off+len(code)]==code and actual['match'] and actual['actualHex']==e['hex'])
            for side in ('before','after'):
                s=v[side];check(label+side+' all model',model(s['tracks'])==model(base));check(label+side+' raw attrs',attrs(s['noteAttributes'])==expected)
                check(label+side+' no real undo/dirty',s['history']['count']==s['history']['cursor']==0 and s['history']['currentStamp']==s['history']['savedStamp']==0 and not s['history']['stampMismatch'])
            check(label+' whole before/after preserved',v['before']==v['after'])
            if 'attributePending' not in v:continue
            info=v['attributePending'];phases=['beforePrepare','prepared']+([] if readonly else ['afterRejection'])+['committed']
            check('bracket closes once',info['prepareCalled'] and info['commitCalled'] and info['status']==info['finishStatus']==0 and info['gui']==v['guiBefore']);r['counts']['prepare']+=1;r['counts']['commit']+=1
            check('owned session finish',info['implicitSessionOwned'] and not info['activeAfter'] and info['commitsAfter']-info['commitsBefore']==1)
            for key in phases:
                s=info[key];pending=key in ('prepared','afterRejection')
                check(key+' actual pending/time flag',s['pending']==s['timeActive']==int(pending) and (s['clone']!=0)==pending and s['children']==0)
                check(key+' target identity',s['note']==s['raw']['note']==s['raw']['typed']==info['beforePrepare']['note'] and s['group']==info['beforePrepare']['group'])
                check(key+' canonical attrs',attrs(s['raw'])==expected)
                check(key+' official owned getter',s['getterStatus']==s['getterCleanupStatus']==0 and decode(s['officialNativeResult'])==canon(expected));r['counts']['native_getter']+=1
                check(key+' public scalars',all(s[k]==value for k,value in {**base[0]['refs'][1]['notes'][0],'detached':False}.items()))
                check(key+' history boundary session',s['history']==v['before']['history'] and s['nextTransaction']==info['beforePrepare']['nextTransaction']==1 and s['sessionActive'] and s['commits']==info['commitsBefore'])
                if pending:
                    check(key+' real clone attrs',s['cloneRaw']['note']==s['cloneRaw']['typed']==s['clone']!=s['note'] and attrs(s['cloneRaw'])==expected)
                    check(key+' saved time',s['savedOnset']==note['onset'] and s['savedDuration']==note['duration'])
                else:check(key+' no stale clone read','cloneRaw' not in s)
            if readonly:continue
            check('C valid scalar refused before boundary',info['guardStatus']==-5 and info['guardCommitsBefore']==info['guardCommitsAfter']==info['commitsBefore']);r['counts']['C_rejection']+=1
            check('successful protected eval',info['evalStatus']==0)
            path=Path(step['lua_output']);check('retained Lua raw output',sha(path)==step['lua_sha256']);r['inputs'].append({'path':str(path),'sha256':sha(path)})
            decoded=[]
            for line in path.read_text(encoding='utf-8').splitlines():
                fields=line.split('\t');check('raw Lua columns',len(fields)==7);decoded.append([*fields[:2],*[bytes.fromhex(s).decode('utf-8') for s in fields[2:]]])
            check('protected Lua order',[row[0] for row in decoded]==['sparse','empty-object','phonemes-array','continued'])
            for row in decoded[:3]:
                check(row[0]+' InvocationError',row[1:5]==['false','table','InvocationError','setAttributes'])
                message='无效的输入类型。' if row[0]=='empty-object' else '目标音符组有未完成的编辑操作。'
                check(row[0]+' exact localized cause',row[5]==message);r['counts']['lua_rejection']+=1
            check('script continued after all refusals',decoded[-1][1:3]==['true','string']);r['pending_message']=decoded[0][5]
        check('actual operation counts',r['counts']=={'prepare':1,'commit':1,'native_getter':3 if readonly else 4,'lua_rejection':0 if readonly else 3,'C_rejection':0 if readonly else 1})
        r['status']='passed_raw_attribute_pending_reads' if readonly else 'passed_raw_attribute_pending_rejections'
    finally:(out/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']},ensure_ascii=False))


if __name__=='__main__':main()
