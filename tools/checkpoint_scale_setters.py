"""Freeze admitted scale setter evidence and exact exercised source scope."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from checkpoint_note_attributes_write import tokens

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/group-scale-setters-v1'
SOURCES=('sdk/backend/live/sv_layout.h','adapter/tests/probe_track_removal_native.c','adapter/tests/probe_scale_setters.h',
         'tools/build_attribute_input_probe.py','tools/extract_scale_setters_ida.py','tools/verify_scale_setters_static.py',
         'tools/probe_scale_setters.py','tools/verify_scale_setters_live.py','tools/annotate_scale_setters_ida.py',
         'tools/probe_note_attributes_write.py','tools/verify_detached_attributes_live.py','tools/checkpoint_scale_setters.py',
         'docs/GROUP_SCALE_REVALIDATION.md','docs/MILESTONE_COMMITS.md')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'sources':[],'limits':['Private diagnostic scope, no public C writer; transaction fields and Note undo behavior are not action-entry or observer/audio traces.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(s):
        p=BATCH/s;r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        for folder,status,count in (('static-replay-v1','passed_scale_setter_static',68),('reads-replay-v1','passed_raw_scale_input_reads',340),
                                   ('reads-replay-v2','passed_raw_scale_input_reads',340),('replay-v1','passed_raw_scale_setters_and_history',3180)):
            gate=load(folder+'/report.json');check(folder+' passed',gate['status']==status and len(gate['checks'])==count and all(v['passed'] for v in gate['checks']))
            for row in gate['inputs']:check(folder+' retained '+row['path'],sha(row['path'])==row['sha256'])
        for folder,status,count in (('reads-live-v1','passed_scale_input_read_admission',3),('reads-live-v2','passed_scale_input_read_admission',4),('live-v1','passed_scale_setters_matrix',12)):
            live=load(folder+'/report.json');check(folder+' closed',live['status']==status and live['restored'] and not live['pending_remote_completion'] and len(live['steps'])==count)
        for name,folder in (('verify_scale_setters_static.py','static-replay-v1'),('verify_scale_setters_live.py','reads-replay-v2'),
                            ('verify_scale_setters_live.py','replay-v1'),('probe_scale_setters.py','reads-live-v2'),
                            ('probe_scale_setters.py','live-v1'),('build_attribute_input_probe.py','native-build-v2')):
            check('current exercised '+name+' '+folder,sha(ROOT/'tools'/name)==sha(BATCH/folder/'tool.py'))
        index=load('static-v1/index.json');check('current extractor',index['tool_sha256']==sha(ROOT/'tools/extract_scale_setters_ida.py'))
        build=load('native-build-v2/report.json');check('actual scale helper',build['status']=='passed' and build['features']==['attribute-input-admission','attribute-write','scale-setters'] and all(v['exit']==0 for v in build['commands']))
        for row in build['sources']:
            check('retained helper source '+row['path'],sha(row['snapshot'])==row['sha256']);check('current compiled tokens '+row['path'],tokens(ROOT/row['path'])==tokens(row['snapshot']))
        for row in build['outputs']:check('retained helper output '+row['path'],sha(row['path'])==row['sha256'])
        early=load('native-build-v1/report.json');check('retained earlier successful build',early['status']=='passed' and all(v['exit']==0 for v in early['commands']))
        live=load('live-v1/report.json');build_path=str((BATCH/'native-build-v2/report.json').resolve());check('only v2 helper exercised',any(v['path']==build_path and v['sha256']==sha(build_path) for v in live['inputs']))
        gate=load('replay-v1/report.json');check('exact observed counts',gate['counts']=={'setter':379,'canonical':360,'native_getter':394,'admission_graph':0,'admission_string':0,'Note_setter':1,'C_history':3})
        tests=load('checks-v1/report.json');check('four terminal offline checks',tests['status']=='passed' and len(tests['commands'])==4 and all(v['exit_code']==0 for v in tests['commands']) and tests['tool_sha256']==sha(BATCH/'checks-v1/run.py'))
        for cmd in tests['commands']:
            for stream in ('stdout','stderr'):check('retained offline '+stream,sha(cmd[stream]['path'])==cmd[stream]['sha256'])
        notes=load('checks-v1/notes-build/report.json');check('old NOTES builds',notes['status']=='passed' and all(v['exit']==0 for v in notes['commands']))
        for row in notes['sources']:check('retained NOTES source '+row['path'],sha(row['snapshot'])==row['sha256'])
        for row in notes['outputs']:check('retained NOTES output '+row['path'],sha(row['path'])==row['sha256'])
        host=load('host-after-v1.json');check('same exact host survived',host['status']=='read_only_transport_passed' and host['before']==host['after']==live['identity'] and host['creation_filetime']==live['creation_filetime']==134368673029754368)
        check('inactive commits91',json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':91});modules=json.loads(host['module_observation']['stdout']);check('no probe',len(modules)==2 and all(v['ModuleName'].lower()=='dwmapi.dll' for v in modules))
        for row in host['fixture_files']+host['disk_files']:check('current host/source/copy '+row['path'],sha(row['path'])==row['sha256'])
        product=json.loads((ROOT/'captures/revalidation-20261018/group-scale-v1/build-v1/report.json').read_bytes())
        for row in product['outputs']:check('product not redeployed/rebuilt '+row['path'],sha(ROOT/row['path'])==row['sha256'])
        ida=load('ida-v1/checkpoint.json');notes=load('ida-v1/annotations.json');check('four saved IDA notes',ida['status']=='saved_and_readback_passed' and ida['readback']==4 and sha(ida['idb_path'])==ida['idb_sha256'] and sha(BATCH/'ida-v1/annotations.json')==ida['notes_sha256'])
        check('current annotation source',notes['tool_sha256']==sha(ROOT/'tools/annotate_scale_setters_ida.py'))
        tables=(ROOT/'sdk/backend/live/sv_thunk_tables.c').read_text(encoding='utf-8');check('setter not publicly catalogued','"NoteGroup.setScale"' not in tables)
        for relative in SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target);r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_scale_setters_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))
if __name__=='__main__':main()
