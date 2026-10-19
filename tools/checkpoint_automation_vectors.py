"""Freeze integer vector reads, true native ownership and official Lua parity."""
import argparse,json,shutil
from pathlib import Path
from extract_automation_vectors_ida import ROOT,BATCH
from revalidate_sample_reads import sha as _sha
from checkpoint_pitch_control_reads import tokens
def sha(p):return _sha(Path(p))
SOURCES=('adapter/tests/probe_track_removal_native.c','adapter/tests/probe_automation_interpolation.h',
         'adapter/tests/probe_automation_vectors.h','sdk/backend/live/sv_layout.h','tools/build_automation_probe.py',
         'tools/extract_automation_vectors_ida.py','tools/verify_automation_vectors_static.py',
         'tools/probe_automation_vectors.py','tools/verify_automation_vectors_live.py',
         'tools/annotate_automation_vectors_ida.py','tools/checkpoint_automation_vectors.py',
         'docs/AUTOMATION_VECTORS_REVALIDATION.md','docs/MILESTONE_COMMITS.md')

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','inputs':[],'checks':[],'sources':[],'limits':['Normal cubic/forced-linear INT64 arrays through513 only. Mixed nested owners/escape/cosine/working/huge values/per-free/observer/audio and full ABI goal unverified.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def load(rel):p=BATCH/rel;r['inputs'].append({'path':str(p),'sha256':sha(p)});return json.loads(p.read_bytes())
    try:
        for rel,status in [('static-replay-v2/report.json','passed_automation_vectors_static'),('replay-v2/report.json','passed_raw_automation_vectors_reads')]:
            gate=load(rel);check('independent proof '+rel,gate['status']==status and all(x['passed'] for x in gate['checks']))
            for row in gate['inputs']:check('retained input',sha(row['path'])==row['sha256'])
        static=load('static-replay-v2/report.json');check('static scope',len(static['checks'])==37 and len(static['ranges'])==32)
        failed=load('static-replay-v1/report.json');check('preserved verifier failure',failed['status']=='incomplete' and any(not x['passed'] for x in failed['checks']))
        failed=load('helper-v1/report.json');check('preserved diagnostic compilation failure',failed['status']=='incomplete' and any(x['exit']!=0 for x in failed['commands']))
        helper=load('helper-v2/report.json');check('helper compiled',helper['status']=='passed' and all(x['exit']==0 for x in helper['commands']))
        for row in helper['sources']:
            check('frozen helper source',sha(row['snapshot'])==row['sha256']);check('current helper code',tokens(ROOT/row['path'])==tokens(row['snapshot']))
        for row in helper['outputs']:check('helper binary retained',sha(row['path'])==row['sha256'])
        live=load('live-v1/report.json');check('closed preserved live',live['status']=='passed_automation_vectors_reads' and live['restored'] and not live['pending_remote_completion'] and len(live['steps'])==10)
        replay=load('replay-v2/report.json');check('exact coverage',replay['counts']=={'curves':8,'sourcePoints':84,'vectorCalls':192,'values':20648,'luaVectorCalls':192,'luaValues':20648,'wireRejections':32,'freedHandles':40})
        for tool,rel in [('tools/probe_automation_vectors.py','live-v1/tool.py'),('tools/verify_automation_vectors_live.py','replay-v2/tool.py'),('tools/verify_automation_vectors_static.py','static-replay-v2/tool.py')]:check('current evidence tool '+tool,sha(ROOT/tool)==sha(BATCH/rel))
        notes=load('ida-v1/annotations.json');ida=load('ida-v1/checkpoint.json')
        check('seven preserved saved annotations',ida['status']=='saved_and_readback_passed' and ida['readback']==len(notes['rows'])==7 and all(x['after'].startswith(x['before']) for x in notes['rows']))
        check('IDA hash checkpoint',sha(ida['idb_path'])==ida['idb_sha256'] and sha(BATCH/'ida-v1/annotations.json')==ida['notes_sha256'] and notes['tool_sha256']==sha(ROOT/'tools/annotate_automation_vectors_ida.py'))
        tests=load('checks-v1/report.json');check('native and guards',tests['status']=='passed' and len(tests['commands'])==3 and all(x['exit']==0 for x in tests['commands']) and tests['tool_sha256']==sha(BATCH/'checks-v1/run.py'))
        for row in tests['commands']:
            for stream in ('stdout','stderr'):check('retained offline log',sha(row[stream]['path'])==row[stream]['sha256'])
        product=load('product-source-v1/report.json');check('14 product sources code unchanged',product['status']=='passed_comment_only_product_sources' and len(product['sources'])==14)
        for row in product['sources']:
            check('comment-only product '+row['path'],tokens(ROOT/row['path'])==tokens(row['current'])==tokens(row['before']))
            check('retained product snapshots',sha(row['current'])==row['sha256'] and sha(row['before'])==row['before_sha256'])
        asmref=product['prior_assembly'];check('retained assembly gate',sha(asmref['path'])==asmref['sha256'])
        asm=json.loads(Path(asmref['path']).read_bytes());check('13 prior consumers assembly equal',asm['status']=='passed_existing_product_assembly_equal' and len(asm['consumers'])==13 and all(x['assembly_equal'] for x in asm['consumers']))
        for row in asm['consumers']:
            check('product source same as assembly',sha(ROOT/row['path'])==row['source_sha256'])
            for item in row['outputs']:check('retained assembly',sha(item['path'])==item['sha256'])
        host=load('host-after-v1.json');check('exact host',host['status']=='read_only_transport_passed' and host['before']==host['after']==live['identity'] and host['creation_filetime']==live['creation_filetime'])
        check('inactive completed Lua sessions commits41',json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':41})
        modules=json.loads(host['module_observation']['stdout']);check('no probe remains',len(modules)==2 and all(x['ModuleName'].lower()=='dwmapi.dll' for x in modules))
        for row in host['fixture_files']+host['disk_files']:check('unchanged fixture/product hash',sha(row['path'])==row['sha256'])
        before=load('host-before-v1.json');check('same process and exactly eight Lua completion callbacks',before['before']==host['after'] and json.loads(before['calls'][0]['body'])['result']=={'active':False,'commits':33} and json.loads(host['calls'][0]['body'])['result']=={'active':False,'commits':41})
        old=json.loads((ROOT/'captures/revalidation-20261018/factory-arity-v1/build-v2/report.json').read_bytes())
        for row in old['outputs']:check('all existing product outputs unchanged',sha(ROOT/row['path'])==row['sha256'])
        for relative in SOURCES:
            target=out/'sources'/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target);r['sources'].append({'path':relative,'snapshot':str(target),'sha256':sha(target)})
        r['status']='passed_automation_vectors_checkpoint'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'sources':len(r['sources'])}))
if __name__=='__main__':main()
