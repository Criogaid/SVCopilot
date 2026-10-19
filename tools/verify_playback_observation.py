"""Independently replay raw seek consumer snapshots and saved-file time math."""
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import struct

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/playback-v1'
BASE=0x140000000
def load(path):return json.loads(Path(path).read_bytes())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def number(raw):return struct.unpack('<d',struct.pack('<Q',raw))[0]
def bits(value):return struct.unpack('<Q',struct.pack('<d',value))[0]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--artifact',type=Path,help='Archived deployed DLL for historical replay; excludes current installed-file checks')
    a=p.parse_args();live,out=a.live.resolve(),a.out.resolve()
    assert live.is_relative_to(BATCH) and out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','checks':[],'inputs':[], 'callback_entry_exit_verified':False,'paint_verified':False,
            'limits':['Paused single160BPM sample, chosen exact positions. Actual consumer state only; callback entry/exit and pixels unobserved.',
                      'Absolute display clock epoch and opaque meter padding have no asserted meaning.']}
    def check(label,value):
        report['checks'].append({'label':label,'passed':bool(value)});assert value,label
    def retained(path):report['inputs'].append({'path':str(path),'sha256':sha(path)});return load(path)
    try:
        row=retained(live/'report.json');mode=row['mode']
        is_seek=mode=='seek';init_read=mode=='init-read';transport_read=mode in ('transport-read','init-read')
        check('known mode',mode in ('read','seek','transport-read','init-read'))
        wanted_status='passed_transport_dependency_read_gate' if transport_read else 'passed_seek_consumer_state_live_callbacks_unobserved' if is_seek else 'passed_seek_observer_read_gate'
        check('closed controller',row['restored'] and row['pending_remote_completion'] is False and row['status']==wanted_status)
        owner=retained(row['ownership']['path']);check('ownership hash',sha(row['ownership']['path'])==row['ownership']['sha256'])
        check('same detached host',owner['status']=='deployed_and_open_readback_passed' and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP' and row['pid']==owner['new_pid'] and row['identity']==owner['after'])
        for key in ('source','copy'):check('fixture hash '+key,sha(owner['fixture'][key])==owner['fixture']['sha256'])
        artifact=ROOT/'adapter/dwmapi.dll'
        if a.artifact:
            artifact=a.artifact.resolve()
            check('historical deployed artifact',artifact.is_relative_to(ROOT/'captures') and sha(artifact)==owner['installed_after_sha256'])
            report['limits'].append('Historical artifact supplied: original loaded-byte/identity evidence is replayed; current process/DLL is observed separately.')
        elif 'deployed_artifact' in row:
            artifact=Path(row['deployed_artifact']['path'])
            check('captured owned deployed artifact',transport_read and artifact.is_relative_to(ROOT/'captures') and sha(artifact)==row['deployed_artifact']['sha256']==owner['installed_after_sha256'])
        for path in ((artifact,) if a.artifact else (artifact,Path(owner['after']['path']).with_name('dwmapi.dll'))):check('DLL '+str(path),sha(path)==owner['installed_after_sha256'])
        fixture=retained(owner['fixture']['copy']);tempos=fixture['time']['tempo'];meters=fixture['time']['meter']
        check('independent sample time domain',len(tempos)==len(meters)==1 and tempos[0]['position']==meters[0]['index']==0 and tempos[0]['bpm']==160 and fixture['time']['startTimeSeconds']==0)
        original=number(row['original_head_bits'])
        prior=retained(BATCH/'seek-live-v2/report.json')
        check('same exact FILETIME',row['creation_filetime']==prior['creation_filetime'])
        fileproof=retained(BATCH/'seek-live-replay-v1/report.json')
        check('prior independent saved-file/read chain',fileproof['status']=='passed_seek_raw_replay_callback_observation_pending' and all(c['passed'] for c in fileproof['checks']))
        for item in fileproof['inputs']:check('retained prior chain '+item['path'],sha(item['path'])==item['sha256'])
        baseline=retained(prior['steps'][-1]['output'])['after']['tracks']
        if is_seek:
            gate=retained(row['read_gate']['path']);check('read gate hash',sha(row['read_gate']['path'])==row['read_gate']['sha256'])
            check('independent readonly gate',gate['status']=='passed_seek_observer_raw_read_gate' and all(c['passed'] for c in gate['checks']))
            for item in gate['inputs']:check('retained read gate '+item['path'],sha(item['path'])==item['sha256'])
        helper=retained(row['helper_build']['path']);check('helper report hash',sha(row['helper_build']['path'])==row['helper_build']['sha256'])
        check('helper actually built',helper['status']=='passed' and helper['features']==['playback'])
        for item in helper['sources']+helper['outputs']:check('helper frozen '+item['path'],sha(item.get('snapshot',item['path']))==item['sha256'])
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authority image',hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        expected_ranges={}
        for item in row['static_evidence']:
            source=retained(item['path']);check('static file hash '+item['path'],sha(item['path'])==item['sha256'])
            if 'regions' in source:
                for region in source['regions']:expected_ranges[region['address']]=region['hex']
            elif 'tables' in source:
                for table in source['tables']:expected_ranges[int(table['va'],16)]=table['bytes_hex']
            else:expected_ranges[int(source['va'],16)]=source['bytes_hex']
        range_count=35 if init_read else 29 if transport_read else 26
        essentials={0x140AB6D20,0x140AB7370,0x140AB7260,0x140D9A920,0x140E6BCA0,0x140E6BC20,0x140E5EE60,0x141595D00,0x1415B7E70} if transport_read else {0x140B94F90,0x140D9B120,0x140D99CE0,0x140A80B10,0x140DAB1F0,0x140A7AE30,0x140CCDA90,0x140CCDDA0}
        if init_read:essentials|={0x140AB71C0,0x140B52C20,0x140B3EEE0,0x140B45500,0x141595860,0x141595A48}
        check('all essential loaded ranges',len(expected_ranges)==range_count and essentials.issubset(expected_ranges))
        for address,hexdata in expected_ranges.items():check('source image '+hex(address),bytes.fromhex(hexdata)==image[address-BASE:address-BASE+len(bytes.fromhex(hexdata))])
        expected_labels=['baseline','ordinary','equal','explicit','negative','restore','final-read'] if is_seek else ['baseline','idle-read','final-read']
        check('complete action sequence',[s['label'] for s in row['steps']]==expected_labels)
        original_state=retained(row['steps'][0]['output'])['before'];initial_observation=original_state['playbackObservation']
        first_clock=None;initial_list_ids=None;initial_panel=None
        def observe(label,state,seconds):
            nonlocal first_clock,initial_list_ids,initial_panel
            check(label+' complete captured model',state['tracks']==baseline)
            check(label+' main UUID file oracle',all(t['refs'][0]['uuid']==saved['mainGroup']['uuid'] for t,saved in zip(state['tracks'],fixture['tracks'])))
            check(label+' history untouched',{k:v for k,v in state['history'].items() if k!='windowTitle'}=={k:v for k,v in original_state['history'].items() if k!='windowTitle'})
            raw=state['playbackRead'];obs=state['playbackObservation']
            check(label+' paused/type identity',raw['rawStatus']==4 and raw['override']==0 and obs['playback']==raw['object']==obs['document']+0xE8 and obs['document']==state['history']['document'] and obs['project']==initial_observation['project'])
            check(label+' exact C/cache heads',all(raw[k]==bits(seconds) for k in ('sdkHeadBits','startBits','pausedBits')))
            check(label+' independent four sample counters',raw['rate']==48000 and all(raw[k]==math.trunc(seconds*48000) for k in ('samplePosition','streamPosition','sourceResetPosition','positionResetPosition')))
            expected_blick=int(Fraction.from_float(seconds)*Fraction(str(tempos[0]['bpm']))*705600000/60)
            check(label+' independently integrated file blick',obs['lastSeekBlick']==expected_blick)
            check(label+' three stable registry vectors',[v['address'] for v in obs['lists']]==[0x14191DB58,0x14191DB40,0x14191DB88] and all(v['stable'] and v['begin']<=v['end']<=v['capacity'] and (v['end']-v['begin'])//8==len(v['rows']) for v in obs['lists']))
            ids=[[(r['receiver'],r['vtable'],r['callback'],r['locator']) for r in v['rows']] for v in obs['lists']]
            if initial_list_ids is None:initial_list_ids=ids
            check(label+' listener identities retained',ids==initial_list_ids)
            main=[r for v in obs['lists'] for r in v['rows'] if r['vtable']==0x14158DC40]
            ui=[r for v in obs['lists'] for r in v['rows'] if r['vtable']==0x1415B6E78]
            check(label+' actual main/UI receivers',len(main)==len(ui)==obs['mainListenerCount']==obs['uiListenerCount']==1)
            for receiver,offset,callback in ((main[0],0x40,0x140A80B10),(ui[0],0x278,0x140DAB1F0)):
                col=bytes.fromhex(receiver['locatorHex']);words=struct.unpack('<6I',col)
                check(label+' actual COL '+hex(offset),col==image[receiver['locator']-BASE:receiver['locator']-BASE+24] and words[0]==1 and words[1]==offset==receiver['completeOffset'] and BASE+words[5]==receiver['locator'] and BASE+words[3]==receiver['typeDescriptor'] and receiver['receiver']-offset==receiver['completeObject'] and receiver['callback']==callback)
            check(label+' first receiver same document',main[0]['completeObject']==obs['document'])
            panel=ui[0]['timeDisplay'];check(label+' panel belongs to playback',panel['readable'] and panel['playback']==raw['object'])
            if initial_panel is None:initial_panel=panel['object']
            check(label+' same time display',panel['object']==initial_panel)
            cache=bytes.fromhex(panel['cacheHex']);check(label+' complete raw cache',len(cache)==56)
            clock=struct.unpack_from('<q',cache)[0];check(label+' clock parsed from raw',panel['clock']==clock)
            if first_clock is None:first_clock=clock
            check(label+' independent elapsed display milliseconds',clock-first_clock==math.trunc(seconds*1000)-math.trunc(original*1000))
            tempo_position,bpm,tempo_seconds=struct.unpack_from('<qdd',cache,8)
            measure,num,den,opaque,meter_blick=struct.unpack_from('<iiiiq',cache,32)
            check(label+' independent file tempo display',tempo_position==0 and bpm==tempos[0]['bpm'] and tempo_seconds==0)
            check(label+' independent file meter display',(measure,num,den,meter_blick)==(meters[0]['index'],meters[0]['numerator'],meters[0]['denominator'],0))
            if transport_read:
                transport_state=state['playbackTransport'];initial=original_state['playbackTransport']
                check(label+' read-only transport state retained',transport_state==initial)
                check(label+' provider root matches document',transport_state['root']==transport_state['document']==obs['document'] and transport_state['rootChain'][0]==raw['object'] and transport_state['rootChain'][-1]==obs['document'] and len(set(transport_state['rootChain']))==len(transport_state['rootChain']))
                check(label+' actual stream control slots',transport_state['streamMethods']==[0x140746770,0x140746700,0x140B52D50])
                if transport_state['wrapper']:
                    check(label+' wrapper known identity',transport_state['wrapperVtable']==0x1415B7E70 and transport_state['wrapperSource']==raw['sampleInterface'] and transport_state['wrapperInit']==0x140E5EE60)
                if init_read:
                    init=transport_state['init']
                    count=struct.unpack('<i',bytes.fromhex(init['projectTrackCountHex']))[0]
                    check(label+' project CC is file track count',count==init['projectTrackCount']==len(fixture['tracks'])==11)
                    check(label+' sample/init source identity',init['sample']==raw['sampleInterface'] and init['sampleSource']==init['stream']==raw['stream'] and init['sampleTable']==0x14158F778)
                    check(label+' init slots from original tables',init['sampleInit']==struct.unpack_from('<Q',image,0x158F778+8)[0]==0x140AB71C0 and init['streamInit']==struct.unpack_from('<Q',image,0x1595D00+8)[0]==0x140B52C20)
                    check(label+' concrete spans readable',all(init[key] is True for key in ('sampleSpanReadable','streamSpanReadable','contextSpanReadable')) and init['context']!=0)
                    check(label+' two embedded init interfaces',len(init['embedded'])==2)
                    for entry,offset,table,method in zip(init['embedded'],(0x74190,0xE8490),(0x141595860,0x141595A48),(0x140B3EEE0,0x140B45500)):
                        check(label+' embedded init '+hex(offset),entry['offset']==offset and entry['receiver']==init['stream']+offset and entry['table']==table and entry['init']==method==struct.unpack_from('<Q',image,table-BASE+8)[0])
        current=original
        for step in row['steps']:
            label=step['label'];q=retained(step['request']);value=retained(step['output'])
            check(label+' raw hashes',sha(step['request'])==step['request_sha256'] and sha(step['output'])==step['output_sha256'])
            check(label+' terminal remote/unload',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check(label+' actual GUI snapshots',value['pid']==row['pid'] and value['guiBefore']==value['guiAfter']!=value['worker'] and value['snapshotValid'] and value['setupStatus']==value['cleanupStatus']==0)
            check(label+' observed ranges',len(q['ranges'])==len(value['loadedByteChecks'])==range_count and {r['address']:r['hex'] for r in q['ranges']}==expected_ranges)
            if transport_read:check(label+' no control calls',q['action']=='read' and q['playbackTransportRead'] is True and 'playbackSeek' not in value)
            if init_read:check(label+' init read requested',q['playbackInitRead'] is True)
            for requested,actual in zip(q['ranges'],value['loadedByteChecks']):check(label+' loaded '+requested['label'],actual['actualHex']==expected_ranges[requested['address']] and actual['match'] is True)
            observe(label+' before',value['before'],current)
            status=0
            if q['action']=='seek':
                seconds=number(q['playbackSeek']['bits']);status=-3 if seconds<0 else 0
                check(label+' expected input',seconds=={'ordinary':4.25,'equal':4.25,'explicit':8.5,'negative':-1.0,'restore':original}[label])
                call=value['playbackSeek'];check(label+' actual C worker/status',call['thread']==value['worker'] and call['status']==status and call['inputBits']==q['playbackSeek']['bits'])
                check(label+' implicit/explicit ownership',[call['activeBefore'],call['activeAfter']]==[q['explicit'],q['explicit']] and call['commitsAfter']-call['commitsBefore']==int(status==0 and not q['explicit']))
                if status==0:current=seconds
            check(label+' top-level status',value['status']==status)
            observe(label+' after',value['after'],current)
        check('full observation restored',value['after']['playbackObservation']==initial_observation and current==original)
        calls=[json.loads(line) for line in (live/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        check('raw journal equals report',calls==row['calls'])
        for call in calls:
            reply=json.loads(call['response']);check('RPC reply '+call['request']['method'],call['http_status']==200 and reply['id']==call['request']['id'] and 'error' not in reply)
        check('final session inactive',[json.loads(c['response'])['result']['active'] for c in calls if c['request']['method']=='session.status'][-1] is False)
        report.update(status='passed_transport_dependency_raw_read_gate' if transport_read else 'passed_seek_consumer_state_raw_replay_callbacks_unobserved' if is_seek else 'passed_seek_observer_raw_read_gate',native_steps=len(row['steps']),seeks=5 if is_seek else 0)
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:(out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'checks':len(report['checks'])}))

if __name__=='__main__':main()
