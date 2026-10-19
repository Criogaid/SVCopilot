"""Freeze fixed coercion evidence and terminal cleanup, without host calls."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from checkpoint_note_attributes_write import tokens

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'
SOURCES=('sdk/backend/live/sv_layout.h','adapter/tests/attribute_input_tree.h','adapter/tests/probe_attribute_input.h',
         'adapter/tests/probe_attribute_write.h','adapter/tests/test_attribute_input_tree.c',
         'tools/probe_attribute_input_admission.py','tools/probe_note_attributes_write.py','tools/verify_note_attributes_write.py',
         'tools/extract_attribute_coercions_ida.py','tools/verify_attribute_coercions_static.py','tools/verify_attribute_coercion_admission.py',
         'tools/annotate_attribute_coercions_ida.py','tools/checkpoint_attribute_coercions.py',
         'docs/NOTE_ATTRIBUTES_REVALIDATION.md','docs/MILESTONE_COMMITS.md')


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'sources':[],'limits':['Fixed attached Note field coercions/filtering only; arbitrary parser grammar, malformed native Vars, detached/pending/temporary and per-observer callback/audio remain unverified.']}
    def check(label,ok):r['checks'].append({'label':label,'passed':bool(ok)});assert ok,label
    def load(relative):
        path=BATCH/relative;r['inputs'].append({'path':str(path),'sha256':sha(path)});return json.loads(path.read_bytes())
    try:
        gates=(('coercions-static-replay-v3/report.json','passed_attribute_coercions_static',75),
               ('coercions-admission-replay-v1/report.json','passed_raw_attribute_coercion_admission',376),
               ('coercions-replay-v1/report.json','passed_raw_attribute_coercion_matrix',958),
               ('write-replay-coercion-tool-v1/report.json','passed_raw_fixed_attribute_setter_matrix',868),
               ('clear-replay-coercion-tool-v1/report.json','passed_raw_attribute_nonempty_clear_matrix',526),
               ('bounds-replay-coercion-tool-v1/report.json','passed_raw_attribute_numeric_matrix',507),
               ('rejections-replay-coercion-tool-v1/report.json','passed_raw_attribute_rejection_matrix',281))
        for relative,status,count in gates:
            g=load(relative);check(relative+' passed',g['status']==status and len(g['checks'])==count and all(v['passed'] for v in g['checks']))
            for row in g['inputs']:check('retained input '+row['path'],sha(row['path'])==row['sha256'])
        live=load('coercions-live-v1/report.json');admission=load('coercions-admission-live-v1/report.json')
        check('closed setter/admission identity',live['status']=='passed_attribute_coercion_matrix' and live['restored'] and not live['pending_remote_completion'] and len(live['steps'])==17 and
              admission['status']=='passed_coercion_attribute_input_admission' and admission['restored'] and not admission['pending_remote_completion'] and len(admission['steps'])==6 and live['identity']==admission['identity'] and live['creation_filetime']==admission['creation_filetime'])
        for report in (live,admission):
            for step in report['steps']:
                for name in ('request','output'):check('raw '+step['label']+' '+name,sha(step[name])==step[name+'_sha256'])
        tools=(('probe_note_attributes_write.py','coercions-live-v1'),('probe_attribute_input_admission.py','coercions-admission-live-v1'),
               ('verify_note_attributes_write.py','coercions-replay-v1'),('verify_attribute_coercions_static.py','coercions-static-replay-v3'),
               ('verify_attribute_coercion_admission.py','coercions-admission-replay-v1'),('build_attribute_input_probe.py','coercions-native-build-v1'))
        for name,folder in tools:check('current exercised '+name,sha(ROOT/'tools'/name)==sha(BATCH/folder/'tool.py'))
        index=load('coercions-static-v2/index.json');check('current extractor',sha(ROOT/'tools/extract_attribute_coercions_ida.py')==index['tool_sha256'])
        build=load('coercions-native-build-v1/report.json');check('frozen helper and own cleanup test',build['status']=='passed' and all(c['exit']==0 for c in build['commands']) and '11 modes,124 acquisition failures; failures=0' in build['commands'][1]['stdout'])
        for row in build['sources']:
            check('retained build source '+row['path'],sha(row['snapshot'])==row['sha256'])
            check('same effective compiled source '+row['path'],tokens(ROOT/row['path'])==tokens(row['snapshot']))
        for row in build['outputs']:check('same build output '+row['path'],sha(row['path'])==row['sha256'])
        tests=load('coercions-checks-v1/report.json');check('three completed offline checks',tests['status']=='passed' and len(tests['commands'])==3 and all(c['exit_code']==0 for c in tests['commands']))
        for c in tests['commands']:
            for stream in ('stdout','stderr'):check('retained check log',sha(c[stream]['path'])==c[stream]['sha256'])
        host=load('host-after-coercions-v1.json');check('exact owner remains alive',host['status']=='read_only_transport_passed' and host['before']==host['after']==live['identity'] and host['creation_filetime']==live['creation_filetime'])
        check('inactive commits51',json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':51})
        modules=json.loads(host['module_observation']['stdout']);check('no residual helper',len(modules)==2 and all(v['ModuleName'].lower()=='dwmapi.dll' for v in modules))
        for row in host['fixture_files']+host['disk_files']:check('preserved '+row['path'],sha(row['path'])==row['sha256'])
        product=json.loads((ROOT/'captures/revalidation-20261018/group-scale-v1/build-v1/report.json').read_bytes())
        for row in product['outputs']:check('product unchanged '+row['path'],sha(ROOT/row['path'])==row['sha256'])
        ida=load('ida-coercions-v1/checkpoint.json');notes=load('ida-coercions-v1/annotations.json')
        check('ten saved IDA readbacks',ida['status']=='saved_and_readback_passed' and ida['readback']==10 and sha(ida['idb_path'])==ida['idb_sha256'] and sha(BATCH/'ida-coercions-v1/annotations.json')==ida['notes_sha256'])
        check('current annotation source',sha(ROOT/'tools/annotate_attribute_coercions_ida.py')==notes['tool_sha256'])
        for relative in SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target)
            r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_attribute_coercions_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))


if __name__=='__main__':main()
