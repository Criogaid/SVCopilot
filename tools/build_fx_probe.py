"""Freeze/build the fixed-tree native FX probe and exercise key cleanup offline.

No deployment or DAW action. The standalone tree test is compiler/graph
evidence only; native invocation requires a separate ownership controller.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(ROOT/'captures') and not out.exists()
    out.mkdir(parents=True);src=out/'src'
    report={'status':'incomplete','features':['fx'],'sources':[],'commands':[],'limits':['Build and own-process fixed tree only; no host calls.']}
    try:
        files=('adapter/tests/probe_track_removal_native.c','adapter/tests/probe_thunk_cache.h','adapter/tests/probe_fx_write.h',
               'adapter/tests/fx_input_tree.h','adapter/tests/test_fx_input_tree.c',
               'sdk/backend/live/sv_fx_input.h',
               'sdk/include/sv_sdk.h','sdk/backend/live/sv_layout.h','sdk/backend/live/sv_internal.h',
               'sdk/backend/live/sv_thunk.c','sdk/backend/live/sv_thunk_tables.c','sdk/backend/live/sv_thunk_tables.h',
               'sdk/core/sv_voice_contract.h','sdk/third_party/yyjson/yyjson.c','sdk/third_party/yyjson/yyjson.h')
        for relative in files:
            source=ROOT/relative;target=src/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
            report['sources'].append({'path':relative,'snapshot':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
        shutil.copyfile(__file__,out/'tool.py')
        common=['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-static-libgcc']
        includes=['-I',str(src/'sdk/include'),'-I',str(src/'sdk/backend/live'),'-I',str(src/'sdk/third_party/yyjson')]
        probe=src/'adapter/tests/probe_track_removal_native.c'
        commands=[common+includes+[str(src/'adapter/tests/test_fx_input_tree.c'),'-o',str(out/'test_fx_input_tree.exe')],
                  [str(out/'test_fx_input_tree.exe')],
                  common+['-shared','-DSV_PROBE_DLL','-DSV_PROBE_FX']+includes+[str(probe),str(src/'sdk/third_party/yyjson/yyjson.c'),'-o',str(out/'probe_track_removal_native.dll')],
                  common+['-municode',str(probe),'-o',str(out/'probe_track_removal_native.exe')]]
        for command in commands:
            run=subprocess.run(command,capture_output=True,text=True,timeout=60)
            report['commands'].append({'argv':command,'exit':run.returncode,'stdout':run.stdout,'stderr':run.stderr})
            run.check_returncode()
        report['outputs']=[{'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
                           for path in (out/'probe_track_removal_native.dll',out/'probe_track_removal_native.exe',out/'test_fx_input_tree.exe')]
        report['status']='passed'
    except Exception as exc:report['failure']=repr(exc);raise
    finally:(out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'out':str(out)}))


if __name__=='__main__':main()
