"""Freeze real-pending evidence, retained false expectation and scoped sources."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from checkpoint_note_attributes_write import tokens

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'
SOURCES=('sdk/backend/live/sv_layout.h','adapter/tests/probe_track_removal_native.c','adapter/tests/probe_attribute_pending.h',
         'tools/build_attribute_input_probe.py','tools/probe_note_attributes_write.py','tools/extract_attribute_pending_ida.py',
         'tools/verify_attribute_pending_static.py','tools/verify_attribute_pending_live.py','tools/verify_detached_attributes_live.py',
         'tools/annotate_attribute_pending_ida.py','tools/checkpoint_attribute_pending.py',
         'docs/NOTE_ATTRIBUTES_REVALIDATION.md','docs/MILESTONE_COMMITS.md')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'sources':[],
       'limits':['Two passed no-change brackets plus one retained controller-failed bracket; canonical and clone attributes always equal. No arbitrary temporary edits/nesting/exception/observer/audio proof.']}
    def check(label,ok):r['checks'].append({'label':label,'passed':bool(ok)});assert ok,label
    def load(relative):
        path=BATCH/relative;r['inputs'].append({'path':str(path),'sha256':sha(path)});return json.loads(path.read_bytes())
    try:
        for folder,status,count in (('pending-static-replay-v1','passed_attribute_pending_static',50),
                                   ('pending-reads-replay-v1','passed_raw_attribute_pending_reads',245),
                                   ('pending-reads-replay-v2','passed_raw_attribute_pending_reads',245),
                                   ('pending-replay-v1','passed_raw_attribute_pending_rejections',276)):
            gate=load(folder+'/report.json');check(folder+' passed',gate['status']==status and len(gate['checks'])==count and all(v['passed'] for v in gate['checks']))
            for row in gate['inputs']:check(folder+' retained '+row['path'],sha(row['path'])==row['sha256'])
        for folder,status in (('pending-reads-live-v1','passed_attribute_read_baseline'),('pending-live-v2','passed_attribute_pending_rejection_matrix')):
            live=load(folder+'/report.json');check(folder+' terminal/restored',live['status']==status and live['restored'] and not live['pending_remote_completion'] and len(live['steps'])==3)
        for source,folder in (('extract_attribute_pending_ida.py','pending-static-v1'),('verify_attribute_pending_static.py','pending-static-replay-v1'),
                              ('verify_attribute_pending_live.py','pending-reads-replay-v2'),('verify_attribute_pending_live.py','pending-replay-v1'),
                              ('probe_note_attributes_write.py','pending-live-v2'),('build_attribute_input_probe.py','pending-native-build-v1')):
            digest=load(folder+'/index.json')['tool_sha256'] if folder=='pending-static-v1' else sha(BATCH/folder/'tool.py')
            check('current exercised '+source+' '+folder,sha(ROOT/'tools'/source)==digest)
        build=load('pending-native-build-v1/report.json');check('actual attribute helper',build['status']=='passed' and build['features']==['attribute-input-admission','attribute-write'] and all(v['exit']==0 for v in build['commands']))
        for row in build['sources']:
            check('retained build source '+row['path'],sha(row['snapshot'])==row['sha256']);check('current compiled tokens '+row['path'],tokens(ROOT/row['path'])==tokens(row['snapshot']))
        for row in build['outputs']:check('retained helper '+row['path'],sha(row['path'])==row['sha256'])
        failed=load('pending-live-v1/report.json');check('retained false empty-table assumption',failed['status']=='failed' and failed['failure']=="AssertionError('empty-object pending message')" and not failed['pending_remote_completion'] and len(failed['steps'])==2)
        step=failed['steps'][1];check('failed controller request retained',sha(step['request'])==step['request_sha256']);check('failed controller raw retained',sha(step['output'])==step['output_sha256'] and sha(step['lua_output'])==step['lua_sha256'])
        raw=json.loads(Path(step['output']).read_bytes());info=raw['attributePending']
        check('failed controller native terminal succeeded',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n') and raw['status']==raw['cleanupStatus']==info['status']==info['finishStatus']==0)
        check('failed controller whole model preserved',raw['before']==raw['after'])
        check('failed controller real bracket closes',info['prepareCalled'] and info['commitCalled'] and [info[k]['pending'] for k in ('beforePrepare','prepared','afterRejection','committed')]==[0,1,1,0] and info['committed']['clone']==info['committed']['timeActive']==0 and not info['activeAfter'])
        check('failed controller localized root-vs-pending causes',[v[5] for v in step['lua_rows'][:3]]==['目标音符组有未完成的编辑操作。','无效的输入类型。','目标音符组有未完成的编辑操作。'])
        checks=load('pending-checks-v1/report.json');check('four observed terminal offline checks',checks['status']=='passed' and len(checks['commands'])==4 and all(v['exit_code']==0 for v in checks['commands']))
        check('offline recording tool retained',checks['recording_tool_sha256']==sha(BATCH/'pending-checks-v1/record.py'))
        for command in checks['commands']:
            for key in ('combined_log','report'):
                if key in command:check('retained offline '+key,sha(command[key]['path'])==command[key]['sha256'])
        notes=load('pending-notes-build-v1/report.json');check('old notes build clean',notes['status']=='passed' and all(v['exit']==0 for v in notes['commands']))
        for row in notes['sources']:check('old notes frozen source '+row['path'],sha(row['snapshot'])==row['sha256'])
        for row in notes['outputs']:check('old notes outputs '+row['path'],sha(row['path'])==row['sha256'])
        host=load('host-after-pending-v1.json');live=load('pending-live-v2/report.json')
        check('same exact owner survived',host['status']=='read_only_transport_passed' and host['before']==host['after']==live['identity'] and host['creation_filetime']==live['creation_filetime']==134368673029754368)
        check('inactive commits79',json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':79})
        modules=json.loads(host['module_observation']['stdout']);check('no residual probe',len(modules)==2 and all(v['ModuleName'].lower()=='dwmapi.dll' for v in modules))
        for row in host['fixture_files']+host['disk_files']:check('preserved '+row['path'],sha(row['path'])==row['sha256'])
        product=json.loads((ROOT/'captures/revalidation-20261018/group-scale-v1/build-v1/report.json').read_bytes())
        for row in product['outputs']:check('product unchanged '+row['path'],sha(ROOT/row['path'])==row['sha256'])
        ida=load('ida-pending-v1/checkpoint.json');notes=load('ida-pending-v1/annotations.json')
        check('four saved IDA readbacks',ida['status']=='saved_and_readback_passed' and ida['readback']==4 and sha(ida['idb_path'])==ida['idb_sha256'] and sha(BATCH/'ida-pending-v1/annotations.json')==ida['notes_sha256'])
        check('current annotation tool',sha(ROOT/'tools/annotate_attribute_pending_ida.py')==notes['tool_sha256'])
        for relative in SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target);r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_attribute_pending_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))


if __name__=='__main__':main()
