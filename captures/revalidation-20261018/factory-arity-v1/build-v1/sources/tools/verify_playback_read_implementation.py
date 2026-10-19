"""Frozen compile/archive/contract proof for Playback reads; no host calls."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import pefile
from audit_c_abi_ida import without_comments

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/playback-v1'
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path):return json.loads(Path(path).read_bytes())
def tokens(path):return re.findall(r'\w+|[^\w\s]',without_comments(Path(path).read_text(encoding='utf-8-sig')))
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--sources',type=Path,required=True)
a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists()
out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
report={'status':'incomplete','checks':[],'commands':[],'inputs':[],
        'limits':['Offline compile/archive and isolated original native-byte evidence; no live read or control proof.']}
def check(label,passed):report['checks'].append({'label':label,'passed':bool(passed)});assert passed,label
def retained(path):report['inputs'].append({'path':str(path),'sha256':sha(path)});return load(path)
def extract(path,label):
    target=out/label;target.mkdir();command=['ar','x',str(Path(path).resolve())]
    result=subprocess.run(command,cwd=target,capture_output=True);report['commands'].append({'argv':command,'exit_code':result.returncode})
    check('extract '+label,result.returncode==0);return target
def contract(path):
    with pefile.PE(str(path)) as pe:
        return (sorted((x.name or b'',x.ordinal,x.forwarder or b'') for x in pe.DIRECTORY_ENTRY_EXPORT.symbols),
                sorted((entry.dll,x.name or b'',x.ordinal) for entry in pe.DIRECTORY_ENTRY_IMPORT for x in entry.imports))
try:
    before=BATCH/'read-boundary-inputs-v1';sdk=BATCH/'read-implementation-inputs-v1';adapter=BATCH/'read-adapter-inputs-v1'
    red=retained(BATCH/'read-boundaries-before-v1/report.json');fault=retained(BATCH/'read-boundaries-after-v2/report.json')
    check('old actual getters red',red['exit_code']==1 and '50 failures; 0 GUI casts' in (BATCH/'read-boundaries-before-v1/output.log').read_text(encoding='utf-8'))
    check('original-byte isolated child fault retained',fault['exit_code']==0xc0000005)
    failed_source=BATCH/'read-guard-failed-inputs-v1'
    for row in retained(failed_source/'manifest.json'):check('failed source preserved '+row['path'],sha(failed_source/row['path'])==row['sha256'])
    for folder,inputs,marker in (('read-sdk-build-v1',sdk,'SDK Build SUCCESS:'),('read-adapter-build-v1',adapter,'Build SUCCESS:')):
        row=retained(BATCH/folder/'report.json');log=(BATCH/folder/'output.log').read_text(encoding='utf-8')
        check(folder+' terminal0',row['status']=='passed' and row['exit_code']==0 and marker in log)
        for source in row['sources']:check(folder+' input '+source['path'],sha(inputs/source['path'])==source['sha256'])
        if folder.startswith('read-sdk'):
            for expected in ('Playback production reads: 0 failures; 45 GUI casts; 5 native head calls; 11 real-byte cases','Ran 6 tests in','Track/Group name production GUI boundaries: 0 failures','Dispatch completion/cancellation: 0 failures'):
                check('required '+expected,expected in log)
    for row in retained(a.sources/'manifest.json'):check('final source '+row['path'],sha(a.sources/row['path'])==row['sha256']==sha(ROOT/row['path']))
    for row in retained(adapter/'manifest.json'):
        name=row['path']
        if name.startswith(('adapter/src/','sdk/backend/','sdk/core/','sdk/include/','sdk/third_party/')) and Path(name).suffix in ('.c','.cpp','.h'):
            check('adapter compiled product tokens unchanged '+name,tokens(adapter/name)==tokens(a.sources/name))
        elif name in ('adapter/build.bat','sdk/build_sdk.bat','adapter/dwmapi.def'):
            check('build recipe unchanged '+name,sha(adapter/name)==sha(a.sources/name))
    for name in ('sdk/include/sv_sdk.h','adapter/dwmapi.def'):check('public unchanged '+name,tokens(before/name)==tokens(a.sources/name))
    old,actual=extract(before/'sdk/lib/libsv_live.a','before-live'),extract(a.sources/'sdk/lib/libsv_live.a','actual-live')
    check('same ten members',len(list(actual.glob('*.o')))==10 and sorted(x.name for x in old.iterdir())==sorted(x.name for x in actual.iterdir()))
    check('only sv_live changes',sorted(x.name for x in actual.glob('*.o') if sha(x)!=sha(old/x.name))==['sv_live.o'])
    for name in sorted(x.name for x in actual.glob('*.o')):
        cpp=name=='sv_ref_offsets.o';source='sv_scalar_setters.cpp' if cpp else name[:-2]+'.c'
        command=['g++' if cpp else 'gcc','-c']+(['-std=c++20','-fno-exceptions','-fno-rtti'] if cpp else [])+[
                 '-O2','-Wall','-Wextra','-I','include','-I','backend/live','backend/live/'+source,'-o',str(out/name)]
        result=subprocess.run(command,cwd=a.sources/'sdk',capture_output=True,text=True)
        report['commands'].append({'argv':command,'exit_code':result.returncode,'stdout':result.stdout,'stderr':result.stderr})
        check('frozen compiles '+source,result.returncode==0);check('exact archive '+name,sha(out/name)==sha(actual/name))
    for name in ('adapter/dwmapi.dll','sdk/lib/sv_mock.dll'):check('PE imports/exports unchanged '+name,contract(before/name)==contract(a.sources/name))
    source=without_comments((a.sources/'sdk/backend/live/sv_live.c').read_text(encoding='utf-8'))
    block=source.split('typedef enum { PLAYBACK_READ_STATUS',1)[1].split('static void playback_play_main',1)[0]
    check('read owner no session/history',all(term not in block for term in ('sv_session_begin','sv_session_finish','host_set_values','sv_project_new_undo_record')))
    check('stream guard precedes paused bypass',block.index('sv_memory_readable(stream, SV_PLAYBACK_STREAM_ACCESS_BYTES)')<block.index('== SV_PLAYBACK_STATE_NATIVE_PAUSED'))
    check('head uses centralized signature','((SvHostPlaybackHeadFn)SV_VA_PLAYBACK_HEAD_NATIVE)(playback)' in block)
    report['status']='passed_playback_read_build_archive_contract_provenance'
finally:(out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'status':report['status'],'checks':len(report['checks'])}))
