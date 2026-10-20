"""Compare existing product consumers with preincluded old/new layout headers.

No product build/deploy/host access. Flags and complete assembly are retained;
this establishes the new diagnostic declarations do not alter these consumers.
"""
import argparse,json,shutil,subprocess
from pathlib import Path
from revalidate_sample_reads import ROOT,sha
from checkpoint_pitch_control_reads import tokens
BATCH=ROOT/'captures/revalidation-20261018/pending-edit-v1'
CONSUMERS=tuple('sdk/backend/live/'+x for x in ('sv_access.c','sv_cores.c','sv_track.c','sv_scalar_setters.cpp','sv_thunk.c','sv_thunk_tables.c','bridge.c','sv_live.c','sv_automation.c','sv_fx.c','sv_voice.c','sv_rpc_legacy.c'))+('adapter/src/main.c',)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--baseline-sources',type=Path,default=ROOT/'captures/revalidation-20261018/factory-arity-v1/build-v2/sources')
    p.add_argument('--diagnostics',action='store_true',help='Also compare actual attribute/scale and pitch-pending native helper configurations')
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(ROOT/'captures') and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    base=a.baseline_sources.resolve();headers=[]
    for name,path in (('old',base/'sdk/backend/live/sv_layout.h'),('current',ROOT/'sdk/backend/live/sv_layout.h')):
        target=out/(name+'-layout.h');shutil.copyfile(path,target);headers.append(target)
    r={'status':'incomplete','headers':[{'path':str(p),'sha256':sha(p)} for p in headers],'commands':[],'consumers':[],
       'limits':['Assembly comparison with explicitly preincluded headers and fixed flags, not new ABI runtime support or a product rebuild.']}
    try:
        jobs=[(Path(relative).stem,relative,[]) for relative in CONSUMERS]
        if a.diagnostics:
            jobs += [('attribute-scale-pending','adapter/tests/probe_track_removal_native.c',
                      ['-std=c11','-DSV_PROBE_DLL','-DSV_PROBE_ATTRIBUTES','-DSV_PROBE_ATTRIBUTE_WRITE','-DSV_PROBE_SCALE']),
                     ('control-note-pending','adapter/tests/probe_track_removal_native.c',
                      ['-std=c11','-DSV_PROBE_DLL','-DSV_PROBE_PITCH_READS','-DSV_PROBE_PITCH_WRITES','-DSV_PROBE_NOTES','-DSV_PROBE_PITCH_SETTERS','-DSV_PROBE_PITCH_PENDING'])]
        for label,relative,flags in jobs:
            source=ROOT/relative;assert tokens(source)==tokens(base/relative),relative
            compiler='g++' if source.suffix=='.cpp' else 'gcc';outputs=[]
            for name,header in zip(('old','current'),headers):
                target=out/(label+'-'+name+'.s')
                argv=[compiler,'-S','-O2','-Wall','-Wextra','-I','sdk/include','-I','sdk/backend/live','-I','sdk/third_party/yyjson','-include','sdk/include/sv_sdk.h','-include',str(header)]+flags
                if compiler=='g++':argv+=['-std=c++20','-fno-exceptions','-fno-rtti']
                argv += [relative,'-o',str(target)]
                v=subprocess.run(argv,cwd=ROOT,capture_output=True,text=True,timeout=60);r['commands'].append({'argv':argv,'exit':v.returncode,'stdout':v.stdout,'stderr':v.stderr});v.check_returncode();outputs.append(target)
            assert outputs[0].read_bytes()==outputs[1].read_bytes(),relative
            r['consumers'].append({'label':label,'path':relative,'flags':flags,'source_sha256':sha(source),'assembly_equal':True,'outputs':[{'path':str(p),'sha256':sha(p)} for p in outputs]})
        r['status']='passed_existing_product_assembly_equal'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'consumers':len(r['consumers'])}))
if __name__=='__main__':main()
