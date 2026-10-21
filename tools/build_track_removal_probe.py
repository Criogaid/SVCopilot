"""Freeze and build the native live probe without changing product outputs."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--notes',action='store_true',help='Enable actual C Note factory/add/remove calls')
    p.add_argument('--mixer',action='store_true',help='Enable actual C Mixer/Track scalar setter calls')
    p.add_argument('--names',action='store_true',help='Enable actual C Track/NoteGroup name setter calls')
    p.add_argument('--playback',action='store_true',help='Enable actual C Playback read-only snapshots')
    p.add_argument('--timeaxis',action='store_true',help='Enable actual C TimeAxis reads and mutations')
    p.add_argument('--catalogue',action='store_true',help='Enable scoped native catalogue request with an owned completion and GUI quiescence')
    p.add_argument('--math',action='store_true',help='Compare exported C conversions with official numeric closures')
    p.add_argument('--initialization',action='store_true',help='Call deployed C initialization/readiness from worker and GUI')
    p.add_argument('--rpc-dispatch',action='store_true',help='Call the deployed public RPC export with guarded output storage')
    p.add_argument('--installed-singers',action='store_true',help='Enable actual C installed singer count/scan')
    p.add_argument('--computed-pitch',action='store_true',help='Enable actual C computed-pitch sampler/readiness')
    a=p.parse_args();out=a.out.resolve()
    if not out.is_relative_to(ROOT/'captures') or out.exists():raise ValueError('Use NEW captures output')
    out.mkdir(parents=True);src=out/'src';src.mkdir()
    report={'status':'incomplete','sources':[],'commands':[],'features':(['notes'] if a.notes else [])+(['mixer'] if a.mixer else [])+(['names'] if a.names else [])+(['playback'] if a.playback else [])}
    try:
        if a.installed_singers:report['features'].append('installed-singers')
        if a.computed_pitch:report['features'].append('computed-pitch')
        if a.timeaxis:report['features'].append('timeaxis')
        if a.catalogue:report['features'].append('catalogue')
        if a.math:report['features'].append('math')
        if a.initialization:report['features'].append('initialization')
        if a.rpc_dispatch:report['features'].append('rpc-dispatch')
        for relative in ('adapter/tests/probe_track_removal_native.c','sdk/include/sv_sdk.h','sdk/backend/live/sv_layout.h',
                         'sdk/third_party/yyjson/yyjson.c','sdk/third_party/yyjson/yyjson.h')+ (('adapter/tests/probe_timeaxis.h',) if a.timeaxis else ())+ (('adapter/tests/probe_catalogue.h','adapter/tests/test_catalogue_completion.c') if a.catalogue else ())+ (('adapter/tests/probe_math.h','sdk/backend/live/sv_internal.h','sdk/backend/live/sv_thunk.c','sdk/backend/live/sv_thunk_tables.c','sdk/backend/live/sv_thunk_tables.h') if a.math else ())+ (('adapter/tests/probe_initialization.h',) if a.initialization else ())+ (('adapter/tests/probe_rpc_dispatch.h','sdk/include/sv_rpc_dispatcher.h') if a.rpc_dispatch else ())+ (('adapter/tests/probe_computed_pitch.h',) if a.computed_pitch else ()):
            source=ROOT/relative;target=src/source.name;shutil.copyfile(source,target)
            report['sources'].append({'path':relative,'snapshot':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
        shutil.copyfile(__file__,out/'tool.py')
        report['compiler']=subprocess.run(['gcc','--version'],capture_output=True,text=True,check=True).stdout
        common=['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-static-libgcc']
        commands=[common+['-shared','-DSV_PROBE_DLL']+(['-DSV_PROBE_NOTES'] if a.notes else [])+(['-DSV_PROBE_MIXER'] if a.mixer else [])+(['-DSV_PROBE_NAMES'] if a.names else [])+(['-DSV_PROBE_PLAYBACK'] if a.playback else [])+(['-DSV_PROBE_TIMEAXIS'] if a.timeaxis else [])+(['-DSV_PROBE_CATALOGUE'] if a.catalogue else [])+['-I',str(src),str(src/'probe_track_removal_native.c'),str(src/'yyjson.c'),'-o',str(out/'probe_track_removal_native.dll')],
                  common+['-municode',str(src/'probe_track_removal_native.c'),'-o',str(out/'probe_track_removal_native.exe')]]
        if a.installed_singers:commands[0].insert(1,'-DSV_PROBE_INSTALLED_SINGERS')
        if a.computed_pitch:commands[0].insert(1,'-DSV_PROBE_F0')
        if a.math:commands[0].insert(1,'-DSV_PROBE_MATH')
        if a.initialization:commands[0].insert(1,'-DSV_PROBE_INITIALIZATION')
        if a.rpc_dispatch:commands[0].insert(1,'-DSV_PROBE_RPC_DISPATCH')
        if a.catalogue:
            test=out/'test_catalogue_completion.exe'
            commands += [common+['-I',str(src),str(src/'test_catalogue_completion.c'),str(src/'yyjson.c'),'-o',str(test)],[str(test)]]
        for command in commands:
            result=subprocess.run(command,capture_output=True,text=True,timeout=60)
            report['commands'].append({'argv':command,'exit':result.returncode,'stdout':result.stdout,'stderr':result.stderr})
            result.check_returncode()
        report['outputs']=[{'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
                           for path in (out/'probe_track_removal_native.dll',out/'probe_track_removal_native.exe')+((test,) if a.catalogue else ())]
        if a.catalogue:
            test_source=src/'test_catalogue_completion.c'
            (out/'completion-test.json').write_text(json.dumps(dict(status='passed',commands=report['commands'][-2:],
                sources=[dict(path=str(test_source),sha256=hashlib.sha256(test_source.read_bytes()).hexdigest())],
                output_sha256=hashlib.sha256(test.read_bytes()).hexdigest()),indent=2)+'\n',encoding='utf-8')
        report['status']='passed'
    finally:
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'out':str(out)}))


if __name__=='__main__':main()
