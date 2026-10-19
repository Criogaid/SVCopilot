"""Independently replay raw pitch-control native and RPC evidence, offline."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/pitch-controls-v1'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_bytes().rstrip(b'\0'))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'counts':{},'limits':['Normal saved sample; no mutation, interpolation, ID or pending-state proof.','Bridge curve overflow is retained, not declared ABI failure.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def retained(p):p=Path(p);r['inputs'].append({'path':str(p.resolve()),'sha256':sha(p)});return load(p)
    def f32(v):return struct.unpack('<f',struct.pack('<f',v))[0]
    def controls(g):return [{'type':x['type'],'pos':x['pos'],'pitch':f32(x['pitch'])}|({'points':[[x['points'][i],f32(x['points'][i+1])] for i in range(0,len(x['points']),2)]} if 'points' in x else {}) for x in g['pitchControls']]
    try:
        live=retained(a.live);check('terminal report',live['status']=='passed_pitch_control_reads_'+live['expect'] and live['restored'] and not live['pending_remote_completion'])
        check('controller checks',all(x['passed'] for x in live['checks']))
        for row in live['inputs']:check('retained input '+row['path'],sha(row['path'])==row['sha256'])
        owner=load(live['inputs'][0]['path']);fixture=retained(owner['fixture']['source']);library={g['uuid']:g for g in fixture['library']}
        check('fixture source/copy',sha(owner['fixture']['source'])==sha(owner['fixture']['copy'])==owner['fixture']['sha256'])
        expected_groups=fixture['library']+[t['mainGroup'] if i==0 else library[ref['groupID']] for t in fixture['tracks'] for i,ref in enumerate([t['mainRef']]+t['groups'])]
        counts={'native_curve_getters':0,'native_point_reads':0,'bridge_controls':0,'bridge_curve_overflows':0,'safe_legacy_lookup_errors':0}
        native=[]
        for step in live['steps']:
            check('request hash',sha(step['request'])==step['request_sha256']);req=retained(step['request'])
            check('read only request',req['action']=='read' and req['pitchControlsRead'] and req['extended'] and req['voiceState'] and req['localDatabase'])
            check('output hash',sha(step['output'])==step['output_sha256']);v=retained(step['output']);native.append(v)
            check('native terminal and GUI',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n') and v['snapshotValid'] and v['pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker'])
            check('native read preserved',v['before']==v['after']);check('native statuses',[v[k] for k in ('setupStatus','status','cleanupStatus')]==[0,0,0])
            check('loaded image ranges',len(req['ranges'])==len(v['loadedByteChecks']) and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(v['loadedByteChecks'],req['ranges'])))
            for phase in ('before','after'):
                for ti,t in enumerate(v[phase]['tracks']):
                    saved=fixture['tracks'][ti]
                    for ri,ref in enumerate(t['refs']):
                        g=saved['mainGroup'] if ri==0 else library[saved['groups'][ri-1]['groupID']]
                        expected=controls(g);actual=ref['pitchControlsRaw'];check('native count file',len(actual)==len(expected))
                        for x,y in zip(actual,expected):
                            check('native fields file',x['object']!=0 and all(x[k]==val for k,val in y.items()))
                            counts['native_point_reads']+=1
                            if y['type']=='curve':
                                check('owned official getter full curve file',x['officialStatus']==x['officialReleaseStatus']==0 and x['officialTag']==0x1415C0E50 and x['officialPoints']==y['points'])
                                counts['native_curve_getters']+=1
        check('two unchanged snapshots',len(native)==2 and native[0]['after']==native[1]['after'])
        handles={};group_order=[];current_controls=[]
        for index,row in enumerate(live['calls'],1):
            req=row['request'];v=json.loads(row['response']);check('raw RPC envelope',row['http_status']==200 and req['id']==v['id']==index)
            if req['method']=='bridge.free':check('free known handle',req['params']['handle'] in handles);del handles[req['params']['handle']];continue
            if req['method']!='bridge.call':continue
            q=req['params'];name=q['method'];h=q.get('handle');args=q['args'];method=name.split('.')[-1]
            target=handles.get(h);result=v.get('result')
            if 'error' in v:
                check('only expected curve errors',target and target[0]=='control' and target[1]['type']=='curve' and method=='getPoints')
                code=v['error']['code']
                if code==-32601:check('legacy lookup only',live['expect']=='legacy' and name=='getPoints');counts['safe_legacy_lookup_errors']+=1
                else:check('bounded curve response',code==-32006);counts['bridge_curve_overflows']+=1
                continue
            if method=='getProject':model=('project',fixture)
            elif method=='getNoteGroup':model=('group',fixture['library'][args[0]-1])
            elif method=='getTrack':model=('track',fixture['tracks'][args[0]-1])
            elif method=='getGroupReference':model=('ref',(target[1],args[0]-1))
            elif method=='getTarget':
                t,ri=target[1];model=('group',t['mainGroup'] if ri==0 else library[t['groups'][ri-1]['groupID']])
            elif method=='getPitchControl':
                pc=controls(target[1])[args[0]-1];model=('control',pc);counts['bridge_controls']+=1
                expected_type='PitchControlCurve' if pc['type']=='curve' and live['expect']=='fixed' else 'PitchControlPoint'
                check('raw returned class',result['__type__']==expected_type)
            else:
                if method=='getNumPitchControls':
                    group_order.append(target[1]);check('official count file',result==len(target[1]['pitchControls']))
                elif method=='getUUID':check('official UUID file',result==target[1]['uuid'])
                elif method in ('getPitch','getPosition'):check('official control field file',result==target[1]['pitch' if method=='getPitch' else 'pos'])
                elif method=='getNumNoteGroupsInLibrary':check('official library count',result==len(fixture['library']))
                else:raise AssertionError('unexpected raw getter '+name)
                continue
            check('new handle record',isinstance(result,dict) and result['__handle__'] not in handles);handles[result['__handle__']]=model
        check('all handles freed',not handles);check('complete library/reference group order',group_order==expected_groups and len(live['groups'])==len(expected_groups))
        expected_controls=sum(len(g['pitchControls']) for g in expected_groups);expected_curves=sum(x['type']=='curve' for g in expected_groups for x in g['pitchControls'])
        check('complete bridge objects',counts['bridge_controls']==expected_controls and counts['bridge_curve_overflows']==expected_curves and counts['safe_legacy_lookup_errors']==(expected_curves if live['expect']=='legacy' else 0))
        r.update(status='passed_raw_pitch_control_reads_'+live['expect'],counts=counts,groups=len(expected_groups),rpc_calls=len(live['calls']))
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']}))
if __name__=='__main__':main()
