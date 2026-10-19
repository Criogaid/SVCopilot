"""Prove frozen seek build/archive/contract provenance, without host calls."""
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
def contract(path):
    with pefile.PE(str(path)) as pe:
        return (sorted((e.name or b'',e.ordinal,e.forwarder or b'') for e in pe.DIRECTORY_ENTRY_EXPORT.symbols),
                sorted((i.dll,e.name or b'',e.ordinal) for i in pe.DIRECTORY_ENTRY_IMPORT for e in i.imports))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for arg in ('sources','out'):p.add_argument('--'+arg,type=Path,required=True)
    p.add_argument('--diagnostic-fields',action='store_true',help='Allow four explicitly unused live-test field definitions added after the build')
    p.add_argument('--notification-fields',action='store_true',help='Also allow the thirteen unused notification diagnostics and the six-uint32 COL type')
    p.add_argument('--transport-fields',action='store_true',help='Also allow eighteen unused control diagnostics and six explicitly checked private function types')
    a=p.parse_args();sources,out=a.sources.resolve(),a.out.resolve()
    if a.notification_fields and not a.diagnostic_fields:p.error('--notification-fields requires --diagnostic-fields')
    if a.transport_fields and not a.notification_fields:p.error('--transport-fields requires --notification-fields')
    assert sources.is_relative_to(BATCH) and out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','checks':[],'inputs':[],'commands':[],
            'limits':['Offline implementation provenance; read-only host source identities do not prove actual seek/undo/notification behavior.']}
    def check(label,passed):report['checks'].append({'label':label,'passed':bool(passed)});assert passed,label
    def retained(path):report['inputs'].append({'path':str(path),'sha256':sha(path)});return load(path)
    def extract(path,label):
        folder=out/label;folder.mkdir();command=['ar','x',str(path)]
        result=subprocess.run(command,cwd=folder,capture_output=True)
        report['commands'].append({'argv':command,'exit_code':result.returncode})
        check('extract '+label,result.returncode==0);return folder
    try:
        red=retained(BATCH/'seek-boundaries-before-v1/report.json')
        check('legacy red retained',red['exit_code']==1 and 'Playback seek production GUI boundaries: 17 failures; 9 invocations' in (BATCH/'seek-boundaries-before-v1/output.log').read_text(encoding='utf-8'))
        failed=retained(BATCH/'seek-boundaries-after-v1/report.json')
        failedlog=(BATCH/'seek-boundaries-after-v1/output.log').read_text(encoding='utf-8')
        check('incomplete old fixture failure retained',failed['exit_code']==1 and 'Playback seek production GUI boundaries: 0 failures; 3 invocations' in failedlog and 'Native layout semantics: 2 failures' in failedlog)
        for folder in ('seek-red-inputs-v1','seek-implementation-inputs-v1'):
            for row in retained(BATCH/folder/'manifest.json'):check('retained '+folder+'/'+row['path'],sha(BATCH/folder/row['path'])==row['sha256'])
        for row in retained(sources/'manifest.json'):
            check('final/current '+row['path'],sha(sources/row['path'])==row['sha256']==sha(ROOT/row['path']))
        build_sources=BATCH/'seek-build-inputs-v1'
        if a.diagnostic_fields:
            expected={'SV_UNDO_FIELD_NEXT_TRANSACTION':0x88,'SV_PLAYBACK_FIELD_START_HEAD':0x60,
                      'SV_PLAYBACK_SOURCE_RESET_FIELD_POSITION':0x18,'SV_PLAYBACK_POSITION_RESET_FIELD_POSITION':0x08}
            header=without_comments((sources/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8'))
            diagnostic_types=[]
            if a.notification_fields:
                expected.update({'SV_VA_NOTIFY_LIST_EARLY':0x14191DB58,'SV_VA_NOTIFY_LIST_NORMAL':0x14191DB40,
                    'SV_VA_NOTIFY_LIST_LATE':0x14191DB88,'SV_NOTIFY_LISTENER_SLOT_CALLBACK':1,
                    'SV_VA_NOTIFY_MAIN_LISTENER_TABLE':0x14158DC40,'SV_VA_NOTIFY_UI_LISTENER_TABLE':0x1415B6E78,
                    'SV_VA_NOTIFY_MAIN_CALLBACK':0x140A80B10,'SV_VA_NOTIFY_UI_CALLBACK':0x140DAB1F0,
                    'SV_DOC_FIELD_LAST_SEEK_BLICK':0x2778,'SV_NOTIFY_UI_FIELD_TIME_DISPLAY':0x50,
                    'SV_TIME_DISPLAY_FIELD_PLAYBACK':0x138,'SV_TIME_DISPLAY_FIELD_CACHE':0x1FA0,
                    'SV_TIME_DISPLAY_CACHE_BYTES':56})
                pattern=(r'typedef\s+struct\s*\{\s*uint32_t\s+signature\s*,\s*offset\s*,\s*constructor_displacement\s*;'
                         r'\s*uint32_t\s+type_descriptor_rva\s*,\s*hierarchy_rva\s*,\s*self_rva\s*;\s*\}\s*SvHostRttiLocator\s*;')
                check('exact diagnostic COL type',len(re.findall(pattern,header))==1)
                header=re.sub(pattern,'',header);diagnostic_types.append('SvHostRttiLocator')
            if a.transport_fields:
                expected.update({'SV_PLAYBACK_CONTROL_ACCESS_BYTES':0xBC,'SV_PLAYBACK_FIELD_LOOP_ENABLED':0x94,
                    'SV_PLAYBACK_FIELD_PAUSE_BEHAVIOR':0x95,'SV_PLAYBACK_FIELD_LOOP_START':0x80,
                    'SV_PLAYBACK_FIELD_AUDIO_WRAPPER':0xA8,'SV_PLAYBACK_FIELD_OUTPUT_BLOCK_SIZE':0xB0,
                    'SV_PLAYBACK_FIELD_OUTPUT_RATE':0xB4,'SV_PLAYBACK_FIELD_OUTPUT_CHANNELS':0xB8,
                    'SV_TD_DOCUMENT_ROOT':0x1418C78F0,'SV_DOC_FIELD_AUDIO_LAYOUT':0x22F8,
                    'SV_VA_NESTED_ROOT_LOOKUP':0x140D9A920,'SV_PLAYBACK_STREAM_SLOT_PREPARE_CONTROL':9,
                    'SV_PLAYBACK_STREAM_SLOT_STOP_CONTROL':10,'SV_PLAYBACK_STREAM_SLOT_RESUME_CONTROL':11,
                    'SV_VA_PLAYBACK_AUDIO_WRAPPER_TABLE':0x1415B7E70,'SV_PLAYBACK_AUDIO_WRAPPER_ALLOCATION_BYTES':0x1E8,
                    'SV_PLAYBACK_AUDIO_WRAPPER_FIELD_SOURCE':0x08,'SV_PLAYBACK_AUDIO_WRAPPER_SLOT_INIT':1})
                signatures={
                    'SvHostPlaybackPlayFn':'typedef void (*SvHostPlaybackPlayFn)(void* playback, uint8_t mode);',
                    'SvHostPlaybackPauseFn':'typedef void (*SvHostPlaybackPauseFn)(void* playback);',
                    'SvHostNestedRootLookupFn':'typedef void* (*SvHostNestedRootLookupFn)(void* object);',
                    'SvHostPlaybackAudioCtorFn':'typedef void* (*SvHostPlaybackAudioCtorFn)(void* memory,void* source,uint8_t mode,int32_t channels);',
                    'SvHostPlaybackAudioRatioFn':'typedef void (*SvHostPlaybackAudioRatioFn)(void* wrapper,double ratio);',
                    'SvHostPlaybackAudioInitFn':'typedef void (*SvHostPlaybackAudioInitFn)(void* wrapper,int32_t frames,double rate);'}
                for name,signature in signatures.items():
                    pattern=r'typedef\s+[^;{}]*\(\s*\*\s*'+name+r'\s*\)[^;{}]*;'
                    actual=re.findall(pattern,header)
                    check('exact unused control type '+name,len(actual)==1 and re.findall(r'\w+|[^\w\s]',actual[0])==re.findall(r'\w+|[^\w\s]',signature))
                    header=re.sub(pattern,'',header);diagnostic_types.append(name)
            for name,value in expected.items():
                pattern=r'^#define\s+'+name+r'\s+(0x[0-9A-Fa-f]+|[0-9]+)(?:ULL|UL|U|LL)?\s*$'
                matches=re.findall(pattern,header,re.M);check('diagnostic definition '+name,len(matches)==1 and int(matches[0],0)==value)
                header=re.sub(pattern,'',header,flags=re.M)
            for name in list(expected)+diagnostic_types:
                for folder in ('sdk/backend/live','sdk/core','adapter/src'):
                    for file in (sources/folder).iterdir():
                        if file.suffix in ('.c','.cpp','.h') and file.name!='sv_layout.h':
                            check('unused by product '+name+'/'+file.name,name not in without_comments(file.read_text(encoding='utf-8')))
            check('only admitted diagnostic header additions',re.findall(r'\w+|[^\w\s]',header)==tokens(build_sources/'sdk/backend/live/sv_layout.h'))
        for kind,marker in (('sdk','SDK Build SUCCESS:'),('adapter','Build SUCCESS:')):
            folder=BATCH/('seek-'+kind+'-build-v1');build=retained(folder/'report.json');log=(folder/'output.log').read_text(encoding='utf-8')
            check(kind+' terminal build',build['status']=='passed' and build['exit_code']==0 and marker in log)
            for row in build['sources']:
                check(kind+' recorded input '+row['path'],sha(build_sources/row['path'])==row['sha256'])
                if a.diagnostic_fields and row['path']=='sdk/backend/live/sv_layout.h':continue
                check(kind+' current compiled source '+row['path'],tokens(sources/row['path'])==tokens(build_sources/row['path']))
            if kind=='sdk':
                for expected in ('Playback seek production GUI boundaries: 0 failures; 5 invocations',
                    'Playback production reads: 0 failures; 45 GUI casts; 5 native head calls; 11 real-byte cases',
                    'Native layout semantics: 0 failures','Ran 6 tests in'):
                    check('required '+expected,expected in log)
        old=BATCH/'read-final-sources-v2'
        for name in ('sdk/include/sv_sdk.h','adapter/dwmapi.def'):
            check('public tokens unchanged '+name,tokens(old/name)==tokens(sources/name))
        for name in ('adapter/dwmapi.dll','sdk/lib/sv_mock.dll'):
            check('PE contract unchanged '+name,contract(old/name)==contract(sources/name))
        before,actual=extract(old/'sdk/lib/libsv_live.a','before-live'),extract(sources/'sdk/lib/libsv_live.a','actual-live')
        members=sorted(p.name for p in actual.glob('*.o'))
        check('same10 members',len(members)==10 and members==sorted(p.name for p in before.glob('*.o')))
        check('expected two changed members',[name for name in members if sha(actual/name)!=sha(before/name)]==['sv_live.o','sv_ref_offsets.o'])
        for name in members:
            cpp=name=='sv_ref_offsets.o';source='sv_scalar_setters.cpp' if cpp else name[:-2]+'.c'
            command=['g++' if cpp else 'gcc','-c']+(['-std=c++20','-fno-exceptions','-fno-rtti'] if cpp else [])+[
                '-O2','-Wall','-Wextra','-I','include','-I','backend/live','backend/live/'+source,'-o',str(out/name)]
            result=subprocess.run(command,cwd=sources/'sdk',capture_output=True,text=True)
            report['commands'].append({'argv':command,'exit_code':result.returncode,'stdout':result.stdout,'stderr':result.stderr})
            check('frozen compile '+source,result.returncode==0);check('exact archive '+name,sha(out/name)==sha(actual/name))
        cpp=without_comments((sources/'sdk/backend/live/sv_scalar_setters.cpp').read_text(encoding='utf-8'))
        ready=cpp.split('sv_error_t playback_seek_ready(',1)[1].split('void set_main(',1)[0]
        check('preflight no session/history/thunk',all(name not in ready for name in ('sv_session_begin','sv_project_new_undo_record','sv_thunk_invoke')))
        check('typed GUI admission precedes session',cpp.index('playback_seek_ready(object, call.values, call.count)')<cpp.index('sv_session_begin()'))
        check('seek skips model boundary','bounced || playback_seek ? nullptr : sv_get_current_project()' in cpp)
        pipeline=retained(BATCH/'control-position-replay-v1/report.json')
        check('position pipeline static proof',pipeline['status']=='passed_static_position_pipeline_readonly_identities')
        for row in pipeline['inputs']:check('pipeline evidence '+row['path'],sha(row['path'])==row['sha256'])
        report['status']='passed_seek_build_archive_contract_provenance'
    finally:(out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'checks':len(report['checks'])}))

if __name__=='__main__':main()
