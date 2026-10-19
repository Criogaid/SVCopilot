"""Replay raw C acoustic setter/history and wire evidence against file-derived state.

No host calls. Independent transition/file oracle; does not reuse the live
controller's projection, mask processing or expected-state implementation.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import re
import struct
from audit_c_abi_ida import without_comments

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/voice-setters-v1'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--sources',type=Path);parser.add_argument('--checkpoint',type=Path)
    parser.add_argument('--restored-voices',type=Path)
    args=parser.parse_args();out=args.out.resolve();assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','checks':[],'counts':{'successful_writes':0,'rejections':0,'history_steps':0,'official_reads':0},
            'limits':['Sample scalar subset, not generic input dictionaries, vocalModeParams writes, arbitrary lifetimes or all voice inventory states.',
                      'Might differ from UI slider bounds; exact declared SDK refusal domain is exercised separately from native clamping.',
                      'No hook-based call/refcount trace or visual repaint pixel check.']}
    def load(path):return json.loads(Path(path).read_bytes().rstrip(b'\0'))
    def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    def check(label,value):report['checks'].append({'label':label,'passed':bool(value)});assert value,label
    def same(label,actual,expected):
        if actual!=expected:report['difference']={'label':label,'actual':actual,'expected':expected}
        check(label,actual==expected)
    def bits(value):return struct.unpack('<I',struct.pack('<f',value))[0]
    def number(value):return struct.unpack('<f',struct.pack('<I',value))[0]
    def resolved(track,index):
        local=([track['mainRef']]+track['groups'])[index]['database'];db=dict(local)
        if index and not local['name']:
            db=dict(track['mainRef']['database'])
            if local['languageOverride']:db.update(languageOverride=local['languageOverride'],phonesetOverride=local['phonesetOverride'])
            if local['version']!='-2':db['version']=local['version']
        if db['version']=='-2':db['version']='-1'
        return db
    def canonical(voice):
        return {'floatBits':[bits(voice[k]) if k in voice else 0x7fc00000 for k in ('paramLoudness','paramTension','paramBreathiness','paramGender','paramToneShift','consonantStrength')]+[bits(voice.get('choirSeatingSeparation',0.7))],
                'singers':voice.get('choirNumStems',1),'preset':voice.get('vocalModePreset',''),'inherited':voice.get('vocalModeInherited',True)}
    def tokens(path):return re.findall(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\w+|[^\s]',without_comments(Path(path).read_text(encoding='utf-8')))
    try:
        live=args.live.resolve();runner=load(live/'report.json');owner=load(runner['ownership']['path']);saved=load(runner['fixture']['path'])
        check('completed run/remote cleanup',runner['status']=='passed' and not runner['pending_remote_completion'] and not runner.get('cleanup_failure'))
        check('executed controller identity',sha(live/'tool.py')==sha(ROOT/'tools/probe_voice_setters.py'))
        check('owned detached deployment',sha(runner['ownership']['path'])==runner['ownership']['sha256'] and owner['status']=='deployed_and_open_readback_passed' and owner['after']==runner['identity'] and owner['new_pid']==runner['pid'] and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        check('source/copy retained',sha(runner['fixture']['path'])==sha(owner['fixture']['source'])==owner['fixture']['sha256']==runner['fixture']['sha256'])
        for path in (ROOT/'adapter/dwmapi.dll',Path(runner['identity']['path']).with_name('dwmapi.dll')):check('actual deployment '+str(path),sha(path)==owner['installed_after_sha256'])
        baseline=copy.deepcopy(runner['baseline']);library={group['uuid']:group for group in saved['library']}
        same('all saved tracks',len(baseline),len(saved['tracks']))
        for t,(track,source) in enumerate(zip(baseline,saved['tracks'])):
            same(f't{t} name/index',[track['name'],track['index']],[source['name'],t]);refs=[source['mainRef']]+source['groups'];same(f't{t} reference count',len(track['refs']),len(refs))
            for r,(got,ref) in enumerate(zip(track['refs'],refs)):
                group=source['mainGroup'] if not r else library[ref['groupID']]
                same(f't{t}/r{r} offsets/name',[got['offset'],got['pitchOffset'],got['name']],[ref.get('blickOffset',0),ref.get('pitchOffset',0),group['name']])
                check(f't{t}/r{r} UUID',bool(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',got['uuid'])) if not r else got['uuid']==group['uuid'])
                same(f't{t}/r{r} canonical bits/metadata',got['voiceState'],canonical(ref['voice']));same(f't{t}/r{r} resolved database',got['database'],resolved(source,r))
                same(f't{t}/r{r} note count',len(got['notes']),len(group['notes']))
                for n,(actual,note) in enumerate(zip(got['notes'],group['notes'])):
                    expected={key:note.get(key,default) for key,default in [('pitch',None),('onset',None),('duration',None),('lyrics',''),('phonemes',''),('detune',0)]};expected['language']=note.get('attributes',{}).get('languageOverride','')
                    same(f't{t}/r{r}/n{n} seven fields',actual,expected)
        raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();check('authoritative PE',hashlib.sha256(raw).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        contracts={
            'refSetVoiceInvoker':(0x140BAB510,'static-v1'),
            'refSetVoiceClosure':(0x140B8DB40,'static-v2'),'refSetVoiceNotify':(0x140C0CD60,'static-v2'),'refIndex':(0x140C118F0,'static-v2'),
            'poolIntern':(0x140EEE270,'input-static-v1'),'objectGetPointer':(0x140701470,'input-static-v2'),
            'numberInputConversion':(0x1407FD550,'input-static-v3'),'doubleInputConversion':(0x1407FD810,'input-static-v3')}
        def image(va,count):return raw[va-0x140000000:va-0x140000000+count]
        for slot,target,body in [(0x1415C38B0+0x38,0x140701470,'488b01c3'),(0x1415C0F80+0x10,0x1407FD550,'8b01c3'),(0x1415C1000+0x20,0x1407FD810,'f20f1001c3')]:
            check(f'native input tag slot {slot:x}',struct.unpack('<Q',image(slot,8))[0]==target and image(target,len(body)//2)==bytes.fromhex(body))
        check('official generated closure slot2',struct.unpack('<Q',image(0x141599AC0+16,8))[0]==0x140B8DB40)
        current=copy.deepcopy(baseline);undo=[];redo=[];states=[];gui=set()
        for i,row in enumerate(runner['steps']):
            request=load(row['request']);value=load(row['output']);action=request['action'];label=f'{i}/{row["label"]}'
            check(label+' raw provenance',sha(row['request'])==row['request_sha256'] and sha(row['output'])==row['output_sha256'])
            check(label+' native/unload identity',row['driver_exit']==0 and row['driver_stdout'].endswith('unload terminal 1\n') and value['pid']==runner['pid'] and value['snapshotValid'] and value['guiBefore']==value['guiAfter']!=value['worker'] and value['setupStatus']==value['cleanupStatus']==0)
            gui.add(value['guiBefore']);same(label+' current before',value['before']['tracks'],current)
            check(label+' loaded contracts count',len(request['ranges'])==len(value['loadedByteChecks'])==8)
            same(label+' complete contract set',sorted(r['label'] for r in request['ranges']),sorted(contracts))
            for wanted,actual in zip(request['ranges'],value['loadedByteChecks']):
                address,folder=contracts[wanted['label']];evidence=load(BATCH/folder/(wanted['label']+'.json'))
                start=wanted['address']-0x140000000;body=bytes.fromhex(wanted['hex']);check(label+' code '+wanted['label'],wanted['address']==address==int(evidence['va'],16) and wanted['hex']==evidence['bytes_hex'] and
                      len(body)==int(evidence['end_va'],16)-address and actual['match'] and actual['actualHex']==wanted['hex'] and raw[start:start+len(body)]==body)
            expected=copy.deepcopy(current);status=0
            if action=='voice':
                write=request['voiceWrite'];mask=255 if write.get('full') else write['mask'];kind=write['target'];t,r=write['track'],write['ref']
                malformed=not mask or mask&~255 or write.get('unterminatedUri') or write.get('invalidUtf8Uri')
                if write.get('vdbUri'):malformed=malformed or write['vdbUri']!=resolved(saved['tracks'][t],r)['name']
                if mask&32:malformed=malformed or not 1<=write['singers']<=16
                for index,flag,lo,hi in [(5,128,0,2),(6,64,0.5,2)]:
                    if mask&flag:
                        scalar=number(write['floatBits'][index]);malformed=malformed or scalar<lo or scalar>hi
                status=-2 if kind=='null' else -3 if kind=='wrong' or malformed else 0
                if not status:
                    undo.append(copy.deepcopy(current));redo=[];voice=expected[t]['refs'][r]['voiceState']
                    for index,flag in enumerate((1,2,4,8,16,128,64)):
                        if mask&flag:voice['floatBits'][index]=write['floatBits'][index]
                    if mask&32:voice['singers']=write['singers']
                    check(label+' cursor/dirty',value['after']['history']['cursor']==value['before']['history']['cursor']+1 and value['after']['history']['stampMismatch'])
                    same(label+' active after C',value['voiceWrite']['activeAfterCall'],request['explicit']);same(label+' captured caller session',value['after']['sessionActive'],request['explicit'])
                    report['counts']['successful_writes']+=1
                else:
                    same(label+' entire rejection snapshot',value['after'],value['before']);report['counts']['rejections']+=1
                check(label+' actual C read status',value['voiceWrite']['readStatus']==0)
                sdk=dict(expected[t]['refs'][r]['voiceState']);sdk.pop('inherited');sdk['vdbUri']=resolved(saved['tracks'][t],r)['name']
                same(label+' public C exact bits',value['voiceWrite']['afterSdk'],sdk)
            elif action in ('undo','redo'):
                source,dest=(undo,redo) if action=='undo' else (redo,undo)
                check(label+' known history',bool(source));dest.append(copy.deepcopy(current));expected=source.pop()
                check(label+' actual history direction',value['after']['history']['cursor']==value['before']['history']['cursor']+(-1 if action=='undo' else 1))
                same(label+' dirty token',value['after']['history']['stampMismatch'],expected!=baseline)
                same(label+' prior title dirty','*' in value['before']['history']['windowTitle'],current!=baseline)
                check(label+' inactive',not value['after']['sessionActive']);report['counts']['history_steps']+=1
            else:check(label+' lifecycle/read action',action in ('read','finish'))
            same(label+' typed status',value['status'],status);same(label+' complete state after',value['after']['tracks'],expected)
            current=expected;states.append((row['rpc_cursor'],copy.deepcopy(current)))
        check('single GUI thread',len(gui)==1);same('final baseline restored',current,baseline)
        same('required live matrix',report['counts'],{'successful_writes':14,'rejections':13,'history_steps':42,'official_reads':0})
        handles={}
        for i,row in enumerate(runner['calls']):
            frame=json.loads(row['response']);q=row['request'];method=q['method'];params=q['params'];reply=frame['result']
            check(f'RPC{i} envelope',row['http_status']==200 and frame['id']==q['id'] and 'error' not in frame and not row.get('failure'))
            if method=='bridge.free':check(f'RPC{i} known free',params['handle'] in handles);del handles[params['handle']];continue
            if method=='bridge.call':
                op=params['method'];owner=handles.get(params.get('handle'));args0=params['args'];made=None
                if op=='getProject':check(f'RPC{i} root',owner is None and args0==[]);made=('Project',None)
                elif op=='getTrack':check(f'RPC{i} track index',owner==('Project',None) and len(args0)==1 and 1<=args0[0]<=len(saved['tracks']));made=('Track',args0[0]-1)
                elif op=='getGroupReference':check(f'RPC{i} ref index',owner is not None and owner[0]=='Track' and len(args0)==1 and 1<=args0[0]<=len(baseline[owner[1]]['refs']));made=('Ref',(owner[1],args0[0]-1))
                else:
                    check(f'RPC{i} allowed getter',op=='getVoice' and owner is not None and owner[0]=='Ref' and not args0)
                    state=next(content for cursor,content in reversed(states) if cursor<=i);t,r=owner[1];voice=state[t]['refs'][r]['voiceState']
                    file_ref=([saved['tracks'][t]['mainRef']]+saved['tracks'][t]['groups'])[r]
                    expected={'singers':voice['singers'],'spacing':number(voice['floatBits'][6]),'vocalModeParams':file_ref['voice'].get('vocalModeParams',{})}
                    for key,raw_float in zip(('paramLoudness','paramTension','paramBreathiness','paramGender','paramToneShift','consonantStrength'),voice['floatBits']):
                        scalar=number(raw_float)
                        if not math.isnan(scalar):expected[key]=scalar
                    same(f'RPC{i} independently derived sparse voice',reply,expected);report['counts']['official_reads']+=1
                if made:check(f'RPC{i} new token',type(reply['__handle__']) is int and reply['__handle__'] not in handles);handles[reply['__handle__']]=made
            else:check(f'RPC{i} allowed outside bridge',method in ('sv_get_project_info','session.status'))
        check('all bridge handles released',not handles);same('all official reads',report['counts']['official_reads'],14)
        check('final lifecycle/survival',runner['host_after']=={'alive':True,'exit_code':None} and not any('probe_track_removal_native' in p.lower() for p in runner['module_paths']))
        build=load(runner['helper_build']['path']);check('helper report identity',build['status']=='passed' and sha(runner['helper_build']['path'])==runner['helper_build']['sha256'])
        for row in build['sources']+build['outputs']:check('helper frozen '+row['path'],sha(row.get('snapshot',row['path']))==row['sha256'])
        proof=load(BATCH/'build-equivalence-v1/report.json');check('five archive object identities',proof['status']=='passed' and len(proof['objects'])==5)
        for row in proof['objects']:check('actual archive '+row['source'],row['equal'] and sha(row['archive'])==row['archive_sha256'] and sha(row['built'])==sha(row['member'])==row['built_sha256']==row['archive_member_sha256'])
        for row in load(BATCH/'build-inputs-v1/manifest.json'):
            path=Path(row['path']);frozen=BATCH/'build-inputs-v1'/path;check('retained build input '+row['path'],sha(frozen)==row['sha256'])
            if path.parts[0] in ('sdk','adapter') and path.suffix in ('.c','.cpp','.h'):check('current build tokens '+row['path'],tokens(frozen)==tokens(ROOT/path))
        before=BATCH/'implementation-before-v1'
        for row in load(before/'manifest.json'):check('baseline retained '+row['path'],sha(before/row['path'])==row['sha256'])
        check('public declaration tokens unchanged',tokens(before/'sdk/include/sv_sdk.h')==tokens(ROOT/'sdk/include/sv_sdk.h'))
        def macros(path):return dict(re.findall(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',without_comments(path.read_text(encoding='utf-8')),re.M))
        check('373 macro values retained',len(macros(before/'sdk/backend/live/sv_layout.h'))==373 and macros(before/'sdk/backend/live/sv_layout.h')==macros(ROOT/'sdk/backend/live/sv_layout.h'))
        code=without_comments((ROOT/'sdk/backend/live/sv_scalar_setters.cpp').read_text(encoding='utf-8'))
        check('raw acoustic algorithm removed','SV_VA_TRACK_PREPARE_REF_UNDO' not in code and 'SV_VA_TRACK_COMMIT_REF_UNDO' not in code and not re.search(r'\*reinterpret_cast<(?:float|int32_t)\*>\(r \+ SV_REF_VOICE_',code))
        import pefile
        report['exports']={}
        for relative in ('adapter/dwmapi.dll','sdk/lib/sv_mock.dll'):
            def pe_identity(path):
                with pefile.PE(str(path)) as binary:
                    return sorted((s.name.decode('ascii') if s.name else '',s.ordinal,s.forwarder.decode('ascii') if s.forwarder else '') for s in binary.DIRECTORY_ENTRY_EXPORT.symbols),sorted(entry.dll.decode('ascii').lower() for entry in binary.DIRECTORY_ENTRY_IMPORT)
            old_exports,old_imports=pe_identity(before/relative);current_exports,current_imports=pe_identity(ROOT/relative)
            same('actual exports retained '+relative,current_exports,old_exports);same('import DLL dependencies retained '+relative,current_imports,old_imports)
            report['exports'][relative]={'sha256':sha(ROOT/relative),'count':len(current_exports)}
        if args.restored_voices:
            final=args.restored_voices.resolve();read=load(final/'report.json')
            check('final reader completed',read['status']=='passed' and not read.get('cleanup_failure') and not read.get('cleanup_unavailable') and read['pid']==runner['pid'] and read['identity']==runner['identity'])
            check('final reader executed owner',sha(final/'tool.py')==sha(ROOT/'tools/probe_voice_state.py') and read['ownership']==runner['ownership'] and read['helper_build']==runner['helper_build'])
            same('final reader same unchanged fixture',read['fixture'],runner['fixture'])
            check('final reader canonical mode only',read['sdk_voice'] is False)
            same('three final native steps',len(read['steps']),3)
            same('five final static contracts',len(read['static_evidence']),5)
            reader_contracts={}
            for item in read['static_evidence']:
                evidence=load(item['path']);start,end=int(evidence['va'],16),int(evidence['end_va'],16)
                check('retained final static '+evidence['label'],sha(item['path'])==item['sha256'] and bytes.fromhex(evidence['bytes_hex'])==image(start,end-start))
                check('distinct final static '+evidence['label'],evidence['label'] not in reader_contracts)
                reader_contracts[evidence['label']]={'label':evidence['label'],'address':start,'hex':evidence['bytes_hex']}
            captured=[]
            for t,track in enumerate(baseline):
                item={k:copy.deepcopy(v) for k,v in track.items() if k!='mixer'}
                for ref in item['refs']:ref.pop('database')
                captured.append(item)
            for step in read['steps']:
                value=load(step['output']);q=load(step['request'])
                check('final native artifacts '+step['label'],sha(step['request'])==step['request_sha256'] and sha(step['output'])==step['output_sha256'] and step['driver_exit']==0 and step['driver_stdout'].endswith('unload terminal 1\n'))
                check('final native read/lifecycle '+step['label'],q['action'] in ('read','finish') and value['status']==value['setupStatus']==value['cleanupStatus']==0 and value['snapshotValid'] and value['guiBefore']==value['guiAfter'] in gui)
                check('final native identity '+step['label'],value['pid']==runner['pid'] and value['worker']!=value['guiBefore'] and q['voiceState'] and not q['sdkVoice'] and Path(q['expectedPath']).resolve()==Path(runner['fixture']['path']).resolve())
                same('final captured before '+step['label'],value['before']['tracks'],captured);same('final captured after '+step['label'],value['after']['tracks'],captured)
                check('final loaded contract count '+step['label'],len(q['ranges'])==len(value['loadedByteChecks'])==5)
                same('final loaded complete contracts '+step['label'],sorted(q['ranges'],key=lambda x:x['label']),sorted(reader_contracts.values(),key=lambda x:x['label']))
                for expected_range,actual_range in zip(q['ranges'],value['loadedByteChecks']):
                    start=expected_range['address']-0x140000000;body=bytes.fromhex(expected_range['hex']);check('final loaded '+expected_range['label'],actual_range['match'] and actual_range['actualHex']==expected_range['hex'] and raw[start:start+len(body)]==body)
            last=load(read['steps'][-1]['output']);check('final reader inactive',last['after']['sessionActive'] is False)
            expected_voices=[]
            for t,track in enumerate(saved['tracks']):
                voices=[]
                for r,file_ref in enumerate([track['mainRef']]+track['groups']):
                    voice=baseline[t]['refs'][r]['voiceState'];item={'vocalModeParams':file_ref['voice'].get('vocalModeParams',{}),'singers':voice['singers'],'spacing':number(voice['floatBits'][6])}
                    for key,encoded in zip(('paramLoudness','paramTension','paramBreathiness','paramGender','paramToneShift','consonantStrength'),voice['floatBits']):
                        scalar=number(encoded)
                        if not math.isnan(scalar):item[key]=scalar
                    voices.append(item)
                expected_voices.append(voices)
            same('one final full official collection',len(read['official']),1)
            entry=read['official'][0];check('final official retained',sha(entry['path'])==entry['sha256']);same('all42 final official voices/mode params',load(entry['path']),expected_voices)
            seen=[];live_handles={}
            for i,call in enumerate(read['calls']):
                frame=json.loads(call['response']);q=call['request'];params=q['params'];value=frame['result']
                check(f'finalRPC{i} envelope',call['http_status']==200 and q['id']==frame['id'] and not call.get('failure') and 'error' not in frame)
                if q['method']=='bridge.free':check(f'finalRPC{i} free',params['handle'] in live_handles);del live_handles[params['handle']];continue
                if q['method']!='bridge.call':check(f'finalRPC{i} permitted method',q['method'] in ('sv_get_project_info','session.status'));continue
                method=params['method'];owner0=live_handles.get(params.get('handle'));arguments=params['args'];made=None
                if method=='getProject':made=('Project',None)
                elif method=='getTrack':check(f'finalRPC{i} Track parent',owner0==('Project',None));made=('Track',arguments[0]-1)
                elif method=='getGroupReference':check(f'finalRPC{i} Ref parent',owner0 is not None and owner0[0]=='Track');made=('Ref',(owner0[1],arguments[0]-1))
                elif method=='getVoice':
                    check(f'finalRPC{i} Voice parent',owner0 is not None and owner0[0]=='Ref' and not arguments);t,r=owner0[1];same(f'finalRPC{i} file voice',value,expected_voices[t][r]);seen.append((t,r))
                elif method=='getNumTracks':same(f'finalRPC{i} Track count',value,len(saved['tracks']))
                elif method=='getName':same(f'finalRPC{i} Track name',value,saved['tracks'][owner0[1]]['name'])
                elif method=='getNumGroups':same(f'finalRPC{i} Ref count',value,len(expected_voices[owner0[1]]))
                else:check(f'finalRPC{i} allowed getter',False)
                if made:check(f'finalRPC{i} fresh handle',value['__handle__'] not in live_handles);live_handles[value['__handle__']]=made
            same('all42 final native owners',seen,[(t,r) for t,voices in enumerate(expected_voices) for r in range(len(voices))]);check('final handles released',not live_handles)
            check('final reader survival',read['host_after_cleanup']=={'alive':True,'exit_code':None} and not any('probe_track_removal_native' in p.lower() for p in read['module_paths']))
            report['counts']['final_official_voices']=len(seen)
        if args.checkpoint:
            cp=load(args.checkpoint);check('saved IDA implementation notes',cp['status']=='saved_and_readback_passed' and cp['readback_count']==5 and sha(cp['idb_path'])==cp['idb_sha256'] and sha(cp['notes_path'])==cp['notes_sha256'])
        if args.sources:
            for row in load(args.sources/'manifest.json'):check('final source '+row['path'],sha(args.sources/row['path'])==sha(ROOT/row['path'])==row['sha256'])
        report['status']='passed_sample_setters'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        (out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'status':report['status'],'checks':len(report['checks']),'counts':report['counts']}))


if __name__=='__main__':main()
