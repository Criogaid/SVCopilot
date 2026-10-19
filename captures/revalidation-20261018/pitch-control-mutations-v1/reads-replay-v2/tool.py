"""Independently replay raw factory/collection/native history evidence."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import shutil
import struct
from probe_track_retention import fx_values,resolved_database
from probe_track_removal_native import projection
ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/pitch-control-mutations-v1'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_bytes().rstrip(b'\0'))
def f32(v):return struct.unpack('<f',struct.pack('<f',v))[0]
def controls(g):return [{'type':c['type'],'pos':c['pos'],'pitch':f32(c['pitch'])}|({'points':[[c['points'][i],f32(c['points'][i+1])] for i in range(0,len(c['points']),2)]} if 'points' in c else {}) for c in g['pitchControls']]
def clean(v):
    v=copy.deepcopy(v);v.pop('sessionActive',None)
    for t in v['tracks']:
        for ref in t['refs']:
            for c in ref['pitchControlsRaw']:
                for key in ('object','officialStatus','officialTag','officialReleaseStatus','officialPoints'):c.pop(key,None)
    return v
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'counts':{},'limits':['Valid default Point/Curve only; no field setters, boundary rejects, actual pending or audio/callback proof.','Native release status is not destructor/free tracing.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def retained(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return load(p)
    def scalar(c,type,attached=False):
        check('factory model type/adjustment',c['type']==type and c['model']==c['object']+8 and c['object']!=0)
        check('constructor scalar/defaults',c['position']==c['officialPosition']==0 and c['pitch']==c['officialPitch']==0.0 and c['transient']==c['clone']==0)
        check('provider ownership state',(c['provider']!=0) if attached else c['provider']==0)
        if type=='PitchControlCurve':check('owned empty native curve',c['officialStatus']==c['officialReleaseStatus']==0 and c['officialTag']==0x1415C0E50 and c['officialPoints']==[])
    try:
        live=retained(a.live);reading=live['read_only'];expected_status='passed_pitch_control_factory_reads' if reading else 'passed_pitch_control_collections_and_history'
        check('closed successful run',live['status']==expected_status and live['restored'] and not live['pending_remote_completion'] and all(x['passed'] for x in live['checks']))
        for x in live['inputs']:check('retained controller input '+x['path'],sha(x['path'])==x['sha256'])
        owner=load(live['inputs'][0]['path']);fixture=retained(owner['fixture']['source']);check('source/copy unchanged',sha(owner['fixture']['source'])==sha(owner['fixture']['copy'])==owner['fixture']['sha256'])
        library={g['uuid']:g for g in fixture['library']};steps=[];counts={'factory':0,'add':0,'remove':0,'undo':0,'redo':0}
        for row in live['steps']:
            check('raw request/output hashes',sha(row['request'])==row['request_sha256'] and sha(row['output'])==row['output_sha256'])
            q=retained(row['request']);v=retained(row['output']);steps.append((row['label'],q,v))
            check('native terminal identity/GUI',row['driver_exit']==0 and 'run terminal 0\n' in row['driver_stdout'] and row['driver_stdout'].endswith('unload terminal 1\n') and v['snapshotValid'] and v['pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker'])
            check('native statuses',[v[k] for k in ('setupStatus','status','cleanupStatus')]==[0,0,0])
            check('loaded original ranges',len(q['ranges'])==len(v['loadedByteChecks']) and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(v['loadedByteChecks'],q['ranges'])))
            if q['action']=='read':check('native read preserves',v['before']==v['after'])
        check('exact step sequence',[label for label,_,_ in steps]==(['baseline','factory','final'] if reading else ['baseline']+[k+s for k in ('point','curve') for s in ('-add','-add-undo','-add-redo','-remove','-remove-undo','-remove-redo')]+['final-restored']))
        base=steps[0][2]['before'];actual=copy.deepcopy(base['tracks'])
        for ti,t in enumerate(actual):
            saved=fixture['tracks'][ti];m=t.pop('mixer')
            for k in ('gainDecibel','pan','mute','solo'):check('file mixer '+k,m[k]==saved['mixer'][k])
            check('file FX',m['fxValues']==[f32(v) if type(v) in (int,float) else v for v in fx_values(saved['mixer']['fxParams'])])
            for ri,ref in enumerate(t['refs']):
                g=saved['mainGroup'] if ri==0 else library[saved['groups'][ri-1]['groupID']]
                pcs=ref.pop('pitchControlsRaw');expected=controls(g);check('file control count',len(pcs)==len(expected))
                for x,y in zip(pcs,expected):
                    check('file exact control values',all(x[k]==val for k,val in y.items()))
                    if y['type']=='curve':check('file complete official curve',x['officialPoints']==y['points'] and x['officialStatus']==x['officialReleaseStatus']==0)
                check('file effective database',ref.pop('database')==resolved_database(saved,ri));check('file local database',ref.pop('localDatabase')==([saved['mainRef']]+saved['groups'])[ri]['database']);ref.pop('voiceState')
            t['refs'][0]['uuid']=saved['mainGroup']['uuid']
        check('full basic file projection',actual==projection(fixture))
        check('target identity/empty',live['target']['uuid']==fixture['tracks'][0]['groups'][0]['groupID'] and not library[live['target']['uuid']]['pitchControls'])
        base_model=clean(base);base_model.pop('history');target=[]
        for label,q,v in steps:
            if q['action']=='pitch-write':
                write=v['pitchWrite'];mode=q['pitchWrite']['mode'];check('write GUI/session closes',write['gui']==v['guiBefore'] and write['status']==write['beginStatus']==write['finishStatus']==0 and not write['activeAfter'])
                if mode=='factory':
                    factories=write['factories'];check('two factories',len(factories)==2)
                    for item,type in zip(factories,('PitchControlPoint','PitchControlCurve')):
                        check('owned factory result/cleanup',item['factoryTag']==0x1415C38B0 and item['factoryStatus']==item['releaseStatus']==0);scalar(item['created'],type);counts['factory']+=1
                    check('distinct consecutive new IDs',factories[1]['created']['id']==factories[0]['created']['id']+1)
                    check('factory owner ends',write['endStatus']==0 and write['envAfterEnd']==0)
                    check('factory leaves captured state',clean(v['before'])==clean(v['after']))
                else:
                    check('boundary/results cleanup',write['boundaryStatus']==write['resultReleaseStatus']==write['createdReleaseStatus']==0)
                    check('temporary state closed',write['pendingNotes']==write['pendingControls']==write['childActive']==0)
                    if mode.startswith('add-'):
                        counts['factory']+=1;counts['add']+=1;kind=mode[4:];type='PitchControlPoint' if kind=='point' else 'PitchControlCurve'
                        check('add owned output type/index',write['factoryTag']==0x1415C38B0 and write['resultTag']==0x1415C0F80 and write['returnedIndex']==1)
                        scalar(write['created'],type);scalar(write['attached'],type,True)
                        check('same object transferred to parent',write['created']['object']==write['attached']['object'] and write['created']['id']==write['attached']['id'])
                        target=[{'type':kind,'pos':0,'pitch':0.0}|({'points':[]} if kind=='curve' else {})]
                    else:check('remove VOID',mode=='remove' and write['resultTag']==0x1415C0CC0);counts['remove']+=1;target=[]
            elif q['action'] in ('undo','redo'):
                action=q['action'];counts[action]+=1
                # Undo/redo re-resolves current Group. No deleted child pointer
                # is held or dereferenced by the next native request.
                kind=label.split('-')[0];has_object=('add-redo' in label or 'remove-undo' in label)
                target=[{'type':kind,'pos':0,'pitch':0.0}|({'points':[]} if kind=='curve' else {})] if has_object else []
            if label in ('final','final-restored'):target=[]
            current=clean(v['after']);history=current.pop('history');want=copy.deepcopy(base_model);want['tracks'][0]['refs'][1]['pitchControlsRaw']=copy.deepcopy(target)
            check(label+' exact model delta',current==want)
            before=v['before']['history'];after=v['after']['history']
            if q['action'] in ('undo','redo'):
                delta=-1 if q['action']=='undo' else 1
                check('history cursor only',after['count']==before['count'] and after['cursor']==before['cursor']+delta)
            if q['action']=='pitch-write' and q['pitchWrite']['mode']!='factory':
                check('new real native transaction',after['count']==after['cursor']==before['cursor']+1 and after['stampMismatch'])
        check('coverage counts',counts==({'factory':2,'add':0,'remove':0,'undo':0,'redo':0} if reading else {'factory':2,'add':2,'remove':2,'undo':4,'redo':4}))
        if reading:check('final exact baseline history',clean(steps[-1][2]['after'])==clean(base))
        else:check('final reopened clean history',steps[-1][2]['after']['history']['count']==steps[-1][2]['after']['history']['cursor']==0 and not steps[-1][2]['after']['history']['stampMismatch'])
        for i,row in enumerate(live['calls'],1):
            response=json.loads(row['response']);check('raw RPC terminal',row['http_status']==200 and response.get('id')==row['request']['id']==i and 'error' not in response)
        r.update(status='passed_raw_pitch_control_factory_reads' if reading else 'passed_raw_pitch_control_collections_and_history',counts=counts)
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']}))
if __name__=='__main__':main()
