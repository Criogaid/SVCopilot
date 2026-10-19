"""Freeze scoped Var/String/scale evidence, preserved tool failure and sources."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
from checkpoint_note_attributes_write import tokens
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/scale-coercions-v1'
SOURCES=('sdk/backend/live/sv_layout.h','adapter/tests/probe_scale_setters.h','adapter/tests/scale_coercion_input.h',
         'tools/build_attribute_input_probe.py','tools/extract_scale_coercions_ida.py','tools/verify_scale_coercions_static.py',
         'tools/probe_scale_setters.py','tools/verify_scale_coercions_live.py','tools/verify_scale_setters_live.py',
         'tools/annotate_scale_coercions_ida.py','tools/checkpoint_scale_coercions.py','docs/GROUP_SCALE_REVALIDATION.md','docs/MILESTONE_COMMITS.md')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'sources':[],'limits':['8 valid field tags and10 text cases on2 Group contexts. No universal payload/grammar/OOM/observer/audio proof.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(s):
        p=BATCH/s;r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        for folder,status,count in (('static-replay-v1','passed_scale_coercion_static',72),('reads-replay-v1','passed_raw_scale_coercion_input_reads',643),
                                   ('replay-v1','passed_raw_scale_coercion_matrix',1938),('previous-reads-replay-v2','passed_raw_scale_input_reads',340),
                                   ('previous-write-replay-v2','passed_raw_scale_setters_and_history',3180)):
            gate=load(folder+'/report.json');check(folder+' passed',gate['status']==status and len(gate['checks'])==count and all(v['passed'] for v in gate['checks']))
            for row in gate['inputs']:check(folder+' retained '+row['path'],sha(row['path'])==row['sha256'])
        for source,folder in (('verify_scale_coercions_static.py','static-replay-v1'),('verify_scale_coercions_live.py','reads-replay-v1'),
                              ('verify_scale_coercions_live.py','replay-v1'),('verify_scale_setters_live.py','previous-reads-replay-v2'),
                              ('verify_scale_setters_live.py','previous-write-replay-v2'),('probe_scale_setters.py','reads-live-v1'),
                              ('probe_scale_setters.py','live-v1'),('build_attribute_input_probe.py','native-build-v2')):
            check('current exercised '+source+' '+folder,sha(ROOT/'tools'/source)==sha(BATCH/folder/'tool.py'))
        index=load('static-v1/index.json');check('current extractor',index['tool_sha256']==sha(ROOT/'tools/extract_scale_coercions_ida.py'))
        build=load('native-build-v2/report.json');check('actual scale helper',build['status']=='passed' and build['features']==['attribute-input-admission','attribute-write','scale-setters'] and all(v['exit']==0 for v in build['commands']))
        for row in build['sources']:
            check('retained compiled '+row['path'],sha(row['snapshot'])==row['sha256']);check('current compiled tokens '+row['path'],tokens(ROOT/row['path'])==tokens(row['snapshot']))
        for row in build['outputs']:check('retained output '+row['path'],sha(row['path'])==row['sha256'])
        old=load('native-build-v1/report.json');check('retained earlier successful build',old['status']=='passed' and all(v['exit']==0 for v in old['commands']))
        counts=Counter()
        for folder,status in (('reads-live-v1','passed_scale_coercion_input_reads'),('live-v1','passed_scale_coercion_matrix')):
            live=load(folder+'/report.json');check(folder+' terminal/restored',live['status']==status and live['restored'] and not live['pending_remote_completion'] and len(live['steps'])==4)
            check(folder+' v2 helper only',any(v['path']==str((BATCH/'native-build-v2/report.json').resolve()) and v['sha256']==sha(BATCH/'native-build-v2/report.json') for v in live['inputs']))
            for step in live['steps']:
                if step['label'] not in ('admit','main-admit','coercions','main-coercions'):continue
                v=json.loads(Path(step['output']).read_bytes())
                for call in v['scaleProbe']['typedCalls']:
                    for field in call['fields']:counts[field['stringFunction']]+=1
        expected={int(row['string_slot'],16):(116 if row['label']=='STRING' else 12) for row in index['tags']};check('200 direct conversions by function',dict(counts)==expected and sum(counts.values())==200)
        failed=load('ida-tool-failure-v1/report.json');check('retained annotation failure before write',failed['status']=='failed_before_annotations' and not failed['annotations_directory_exists'] and failed['host_operation'] is False and failed['tool_sha256']==sha(BATCH/'ida-tool-failure-v1/tool.py'))
        source=(BATCH/'ida-tool-failure-v1/tool.py').read_text(encoding='utf-8');current=(ROOT/'tools/annotate_scale_coercions_ida.py').read_text(encoding='utf-8')
        check('failure fixed only Path conversion',source.replace("sha(row['path'])","sha(Path(row['path']))")==current)
        check('exact old failure text',"AttributeError: 'str' object has no attribute 'read_bytes'" in (BATCH/'ida-tool-failure-v1/error.txt').read_text(encoding='utf-8'))
        tests=load('checks-v1/report.json');check('four terminal offline checks',tests['status']=='passed' and len(tests['commands'])==4 and all(v['exit_code']==0 for v in tests['commands']) and tests['tool_sha256']==sha(BATCH/'checks-v1/run.py'))
        for c in tests['commands']:
            for stream in ('stdout','stderr'):check('retained offline '+stream,sha(c[stream]['path'])==c[stream]['sha256'])
        notes=load('checks-v1/notes-build/report.json');check('old NOTES build',notes['status']=='passed' and all(v['exit']==0 for v in notes['commands']))
        for row in notes['sources']:check('retained NOTES source '+row['path'],sha(row['snapshot'])==row['sha256'])
        for row in notes['outputs']:check('retained NOTES output '+row['path'],sha(row['path'])==row['sha256'])
        live=load('live-v1/report.json');host=load('host-after-v1.json');check('same exact host survives',host['status']=='read_only_transport_passed' and host['before']==host['after']==live['identity'] and host['creation_filetime']==live['creation_filetime']==134368673029754368)
        check('inactive commits96',json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':96});modules=json.loads(host['module_observation']['stdout']);check('no probe',len(modules)==2 and all(v['ModuleName'].lower()=='dwmapi.dll' for v in modules))
        for row in host['fixture_files']+host['disk_files']:check('current source/copy/host '+row['path'],sha(row['path'])==row['sha256'])
        product=json.loads((ROOT/'captures/revalidation-20261018/group-scale-v1/build-v1/report.json').read_bytes())
        for row in product['outputs']:check('product unchanged '+row['path'],sha(ROOT/row['path'])==row['sha256'])
        ida=load('ida-v1/checkpoint.json');notes=load('ida-v1/annotations.json');check('13 saved IDA readbacks',ida['status']=='saved_and_readback_passed' and ida['readback']==13 and sha(ida['idb_path'])==ida['idb_sha256'] and sha(BATCH/'ida-v1/annotations.json')==ida['notes_sha256'])
        check('current annotation tool',notes['tool_sha256']==sha(ROOT/'tools/annotate_scale_coercions_ida.py'))
        for relative in SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target);r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_scale_coercions_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))
if __name__=='__main__':main()
