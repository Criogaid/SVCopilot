"""Read-only Playback actual-C/file/model/official comparison on an owned host.

Does not play, pause or seek. Native helper uses only exported getters and
read-only raw snapshots. Cold case ends its inactive SDK environment only.
Unresolved sample-counter oracles are retained as partial, never called pass.
"""
import argparse
import copy
from datetime import datetime,timezone
import http.client
import json
from pathlib import Path
import shutil
import struct
import subprocess

import probe_track_removal_native as transport
from probe_track_retention import equal,fx_values,resolved_database
from revalidate_live_readonly import snapshot

ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/playback-v1'
def load(path):return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path):return transport.reads.sha(Path(path))
def number(bits):return struct.unpack('<d',struct.pack('<Q',bits))[0]
def collect_ranges(source_state=False,stream_state=False,undo_state=False):
    """Shared read-only loaded-byte selection; all bytes checked to the input."""
    import hashlib
    image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    assert hashlib.sha256(image).hexdigest()=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3'
    ranges={};evidence=[]
    phases=('static-v1','static-v2')+(('control-sample-static-v1','control-source-static-v1') if source_state or stream_state else ())
    if stream_state:phases+=('control-stream-static-v1','control-stream-static-v2','control-embedded-static-v1','control-embedded-static-v2')
    def function(path):
        row=load(path);start,end=int(row['va'],16),int(row['end_va'],16)
        assert bytes.fromhex(row['bytes_hex'])==image[start-0x140000000:end-0x140000000]
        ranges[start]={'address':start,'label':row['label'],'hex':row['bytes_hex']}
        evidence.append({'path':str(path),'sha256':sha(path)})
    for phase in phases:
        folder=BATCH/phase;index=load(folder/'index.json')
        for item in index['functions']:function(folder/(item['label']+'.json'))
        if phase.startswith('control-'):
            for table in index['tables']:
                start=int(table['va'],16);raw=bytes.fromhex(table['bytes_hex'])
                assert raw==image[start-0x140000000:start-0x140000000+len(raw)]
                ranges[start]={'address':start,'label':'interface-prefix-'+table['va'],'hex':table['bytes_hex']}
    if undo_state:function(ROOT/'captures/revalidation-20261018/notification-chain-v1/static-v1/projectNewUndo.json')
    assert len(ranges)==(31 if stream_state else 20 if source_state else 15)+int(undo_state)
    return list(ranges.values()),evidence
def oracle(raw):
    if raw['override']:return 'override',number(raw['overrideBits'])
    if not raw['stream']:return 'null_stream',0.0
    if not raw.get('rateReadable'):return 'unreadable_stream',0.0
    if raw['rawStatus']==4:return 'native_paused',number(raw['pausedBits'])
    return 'sample_counter_pending',None

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('owned-report','helpers','out'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--source-state',action='store_true',help='Read stream/source identity and loaded control-interface evidence; no control calls')
    p.add_argument('--stream-state',action='store_true',help='Also capture verified stream/embedded position source ranges; no setter calls')
    a=p.parse_args();a.source_state=a.source_state or a.stream_state
    out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    report={'status':'incomplete','utc':datetime.now(timezone.utc).isoformat(),'checks':[],'steps':[],'calls':[],'oracle_pending':[],
            'limits':['Normal stopped sample; no play/pause/seek, pending/audio/rate-zero/stale/foreign host-state manufacture.',
                      'Original native-byte cases in own child are distinct from actual host observations.',
                      'Native C snapshot covers captured Note/ref/FX/DB/voice fields, not a new full attributes/curves pass.']}
    process=owner=fixture_path=baseline=None;pending=admitted=False
    def save():(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(label,actual,wanted):
        ok=equal(actual,wanted);report['checks'].append({'label':label,'passed':ok})
        if not ok:report['difference']={'label':label,'actual':actual,'expected':wanted};save();raise AssertionError(label)
    def rpc(method,params=None):
        check('exact host alive',process.state(),(True,None))
        q={'jsonrpc':'2.0','id':len(report['calls'])+1,'method':method,'params':params or {}};row={'request':q};report['calls'].append(row)
        conn=http.client.HTTPConnection('127.0.0.1',28765,timeout=5)
        try:
            conn.request('POST','/',json.dumps(q).encode('utf-8'),{'Content-Type':'application/json'})
            response=conn.getresponse();raw=response.read(65537);row.update(http_status=response.status,response=raw.decode('utf-8'));value=json.loads(raw)
            check('RPC '+method,response.status==200 and len(raw)<=65536 and value.get('id')==q['id'] and 'error' not in value,True)
            return value['result']
        except Exception as exc:row['failure']=repr(exc);raise
        finally:
            conn.close()
            with (out/'rpc.jsonl').open('a',encoding='utf-8') as log:log.write(json.dumps(row,ensure_ascii=False)+'\n')
    def finish(label):
        if rpc('session.status')['active']:check(label+' finish',rpc('session.finish')['ok'],True)
        check(label+' inactive',rpc('session.status')['active'],False)
    def official(label,wanted_status,wanted_head):
        handle=rpc('bridge.call',{'method':'SV.getPlayback','args':[]})['__handle__']
        try:
            status=rpc('bridge.call',{'method':'PlaybackControl.getStatus','handle':handle,'args':[]})
            head=rpc('bridge.call',{'method':'PlaybackControl.getPlayhead','handle':handle,'args':[]})
            check(label+' official status',status,{0:'stopped',1:'playing',3:'looping'}[wanted_status])
            check(label+' official vs C head',head,wanted_head)
        finally:rpc('bridge.free',{'handle':handle})
    try:
        owned_path=a.owned_report.resolve();owner=load(owned_path)
        check('ownership',owned_path.is_relative_to(BATCH) and owner['status']=='deployed_and_open_readback_passed' and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP',True)
        check('listener',snapshot(),owner['after']);process=transport.Process(owner['new_pid'])
        fixture_path=Path(owner['fixture']['copy']).resolve();fixture=load(fixture_path)
        report.update(pid=owner['new_pid'],identity=owner['after'],creation_filetime=transport.filetime(process),ownership={'path':str(owned_path),'sha256':sha(owned_path)})
        for path in (fixture_path,Path(owner['fixture']['source'])):check('fixture '+str(path),sha(path),owner['fixture']['sha256'])
        for path in (ROOT/'adapter/dwmapi.dll',process.path.with_name('dwmapi.dll')):check('DLL '+str(path),sha(path),owner['installed_after_sha256'])
        check('loaded path',str(Path(rpc('sv_get_project_info')['fileName']).resolve()),str(fixture_path))
        helpers=a.helpers.resolve();build=load(helpers/'report.json')
        check('helper feature',helpers.is_relative_to(BATCH) and build['status']=='passed' and build['features']==['playback'],True)
        for row in build['sources']+build['outputs']:check('helper '+row['path'],sha(row.get('snapshot',row['path'])),row['sha256'])
        report['helper_build']={'path':str(helpers/'report.json'),'sha256':sha(helpers/'report.json')}
        ranges,report['static_evidence']=collect_ranges(a.source_state,a.stream_state)
        check('loaded range count',len(ranges),31 if a.stream_state else 20 if a.source_state else 15);admitted=True
        report['source_state']=a.source_state
        report['stream_state']=a.stream_state
        for label,explicit,cold in (('ordinary',False,False),('explicit',True,False),('cold_no_env',False,True)):
            check(label+' identity',snapshot(),owner['after']);finish(label+' before')
            n=len(report['steps']);request,target=out/f'{n:03d}-request.json',out/f'{n:03d}-native.json'
            q={'action':'read','argument':'project','index':0,'explicit':explicit,'extended':True,'voiceState':True,'localDatabase':True,
               'playbackRead':True,'coldRead':cold,'expectedPath':str(fixture_path),'output':str(target),'ranges':ranges}
            request.write_text(json.dumps(q)+'\n',encoding='utf-8')
            row={'label':label,'request':str(request),'request_sha256':sha(request),'rpc_cursor':len(report['calls'])};report['steps'].append(row)
            pending=True;save()
            run=subprocess.run([str(helpers/'probe_track_removal_native.exe'),str(report['pid']),str(process.path),str(report['creation_filetime']),
                                str(helpers/'probe_track_removal_native.dll'),str(request)],capture_output=True,text=True,encoding='utf-8',timeout=110)
            row.update(driver_exit=run.returncode,driver_stdout=run.stdout,driver_stderr=run.stderr)
            if 'run terminal ' in run.stdout and run.stdout.endswith('unload terminal 1\n'):pending=False
            check(label+' terminal/unload',run.returncode==0 and not pending and 'run terminal 0\n' in run.stdout,True)
            value=load(target);row.update(output=str(target),output_sha256=sha(target))
            check(label+' GUI/status',[value['pid'],value['guiBefore']==value['guiAfter']!=value['worker'],value['snapshotValid'],value['setupStatus'],value['status'],value['cleanupStatus']],
                                    [report['pid'],True,True,0,0,0])
            check(label+' range count',len(value['loadedByteChecks']),len(ranges))
            for observed,expected in zip(value['loadedByteChecks'],q['ranges']):check(label+' loaded '+expected['label'],[observed['match'],observed['actualHex']],[True,expected['hex']])
            check(label+' full C unchanged',value['after']['tracks'],value['before']['tracks'])
            if baseline is None:baseline=copy.deepcopy(value['before']['tracks']);report['baseline']=baseline
            check(label+' same baseline C',value['after']['tracks'],baseline)
            check(label+' history unchanged',{k:v for k,v in value['after']['history'].items() if k!='windowTitle'},
                                             {k:v for k,v in value['before']['history'].items() if k!='windowTitle'})
            worker=value['workerPlaybackRead'];check(label+' worker identity',worker['thread'],value['worker'])
            check(label+' read session neutral',[worker['activeBefore'],worker['activeAfter']],[explicit,explicit])
            check(label+' NULL/wrong receiver',[worker[k] for k in ('nullStatus','nullHeadBits','wrongStatus','wrongHeadBits')],[0,0,0,0])
            if cold:check(label+' no env creation',[worker['coldResetStatus'],worker['envBefore'],worker['envAfter']],[0,0,0])
            for side in ('before','after'):
                raw=value[side]['playbackRead'];status=1 if raw['rawStatus']==0 else 3 if raw['rawStatus']==3 else 0
                if a.source_state:
                    check(label+' '+side+' source readable',raw['sampleSourceReadable'],True)
                    check(label+' '+side+' source equals stream',raw['sampleSource'],raw['stream'])
                    check(label+' '+side+' counter readable',raw['samplePositionReadable'],True)
                if a.stream_state:
                    check(label+' '+side+' positive block size',raw['streamBlockSize']>0,True)
                    for method in ('streamSetPositionMethod','sourceResetMethod','positionResetMethod'):
                        check(label+' '+side+' captured method '+method,raw[method] in {item['address'] for item in ranges},True)
                check(label+' '+side+' C status',raw['sdkStatus'],status)
                branch,wanted=oracle(raw)
                if wanted is None:report['oracle_pending'].append({'step':n,'side':side,'branch':branch,'method':raw.get('sampleMethod'),'interface':raw['sampleInterface']})
                else:check(label+' '+side+' independent head',number(raw['sdkHeadBits']),wanted)
                check(label+' '+side+' worker C status',worker['status'],status)
                check(label+' '+side+' worker C head',worker['headBits'],raw['sdkHeadBits'])
            raw=value['after']['playbackRead'];official(label,raw['sdkStatus'],number(raw['sdkHeadBits']));finish(label+' after last read')
            save();print(label+' native/official reads retained',flush=True)
        ordinary=copy.deepcopy(baseline)
        for t,track in enumerate(ordinary):
            track['refs'][0]['uuid']=fixture['tracks'][t]['mainGroup']['uuid'];mix=track.pop('mixer');saved=fixture['tracks'][t]
            for field in ('gainDecibel','pan','mute','solo'):check('file mixer '+field,mix[field],saved['mixer'][field])
            check('file full FX',mix['fxValues'],fx_values(saved['mixer']['fxParams']))
            for r,ref in enumerate(track['refs']):
                check('file effective DB',ref['database'],resolved_database(saved,r));check('file local DB',ref['localDatabase'],([saved['mainRef']]+saved['groups'])[r]['database'])
                for key in ('database','localDatabase','voiceState'):ref.pop(key)
        check('file full Note/reference projection',ordinary,transport.projection(fixture))
        report['status']='partial_sample_oracle_pending' if report['oracle_pending'] else 'passed'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        try:
            if process and admitted and not pending and process.state()==(True,None):
                finish('final cleanup');check('10s survival',process.state(10000),(True,None))
                for path in (fixture_path,Path(owner['fixture']['source'])):check('unchanged source/copy',sha(path),owner['fixture']['sha256'])
        except Exception as exc:report.update(status='cleanup_failed',cleanup_failure=repr(exc))
        finally:
            report['pending_remote_completion']=pending
            if process:process.close()
            save();print(json.dumps({'status':report['status'],'native_steps':len(report['steps']),'oracle_pending':len(report['oracle_pending'])}),flush=True)
    if report['status']!='passed':raise SystemExit(2 if report['status']=='partial_sample_oracle_pending' else 1)

if __name__=='__main__':main()
