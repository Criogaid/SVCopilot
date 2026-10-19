"""Freeze pending reader/refusal evidence, signatures and exact-owned cleanup."""
import argparse,json,shutil
from pathlib import Path
from revalidate_sample_reads import ROOT,sha
from checkpoint_pitch_control_reads import tokens
from extract_control_pending_ida import BATCH
SOURCES=('adapter/tests/probe_track_removal_native.c','adapter/tests/probe_pitch_control_mutations.h','adapter/tests/probe_pitch_control_pending.h',
         'sdk/backend/live/sv_layout.h','tools/build_pitch_control_probe.py','tools/extract_control_pending_ida.py',
         'tools/verify_control_pending_static.py','tools/probe_control_pending.py','tools/verify_control_pending_live.py',
         'tools/verify_pending_product_assembly.py','tools/annotate_control_pending_ida.py','tools/checkpoint_control_pending.py',
         'docs/PITCH_CONTROL_REVALIDATION.md','docs/MILESTONE_COMMITS.md')
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'sources':[],'limits':['Equal-valued real clones only; divergent values/deferred nonempty/nested/observer/audio and full ABI goal remain unverified.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(rel):path=BATCH/rel;r['inputs'].append({'path':str(path),'sha256':sha(path)});return json.loads(path.read_bytes())
    try:
        for rel,status,count in (('static-replay-v3/report.json','passed_control_pending_static',73),('reads-replay-v1/report.json','passed_raw_control_pending_reads',359),('replay-v1/report.json','passed_raw_control_pending_rejections',270)):
            proof=load(rel);check('independent proof '+rel,proof['status']==status and len(proof['checks'])==count and all(x['passed'] for x in proof['checks']))
            for x in proof['inputs']:check('retained evidence '+x['path'],sha(Path(x['path']))==x['sha256'])
        disproved=load('static-v1/disproved-candidate.json');check('wrong complete table candidate excluded',disproved['status']=='disproved_static_candidate_no_host_call')
        for rel in ('static-replay-v1/report.json','static-replay-v2/report.json'):
            failed=load(rel);check('preserved static replay failure',failed['status']=='incomplete' and not failed['checks'][-1]['passed'])
        for rel,features in (('native-build-v1/report.json',['pitch-controls-read','pitch-controls-write','notes','pitch-controls-setters','pitch-controls-pending']),('legacy-helper-build-v1/report.json',['pitch-controls-read','pitch-controls-write','pitch-controls-setters'])):
            build=load(rel);check('helper compilation '+rel,build['status']=='passed' and build['features']==features and all(x['exit']==0 for x in build['commands']))
            for row in build['sources']:
                frozen=Path(row['snapshot']);check('frozen source',sha(frozen)==row['sha256']);check('current helper code matches '+row['path'],tokens(ROOT/row['path'])==tokens(frozen))
            for row in build['outputs']:check('helper binary unchanged',sha(Path(row['path']))==row['sha256'])
        for rel,status,steps,calls in (('reads-live-v1/report.json','passed_control_pending_reads',6,37),('live-v1/report.json','passed_control_pending_rejections',4,29)):
            live=load(rel);check('closed restored live '+rel,live['status']==status and live['restored'] and not live['pending_remote_completion'] and len(live['steps'])==steps and len(live['calls'])==calls)
        check('current controller source',sha(ROOT/'tools/probe_control_pending.py')==sha(BATCH/'live-v1/tool.py'))
        check('current raw verifier',sha(ROOT/'tools/verify_control_pending_live.py')==sha(BATCH/'replay-v1/tool.py'))
        notes=load('ida-v1/annotations.json');ida=load('ida-v1/checkpoint.json')
        check('20 durable preserved notes',ida['status']=='saved_and_readback_passed' and ida['readback']==len(notes['rows'])==20 and all(x['after'].startswith(x['before']) for x in notes['rows']) and ida['notes_sha256']==sha(BATCH/'ida-v1/annotations.json') and ida['idb_sha256']==sha(Path(ida['idb_path'])))
        check('annotation source unchanged',notes['tool_sha256']==sha(ROOT/'tools/annotate_control_pending_ida.py'))
        tests=load('checks-v1/report.json');check('all three offline checks',tests['status']=='passed' and len(tests['commands'])==3 and all(x['exit']==0 for x in tests['commands']) and tests['tool_sha256']==sha(BATCH/'checks-v1/run.py'))
        for row in tests['commands']:
            for stream in ('stdout','stderr'):check('retained test log',sha(Path(row[stream]['path']))==row[stream]['sha256'])
        asm=load('product-assembly-v1/report.json');check('13 product consumers assembly equal',asm['status']=='passed_existing_product_assembly_equal' and len(asm['consumers'])==13 and all(x['assembly_equal'] for x in asm['consumers']) and all(x['exit']==0 for x in asm['commands']))
        for row in asm['headers']:check('frozen header assembly input',sha(Path(row['path']))==row['sha256'])
        check('current layout differs only in comments since assembly',tokens(ROOT/'sdk/backend/live/sv_layout.h')==tokens(BATCH/'product-assembly-v1/current-layout.h'))
        for row in asm['consumers']:
            check('product source still identical',sha(ROOT/row['path'])==row['source_sha256'])
            for x in row['outputs']:check('retained assembly hash',sha(Path(x['path']))==x['sha256'])
        host=load('host-after-v1.json');live=load('live-v1/report.json');check('same exact owned host',host['status']=='read_only_transport_passed' and host['before']==host['after']==live['identity'] and host['creation_filetime']==live['creation_filetime'])
        check('inactive commits28',json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':28})
        modules=json.loads(host['module_observation']['stdout']);check('no probe remains',len(modules)==2 and all(x['ModuleName'].lower()=='dwmapi.dll' for x in modules))
        for row in host['fixture_files']+host['disk_files']:check('unchanged fixture/product hash',sha(Path(row['path']))==row['sha256'])
        prior=json.loads((ROOT/'captures/revalidation-20261018/factory-arity-v1/build-v2/report.json').read_bytes())
        for row in prior['outputs']:check('all existing build products unchanged',sha(ROOT/row['path'])==row['sha256'])
        for relative in SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target);r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_control_pending_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))
if __name__=='__main__':main()
