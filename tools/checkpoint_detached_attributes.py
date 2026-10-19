"""Freeze detached evidence, retained tool failures and terminal cleanup."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
from checkpoint_note_attributes_write import tokens

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'
SOURCES=('sdk/backend/live/sv_layout.h','adapter/tests/probe_track_removal_native.c','adapter/tests/probe_attribute_state.h',
         'adapter/tests/probe_attribute_detached.h','tools/build_attribute_input_probe.py','tools/probe_note_attributes_write.py',
         'tools/extract_detached_attributes_ida.py','tools/verify_detached_attributes_static.py','tools/verify_detached_attributes_live.py',
         'tools/annotate_detached_attributes_ida.py','tools/checkpoint_detached_attributes.py',
         'docs/NOTE_ATTRIBUTES_REVALIDATION.md','docs/MILESTONE_COMMITS.md')


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'sources':[],'limits':['SDK owner scope/value behavior only, no per-atomic/free trace; real pending/temporary and per-observer/audio remain unverified.']}
    def check(label,ok):r['checks'].append({'label':label,'passed':bool(ok)});assert ok,label
    def load(relative):
        path=BATCH/relative;r['inputs'].append({'path':str(path),'sha256':sha(path)});return json.loads(path.read_bytes())
    try:
        for folder,status,count in (('detached-static-replay-v1','passed_detached_attribute_static',54),
                                    ('detached-reads-replay-v3','passed_raw_detached_attribute_reads',228),
                                    ('detached-replay-v2','passed_raw_detached_attribute_transfer',679)):
            gate=load(folder+'/report.json');check(folder+' passed',gate['status']==status and len(gate['checks'])==count and all(v['passed'] for v in gate['checks']))
            for row in gate['inputs']:check('retained gate input '+row['path'],sha(row['path'])==row['sha256'])
        live=load('detached-live-v1/report.json');reads=load('detached-reads-live-v2/report.json')
        check('closed independent reads/write identity',live['status']=='passed_detached_attribute_transfer_matrix' and live['restored'] and not live['pending_remote_completion'] and len(live['steps'])==10 and
              reads['status']=='passed_attribute_read_baseline' and reads['restored'] and not reads['pending_remote_completion'] and len(reads['steps'])==3 and live['identity']==reads['identity'] and live['creation_filetime']==reads['creation_filetime'])
        for report in (live,reads):
            for step in report['steps']:
                for name in ('request','output'):check('retained raw '+step['label']+' '+name,sha(step[name])==step[name+'_sha256'])
        for name,folder in (('probe_note_attributes_write.py','detached-live-v1'),('verify_detached_attributes_static.py','detached-static-replay-v1'),
                            ('verify_detached_attributes_live.py','detached-replay-v2'),('build_attribute_input_probe.py','detached-native-build-v3')):
            check('current exercised '+name,sha(ROOT/'tools'/name)==sha(BATCH/folder/'tool.py'))
        check('current read verifier',sha(ROOT/'tools/verify_detached_attributes_live.py')==sha(BATCH/'detached-reads-replay-v3/tool.py'))
        index=load('detached-static-v1/index.json');check('current extractor',index['tool_sha256']==sha(ROOT/'tools/extract_detached_attributes_ida.py'))
        build=load('detached-native-build-v3/report.json');check('actual dedicated build',build['status']=='passed' and build['features']==['attribute-input-admission','attribute-write'] and all(c['exit']==0 for c in build['commands']))
        for row in build['sources']:
            check('retained source '+row['path'],sha(row['snapshot'])==row['sha256']);check('current compiled effective source '+row['path'],tokens(ROOT/row['path'])==tokens(row['snapshot']))
        for row in build['outputs']:check('retained helper '+row['path'],sha(row['path'])==row['sha256'])
        # Retained failures are never rewritten to passed. Their terminal/raw
        # evidence distinguishes compiler/controller/verifier expectations.
        failed=load('detached-native-build-v2/report.json');check('retained compiler warning',failed['status']=='incomplete' and failed['commands'][-1]['exit']==1 and '-Werror=misleading-indentation' in failed['commands'][-1]['stderr'])
        failed=load('detached-reads-live-v1/report.json');check('retained zero-native gate rejection',failed['status']=='failed' and failed['steps']==[] and not failed['pending_remote_completion'] and failed['failure']=="AssertionError('dedicated write helper')")
        failed=load('detached-reads-replay-v1/report.json');check('retained snapshot session assertion',[v['label'] for v in failed['checks'] if not v['passed']]==['factory-read no project mutation'])
        q=json.loads(Path(reads['steps'][1]['output']).read_bytes());check('snapshot differs only in active flag',[k for k in q['before'] if q['before'][k]!=q['after'][k]]==['sessionActive'] and q['attributeDetached']['envAfterEnd']==0 and not q['attributeDetached']['activeAfterEnd'])
        failed=load('detached-replay-v1/report.json');check('retained bookkeeping assertion',[v['label'] for v in failed['checks'] if not v['passed']]==['discard session disposal/status'])
        q=json.loads(Path(live['steps'][1]['output']).read_bytes());info=q['attributeDetached'];check('actual successful discard SDK delta6',info['status']==info['endStatus']==0 and info['commitsAfter']-info['commitsBefore']==6 and q['before']['history']==q['after']['history'])
        tests=load('detached-checks-v1/report.json');check('three terminal offline checks',tests['status']=='passed' and len(tests['commands'])==3 and all(c['exit_code']==0 for c in tests['commands']))
        for c in tests['commands']:
            for stream in ('stdout','stderr'):check('retained offline log',sha(c[stream]['path'])==c[stream]['sha256'])
        host=load('host-after-detached-v1.json');check('exact owner survived',host['status']=='read_only_transport_passed' and host['before']==host['after']==live['identity'] and host['creation_filetime']==live['creation_filetime'])
        check('inactive commits75',json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':75})
        modules=json.loads(host['module_observation']['stdout']);check('no residual probe',len(modules)==2 and all(v['ModuleName'].lower()=='dwmapi.dll' for v in modules))
        for row in host['fixture_files']+host['disk_files']:check('preserved '+row['path'],sha(row['path'])==row['sha256'])
        product=json.loads((ROOT/'captures/revalidation-20261018/group-scale-v1/build-v1/report.json').read_bytes())
        for row in product['outputs']:check('product unchanged '+row['path'],sha(ROOT/row['path'])==row['sha256'])
        ida=load('ida-detached-v1/checkpoint.json');notes=load('ida-detached-v1/annotations.json')
        check('seven saved IDA readbacks',ida['status']=='saved_and_readback_passed' and ida['readback']==7 and sha(ida['idb_path'])==ida['idb_sha256'] and sha(BATCH/'ida-detached-v1/annotations.json')==ida['notes_sha256'])
        check('current annotation source',sha(ROOT/'tools/annotate_detached_attributes_ida.py')==notes['tool_sha256'])
        for relative in SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target);r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_detached_attributes_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))


if __name__=='__main__':main()
