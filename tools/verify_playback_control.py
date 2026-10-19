"""Independently replay actual C transport requests/raw snapshots, no host calls."""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import struct
from audit_c_abi_ida import without_comments
from verify_track_removal_native import function_tokens
from verify_model_scalars import compare_scalar_consumers,compare_scalar_abi,drop_guard_tokens

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/playback-v1';BASE=0x140000000
def load(path):return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def bits(value):return struct.unpack('<Q',struct.pack('<d',value))[0]
def number(value):return struct.unpack('<d',struct.pack('<Q',value))[0]
def history(state):return {k:v for k,v in state['history'].items() if k!='windowTitle'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--reuse-current',action='store_true',help='Require current Playback wrappers, dependencies and equivalent shared seek owner')
    a=p.parse_args();live=a.live.resolve();out=a.out.resolve()
    assert live.is_relative_to(BATCH) and out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    report={'status':'incomplete','checks':[],'inputs':[],
            'limits':['Raw requests/worker and GUI snapshots, loaded code, source/file read proof and restoration. No audio waveform, pixels, every callback or universal object lifetime proof.',
                      'Live loop0/pauseBehavior0 and mode0; wrapper reuse inferred from actual input/output plus byte-checked native branch. No independent constructor/destructor invocation or free-count proof.']}
    def check(label,value):report['checks'].append({'label':label,'passed':bool(value)});assert value,label
    def retained(path):report['inputs'].append({'path':str(path),'sha256':sha(path)});return load(path)
    try:
        row=retained(live/'report.json');bracket_mode=row.get('mode')=='head-bracket'
        if a.reuse_current:
            frozen=BATCH/'control-live-final-sources-v2'
            manifest={entry['path']:entry['sha256'] for entry in retained(frozen/'manifest.json')}
            selected={
                'sdk/backend/live/sv_live.c':['playback_read_main','sv_playback_get_status','sv_playback_get_playhead','sv_playback_seek','sv_playback_play','sv_playback_pause'],
                'sdk/backend/live/sv_scalar_setters.cpp':['playback_virtual_method','playback_position_method','playback_seek_ready','playback_root_link','playback_root',
                    'playback_stream_control_ready','playback_audio_init_ready','playback_sample_target_ready','playback_loop_seconds','playback_channels',
                    'playback_control_ready','playback_control_main','host_playback_control','set_values','host_set_values'],
                'sdk/backend/live/sv_cores.c':['session_wire_gui','session_begin_gui','session_finish_gui','session_call_main','session_call'],
                'sdk/backend/live/sv_layout.h':['sv_memory_readable','sv_is_host_object','sv_playback_head_dependencies_readable','sv_playback_sample_getter_readable'],
            }
            for path in [*selected,'sdk/include/sv_sdk.h','sdk/backend/live/sv_thunk_tables.c']:
                check('frozen compiled Playback source '+path,sha(frozen/path)==manifest[path])
            def same(label,actual,wanted):check(label,actual==wanted)
            compare_scalar_consumers(frozen,selected,same)
            for relative,kind,name in (
                ('sdk/backend/live/sv_live.c','enum','PlaybackReadOperation'),('sdk/backend/live/sv_live.c','struct','PlaybackRead'),
                ('sdk/backend/live/sv_scalar_setters.cpp','struct','PlaybackControlCall'),
            ):
                pattern=(r'typedef\s+'+kind+r'\s*\{[^}]*\}\s*'+name+r'\s*;' if relative.endswith('.c') else kind+r' '+name+r'\s*\{[^}]*\}\s*;')
                def aggregate(path):return re.search(pattern,without_comments(path.read_text()),re.S).group().split()
                same('Playback callback layout '+name,aggregate(ROOT/relative),aggregate(frozen/relative))
            relative='sdk/backend/live/sv_scalar_setters.cpp'
            for kind,name in (('class','SessionFinish'),('struct','HostSetter')):
                def aggregate(path):return re.search(kind+r' '+name+r'\s*\{.*?\n\};',without_comments(path.read_text()),re.S).group().split()
                same('Playback session/default owner '+name,aggregate(ROOT/relative),aggregate(frozen/relative))
            def seek_owner(path):
                tokens=function_tokens(path,'set_main')
                # Playback guards remain intact. Only the new TimeAxis guard
                # is unreachable for this fixed Playback receiver/method.
                drop_guard_tokens(tokens,'if (type == SV_TD_TIMEAXIS && call.method &&')
                return ' '.join(tokens).replace('! sv_thunk_arity_known_accepts ( entry , call . count )','entry - > arity ! = call . count')
            same('reachable current seek owner',seek_owner(ROOT/relative),seek_owner(frozen/relative))
            compare_scalar_abi(frozen,set(function_tokens(frozen/relative,'set_main')),same)
            # The earlier seek capture predates moving the getter guard into
            # the shared header. Its paused prefix is unchanged; the added
            # concrete-sample span check is on the active branch only.
            prior=BATCH/'seek-live-final-sources-v1'
            prior_manifest={entry['path']:entry['sha256'] for entry in retained(prior/'manifest.json')}
            for path in ('sdk/backend/live/sv_live.c','sdk/backend/live/sv_scalar_setters.cpp','sdk/backend/live/sv_layout.h'):
                check('prior seek compiled source '+path,sha(prior/path)==prior_manifest[path])
            same('prior seek owner still applicable',seek_owner(ROOT/relative),seek_owner(prior/relative))
            old_read=function_tokens(prior/'sdk/backend/live/sv_live.c','playback_read_main')
            old_read=['sv_playback_head_dependencies_readable' if token=='playback_head_dependencies_readable' else token for token in old_read]
            same('prior seek reader helper rename only',function_tokens(ROOT/'sdk/backend/live/sv_live.c','playback_read_main'),old_read)
            old_head=' '.join(function_tokens(prior/'sdk/backend/live/sv_live.c','playback_head_dependencies_readable'))
            old_head=old_head.replace('playback_head_dependencies_readable (','sv_playback_head_dependencies_readable (',1).replace('const char * bytes = playback ;','const char * bytes = ( const char * ) playback ;',1)
            current_head=' '.join(function_tokens(ROOT/'sdk/backend/live/sv_layout.h','sv_playback_head_dependencies_readable'))
            stop='SV_PLAYBACK_STATE_NATIVE_PAUSED ) return true ;'
            check('paused prefix present in both guard versions',stop in old_head and stop in current_head)
            same('prior paused getter guard equivalent',current_head.split(stop)[0],old_head.split(stop)[0])
            note=retained(ROOT/'captures/revalidation-20261018/note-text-setters-v1/current-reuse-final-v2-20261019/report.json')
            check('current shared invoker accepted',note['status']=='passed' and all(entry['passed'] for entry in note['checks']))
            representative=retained(note['current_representative']['path'])
            check('accepted representative hash',sha(note['current_representative']['path'])==note['current_representative']['sha256'])
            same('same accepted typed invoker',sha(ROOT/'sdk/backend/live/sv_thunk.c'),representative['product_sources']['sdk/backend/live/sv_thunk.c'])
            tables=retained(ROOT/'captures/thunk-tables.json');arities=retained(ROOT/'captures/thunk-arities.json')
            old=(frozen/'sdk/backend/live/sv_thunk_tables.c').read_text();current=(ROOT/'sdk/backend/live/sv_thunk_tables.c').read_text()
            for name,count in (('PlaybackControl.seek',1),('PlaybackControl.getStatus',0),('PlaybackControl.getPlayhead',0),('PlaybackControl.play',0),('PlaybackControl.pause',0)):
                original=re.search(r'\{ "'+name+r'", (0x[0-9a-f]+)ULL, '+str(count)+r', NULL \}',old)
                check('original fixed Playback catalogue '+name,original is not None)
                same('same Playback table '+name,tables[name],original[1]);same('fixed Playback arity '+name,arities[name],count)
                check('current fixed Playback catalogue '+name,re.search(r'\{ "'+name+r'", '+original[1]+r'ULL, '+str(count)+', '+str(count)+r', NULL \}',current) is not None)
            report['applicability_tool']={'path':'tools/verify_model_scalars.py','sha256':sha(ROOT/'tools/verify_model_scalars.py')}
            report['reuse_limits']=['Exact current Playback wrappers/read/control/dependency/session paths match the retained compiled implementation. Seek owner only differs by unreachable TimeAxis guard and equivalent fixed1 arity admission.',
                'Retained stopped/active head, seek, loop0 play/pause behavior0 and chosen consumer-state observations only. No new audio waveform, every callback, painting, other loop/pause modes or universal lifetime claim.']
        check('closed controller',row['status']==('passed_actual_c_head_bracket_scoped' if bracket_mode else 'passed_actual_c_playback_control_scoped') and row['restored'] is True and row['pending_remote_completion'] is False)
        owner=retained(row['ownership']['path']);check('ownership hash',sha(row['ownership']['path'])==row['ownership']['sha256'])
        check('same detached owned host',owner['status']=='deployed_and_open_readback_passed' and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP' and row['pid']==owner['new_pid'] and row['identity']==owner['after'])
        reads=retained(row['reads']['path']);gate=retained(row['read_gate']['path'])
        check('fresh independent reader proof',sha(row['reads']['path'])==row['reads']['sha256'] and sha(row['read_gate']['path'])==row['read_gate']['sha256'] and gate['status']=='passed_raw_playback_read_replay' and not gate['pending'] and reads['pid']==row['pid'] and reads['creation_filetime']==row['creation_filetime'] and reads['pending_remote_completion'] is False)
        for entry in gate['inputs']:check('retained independent reader input '+entry['path'],sha(entry['path'])==entry['sha256'])
        original=retained(reads['steps'][0]['output'])['before']['tracks']
        fixture=retained(owner['fixture']['copy'])
        for key in ('source','copy'):check('unmodified fixture '+key,sha(owner['fixture'][key])==owner['fixture']['sha256'])
        helper=retained(row['helper_build']['path']);check('helper proof hash',sha(row['helper_build']['path'])==row['helper_build']['sha256'] and helper['status']=='passed' and helper['features']==['playback'])
        for entry in helper['sources']+helper['outputs']:check('frozen helper '+entry['path'],sha(entry.get('snapshot',entry['path']))==entry['sha256'])
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();check('authority image',hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        expected_ranges={}
        for entry in row['static_evidence']:
            source=retained(entry['path']);check('static input '+entry['path'],sha(entry['path'])==entry['sha256'])
            if 'regions' in source:
                for part in source['regions']:expected_ranges[part['address']]=part['hex']
            elif 'tables' in source:
                for part in source['tables']:expected_ranges[int(part['va'],16)]=part['bytes_hex']
            else:expected_ranges[int(source['va'],16)]=source['bytes_hex']
        check('full init/control range coverage',len(expected_ranges)==35 and {0x140AB6D20,0x140AB7370,0x140AB7260,0x140AB7910,0x140AB71C0,0x140B52C20,0x140B3EEE0,0x140B45500,0x140E6BCA0,0x140E6BC20,0x140E5EE60}.issubset(expected_ranges))
        for address,value in expected_ranges.items():check('original input bytes '+hex(address),bytes.fromhex(value)==image[address-BASE:address-BASE+len(bytes.fromhex(value))])
        steps=[];labels=[]
        for step in row['steps']:
            q=retained(step['request']);value=retained(step['output']);label=step['label'];labels.append(label)
            check(label+' raw hashes',sha(step['request'])==step['request_sha256'] and sha(step['output'])==step['output_sha256'])
            check(label+' terminal remote/unload',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check(label+' worker and GUI',value['pid']==row['pid'] and value['worker']!=value['guiBefore']==value['guiAfter'] and value['snapshotValid'] is True and value['setupStatus']==value['cleanupStatus']==0)
            check(label+' only authorized fixture',q['expectedPath']==owner['fixture']['copy'] and q['argument']=='project' and q['index']==0 and all(q[k] is True for k in ('extended','voiceState','localDatabase','playbackRead','playbackObservation','playbackTransportRead','playbackInitRead')))
            check(label+' exact authority ranges',{part['address']:part['hex'] for part in q['ranges']}==expected_ranges and len(value['loadedByteChecks'])==35)
            for requested,observed in zip(q['ranges'],value['loadedByteChecks']):check(label+' loaded '+requested['label'],observed['match'] is True and observed['actualHex']==expected_ranges[requested['address']])
            for side in ('before','after'):
                state=value[side];raw=state['playbackRead'];transport=state['playbackTransport'];init=transport['init']
                check(label+' '+side+' file main UUIDs',[t['refs'][0]['uuid'] for t in state['tracks']]==[t['mainGroup']['uuid'] for t in fixture['tracks']])
                check(label+' '+side+' live config',transport['loop']==transport['pauseBehavior']==0 and raw['rate']==48000 and transport['outputRate']==44100 and transport['outputBlock']==441 and transport['layoutSelector']==0x20000011)
                check(label+' '+side+' independent file track count',struct.unpack('<i',bytes.fromhex(init['projectTrackCountHex']))[0]==init['projectTrackCount']==len(fixture['tracks'])==11)
                check(label+' '+side+' source identity',init['sample']==raw['sampleInterface'] and init['sampleSource']==init['stream']==raw['stream'] and init['sampleInit']==0x140AB71C0 and init['streamInit']==0x140B52C20)
                if transport['wrapper']:
                    ratio=48000/44100
                    check(label+' '+side+' concrete wrapper identity',transport['wrapperVtable']==0x1415B7E70 and transport['wrapperSource']==raw['sampleInterface'] and transport['wrapperInit']==0x140E5EE60 and transport['wrapperChannels']==transport['outputChannels']==2)
                    check(label+' '+side+' native ratio double',transport['wrapperRatioBits']==bits(ratio))
                    check(label+' '+side+' third-argument rate propagation',init['sourceInitRateBits']==bits(ratio*44100))
            steps.append((label,q,value))
        if bracket_mode:
            check('complete focused read sequence',labels==['baseline','bracket-play','bracket-read-0','bracket-read-1','bracket-read-2','bracket-pause','bracket-restored'])
            base_history=history(steps[0][2]['before']);brackets=0;advanced=False
            for label,q,value in steps:
                check(label+' complete file-backed model retained',value['before']['tracks']==value['after']['tracks']==original)
                if label!='bracket-restored':check(label+' history unchanged',history(value['before'])==history(value['after'])==base_history)
                for side in ('before','after'):
                    raw=value[side]['playbackRead']
                    if raw['rawStatus']==0:
                        brackets+=1;head=number(raw['sdkHeadBits']);lo=raw['headSamplesBefore'];hi=raw['headSamplesAfter']
                        check(label+' '+side+' source getter original bytes',raw['sampleMethod']==0x140AB7200 and bytes.fromhex(raw['sampleMethodHex'])==image[0xAB7200:0xAB7200+16])
                        check(label+' '+side+' bracketed native/C domain',raw['headSampleBracketReadable'] is True and raw['sdkStatus']==1 and raw['override']==0 and raw['rate']==48000 and 0<=lo<=hi)
                        check(label+' '+side+' independent moving-counter oracle',math.isfinite(head) and lo/48000<=head<=hi/48000)
                        advanced=advanced or head>0
                if q['action']=='control':
                    call=value['playbackControl'];operation=q['playbackControl']['operation']
                    check(label+' actual C control retained',call['operation']==operation and call['target']=='valid' and call['called'] is True and call['completed'] is True and call['thread']==value['worker'] and call['status']==value['status']==0 and call['activeBefore'] is False and call['activeAfter'] is False and call['commitsAfter']-call['commitsBefore']==1)
            check('eight active bracket observations',brackets==8 and advanced)
            final=steps[-1][2];check('native restoration after focused read',all(final[side]['history']['count']==final[side]['history']['cursor']==0 and final[side]['playbackRead']['rawStatus']==4 and final[side]['playbackRead']['sdkHeadBits']==0 for side in ('before','after')))
            calls=[json.loads(line) for line in (live/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
            for entry in calls:
                frame=json.loads(entry['response']);check('focused RPC frame '+str(entry['request']['id']),entry['http_status']==200 and frame.get('id')==entry['request']['id'] and 'error' not in frame)
            opens=[entry for entry in calls if entry['request']['method']=='ui.open_project'];check('focused internal restoration',len(opens)==1 and opens[0]['request']['params']['path']==owner['fixture']['copy'])
            sessions=[json.loads(entry['response'])['result'] for entry in calls if entry['request']['method']=='session.status'];check('focused final inactive',sessions[-1]['active'] is False)
            report.update(status='passed_actual_c_head_counter_brackets',steps=len(steps),active_brackets=brackets)
            print(json.dumps({'status':report['status'],'checks':len(report['checks']),'steps':len(steps),'active_brackets':brackets}))
            return
        check('complete prefix',labels[:8]==['baseline','play-null','play-wrong','pause-null','pause-wrong','paused-noop','explicit-paused-noop','seed'])
        check('complete suffix',labels[-8:]==['ordinary-stop-to-start','repeated-pause-noop','explicit-wrapper-reuse','explicit-stop-to-start','undo-seed','redo-seed','restore-seed','final-restored-read'])
        check('one first play and bounded read observations',labels[8]=='cold-new-wrapper' and len(labels[9:-8]) in range(1,13) and all(label=='playing-read-'+str(i) for i,label in enumerate(labels[9:-8])))
        baseline=steps[0][2];check('baseline matches independent read raw',baseline['before']['tracks']==baseline['after']['tracks']==original)
        check('fresh stopped/no wrapper',baseline['before']['playbackRead']['rawStatus']==4 and baseline['before']['playbackRead']['sdkHeadBits']==0 and baseline['before']['playbackTransport']['wrapper']==0)
        seed=row['seed'];expected=copy.deepcopy(original);source=original[seed['track']]['refs'][seed['ref']]
        check('seed belongs to file-backed model',source['uuid']==seed['uuid'] and source['notes'][seed['note']]['pitch']==seed['old_pitch'] and seed['new_pitch']==seed['old_pitch']+1)
        for track in expected:
            for ref in track['refs']:
                if ref['uuid']==source['uuid']:ref['notes'][seed['note']]['pitch']=seed['new_pitch']
        seed_value=steps[7][2];seed_history=history(seed_value['after'])
        check('actual Note action seed',steps[7][1]['action']=='seed' and seed_value['status']==0 and seed_value['before']['tracks']==original and seed_value['after']['tracks']==expected and [seed_history[k] for k in ('count','cursor','nextTransaction')]==[1,1,0])
        base_history=history(baseline['before']);counts={'play':0,'pause':0,'refused':0,'no_op':0,'changed':0};wrapper=None
        for i,(label,q,value) in enumerate(steps):
            if q['action']!='control':continue
            call=value['playbackControl'];control=q['playbackControl'];operation=control['operation'];counts[operation]+=1
            refusal=control['target']!='valid';no_op=label in ('paused-noop','explicit-paused-noop','repeated-pause-noop')
            expected_status=-2 if control['target']=='null' else -3 if control['target']=='wrong' else 0
            counts['refused' if refusal else 'no_op' if no_op else 'changed']+=1
            check(label+' actual C arguments and result',call['operation']==operation and call['target']==control['target'] and call['called'] is True and call['completed'] is True and call['thread']==value['worker'] and call['status']==value['status']==expected_status and call['tickAfter']>=call['tickBefore'])
            check(label+' explicit retention',call['activeBefore']==call['activeAfter']==q['explicit'])
            check(label+' implicit finish domain',call['commitsAfter']-call['commitsBefore']==int(not refusal and not no_op and not q['explicit']))
            if control['cold']:check(label+' cold admission',call['coldResetStatus']==0 and call['envBefore']==0 and bool(call['envAfter'])==(not refusal and not no_op))
            wanted=original if i<7 else expected;h=base_history if i<7 else seed_history
            check(label+' all captured model/history retained',all(value[side]['tracks']==wanted and history(value[side])==h for side in ('before','after')))
            if not refusal:
                playing=operation=='play';after=value['after']['playbackRead']
                check(label+' native/C statuses',[after['rawStatus'],after['sdkStatus'],call['statusAfter']]==([0,1,1] if playing else [4,0,0]))
                if not playing:check(label+' stopped head restored',all(after[key]==0 for key in ('sdkHeadBits','startBits','pausedBits')))
                if label=='cold-new-wrapper':
                    wrapper=value['after']['playbackTransport']['wrapper'];check('new wrapper created by C play',value['before']['playbackTransport']['wrapper']==0 and wrapper!=0)
                if label=='explicit-wrapper-reuse':check('existing native wrapper reused',value['before']['playbackTransport']['wrapper']==value['after']['playbackTransport']['wrapper']==wrapper)
        active=[value for label,q,value in steps if label.startswith('playing-read-')]
        check('actual playing readback advanced',any(value['after']['playbackRead']['rawStatus']==0 and value['after']['playbackRead']['sdkStatus']==1 and math.isfinite(number(value['after']['playbackRead']['sdkHeadBits'])) and number(value['after']['playbackRead']['sdkHeadBits'])>0 for value in active))
        for value in active:check('playing preserves seeded action/model',all(value[side]['tracks']==expected and history(value[side])==seed_history for side in ('before','after')))
        for label,action,wanted,cursor in (('undo-seed','undo',original,0),('redo-seed','redo',expected,1),('restore-seed','undo',original,0)):
            _,q,value=next(step for step in steps if step[0]==label)
            check(label+' original C history action',q['action']==action and value['status']==0 and value['after']['tracks']==wanted and value['after']['history']['count']==1 and value['after']['history']['cursor']==cursor)
        final=steps[-1][2];check('native reopen complete captured restoration',all(final[side]['tracks']==original and final[side]['history']['count']==final[side]['history']['cursor']==0 and final[side]['playbackRead']['rawStatus']==4 and final[side]['playbackRead']['sdkHeadBits']==0 for side in ('before','after')))
        calls=[json.loads(line) for line in (live/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        for entry in calls:
            frame=json.loads(entry['response']);check('RPC frame '+str(entry['request']['id']),entry['http_status']==200 and frame.get('id')==entry['request']['id'] and 'error' not in frame)
        opens=[entry for entry in calls if entry['request']['method']=='ui.open_project'];check('one verified internal restoration',len(opens)==1 and opens[0]['request']['params']['path']==owner['fixture']['copy'])
        sessions=[json.loads(entry['response'])['result'] for entry in calls if entry['request']['method']=='session.status'];check('final session inactive',sessions[-1]['active'] is False)
        check('eleven C controls',counts=={'play':4,'pause':7,'refused':4,'no_op':3,'changed':4})
        report.update(status='passed_actual_c_control_raw_replay',counts=counts,steps=len(steps),wrapper=wrapper)
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:(out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'checks':len(report['checks']),'counts':counts,'steps':len(steps)}))

if __name__=='__main__':main()
