"""Freeze factory/add/remove/history evidence and unresolved bridge arity gap."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from checkpoint_pitch_control_reads import tokens
ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/pitch-control-mutations-v1'
SOURCES=('adapter/tests/probe_track_removal_native.c','adapter/tests/probe_pitch_control_reads.h','adapter/tests/probe_pitch_control_mutations.h',
         'sdk/backend/live/sv_layout.h','sdk/backend/live/bridge.c','sdk/backend/live/sv_thunk_tables.h',
         'tools/build_pitch_control_probe.py','tools/extract_pitch_control_mutations_ida.py','tools/verify_pitch_control_mutations_static.py',
         'tools/probe_pitch_control_collections.py','tools/verify_pitch_control_collections.py','tools/probe_pitch_factory_arity.py',
         'tools/annotate_pitch_control_mutations_ida.py','tools/checkpoint_pitch_control_collections.py',
         'docs/PITCH_CONTROL_REVALIDATION.md','docs/MILESTONE_COMMITS.md')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'sources':[],'limits':['Point/Curve default factories and collection history only; bridge argc1 refusal and five setter live paths remain unresolved.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(rel):
        path=BATCH/rel;r['inputs'].append({'path':str(path),'sha256':sha(path)});return json.loads(path.read_bytes())
    try:
        for rel,status,count in (('static-replay-v2','passed_pitch_control_factory_and_mutation_static',89),
                                ('reads-replay-v3','passed_raw_pitch_control_factory_reads',266),
                                ('replay-v1','passed_raw_pitch_control_collections_and_history',402)):
            v=load(rel+'/report.json');check(rel+' passed',v['status']==status and len(v['checks'])==count and all(x['passed'] for x in v['checks']))
            for x in v['inputs']:check('retained '+x['path'],sha(x['path'])==x['sha256'])
        for source,rel in (('verify_pitch_control_mutations_static.py','static-replay-v2'),('verify_pitch_control_collections.py','reads-replay-v3'),
                           ('verify_pitch_control_collections.py','replay-v1'),('probe_pitch_control_collections.py','reads-live-v2'),
                           ('probe_pitch_control_collections.py','live-v1'),('build_pitch_control_probe.py','native-build-v1'),
                           ('build_pitch_control_probe.py','native-build-v2'),('probe_pitch_factory_arity.py','arity-gap-v1')):
            check('current exercised '+source+' '+rel,sha(ROOT/'tools'/source)==sha(BATCH/rel/'tool.py'))
        static=load('static-v1/index.json');check('current static extractor',static['tool_sha256']==sha(ROOT/'tools/extract_pitch_control_mutations_ida.py'))
        for rel in ('native-build-v1','native-build-v2'):
            v=load(rel+'/report.json');check(rel+' built',v['status']=='passed' and v['features']==['pitch-controls-read','pitch-controls-write'] and all(x['exit']==0 for x in v['commands']))
            for x in v['sources']:check('retained helper source '+x['path'],sha(x['snapshot'])==x['sha256'])
            for x in v['outputs']:check('retained helper binary '+x['path'],sha(x['path'])==x['sha256'])
            if rel=='native-build-v2':
                for x in v['sources']:check('current compiled tokens '+x['path'],tokens(ROOT/x['path'])==tokens(x['snapshot']))
        for rel,status,steps in (('reads-live-v1','passed_pitch_control_factory_reads',3),('reads-live-v2','passed_pitch_control_factory_reads',3),('live-v1','passed_pitch_control_collections_and_history',14)):
            v=load(rel+'/report.json');check(rel+' closed',v['status']==status and v['restored'] and not v['pending_remote_completion'] and len(v['steps'])==steps)
            check(rel+' GUI terminal requests',all(x['driver_exit']==0 and x['driver_stdout'].endswith('unload terminal 1\n') for x in v['steps']))
        failed=load('static-replay-v1/report.json');check('retained consume-register tool failure',failed['status']=='incomplete' and any(x['label']=='add consumes pointer' and not x['passed'] for x in failed['checks']))
        failed=load('reads-replay-v1/report.json');check('retained FX precision tool failure',failed['status']=='incomplete' and any(x['label']=='file FX' and not x['passed'] for x in failed['checks']))
        failed=load('reads-replay-v2/report.json');check('retained shadowed-type tool failure',failed['status']=='incomplete' and failed['checks'][-1]['passed'])
        first=load('ida-v1/annotations.json');recovery=load('ida-first-attempt-failure-v1/recovery.json')
        check('truncated IDA comment restored',recovery['status']=='old_comments_restored_and_readback' and len(recovery['rows'])==1 and recovery['rows'][0]['new_line_expected_length']==1158 and recovery['rows'][0]['new_line_actual_length']==1024 and recovery['rows'][0]['original']==first['rows'][0]['before'])
        notes=load('ida-v2/annotations.json');ida=load('ida-v2/checkpoint.json')
        check('17 IDA preserved old notes',len(notes['rows'])==17 and all(x['before']==y['before'] and x['after'].startswith(x['before']) for x,y in zip(notes['rows'],first['rows'])))
        check('17 IDA saved/readback',ida['status']=='saved_and_readback_passed' and ida['readback']==17 and sha(ida['idb_path'])==ida['idb_sha256'] and ida['notes_sha256']==sha(BATCH/'ida-v2/annotations.json'))
        check('current annotation tool',notes['tool_sha256']==sha(ROOT/'tools/annotate_pitch_control_mutations_ida.py'))
        gap=load('arity-gap-v1/report.json');check('bridge optional-argument defect retained',gap['status']=='reproduced_bridge_factory_arity_mismatch' and gap['session_before']==gap['session_after']=={'active':False,'commits':14} and json.loads(gap['calls'][1]['response'])['error']['code']==-32002)
        check('catalogue still incorrectly exact2',json.loads((ROOT/'captures/thunk-arities.json').read_bytes())['SV.create']==2)
        tests=load('checks-v1/report.json');check('three complete offline checks',tests['status']=='passed' and len(tests['commands'])==3 and all(x['exit']==0 for x in tests['commands']) and tests['tool_sha256']==sha(BATCH/'checks-v1/run.py'))
        for x in tests['commands']:
            for stream in ('stdout','stderr'):check('retained test '+stream,sha(x[stream]['path'])==x[stream]['sha256'])
        live=load('live-v1/report.json');host=load('host-after-v1.json');check('same exact live owner',host['status']=='read_only_transport_passed' and host['before']==host['after']==live['identity'] and host['creation_filetime']==live['creation_filetime']==134368799652264756)
        check('inactive commits14',json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':14})
        modules=json.loads(host['module_observation']['stdout']);check('no leftover helper',len(modules)==2 and all(x['ModuleName'].lower()=='dwmapi.dll' for x in modules))
        for x in host['fixture_files']+host['disk_files']:check('current fixture/product '+x['path'],sha(x['path'])==x['sha256'])
        previous=json.loads((ROOT/'captures/revalidation-20261018/pitch-controls-v1/build-v1/report.json').read_bytes())
        for x in previous['outputs']:check('prior product output unchanged '+x['path'],sha(ROOT/x['path'])==x['sha256'])
        for relative in SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target)
            r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_pitch_control_collections_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))
if __name__=='__main__':main()
