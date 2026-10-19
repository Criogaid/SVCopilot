"""Replay real pending ownership, file getters, clean brackets and Lua errors."""
import argparse,copy,json,shutil,struct
from pathlib import Path
from revalidate_sample_reads import ROOT,sha
from probe_control_pending import BATCH,model
from probe_pitch_control_collections import semantic
from probe_track_retention import equal
from probe_track_removal_native import projection
def load(p):return json.loads(Path(p).read_bytes().rstrip(b'\0'))
def f32(v):return struct.unpack('<f',struct.pack('<f',v))[0]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'counts':{'prepare':0,'commit':0,'controlClones':0,'controlGetterRecords':0,'luaRefusals':0},'limits':['No divergent canonical/clone values, nesting, failed allocation, observer/audio or individual-free tracing.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def same(s,x,y):
        if not equal(x,y):r['difference']={'label':s,'actual':x,'expected':y}
        check(s,equal(x,y))
    def retained(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return load(p)
    try:
        live=retained(a.live);reject=live['rejections'];same('controller terminal status',live['status'],'passed_control_pending_rejections' if reject else 'passed_control_pending_reads')
        check('restored terminal checks',live['restored'] and not live['pending_remote_completion'] and all(x['passed'] for x in live['checks']))
        for x in live['inputs']:same('retained input',sha(Path(x['path'])),x['sha256'])
        owner=retained(live['inputs'][0]['path']);fixture=retained(owner['fixture']['source']);library={g['uuid']:g for g in fixture['library']}
        same('exact host',live['identity'],owner['after']);check('process identity',live['pid']==owner['new_pid'] and live['creation_filetime']>0)
        for path in (owner['fixture']['source'],owner['fixture']['copy']):same('fixture hash',sha(Path(path)),owner['fixture']['sha256'])
        snapshots=[];brackets=[]
        for step in live['steps']:
            same('request hash',sha(Path(step['request'])),step['request_sha256']);req=retained(step['request']);same('output hash',sha(Path(step['output'])),step['output_sha256']);v=retained(step['output']);snapshots.append(v)
            check('native terminal',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check('native GUI',v['snapshotValid'] and v['pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker']);same('native statuses',[v[k] for k in ('setupStatus','status','cleanupStatus')],[0,0,0])
            check('loaded original image',len(req['ranges'])==len(v['loadedByteChecks']) and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(v['loadedByteChecks'],req['ranges'])))
            same('no captured field mutation',model(v['before']),model(v['after']));same('history also unchanged in this no-change bracket',v['before']['history'],v['after']['history'])
            q=req.get('pitchWrite')
            if not q:continue
            pw=v['pitchWrite'];brackets.append(q['mode']);child=q['mode']=='pending-child';uuid=fixture['tracks'][q['track']]['groups'][q['ref']-1]['groupID'];same('asserted source group',q['uuid'],uuid)
            saved=library[uuid];control=saved['pitchControls'][q['controlIndex']];note=saved['notes'][0]
            check('one acquired/closed bracket',pw['prepareCalled'] and pw['commitCalled']);r['counts']['prepare']+=1;r['counts']['commit']+=1
            same('committed index',pw['committedIndex'],q['controlIndex']);same('callback statuses',[pw[k] for k in ('beginStatus','finishStatus','status')],[0,0,0]);same('callback GUI',pw['gui'],v['guiBefore']);same('inactive callback return',pw['activeAfter'],False)
            keys=['beforePrepare','prepared']+(['afterRejection'] if reject else [])+['committed'];first=pw['beforePrepare']
            for key in keys:
                phase=pw[key];pending=key in ('prepared','afterRejection')
                same('distinct real counters',[phase['notesPending'],phase['controlsPending'],phase['deferred']],[int(pending and not child),int(pending and child),0])
                # 2C9 is set inside commit; it is not a has-pending boolean.
                same('commit interval flag at sampled boundaries',phase['childActive'],0)
                same('held session throughout bracket',phase['sessionActive'],True);same('getter owner cleanup',phase['ownerReleaseStatus'],0)
                same('history unchanged within bracket',phase['history'],first['history']);same('SDK bookkeeping unchanged within bracket',phase['commits'],first['commits'])
                n=phase['note'];same('Note pending ownership',[bool(n['clone']),n['timeActive']],[pending and not child,int(pending and not child)])
                for field in ('pitch','onset','duration','lyrics','phonemes','detune'):same('pending Note file '+field,n[field],note.get(field,'' if field in ('lyrics','phonemes') else 0))
                records=[phase['control']]
                same('Control clone presence',bool(records[0]['clone']),pending and child)
                if child and pending:
                    clone=phase['controlClone'];records.append(clone);r['counts']['controlClones']+=1
                    check('real independent typed clone',clone['object']!=records[0]['object'] and clone['id']!=records[0]['id'] and clone['provider']==0 and clone['clone']==0)
                for item in records:
                    r['counts']['controlGetterRecords']+=1
                    same('native kind vs file',item['type'],'PitchControlCurve' if control['type']=='curve' else 'PitchControlPoint')
                    check('exact raw/official/file position',item['position']==item['officialPosition']==control['pos'])
                    check('exact raw/official/file float32',item['pitch']==item['officialPitch']==f32(control['pitch']))
                    if control['type']=='curve':
                        points=control['points'];expected=[[points[i],f32(points[i+1])] for i in range(0,len(points),2)]
                        check('complete owned getter vs file208',item['officialPoints']==expected and len(expected)==208);same('curve result cleanup',[item[k] for k in ('officialStatus','officialTag','officialReleaseStatus')],[0,0x1415C0E50,0])
            if reject:
                same('protected eval success',pw['evalStatus'],0);same('Lua path request/actual',pw['luaOutput'],q['luaOutput']);path=Path(step['lua_output']);same('Lua raw hash',sha(path),step['lua_sha256']);r['inputs'].append({'path':str(path),'sha256':sha(path)})
                decoded=[]
                for line in path.read_text(encoding='utf-8').splitlines():
                    cells=line.split('\t');same('TSV width',len(cells),7);decoded.append([*cells[:2],*[bytes.fromhex(s).decode('utf-8') for s in cells[2:]]])
                same('Lua rows match retained bytes',decoded,step['decoded_lua']);methods=['setPosition','setPitch']+(['setPoints'] if q['curve'] else [])
                same('Lua case count',len(decoded),len(methods)+1)
                for row,method in zip(decoded,methods):
                    same('protected official InvocationError',row[1:5],['false','table','InvocationError',method]);same('localized pending cause',row[5],'目标音符组有未完成的编辑操作。');r['counts']['luaRefusals']+=1
                same('Lua continues after every error',decoded[-1][0:3],['continued','true','string'])
        same('expected brackets',brackets,['pending-reject']*2 if reject else ['pending-child']*2+['pending-note']*2)
        same('native step count',len(snapshots),4 if reject else 6)
        for v in snapshots:same('baseline capture preserved',model(v['after']),model(snapshots[0]['after']))
        # Independent complete file Note/reference projection on both endpoint
        # captures; IDs and native addresses are never used as file expectations.
        for endpoint in (snapshots[0],snapshots[-1]):
            basic=copy.deepcopy(endpoint['after']['tracks'])
            for ti,t in enumerate(basic):
                t.pop('mixer')
                for ref in t['refs']:
                    for key in ('database','localDatabase','voiceState','pitchControlsRaw'):ref.pop(key)
                t['refs'][0]['uuid']=fixture['tracks'][ti]['mainGroup']['uuid']
            same('complete file Note/reference projection',basic,projection(fixture))
            same('clean endpoint history',[endpoint['after']['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
        same('counts',r['counts'],{'prepare':2,'commit':2,'controlClones':0,'controlGetterRecords':8,'luaRefusals':5} if reject else {'prepare':4,'commit':4,'controlClones':2,'controlGetterRecords':14,'luaRefusals':0})
        for row in live['calls']:
            v=json.loads(row['response']);check('raw RPC envelope',row['http_status']==200 and v.get('id')==row['request']['id'] and 'error' not in v)
        r['status']='passed_raw_control_pending_rejections' if reject else 'passed_raw_control_pending_reads'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']}))
if __name__=='__main__':main()
