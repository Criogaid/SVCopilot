"""Freeze rejection evidence, source identity and terminal cleanup; no host calls."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from checkpoint_note_attributes_write import tokens

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'
SOURCES=('sdk/backend/live/sv_layout.h','adapter/tests/probe_track_removal_native.c',
         'adapter/tests/probe_attribute_rejections.h','tools/build_attribute_input_probe.py',
         'tools/probe_note_attributes_write.py','tools/verify_note_attributes_write.py',
         'tools/extract_attribute_rejections_ida.py','tools/verify_attribute_rejections_static.py',
         'tools/verify_attribute_rejection_failure.py','tools/annotate_attribute_rejections_ida.py',
         'tools/checkpoint_attribute_rejections.py','docs/NOTE_ATTRIBUTES_REVALIDATION.md','docs/MILESTONE_COMMITS.md')


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'sources':[],
       'limits':['Seven actual root/arity rejections in official Lua pcall, batch snapshots only; field coercion/pending/temporary/invalid self/native malformed tags remain unverified.']}
    def check(label,ok):r['checks'].append({'label':label,'passed':bool(ok)});assert ok,label
    def load(relative):
        path=BATCH/relative;r['inputs'].append({'path':str(path),'sha256':sha(path)});return json.loads(path.read_bytes())
    try:
        gates=(('rejections-static-replay-v4/report.json','passed_attribute_rejection_static',39),
               ('rejections-replay-v1/report.json','passed_raw_attribute_rejection_matrix',281),
               ('rejections-failure-replay-v1/report.json','passed_retained_attribute_locale_tool_failure',46),
               ('write-replay-reject-tool-v1/report.json','passed_raw_fixed_attribute_setter_matrix',868),
               ('clear-replay-reject-tool-v1/report.json','passed_raw_attribute_nonempty_clear_matrix',526),
               ('bounds-replay-reject-tool-v1/report.json','passed_raw_attribute_numeric_matrix',507))
        for relative,status,count in gates:
            gate=load(relative);check(relative+' passed',gate['status']==status and len(gate['checks'])==count and all(row['passed'] for row in gate['checks']))
            for row in gate['inputs']:check('retained gate input '+row['path'],sha(row['path'])==row['sha256'])
        live=load('rejections-live-v2/report.json');check('closed four-step matrix',live['status']=='passed_attribute_rejection_matrix' and live['restored'] and not live['pending_remote_completion'] and len(live['steps'])==4)
        for step in live['steps']:
            for name in ('request','output'):check('retained raw '+step['label']+name,sha(step[name])==step[name+'_sha256'])
        for relative,folder in (('tools/probe_note_attributes_write.py','rejections-live-v2'),('tools/verify_note_attributes_write.py','rejections-replay-v1'),
                                ('tools/verify_attribute_rejections_static.py','rejections-static-replay-v4'),('tools/verify_attribute_rejection_failure.py','rejections-failure-replay-v1'),
                                ('tools/build_attribute_input_probe.py','rejections-native-build-v1')):
            check('current exercised tool '+relative,sha(ROOT/relative)==sha(BATCH/folder/'tool.py'))
        index=load('rejections-static-v3/index.json');check('current extractor identity',index['tool_sha256']==sha(ROOT/'tools/extract_attribute_rejections_ida.py'))
        build=load('rejections-native-build-v1/report.json');check('dedicated frozen helper',build['status']=='passed' and build['features']==['attribute-input-admission','attribute-write'])
        for row in build['sources']:
            check('retained build '+row['path'],sha(row['snapshot'])==row['sha256'])
            check('current build effective source '+row['path'],tokens(ROOT/row['path'])==tokens(row['snapshot']))
        for row in build['outputs']:check('unchanged helper '+row['path'],sha(row['path'])==row['sha256'])
        tests=load('rejections-checks-v1/report.json');check('three terminal offline checks',tests['status']=='passed' and len(tests['commands'])==3 and all(c['exit_code']==0 for c in tests['commands']))
        for c in tests['commands']:
            for stream in ('stdout','stderr'):check('retained check log',sha(c[stream]['path'])==c[stream]['sha256'])
        host=load('host-after-rejections-v1.json');check('same exact owner alive',host['status']=='read_only_transport_passed' and host['before']==host['after']==live['identity'] and host['creation_filetime']==live['creation_filetime'])
        check('inactive commits40',json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':40})
        modules=json.loads(host['module_observation']['stdout']);check('no residual helper',len(modules)==2 and all(v['ModuleName'].lower()=='dwmapi.dll' for v in modules))
        for row in host['fixture_files']+host['disk_files']:check('preserved '+row['path'],sha(row['path'])==row['sha256'])
        product=ROOT/'captures/revalidation-20261018/group-scale-v1/build-v1/report.json'
        for row in json.loads(product.read_bytes())['outputs']:check('product unchanged '+row['path'],sha(ROOT/row['path'])==row['sha256'])
        ida=load('ida-rejections-v1/checkpoint.json');notes=load('ida-rejections-v1/annotations.json')
        check('IDA saved two readbacks',ida['status']=='saved_and_readback_passed' and ida['readback']==2 and sha(ida['idb_path'])==ida['idb_sha256'] and sha(BATCH/'ida-rejections-v1/annotations.json')==ida['notes_sha256'])
        check('current annotation source',notes['tool_sha256']==sha(ROOT/'tools/annotate_attribute_rejections_ida.py'))
        for relative in SOURCES:
            source=ROOT/relative;target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
            r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_attribute_rejections_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))


if __name__=='__main__':main()
