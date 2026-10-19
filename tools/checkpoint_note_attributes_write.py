"""Freeze selected Note attribute setter evidence without host calls."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
from audit_c_abi_ida import without_comments

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'
SOURCES=('sdk/backend/live/sv_layout.h','adapter/tests/probe_track_removal_native.c',
         'adapter/tests/probe_attribute_state.h','adapter/tests/probe_attribute_write.h','tools/build_attribute_input_probe.py',
         'tools/probe_note_attributes_write.py','tools/verify_attribute_write_reads.py','tools/verify_note_attributes_write.py',
         'tools/annotate_note_attributes_live_ida.py','tools/checkpoint_note_attributes_write.py',
         'docs/NOTE_ATTRIBUTES_REVALIDATION.md','docs/MILESTONE_COMMITS.md')
SOURCES_BOUNDS=SOURCES+('adapter/tests/attribute_input_tree.h','adapter/tests/probe_attribute_input.h',
         'adapter/tests/test_attribute_input_tree.c','adapter/tests/attribute_result_bits.h','adapter/tests/test_attribute_clamp_bytes.c',
         'tools/extract_attribute_bounds_ida.py','tools/verify_attribute_bounds_static.py','tools/probe_attribute_input_admission.py',
         'tools/verify_attribute_input_admission.py','tools/annotate_attribute_numeric_ida.py')


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path):return json.loads(Path(path).read_bytes())
def tokens(path):return re.findall(r'\w+|[^\w\s]',without_comments(Path(path).read_text(encoding='utf-8')))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--matrix',choices=('basic','clear','bounds'),default='basic')
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'sources':[],
       'limits':['Selected attached Note and fixed full/sparse/empty inputs only; no nonempty clear/NaN/bounds/invalid-tag/pending/temporary or per-observer trace proof.']}
    def check(label,ok):r['checks'].append({'label':label,'passed':bool(ok)});assert ok,label
    def evidence(relative):
        path=BATCH/relative;r['inputs'].append({'path':str(path),'sha256':sha(path)});return load(path)
    try:
        clear=a.matrix=='clear';numeric=a.matrix=='bounds';r['matrix']=a.matrix
        if clear:r['limits'][0]='Selected attached Note nonempty clear/absent array and history only; no NaN/bounds/invalid-tag/pending/temporary or per-observer trace proof.'
        if numeric:r['limits'][0]='Fixed finite values and canonical positive quiet NaN only; existing NaN-strength wire encoding failure is explicitly classified. No sNaN/payload/live infinity/rounding/subnormal/invalid tags/pending/temporary proof.'
        gates=[('write-reads-replay-v1/report.json','passed_raw_attribute_read_baseline',93),
               ('write-failure-replay-v1/report.json','passed_failed_matrix_noop_and_terminal_recovery_replay',42)]
        gates+=([('clear-replay-v1/report.json','passed_raw_attribute_nonempty_clear_matrix',525),
                 ('write-replay-clear-tool-v1/report.json','passed_raw_fixed_attribute_setter_matrix',867)] if clear else
                [('write-replay-v1/report.json','passed_raw_fixed_attribute_setter_matrix',866)])
        if numeric:gates=[('bounds-static-replay-v1/report.json','passed_static_and_own_process_attribute_clamps',50),
                          ('bounds-admission-replay-v1/report.json','passed_raw_numeric_attribute_input_admission',248),
                          ('bounds-replay-v1/report.json','passed_raw_attribute_numeric_matrix',507),
                          ('write-replay-bounds-tool-v1/report.json','passed_raw_fixed_attribute_setter_matrix',868),
                          ('clear-replay-bounds-tool-v1/report.json','passed_raw_attribute_nonempty_clear_matrix',526),
                          ('input-replay-bounds-tool-v1/report.json','passed_raw_fixed_attribute_input_admission',311)]
        for relative,status,count in gates:
            gate=evidence(relative);check(relative+' gate',gate['status']==status and len(gate['checks'])==count and all(row['passed'] for row in gate['checks']))
            for row in gate['inputs']:check('retained input '+row['path'],sha(row['path'])==row['sha256'])
        live_folder='bounds-live-v1' if numeric else 'clear-live-v1' if clear else 'write-live-v2'
        live=evidence(live_folder+'/report.json')
        wanted_status='passed_attribute_numeric_matrix' if numeric else 'passed_attribute_nonempty_clear_matrix' if clear else 'passed_fixed_attribute_setter_matrix'
        check('complete live matrix',live['status']==wanted_status and live['restored'] and not live['pending_remote_completion'] and len(live['steps'])==(8 if numeric else 9 if clear else 16))
        for step in live['steps']:
            check('raw step digests '+step['label'],sha(step['request'])==step['request_sha256'] and sha(step['output'])==step['output_sha256'])
        for name,folder in (('probe_note_attributes_write.py',live_folder),('verify_note_attributes_write.py','bounds-replay-v1' if numeric else 'clear-replay-v1' if clear else 'write-replay-v1'),
                            ('verify_attribute_write_reads.py','write-reads-replay-v1'),('build_attribute_input_probe.py','write-native-build-v2')):
            if numeric and name=='build_attribute_input_probe.py':folder='bounds-native-build-v2'
            check('current exercised tool '+name,sha(ROOT/'tools'/name)==sha(BATCH/folder/'tool.py'))
        if numeric:
            for name,folder in (('probe_attribute_input_admission.py','bounds-admission-live-v1'),('verify_attribute_input_admission.py','bounds-admission-replay-v1'),('verify_attribute_bounds_static.py','bounds-static-replay-v1')):
                check('current exercised numeric tool '+name,sha(ROOT/'tools'/name)==sha(BATCH/folder/'tool.py'))
            index=evidence('bounds-static-v1/index.json');check('numeric extractor source',index['tool_sha256']==sha(ROOT/'tools/extract_attribute_bounds_ida.py'))
        build=evidence(('bounds-native-build-v2' if numeric else 'write-native-build-v2')+'/report.json');check('frozen build feature',build['status']=='passed' and build['features']==['attribute-input-admission','attribute-write'])
        for row in build['sources']:
            path=Path(row['snapshot']);check('frozen source '+row['path'],sha(path)==row['sha256']);check('current effective source '+row['path'],tokens(ROOT/row['path'])==tokens(path))
        for row in build['outputs']:check('helper output unchanged',sha(row['path'])==row['sha256'])
        tests=evidence(('bounds-checks-v1' if numeric else 'write-checks-v1')+'/report.json');check('native regressions/notes feature/guard',tests['status']=='passed' and len(tests['commands'])==3 and all(row['exit_code']==0 for row in tests['commands']))
        for command in tests['commands']:
            for stream in ('stdout','stderr'):check('retained regression log '+command[stream]['path'],sha(command[stream]['path'])==command[stream]['sha256'])
        host=evidence('host-after-bounds-v1.json' if numeric else 'host-after-clear-v1.json' if clear else 'host-after-write-v1.json');check('exact owner transport closed',host['status']=='read_only_transport_passed' and host['before']==host['after']==live['identity'] and host['creation_filetime']==live['creation_filetime'])
        commits=35 if numeric else 30 if clear else 23;check('inactive/commits'+str(commits),json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':commits})
        modules=json.loads(host['module_observation']['stdout']);check('no residual probe',len(modules)==2 and all(row['ModuleName'].lower()=='dwmapi.dll' for row in modules))
        for row in host['fixture_files']+host['disk_files']:check('fixture/product preserved '+row['path'],sha(row['path'])==row['sha256'])
        for row in load(ROOT/'captures/revalidation-20261018/group-scale-v1/build-v1/report.json')['outputs']:check('unchanged product output '+row['path'],sha(ROOT/row['path'])==row['sha256'])
        ida_folder='ida-bounds-v1' if numeric else 'ida-clear-v1' if clear else 'ida-write-v1'
        notes=evidence(ida_folder+'/checkpoint.json');annotations=evidence(ida_folder+'/annotations.json')
        check('IDA saved/readback',notes['status']=='saved_and_readback_passed' and notes['readback']==(5 if numeric else 2) and sha(notes['idb_path'])==notes['idb_sha256'] and sha(BATCH/ida_folder/'annotations.json')==notes['notes_sha256'])
        check('annotation source',sha(ROOT/'tools'/('annotate_attribute_numeric_ida.py' if numeric else 'annotate_note_attributes_live_ida.py'))==annotations['tool_sha256'])
        for relative in SOURCES_BOUNDS if numeric else SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target)
            r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_note_attributes_numeric_checkpoint' if numeric else 'passed_note_attributes_clear_checkpoint' if clear else 'passed_note_attributes_write_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))


if __name__=='__main__':main()
