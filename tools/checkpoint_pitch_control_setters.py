"""Freeze scoped native setter/ownership/history evidence and current source."""
import argparse
import json
from pathlib import Path
import shutil
from checkpoint_pitch_control_reads import tokens
from revalidate_sample_reads import ROOT,sha
BATCH=ROOT/'captures/revalidation-20261018/pitch-control-setters-v1'
SOURCES=('adapter/tests/probe_pitch_control_mutations.h','adapter/tests/probe_pitch_control_setters.h',
         'sdk/backend/live/sv_layout.h','tools/build_pitch_control_probe.py',
         'tools/extract_pitch_control_setters_ida.py','tools/verify_pitch_control_setters_static.py',
         'tools/probe_pitch_control_setters.py','tools/verify_pitch_control_setters_live.py',
         'tools/annotate_pitch_control_setters_ida.py','tools/checkpoint_pitch_control_setters.py',
         'docs/PITCH_CONTROL_REVALIDATION.md','docs/MILESTONE_COMMITS.md')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'sources':[],'limits':['Scoped native setter scenarios only; real pending/rejection/observer/audio and full ABI goal remain open.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(rel):path=BATCH/rel;r['inputs'].append({'path':str(path),'sha256':sha(path)});return json.loads(path.read_bytes())
    try:
        for rel,status,count in (('static-replay-v1/report.json','passed_pitch_control_setters_static',59),('reads-replay-v1/report.json','passed_raw_pitch_control_setter_reads',271),('replay-v1/report.json','passed_raw_pitch_control_setters_and_history',731)):
            proof=load(rel);check('independent proof '+rel,proof['status']==status and len(proof['checks'])==count and all(x['passed'] for x in proof['checks']))
            for row in proof['inputs']:check('retained '+row['path'],sha(Path(row['path']))==row['sha256'])
        for rel,features in (('native-build-v1/report.json',['pitch-controls-read','pitch-controls-write','pitch-controls-setters']),('legacy-helper-build-v1/report.json',['pitch-controls-read','pitch-controls-write'])):
            helper=load(rel);check('helper compiled '+rel,helper['status']=='passed' and helper['features']==features and all(x['exit']==0 for x in helper['commands']))
            for row in helper['sources']:
                frozen=Path(row['snapshot']);check('frozen source hash',sha(frozen)==row['sha256']);check('current helper code matches build '+row['path'],tokens(ROOT/row['path'])==tokens(frozen))
            for row in helper['outputs']:check('helper binary hash',sha(Path(row['path']))==row['sha256'])
        live=load('live-v1/report.json');check('terminal restored setters',live['status']=='passed_pitch_control_setters_and_history' and live['restored'] and not live['pending_remote_completion'] and len(live['steps'])==26 and len(live['calls'])==117)
        check('current controller source',sha(BATCH/'live-v1/tool.py')==sha(ROOT/'tools/probe_pitch_control_setters.py'))
        check('current raw write verifier source',sha(BATCH/'replay-v1/tool.py')==sha(ROOT/'tools/verify_pitch_control_setters_live.py'))
        notes=load('ida-v1/annotations.json');ida=load('ida-v1/checkpoint.json')
        check('11 saved preserved IDA notes',ida['status']=='saved_and_readback_passed' and ida['readback']==len(notes['rows'])==11 and all(x['after'].startswith(x['before']) for x in notes['rows']) and ida['notes_sha256']==sha(BATCH/'ida-v1/annotations.json') and ida['idb_sha256']==sha(Path(ida['idb_path'])))
        check('current IDA tool',notes['tool_sha256']==sha(ROOT/'tools/annotate_pitch_control_setters_ida.py'))
        tests=load('checks-v1/report.json');check('three complete offline gates',tests['status']=='passed' and len(tests['commands'])==3 and all(x['exit']==0 for x in tests['commands']) and tests['tool_sha256']==sha(BATCH/'checks-v1/run.py'))
        for row in tests['commands']:
            for stream in ('stdout','stderr'):check('retained test output',sha(Path(row[stream]['path']))==row[stream]['sha256'])
        host=load('host-after-v1.json');check('closed exact host audit',host['status']=='read_only_transport_passed' and host['before']==host['after']==live['identity'] and host['creation_filetime']==live['creation_filetime'])
        check('inactive commits20',json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':20})
        modules=json.loads(host['module_observation']['stdout']);check('no leftover helper',len(modules)==2 and all(x['ModuleName'].lower()=='dwmapi.dll' for x in modules))
        for row in host['fixture_files']+host['disk_files']:check('final unchanged hash '+row['path'],sha(Path(row['path']))==row['sha256'])
        prior=json.loads((ROOT/'captures/revalidation-20261018/factory-arity-v1/build-v2/report.json').read_bytes())
        for row in prior['outputs']:check('prior product unchanged '+row['path'],sha(ROOT/row['path'])==row['sha256'])
        check('product layout code unchanged since build',tokens(ROOT/'sdk/backend/live/sv_layout.h')==tokens(ROOT/'captures/revalidation-20261018/factory-arity-v1/build-v2/sources/sdk/backend/live/sv_layout.h'))
        for relative in SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target);r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_pitch_control_setters_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))
if __name__=='__main__':main()
