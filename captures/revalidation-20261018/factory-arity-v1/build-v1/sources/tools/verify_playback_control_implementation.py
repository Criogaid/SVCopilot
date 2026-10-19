"""Rebuild frozen control repair objects and check artifacts; never contacts host."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import pefile

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/playback-v1'

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sources',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();sources=args.sources.resolve();out=args.out.resolve()
    assert sources.is_relative_to(BATCH) and out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    report={'status':'incomplete','checks':[],'commands':[],
            'limits':['Frozen compiler inputs and complete SDK object/PE contracts. This is artifact provenance, not actual host play/pause, wrapper lifecycle, observer or audio proof.']}
    def check(label,value):
        report['checks'].append({'label':label,'passed':bool(value)})
        assert value,label
    def command(argv,cwd):
        run=subprocess.run(argv,cwd=cwd,capture_output=True,text=True,timeout=90)
        report['commands'].append({'argv':argv,'cwd':str(cwd),'exit':run.returncode,'stdout':run.stdout,'stderr':run.stderr})
        run.check_returncode()
    try:
        manifest=json.loads((sources/'manifest.json').read_bytes())
        for row in manifest:check('frozen '+row['path'],sha(sources/row['path'])==row['sha256'])
        # Annotator/docs updates do not change compiler inputs. Verify every
        # captured C/C++/header/build definition independently against current.
        for row in manifest:
            if Path(row['path']).suffix in ('.c','.cpp','.h','.bat','.def','.rc'):
                check('current compiler input '+row['path'],sha(ROOT/row['path'])==row['sha256'])
        for name in ('control-sdk-build-v2','control-adapter-build-v2'):
            check('build terminal '+name,json.loads((BATCH/name/'report.json').read_bytes())['exit_code']==0)
        archive=ROOT/'sdk/lib/libsv_live.a';actual=out/'actual';prior=out/'prior';rebuilt=out/'rebuilt'
        for path in (actual,prior,rebuilt):path.mkdir()
        shutil.copyfile(archive,out/'libsv_live.a')
        command(['ar','x',str(out/'libsv_live.a')],actual)
        command(['ar','x',str(BATCH/'transport-final-sources-v1/sdk/lib/libsv_live.a')],prior)
        units={'sv_access.o':'sv_access.c','sv_cores.o':'sv_cores.c','sv_track.o':'sv_track.c',
               'sv_ref_offsets.o':'sv_scalar_setters.cpp','sv_thunk.o':'sv_thunk.c',
               'sv_thunk_tables.o':'sv_thunk_tables.c','sv_live.o':'sv_live.c',
               'sv_automation.o':'sv_automation.c','sv_fx.o':'sv_fx.c','sv_voice.o':'sv_voice.c'}
        check('exact archive members',set(path.name for path in actual.iterdir())==set(units))
        changed=[]
        for member,source in units.items():
            compiler,flags=('g++',['-std=c++20','-fno-exceptions','-fno-rtti']) if source.endswith('.cpp') else ('gcc',[])
            command([compiler,'-c',*flags,'-O2','-Wall','-Wextra','-I','include','-I','backend/live',
                     'backend/live/'+source,'-o',str(rebuilt/member)],sources/'sdk')
            check('whole rebuilt '+member,(rebuilt/member).read_bytes()==(actual/member).read_bytes())
            if (prior/member).read_bytes()!=(actual/member).read_bytes():changed.append(member)
        check('only intended two SDK members change',set(changed)=={'sv_live.o','sv_ref_offsets.o'})
        report.update(archive_sha256=sha(archive),changed_members=changed)
        before=BATCH/'transport-final-sources-v1'
        check('public C header unchanged',(ROOT/'sdk/include/sv_sdk.h').read_bytes()==(before/'sdk/include/sv_sdk.h').read_bytes())
        def contract(path):
            with pefile.PE(str(path)) as pe:
                exports=sorted((entry.name or b'',entry.ordinal,entry.forwarder or b'') for entry in pe.DIRECTORY_ENTRY_EXPORT.symbols)
                imports=sorted((entry.dll,tuple(sorted((symbol.name or b'',symbol.ordinal or 0) for symbol in entry.imports))) for entry in pe.DIRECTORY_ENTRY_IMPORT)
                return exports,imports
        check('adapter PE export/import contracts unchanged',contract(ROOT/'adapter/dwmapi.dll')==contract(BATCH/'transport-final-sources-v1/adapter/dwmapi.dll'))
        report['adapter_sha256']=sha(ROOT/'adapter/dwmapi.dll')
        check('source sample unchanged',sha(ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp')=='577adfb2917cc8286b267705b5dc67e8b3189d798d11125fe37cea076a856098')
        report['status']='passed_frozen_control_implementation_provenance'
    except Exception as exc:
        report['failure']=repr(exc)
        raise
    finally:(out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'checks':len(report['checks']),'changed_members':report['changed_members']}))

if __name__=='__main__':main()
