"""Freeze bit-exact scalar interpolation, corrected IDA type and cleanup."""
import argparse,json,shutil
from pathlib import Path
from extract_automation_interpolation_ida import ROOT,BATCH
from revalidate_sample_reads import sha as _sha
from checkpoint_pitch_control_reads import tokens
def sha(p):return _sha(Path(p))
SOURCES=('adapter/tests/probe_track_removal_native.c','adapter/tests/probe_automation_interpolation.h',
         'sdk/backend/live/sv_layout.h','tools/build_automation_probe.py',
         'tools/extract_automation_interpolation_ida.py','tools/verify_automation_interpolation_static.py',
         'tools/automation_interpolation_oracle.py','tools/probe_automation_interpolation.py',
         'tools/verify_automation_interpolation_live.py','tools/annotate_automation_interpolation_ida.py',
         'tools/correct_automation_evaluator_type_ida.py','tools/checkpoint_automation_interpolation.py',
         'docs/AUTOMATION_INTERPOLATION_REVALIDATION.md','docs/MILESTONE_COMMITS.md')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'sources':[],'limits':['Normal cubic/forced-linear scalar only. Cosine/ARRAY input/working edit/arbitrary tags/huge values/observer/audio and full ABI goal remain unverified.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(rel):p=BATCH/rel;r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        for rel,status,count in [('static-replay-v2/report.json','passed_automation_interpolation_static',53),('replay-v1/report.json','passed_raw_automation_interpolation_reads',10656)]:
            gate=load(rel);check('independent proof '+rel,gate['status']==status and len(gate['checks'])==count and all(x['passed'] for x in gate['checks']))
            for row in gate['inputs']:check('retained input',sha(row['path'])==row['sha256'])
        failure=load('static-v2/failure.json');check('preserved IDA dependency failure',failure['status']=='extraction_tool_error_no_host_call' and 'capstone' in failure['observed_error'])
        failed=load('live-v1/report.json');check('preserved closed admission failure',failed['status']=='incomplete' and not failed['pending_remote_completion'] and len(failed['steps'])==1 and failed['steps'][0]['driver_exit']==0 and failed['steps'][0]['driver_stdout'].endswith('unload terminal 1\n'))
        native=load('live-v1/baseline-native.json');check('no GUI/business callback in failed admission',not native['snapshotValid'] and native['guiBefore']==native['guiAfter']==0 and [x['label'] for x in native['loadedByteChecks'] if not x['match']]==['tableOrData0x14191d7f0'])
        gate=load('static-replay-v2/report.json');check('mutable DATA is separated',len(gate['ranges'])==23 and len(gate['mutableDataRanges'])==1 and gate['mutableDataRanges'][0]['address']==0x14191D7F0 and all(x['address']!=0x14191D7F0 for x in gate['ranges']))
        helper=load('helper-v2/report.json');check('helper compiled',helper['status']=='passed' and all(x['exit']==0 for x in helper['commands']))
        for row in helper['sources']:
            check('frozen helper source',sha(row['snapshot'])==row['sha256']);check('current helper code',tokens(ROOT/row['path'])==tokens(row['snapshot']))
        for row in helper['outputs']:check('helper binary retained',sha(row['path'])==row['sha256'])
        live=load('live-v2/report.json');check('closed preserved live',live['status']=='passed_automation_interpolation_reads' and live['restored'] and not live['pending_remote_completion'] and len(live['steps'])==10 and len(live['calls'])==1169 and len(live['checks'])==9951)
        for tool,rel in [('tools/probe_automation_interpolation.py','live-v2/tool.py'),('tools/verify_automation_interpolation_live.py','replay-v1/tool.py'),('tools/verify_automation_interpolation_static.py','static-replay-v2/tool.py')]:check('current evidence tool '+tool,sha(ROOT/tool)==sha(BATCH/rel))
        notes=load('ida-v1/annotations.json');ida=load('ida-v1/checkpoint.json')
        check('nine preserved saved annotations',ida['status']=='saved_and_readback_passed' and ida['readback']==len(notes['rows'])==9 and all(x['after'].startswith(x['before']) for x in notes['rows']))
        check('IDA hash checkpoint',sha(ida['idb_path'])==ida['idb_sha256'] and sha(BATCH/'ida-v1/annotations.json')==ida['notes_sha256'] and notes['tool_sha256']==sha(ROOT/'tools/annotate_automation_interpolation_ida.py'))
        fixed=load('ida-type-v1/type.json');fixed_saved=load('ida-type-v1/checkpoint.json')
        check('corrected effective third input type',fixed['before']=='float __rust(__int64, __int64)' and fixed['argument_sizes']==[8,8,4] and fixed['return_size']==4 and 'interpolation_mode' in fixed['after'])
        check('type durably saved/readback',fixed_saved['status']=='type_saved_and_readback_passed' and fixed_saved['idb_sha256']==ida['idb_sha256'] and fixed_saved['type_sha256']==sha(BATCH/'ida-type-v1/type.json') and fixed_saved['after']==fixed['after'] and fixed['tool_sha256']==sha(ROOT/'tools/correct_automation_evaluator_type_ida.py'))
        tests=load('checks-v1/report.json');check('native and guards',tests['status']=='passed' and len(tests['commands'])==3 and all(x['exit']==0 for x in tests['commands']) and tests['tool_sha256']==sha(BATCH/'checks-v1/run.py'))
        for row in tests['commands']:
            for stream in ('stdout','stderr'):check('retained offline log',sha(row[stream]['path'])==row[stream]['sha256'])
        asm=load('product-assembly-v1/compare/report.json');check('13 product consumers assembly equal',asm['status']=='passed_existing_product_assembly_equal' and len(asm['consumers'])==13 and all(x['assembly_equal'] for x in asm['consumers']) and all(x['exit']==0 for x in asm['commands']))
        check('layout code unchanged since assembly',tokens(ROOT/'sdk/backend/live/sv_layout.h')==tokens(BATCH/'product-assembly-v1/compare/current-layout.h'))
        for row in asm['headers']:check('retained assembly header',sha(row['path'])==row['sha256'])
        for row in asm['consumers']:
            check('product source still unchanged',sha(ROOT/row['path'])==row['source_sha256'])
            for x in row['outputs']:check('retained assembly output',sha(x['path'])==x['sha256'])
        host=load('host-after-v1.json');check('exact host',host['status']=='read_only_transport_passed' and host['before']==host['after']==live['identity'] and host['creation_filetime']==live['creation_filetime'])
        check('inactive unchanged commits33',json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':33})
        modules=json.loads(host['module_observation']['stdout']);check('no probe remains',len(modules)==2 and all(x['ModuleName'].lower()=='dwmapi.dll' for x in modules))
        for row in host['fixture_files']+host['disk_files']:check('unchanged fixture/product hash',sha(row['path'])==row['sha256'])
        before=load('host-before-v1.json');check('same initial and final process/session',before['before']==host['after'] and before['calls'][0]['body']==host['calls'][0]['body'])
        old=json.loads((ROOT/'captures/revalidation-20261018/factory-arity-v1/build-v2/report.json').read_bytes())
        for row in old['outputs']:check('all existing product outputs unchanged',sha(ROOT/row['path'])==row['sha256'])
        for relative in SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target);r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_automation_interpolation_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))
if __name__=='__main__':main()
