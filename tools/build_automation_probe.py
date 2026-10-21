"""Freeze/build the existing native transport with optional Automation C calls.

The probe includes frozen production thunk/getter machinery for resolving raw
curves on GUI, and releases its own cached Identifier before DLL unload.
No host operation, deployment or model mutation occurs in this builder.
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
    p.add_argument('--selection',action='store_true')
    p.add_argument('--note-selection',action='store_true')
    p.add_argument('--note-resize',action='store_true')
    p.add_argument('--automation-clone',action='store_true')
    p.add_argument('--computed-pitch',action='store_true')
    p.add_argument('--business-state',action='store_true',help='Pure finished/language/loop-range reads before model getters')
    p.add_argument('--console-read',action='store_true',help='Read an explicit existing process-local console output HANDLE with standard WinAPI only')
    p.add_argument('--installed-singers',action='store_true')
    p.add_argument('--catalogue-reads',action='store_true')
    p.add_argument('--write-scenarios',action='store_true')
    p.add_argument('--native-cores',action='store_true')
    p.add_argument('--structured-bridge',action='store_true')
    p.add_argument('--timeaxis',action='store_true')
    p.add_argument('--playback',action='store_true',help='Include existing read-only playback transport snapshots')
    p.add_argument('--pitch-controls',action='store_true',help='Include full raw and owned official PitchControl reads')
    p.add_argument('--retakes',action='store_true',help='Include read-only native Retake seed records')
    p.add_argument('--ref-ranges',action='store_true',help='Include read-only native Ref raw range bounds')
    p.add_argument('--library-reads',action='store_true',help='Include official library enumeration and actual C Note reads')
    p.add_argument('--selection-callbacks',action='store_true',help='Read native selection callback registrations and observe public C end')
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(ROOT/'captures') and not out.exists()
    if a.note_resize:a.note_selection=True
    if a.note_selection:a.selection=True
    out.mkdir(parents=True);src=out/'src'
    report={'status':'incomplete','features':['automation']+(['automation-clone'] if a.automation_clone else [])+(['computed-pitch'] if a.computed_pitch else [])+(['selection-reads'] if a.selection else [])+(['note-selection-transient'] if a.note_selection else [])+(['note-resize'] if a.note_resize else []),'sources':[],'commands':[]}
    try:
        if a.installed_singers:report['features'].append('installed-singers')
        if a.catalogue_reads:report['features'].append('catalogue-reads')
        if a.write_scenarios:report['features'].append('write-scenarios')
        if a.native_cores:report['features'].append('native-cores')
        if a.structured_bridge:report['features'].append('structured-bridge')
        if a.timeaxis:report['features'].append('timeaxis')
        if a.playback:report['features'].append('playback')
        if a.pitch_controls:report['features'].append('pitch-controls-read')
        if a.retakes:report['features'].append('retakes-read')
        if a.ref_ranges:report['features'].append('ref-ranges-read')
        if a.library_reads:report['features'].append('library-read')
        if a.selection_callbacks:report['features'].append('selection-callbacks-read')
        if a.business_state:report['features'].append('business-state-read')
        if a.console_read:report['features'].append('console-read')
        for relative in ('adapter/tests/probe_track_removal_native.c','adapter/tests/probe_thunk_cache.h','adapter/tests/probe_automation_ranges.h','adapter/tests/probe_automation_interpolation.h','adapter/tests/probe_automation_vectors.h','adapter/tests/probe_automation_transient.h','sdk/include/sv_sdk.h','sdk/backend/live/sv_layout.h',
                         'sdk/backend/live/sv_internal.h','sdk/backend/live/sv_thunk.c','sdk/backend/live/sv_thunk_tables.c',
                         'sdk/backend/live/sv_thunk_tables.h','sdk/core/sv_voice_contract.h',
                         'sdk/third_party/yyjson/yyjson.c','sdk/third_party/yyjson/yyjson.h')+ (('adapter/tests/probe_automation_clone.h','adapter/tests/probe_automation_clone_crud.h') if a.automation_clone else ())+ (('adapter/tests/probe_selection_reads.h',) if a.selection else ())+ (('adapter/tests/probe_note_selection_transient.h',) if a.note_selection else ())+ (('adapter/tests/probe_note_resize.h','adapter/tests/probe_note_resize_write.h') if a.note_resize else ()):
            source=ROOT/relative;target=src/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
            report['sources'].append({'path':relative,'snapshot':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
        shutil.copyfile(__file__,out/'tool.py')
        if a.timeaxis:
            relative='adapter/tests/probe_timeaxis.h';source=ROOT/relative;target=src/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target);report['sources'].append({'path':relative,'snapshot':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
        if a.pitch_controls:
            relative='adapter/tests/probe_pitch_control_reads.h';source=ROOT/relative;target=src/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target);report['sources'].append({'path':relative,'snapshot':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
        if a.retakes:
            relative='adapter/tests/probe_retake_reads.h';source=ROOT/relative;target=src/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target);report['sources'].append({'path':relative,'snapshot':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
        if a.selection_callbacks:
            relative='adapter/tests/probe_selection_callbacks.h';source=ROOT/relative;target=src/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target);report['sources'].append({'path':relative,'snapshot':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
        if a.library_reads:
            relative='adapter/tests/probe_library_reads.h';source=ROOT/relative;target=src/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target);report['sources'].append({'path':relative,'snapshot':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
        if a.catalogue_reads:
            relative='adapter/tests/probe_catalogue_reads.h';source=ROOT/relative;target=src/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target);report['sources'].append({'path':relative,'snapshot':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
        if a.structured_bridge:
            for relative in ('adapter/tests/probe_structured_bridge.h','sdk/include/sv_rpc_dispatcher.h'):
                source=ROOT/relative;target=src/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target);report['sources'].append({'path':relative,'snapshot':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
        if a.native_cores:
            relative='adapter/tests/probe_native_cores.h';source=ROOT/relative;target=src/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target);report['sources'].append({'path':relative,'snapshot':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
        if a.write_scenarios:
            relative='adapter/tests/probe_write_scenarios.h';source=ROOT/relative;target=src/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target);report['sources'].append({'path':relative,'snapshot':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
        if a.computed_pitch:
            relative='adapter/tests/probe_computed_pitch.h';source=ROOT/relative;target=src/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target);report['sources'].append({'path':relative,'snapshot':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
        if a.business_state:
            relative='adapter/tests/probe_business_state.h';source=ROOT/relative;target=src/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target);report['sources'].append({'path':relative,'snapshot':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
        if a.console_read:
            relative='adapter/tests/probe_console_read.h';source=ROOT/relative;target=src/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target);report['sources'].append({'path':relative,'snapshot':str(target),'sha256':hashlib.sha256(target.read_bytes()).hexdigest()})
        common=['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-static-libgcc']+(['-DSV_PROBE_CONSOLE_READ'] if a.console_read else [])+(['-DSV_PROBE_TIMEAXIS'] if a.timeaxis else [])+(['-DSV_PROBE_PITCH_READS'] if a.pitch_controls else [])+(['-DSV_PROBE_RETAKES'] if a.retakes else [])+(['-DSV_PROBE_REF_RANGES'] if a.ref_ranges else [])+(['-DSV_PROBE_LIBRARY_READS'] if a.library_reads else [])+(['-DSV_PROBE_SELECTION_CALLBACKS'] if a.selection_callbacks else [])
        probe=src/'adapter/tests/probe_track_removal_native.c'
        commands=[common+(['-DSV_PROBE_BUSINESS_STATE_READ'] if a.business_state else [])+(['-DSV_PROBE_PLAYBACK'] if a.playback else [])+(['-DSV_PROBE_STRUCTURED_BRIDGE'] if a.structured_bridge else [])+(['-DSV_PROBE_NATIVE_CORES'] if a.native_cores else [])+(['-DSV_PROBE_WRITE_SCENARIOS'] if a.write_scenarios else [])+(['-DSV_PROBE_CATALOGUE_READS'] if a.catalogue_reads else [])+(['-DSV_PROBE_INSTALLED_SINGERS'] if a.installed_singers else [])+(['-DSV_PROBE_AUTOMATION_CLONE'] if a.automation_clone else [])+(['-DSV_PROBE_F0'] if a.computed_pitch else [])+(['-DSV_PROBE_SELECTION_READS'] if a.selection else [])+(['-DSV_PROBE_NOTE_SELECTION'] if a.note_selection else [])+(['-DSV_PROBE_NOTE_RESIZE'] if a.note_resize else [])+['-shared','-DSV_PROBE_DLL','-DSV_PROBE_AUTOMATION',
                           '-I',str(src/'sdk/include'),'-I',str(src/'sdk/backend/live'),'-I',str(src/'sdk/third_party/yyjson'),
                           str(probe),str(src/'sdk/third_party/yyjson/yyjson.c'),'-o',str(out/'probe_track_removal_native.dll')],
                  common+['-municode',str(probe),'-o',str(out/'probe_track_removal_native.exe')]]
        for command in commands:
            run=subprocess.run(command,capture_output=True,text=True,timeout=60)
            report['commands'].append({'argv':command,'exit':run.returncode,'stdout':run.stdout,'stderr':run.stderr})
            run.check_returncode()
        report['outputs']=[{'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
                           for path in (out/'probe_track_removal_native.dll',out/'probe_track_removal_native.exe')]
        report['status']='passed'
    finally:(out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'out':str(out)}))


if __name__=='__main__':main()
