"""Independently replay requests, typed getters, full model deltas and history."""
import argparse
import copy
import json
from pathlib import Path
import shutil
import struct
from probe_pitch_control_collections import semantic
from probe_track_retention import equal
from probe_track_removal_native import projection
from revalidate_sample_reads import ROOT,sha
BATCH=ROOT/'captures/revalidation-20261018/pitch-control-setters-v1'
def load(p):return json.loads(Path(p).read_bytes().rstrip(b'\0'))
def f32(v):return struct.unpack('<f',struct.pack('<f',v))[0]
def model(v):v=semantic(v);v.pop('history');return v

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'counts':{},'limits':['Scoped finite sample/native-owner input only; no malformed throwing call, real pending, observer/audio or per-free proof.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def same(s,x,y):
        if not equal(x,y):r['difference']={'label':s,'actual':x,'expected':y}
        check(s,equal(x,y))
    def retained(path):path=Path(path).resolve();r['inputs'].append({'path':str(path),'sha256':sha(path)});return load(path)
    try:
        live=retained(a.live);is_read=live['read_only'];same('closed controller status',live['status'],'passed_pitch_control_setter_reads' if is_read else 'passed_pitch_control_setters_and_history')
        check('restored terminal controller',live['restored'] and not live['pending_remote_completion'] and all(x['passed'] for x in live['checks']))
        for x in live['inputs']:same('retained input '+x['path'],sha(Path(x['path'])),x['sha256'])
        owner=retained(live['inputs'][0]['path']);fixture=retained(owner['fixture']['source']);library={g['uuid']:g for g in fixture['library']}
        same('exact owner',live['identity'],owner['after']);check('exact PID/FILETIME',live['pid']==owner['new_pid'] and live['creation_filetime']>0)
        for path in (owner['fixture']['source'],owner['fixture']['copy']):same('fixture preserved',sha(Path(path)),owner['fixture']['sha256'])
        parsed=[];counts={'setter_reads':0,'array_admissions':0,'setters':0,'undo':0,'redo':0,'full_curve_getters':0}
        for step in live['steps']:
            same('request hash',sha(Path(step['request'])),step['request_sha256']);req=retained(step['request'])
            same('native hash',sha(Path(step['output'])),step['output_sha256']);v=retained(step['output']);parsed.append((req,v))
            check('driver terminal',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check('native GUI',v['snapshotValid'] and v['pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker'])
            same('native statuses',[v[k] for k in ('setupStatus','status','cleanupStatus')],[0,0,0])
            check('loaded original bytes',len(req['ranges'])==len(v['loadedByteChecks']) and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(v['loadedByteChecks'],req['ranges'])))
            same('correct disposable path',req['expectedPath'],owner['fixture']['copy'])
            # Every snapshot decodes the raw tree and independently calls the
            # native owned getter. Keep this equality for modified and undo states.
            for phase in ('before','after'):
                for t in v[phase]['tracks']:
                    for ref in t['refs']:
                        for pc in ref['pitchControlsRaw']:
                            if pc['type']=='curve':
                                counts['full_curve_getters']+=1;same('native raw/official full curve',pc['points'],pc['officialPoints'])
                                same('owned curve status/tag/release',[pc[k] for k in ('officialStatus','officialTag','officialReleaseStatus')],[0,0x1415C0E50,0])
            if req['action'] in ('undo','redo'):counts[req['action']]+=1
            q=req.get('pitchWrite')
            if q:
                pw=v['pitchWrite'];mode=q['mode']
                same('setter callback GUI',pw['gui'],v['guiBefore']);same('callback begin/finish/status',[pw[k] for k in ('beginStatus','finishStatus','status')],[0,0,0]);same('inactive return',pw['activeAfter'],False)
                for key in ('selfReleaseStatus','afterReleaseStatus','sourceReleaseStatus','resultReleaseStatus'):same('owned cleanup '+key,pw[key],0)
                for key in ('pendingBefore','pendingAfter'):same('completed transaction counters '+key,pw[key],[0,0,0])
                before=pw['beforeControl'];after=pw['afterControl'];same('native model id preserved',before['id'],after['id'])
                for key in ('model','object','type','provider','transient'):same('preserved target identity '+key,before[key],after[key])
                for item in (before,after):
                    check('attached target and completed clone',item['provider']!=0 and item['clone']==0)
                    same('official position agrees',item['position'],item['officialPosition']);same('official pitch agrees',item['pitch'],item['officialPitch'])
                saved=library[fixture['tracks'][q['track']]['groups'][q['ref']-1]['groupID']]['pitchControls'][q['controlIndex']]
                same('before position file',before['position'],saved['pos']);same('before pitch file',before['pitch'],f32(saved['pitch']))
                if mode in ('setter-points','setter-admit'):
                    points=saved['points'];expected=[[points[2*i],f32(points[2*i+1])] for i in q['selection']]
                    same('selected native pairs vs independent file',pw['inputPairs'],expected)
                    same('source native count',pw['sourceCount'],len(points)//2);same('source native array tag',pw['sourceTag'],0x1415C0E50)
                    check('outer RTTI/storage intact',pw['outerAdmission'] and pw['borrowedUnchanged'])
                    if mode=='setter-admit':counts['array_admissions']+=1
                if mode in ('setter-read','setter-admit'):
                    counts['setter_reads']+=1;same('inspection keeps model/history',semantic(v['before']),semantic(v['after']));same('inspection keeps target',before,after)
                else:
                    counts['setters']+=1;same('actual setter VOID',pw['resultTag'],0x1415C0CC0);same('new transaction boundary',pw['boundaryStatus'],0)
                    if mode=='setter-position':same('position result',after['position'],q['value'])
                    elif mode=='setter-pitch':same('float32 pitch result',after['pitch'],f32(q['value']))
                    else:same('sorted/deduplicated curve result',after['officialPoints'],[list(x) for x in sorted(dict(expected).items())])
            elif req['action']=='read':same('plain read preserves model/history',semantic(v['before']),semantic(v['after']))
        baseline=parsed[0][1]['after'];original=model(baseline)
        # File expectation for every baseline reference/Note and every control.
        basic=copy.deepcopy(baseline['tracks'])
        for ti,t in enumerate(basic):
            t.pop('mixer')
            for ri,ref in enumerate(t['refs']):
                saved=fixture['tracks'][ti]['mainGroup'] if ri==0 else library[fixture['tracks'][ti]['groups'][ri-1]['groupID']]
                controls=ref.pop('pitchControlsRaw');same('baseline file controls count',len(controls),len(saved['pitchControls']))
                for got,want in zip(controls,saved['pitchControls']):
                    same('baseline control file type/position/pitch',[got['type'],got['pos'],got['pitch']],[want['type'],want['pos'],f32(want['pitch'])])
                    if want['type']=='curve':same('baseline full curve file',got['points'],[[want['points'][i],f32(want['points'][i+1])] for i in range(0,len(want['points']),2)])
                for key in ('database','localDatabase','voiceState'):ref.pop(key)
            t['refs'][0]['uuid']=fixture['tracks'][ti]['mainGroup']['uuid']
        same('independent complete file basic projection',basic,projection(fixture))
        if is_read:
            same('read counts',[len(parsed),counts['setter_reads'],counts['array_admissions'],counts['setters']],[6,4,2,0])
            for _,v in parsed:same('all read captures unchanged',semantic(v['after']),semantic(baseline))
            r['status']='passed_raw_pitch_control_setter_reads'
        else:
            same('write/history counts',[len(parsed),counts['setters'],counts['undo'],counts['redo']],[26,6,12,6])
            # Six independent cycles. Each new write at history cursor0 replaces
            # the previous redo branch; its own undo/redo/undo remains observable.
            for i in range(6):
                cycle=parsed[1+4*i:5+4*i];q=cycle[0][0]['pitchWrite'];want=copy.deepcopy(original)
                uuid=fixture['tracks'][q['track']]['groups'][q['ref']-1]['groupID'];index=q['controlIndex'];mode=q['mode']
                for t in want['tracks']:
                    for ref in t['refs']:
                        if ref['uuid']!=uuid:continue
                        item=ref['pitchControlsRaw'][index]
                        if mode=='setter-position':item['pos']=q['value']
                        elif mode=='setter-pitch':item['pitch']=f32(q['value'])
                        else:
                            p=library[uuid]['pitchControls'][index]['points'];item['points']=[list(x) for x in sorted({p[2*j]:f32(p[2*j+1]) for j in q['selection']}.items())]
                        ref['pitchControlsRaw'].sort(key=lambda x:x['pos'])
                same('write begins at baseline model',model(cycle[0][1]['before']),original)
                for j,(req,v) in enumerate(cycle):
                    same('exact full model delta/history replay',model(v['after']),want if j%2==0 else original)
                    h=v['after']['history'];same('one transaction/cursor/dirty',[h['count'],h['cursor'],h['stampMismatch']],[1,1 if j%2==0 else 0,j%2==0])
                    same('native saved stamp unchanged',h['savedStamp'],baseline['history']['savedStamp'])
                newindex=cycle[0][1]['pitchWrite']['newIndex']
                if mode=='setter-position':same('position causes native reorder',newindex,4 if q['track']==6 else 0)
            same('restored complete model',model(parsed[-1][1]['after']),original)
            h=parsed[-1][1]['after']['history'];same('restored clean history',[h[k] for k in ('count','cursor','stampMismatch')],[0,0,False])
            r['status']='passed_raw_pitch_control_setters_and_history'
        for row in live['calls']:
            v=json.loads(row['response']);check('RPC envelope',row['http_status']==200 and v.get('id')==row['request']['id'] and 'error' not in v)
        r['counts']=counts
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']}))
if __name__=='__main__':main()
