"""Freeze the verified pitch-control read/type-repair milestone, no host calls."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
from audit_c_abi_ida import without_comments
from generate_thunk_catalogue import render
ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/pitch-controls-v1'
SOURCES=(
    'adapter/tests/probe_track_removal_native.c','adapter/tests/probe_pitch_control_reads.h',
    'sdk/backend/live/bridge.c','sdk/backend/live/sv_layout.h','sdk/backend/live/sv_thunk_tables.c','sdk/backend/live/sv_thunk_tables.h',
    'sdk/tests/test_bridge_json.c','captures/thunk-tables.json','captures/thunk-arities.json','captures/thunk-returns.json',
    'tools/extract_pitch_control_reads_ida.py','tools/verify_pitch_control_reads_static.py','tools/build_pitch_control_probe.py',
    'tools/probe_pitch_control_reads.py','tools/verify_pitch_control_reads_live.py','tools/generate_pitch_control_catalogue.py',
    'tools/annotate_pitch_control_reads_ida.py','tools/audit_sdk_surface.py','tools/checkpoint_pitch_control_reads.py',
    'docs/PITCH_CONTROL_REVALIDATION.md','docs/MILESTONE_COMMITS.md')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def tokens(p):return re.findall(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|[A-Za-z_][A-Za-z_0-9]*|[0-9]+|[^\s]',without_comments(Path(p).read_text(encoding='utf-8-sig')))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'sources':[],
       'limits':['This milestone proves normal read coverage/type repair, not control CRUD, interpolation or full ABI completion.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(rel):
        p=BATCH/rel;r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        for rel,status,count in (('static-replay-v2','passed_pitch_control_read_static',57),('legacy-replay-v2','passed_raw_pitch_control_reads_legacy',1335),('fixed-replay-v1','passed_raw_pitch_control_reads_fixed',1329)):
            v=load(rel+'/report.json');check(rel+' passed',v['status']==status and len(v['checks'])==count and all(x['passed'] for x in v['checks']))
            for x in v['inputs']:check('retained '+x['path'],sha(x['path'])==x['sha256'])
        for source,rel in (('verify_pitch_control_reads_static.py','static-replay-v2'),('verify_pitch_control_reads_live.py','fixed-replay-v1'),
                           ('verify_pitch_control_reads_live.py','legacy-replay-v2'),('probe_pitch_control_reads.py','fixed-live-v2'),
                           ('build_pitch_control_probe.py','native-build-v2'),('build_pitch_control_probe.py','native-build-v3')):
            check('current exercised '+source+' '+rel,sha(ROOT/'tools'/source)==sha(BATCH/rel/'tool.py'))
        # The legacy controller was extended only after the completed legacy
        # run, to finish a fresh deployment-owned session and bootstrap FILETIME.
        old=(BATCH/'legacy-live-v2/tool.py').read_text(encoding='utf-8')
        current=(ROOT/'tools/probe_pitch_control_reads.py').read_text(encoding='utf-8')
        check('preserved legacy controller and fresh-session extension',old!=current and "same('starts inactive',active_before,False)" in old and "finish fresh deployment-owned session" in current)
        index=load('static-v2/index.json');check('current extractor',sha(ROOT/'tools/extract_pitch_control_reads_ida.py')==index['tool_sha256'])
        for rel in ('native-build-v1','native-build-v2','native-build-v3'):
            v=load(rel+'/report.json');check(rel+' successful',v['status']=='passed' and all(x['exit']==0 for x in v['commands']))
            for x in v['sources']:check('retained diagnostic '+x['path'],sha(x['snapshot'])==x['sha256'])
            for x in v['outputs']:check('retained diagnostic binary '+x['path'],sha(x['path'])==x['sha256'])
            if rel=='native-build-v3':
                for x in v['sources']:check('current diagnostic tokens '+x['path'],tokens(ROOT/x['path'])==tokens(x['snapshot']))
        build=load('build-v1/report.json');check('complete build',build['status']=='passed_sdk_and_adapter_builds_sources_frozen' and len(build['commands'])==2 and all(x['exit']==0 for x in build['commands']))
        for x in build['commands']:check('retained build log',sha(x['log'])==x['log_sha256'])
        for x in build['sources']:
            saved=BATCH/'build-v1/sources'/x['path'];check('retained build source '+x['path'],sha(saved)==x['sha256'])
            if x['path'].startswith(('sdk/','adapter/')) and saved.suffix in ('.c','.cpp','.h','.S','.bat','.def'):
                check('current compiled tokens '+x['path'],tokens(ROOT/x['path'])==tokens(saved))
        for x in build['outputs']:check('current built output '+x['path'],sha(ROOT/x['path'])==x['sha256'])
        recovery=load('catalogue-v1/baseline-recovery.json')
        for x in recovery['sources']:check('baseline maps recovered '+x['original'],sha(x['snapshot'])==x['sha256'])
        baseline={k:json.loads((BATCH/f'catalogue-v1/baseline/thunk-{k}.json').read_bytes()) for k in ('tables','arities','returns')}
        maps={k:json.loads((ROOT/f'captures/thunk-{k}.json').read_bytes()) for k in baseline}
        check('baseline exact generator',render(**baseline)==(BATCH/'catalogue-v1/baseline/sv_thunk_tables.c').read_text(encoding='utf-8'))
        check('unchanged table addresses and arities',maps['tables']==baseline['tables'] and maps['arities']==baseline['arities'])
        changed=[k for k in maps['returns'] if maps['returns'][k]!=baseline['returns'].get(k)]
        check('only verified family marker changed',changed==['NoteGroup.getPitchControl'] and maps['returns'][changed[0]]=='PitchControl' and baseline['returns'][changed[0]]=='PitchControlPoint')
        check('current generated C exact',render(**maps)==(ROOT/'sdk/backend/live/sv_thunk_tables.c').read_text(encoding='utf-8'))
        surface=load('public-surface-v1/report.json');check('129 public symbol surface',surface['status']=='passed_public_sdk_symbol_surface' and len(surface['public'])==129 and all(x['passed'] for x in surface['checks']))
        for x in surface['inputs']:check('current public input '+x['path'],sha(ROOT/x['path'])==x['sha256'])
        for rel in ('initial-layout-inventory-v1','layout-inventory-v2'):
            v=load(rel+'/inventory.json');check(rel+' bounded clean entries',not v['numeric_host_addresses_outside_owner'] and all(x['classification']!='inside_function' and x.get('bytes_equal_flat_rva') is not False for x in v['va_classifications']))
            if rel=='layout-inventory-v2':
                for x in v['source_files']:check('current inventory source '+x['path'],sha(ROOT/x['path'])==x['sha256'])
            else:
                snapshots=load(rel+'/snapshot-report.json')
                for x in snapshots['sources']:check('initial exact source '+x['path'],sha(x['snapshot'])==x['sha256'])
        static_fail=load('static-replay-v1/report.json');check('retained static assertion failure',static_fail['status']=='incomplete' and any(not x['passed'] and x['label']=='node float28' for x in static_fail['checks']))
        old_fail=load('legacy-live-v1/report.json');check('retained bridge overflow failure',old_fail['status']=='incomplete' and not old_fail['pending_remote_completion'] and len(old_fail['steps'])==1 and any(json.loads(x['response']).get('error',{}).get('code')==-32006 for x in old_fail['calls']))
        fail=load('fixed-live-v1/report.json');check('fresh session refusal before native',fail['status']=='incomplete' and not fail['pending_remote_completion'] and not fail['steps'] and fail['failure']=="AssertionError('starts inactive')")
        replay_fail=load('legacy-replay-v1/report.json');check('retained float-width assertion',replay_fail['status']=='incomplete' and any(not x['passed'] and x['label']=='native fields file' for x in replay_fail['checks']))
        live=load('fixed-live-v2/report.json');host=load('host-after-v1.json');owner=load('deployment-v1/report.json')
        check('new exact owned host survives',owner['status']=='deployed_and_open_readback_passed' and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP' and host['status']=='read_only_transport_passed' and host['before']==host['after']==live['identity']==owner['after'] and host['creation_filetime']==live['creation_filetime']==134368799652264756)
        check('inactive commits1',json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':1})
        modules=json.loads(host['module_observation']['stdout']);check('no leftover probe',len(modules)==2 and all(x['ModuleName'].lower()=='dwmapi.dll' for x in modules))
        for x in host['disk_files']+host['fixture_files']:check('current fixture/product '+x['path'],sha(x['path'])==x['sha256'])
        ida=load('ida-v1/checkpoint.json');notes=load('ida-v1/annotations.json');check('7 saved IDA notes',ida['status']=='saved_and_readback_passed' and ida['readback']==7 and sha(ida['idb_path'])==ida['idb_sha256'] and ida['notes_sha256']==sha(BATCH/'ida-v1/annotations.json'))
        check('current annotation tool',notes['tool_sha256']==sha(ROOT/'tools/annotate_pitch_control_reads_ida.py'))
        for relative in SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target)
            r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_pitch_control_reads_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))
if __name__=='__main__':main()
