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
    p.add_argument('--pitch-controls',action='store_true',help='Enable typed GUI-only pitch-control snapshots')
    a=p.parse_args();out=a.out.resolve()
    if not out.is_relative_to(ROOT/'captures') or out.exists():raise ValueError('Use NEW captures output')
    out.mkdir(parents=True);src=out/'src';src.mkdir()
    report={'status':'incomplete','sources':[],'commands':[],'features':(['notes'] if a.notes else [])+(['mixer'] if a.mixer else [])+(['names'] if a.names else [])+(['playback'] if a.playback else [])+(['pitch-controls-read'] if a.pitch_controls else [])}
    try:
        for relative in ('adapter/tests/probe_track_removal_native.c','adapter/tests/probe_pitch_control_reads.h','sdk/include/sv_sdk.h','sdk/backend/live/sv_layout.h',
                         'sdk/third_party/yyjson/yyjson.c','sdk/third_party/yyjson/yyjson.h'):
            source=ROOT/relative;target=src/source.name;shutil.copyfile(source,target)
            report['sources'].append({'path':relative,'snapshot':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
        shutil.copyfile(__file__,out/'tool.py')
        report['compiler']=subprocess.run(['gcc','--version'],capture_output=True,text=True,check=True).stdout
        common=['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-static-libgcc']
        commands=[common+['-shared','-DSV_PROBE_DLL']+(['-DSV_PROBE_NOTES'] if a.notes else [])+(['-DSV_PROBE_MIXER'] if a.mixer else [])+(['-DSV_PROBE_NAMES'] if a.names else [])+(['-DSV_PROBE_PLAYBACK'] if a.playback else [])+(['-DSV_PROBE_PITCH_READS'] if a.pitch_controls else [])+['-I',str(src),str(src/'probe_track_removal_native.c'),str(src/'yyjson.c'),'-o',str(out/'probe_track_removal_native.dll')],
                  common+['-municode',str(src/'probe_track_removal_native.c'),'-o',str(out/'probe_track_removal_native.exe')]]
        for command in commands:
            result=subprocess.run(command,capture_output=True,text=True,timeout=60)
            report['commands'].append({'argv':command,'exit':result.returncode,'stdout':result.stdout,'stderr':result.stderr})
            result.check_returncode()
        report['outputs']=[{'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
                           for path in (out/'probe_track_removal_native.dll',out/'probe_track_removal_native.exe')]
        report['status']='passed'
    finally:
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'out':str(out)}))


if __name__=='__main__':main()
