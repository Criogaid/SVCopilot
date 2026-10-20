"""Freeze/build read-only pitch-control native getter diagnostic, no deployment."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
ROOT=Path(__file__).resolve().parents[1]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--write',action='store_true',help='Include native factory and official add/remove diagnostics')
    p.add_argument('--notes',action='store_true',help='Include existing exported C Note factory/discard diagnostic')
    p.add_argument('--setters',action='store_true',help='Include read/admission-gated native Control setter diagnostic (requires --write)')
    p.add_argument('--pending',action='store_true',help='Include real Control/Note pending brackets and protected Lua rejections (requires --setters --notes)')
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(ROOT/'captures') and not out.exists()
    out.mkdir(parents=True);src=out/'src';shutil.copyfile(__file__,out/'tool.py')
    if a.setters and not a.write:p.error('--setters requires --write')
    if a.pending and not(a.setters and a.notes):p.error('--pending requires --setters --notes')
    r={'status':'incomplete','features':['pitch-controls-read']+(['pitch-controls-write'] if a.write else [])+(['notes'] if a.notes else [])+(['pitch-controls-setters'] if a.setters else [])+(['pitch-controls-pending'] if a.pending else []),'sources':[],'commands':[]}
    try:
        for relative in ('adapter/tests/probe_track_removal_native.c','adapter/tests/probe_thunk_cache.h','adapter/tests/probe_pitch_control_reads.h',
                         'sdk/include/sv_sdk.h','sdk/backend/live/sv_layout.h','sdk/backend/live/sv_internal.h',
                         'sdk/backend/live/sv_thunk.c','sdk/backend/live/sv_thunk_tables.c','sdk/backend/live/sv_thunk_tables.h',
                         'sdk/core/sv_voice_contract.h','sdk/third_party/yyjson/yyjson.c','sdk/third_party/yyjson/yyjson.h')+(('adapter/tests/probe_pitch_control_mutations.h',) if a.write else ())+(('adapter/tests/probe_pitch_control_setters.h',) if a.setters else ())+(('adapter/tests/probe_pitch_control_pending.h',) if a.pending else ()):
            target=src/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target)
            r['sources'].append({'path':relative,'snapshot':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
        r['compiler']=subprocess.run(['gcc','--version'],capture_output=True,text=True,check=True).stdout
        common=['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-static-libgcc']
        inc=['-I',str(src/'sdk/include'),'-I',str(src/'sdk/backend/live'),'-I',str(src/'sdk/third_party/yyjson')]
        source=src/'adapter/tests/probe_track_removal_native.c'
        for command in (common+inc+['-shared','-DSV_PROBE_DLL','-DSV_PROBE_PITCH_READS']+(['-DSV_PROBE_PITCH_WRITES'] if a.write else [])+(['-DSV_PROBE_NOTES'] if a.notes else [])+(['-DSV_PROBE_PITCH_SETTERS'] if a.setters else [])+(['-DSV_PROBE_PITCH_PENDING'] if a.pending else [])+[str(source),str(src/'sdk/third_party/yyjson/yyjson.c'),'-o',str(out/'probe_track_removal_native.dll')],
                        common+['-municode',str(source),'-o',str(out/'probe_track_removal_native.exe')]):
            v=subprocess.run(command,capture_output=True,text=True,timeout=60);r['commands'].append({'argv':command,'exit':v.returncode,'stdout':v.stdout,'stderr':v.stderr});v.check_returncode()
        r['outputs']=[{'path':str(p),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in (out/'probe_track_removal_native.dll',out/'probe_track_removal_native.exe')]
        r['status']='passed'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status']}))
if __name__=='__main__':main()
