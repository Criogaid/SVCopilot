"""Exact-owned C acoustic setter/history checks on an unchanged sample copy.

No hooks, input simulation, raw model writes or fixture/singer-file edits.
Only corrected official-closure C setters are exercised. Any uncertain remote
completion forbids further host calls; retain the same handle/process evidence.
"""
import argparse
import copy
from datetime import datetime,timezone
import http.client
import json
from pathlib import Path
import struct
import subprocess
import probe_track_removal_native as transport
from probe_voice_state import canonical,official
from probe_track_retention import resolved_database
from revalidate_live_readonly import snapshot

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/voice-setters-v1'
FLAGS=(1,2,4,8,16,128,64) # float order; public Singers mask is0x20
NAN=0x7fc00000


def load(path):return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path):return transport.reads.sha(Path(path))
def bits(number):return struct.unpack('<I',struct.pack('<f',number))[0]
def number(raw):return struct.unpack('<f',struct.pack('<I',raw))[0]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--owned-report',type=Path,required=True);parser.add_argument('--helpers',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args();out=args.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','utc':datetime.now(timezone.utc).isoformat(),'calls':[],'steps':[],'checks':[],'cases':[],
            'limits':['Sample main/extra Ref acoustic scalars, not arbitrary stale/foreign/pending/clone or all dictionary fields.',
                      'Singers behavior uses current initialized manager state, not general installed/activated voice coverage.',
                      'No hooks: native byte identity and actual state/history readback, not individual setter call/refcount tracing.']}
    process=None;pending=False;mutated=False;owned=None;fixture_path=None
    def save():(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(label,condition):
        report['checks'].append({'label':label,'passed':bool(condition)});save()
        if not condition:raise AssertionError(label)
    def same(label,actual,expected):
        if actual!=expected:report['difference']={'label':label,'actual':actual,'expected':expected}
        check(label,actual==expected)
    def rpc(method,params=None):
        check('exact process alive before '+method,process.state()==(True,None))
        request={'jsonrpc':'2.0','id':len(report['calls'])+1,'method':method,'params':params or {}}
        row={'request':request};report['calls'].append(row);save()
        connection=http.client.HTTPConnection('127.0.0.1',28765,timeout=60 if method=='ui.open_project' else 5)
        try:
            connection.request('POST','/',json.dumps(request).encode('utf-8'),{'Content-Type':'application/json'});response=connection.getresponse();raw=response.read(65537)
            row.update(http_status=response.status,response=raw.decode('utf-8'));frame=json.loads(raw)
            check('typed complete '+method,response.status==200 and len(raw)<=65536 and frame.get('id')==request['id'] and 'error' not in frame)
            return frame['result']
        except Exception as exc:row['failure']=repr(exc);raise
        finally:connection.close();save()
    def native(action,label,write=None,explicit=False,status=0):
        nonlocal pending
        same(label+' listener',snapshot(),owned['after']);check(label+' alive',process.state()==(True,None))
        i=len(report['steps']);q={'action':action,'argument':'project','index':0,'explicit':explicit,'extended':True,'voiceState':True,
                                'expectedPath':str(fixture_path),'output':str(out/f'{i:03d}-native.json'),'ranges':ranges}
        if write:q['voiceWrite']=write
        request=out/f'{i:03d}-request.json';request.write_text(json.dumps(q)+'\n',encoding='utf-8')
        row={'label':label,'request':str(request),'request_sha256':sha(request),'rpc_cursor':len(report['calls'])};report['steps'].append(row)
        pending=True;save()
        result=subprocess.run([str(helpers/'probe_track_removal_native.exe'),str(report['pid']),str(process.path),str(report['creation_filetime']),str(helpers/'probe_track_removal_native.dll'),str(request)],capture_output=True,text=True,encoding='utf-8',timeout=110)
        row.update(driver_exit=result.returncode,driver_stdout=result.stdout,driver_stderr=result.stderr)
        check(label+' run/unload terminal',result.returncode==0 and 'run terminal 0\nunload thread ' in result.stdout and result.stdout.endswith('unload terminal 1\n'))
        pending=False;value=load(q['output']);row.update(output=q['output'],output_sha256=sha(q['output']));save()
        check(label+' GUI/status',value['pid']==report['pid'] and value['guiBefore']==value['guiAfter']!=value['worker'] and value['snapshotValid'] and value['setupStatus']==value['cleanupStatus']==0 and value['status']==status)
        check(label+' loaded contracts',len(value['loadedByteChecks'])==len(ranges) and all(a['match'] and a['actualHex']==b['hex'] for a,b in zip(value['loadedByteChecks'],ranges)))
        return value
    def state(label,state,expected):
        same(label+' path',str(Path(state['path']).resolve()),str(fixture_path))
        same(label+' complete captured tracks',state['tracks'],expected)
    def official_voice(label,t,r,want):
        handles=[]
        try:
            def obj(method,handle=None,args=None):
                params={'method':method,'args':args or []}
                if handle is not None:params['handle']=handle
                value=rpc('bridge.call',params)['__handle__'];handles.append(value);return value
            project=obj('getProject');track=obj('getTrack',project,[t+1]);ref=obj('getGroupReference',track,[r+1])
            got=rpc('bridge.call',{'method':'getVoice','handle':ref,'args':[]})
            expected={'vocalModeParams':copy.deepcopy(([fixture['tracks'][t]['mainRef']]+fixture['tracks'][t]['groups'])[r]['voice'].get('vocalModeParams',{})),
                      'singers':want['singers'],'spacing':number(want['floatBits'][6])}
            for key,raw in zip(('paramLoudness','paramTension','paramBreathiness','paramGender','paramToneShift','consonantStrength'),want['floatBits']):
                if (raw&0x7f800000)!=0x7f800000 or not (raw&0x7fffff):expected[key]=number(raw)
            same(label+' official sparse voice',got,expected)
        finally:
            for handle in reversed(handles):rpc('bridge.free',{'handle':handle})
    try:
        owner_path=args.owned_report.resolve();owned=load(owner_path)
        check('owned detached host',owner_path.is_relative_to(ROOT/'captures') and owned['status']=='deployed_and_open_readback_passed' and owned['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        same('initial listener',snapshot(),owned['after']);process=transport.Process(owned['new_pid']);fixture_path=Path(owned['fixture']['copy']).resolve();fixture=load(fixture_path)
        report.update(pid=owned['new_pid'],identity=owned['after'],creation_filetime=transport.filetime(process),ownership={'path':str(owner_path),'sha256':sha(owner_path)},fixture={'path':str(fixture_path),'sha256':sha(fixture_path)})
        check('unchanged source/copy',sha(fixture_path)==sha(owned['fixture']['source'])==owned['fixture']['sha256'])
        for path in (ROOT/'adapter/dwmapi.dll',process.path.with_name('dwmapi.dll')):check('deployment '+str(path),sha(path)==owned['installed_after_sha256'])
        helpers=args.helpers.resolve();build=load(helpers/'report.json');check('frozen helper build',helpers.is_relative_to(BATCH) and build['status']=='passed')
        for row in build['sources']+build['outputs']:check('helper '+row['path'],sha(row.get('snapshot',row['path']))==row['sha256'])
        report['helper_build']={'path':str(helpers/'report.json'),'sha256':sha(helpers/'report.json')}
        raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();ranges=[]
        for folder,labels in [('static-v1',['refSetVoiceInvoker']),('static-v2',['refSetVoiceClosure','refSetVoiceNotify','refIndex']),('input-static-v1',['poolIntern']),('input-static-v2',['objectGetPointer']),('input-static-v3',['numberInputConversion','doubleInputConversion'])]:
            for label in labels:
                e=load(BATCH/folder/(label+'.json'));start,end=int(e['va'],16),int(e['end_va'],16)
                check('static input '+label,bytes.fromhex(e['bytes_hex'])==raw[start-0x140000000:end-0x140000000]);ranges.append({'label':label,'address':start,'hex':e['bytes_hex']})
        info=rpc('sv_get_project_info');same('loaded fixture',str(Path(info['fileName']).resolve()),str(fixture_path))
        initial=rpc('session.status');v=native('finish' if initial['active'] else 'read','cold session completion');check('inactive baseline',not v['after']['sessionActive'])
        baseline=copy.deepcopy(v['after']['tracks']);report['baseline']=baseline;save()
        projected=transport.projection(fixture)
        same('baseline track count',len(baseline),len(projected))
        for t,(track,saved) in enumerate(zip(baseline,fixture['tracks'])):
            refs=[saved['mainRef']]+saved['groups']
            for r,(ref,source) in enumerate(zip(track['refs'],refs)):
                same(f'baseline {t}/{r} canonical',ref['voiceState'],canonical(source['voice']))
                same(f'baseline {t}/{r} descriptor',ref['database'],resolved_database(saved,r))
                base_ref={k:value for k,value in ref.items() if k not in ('voiceState','database')}
                if not r:base_ref['uuid']=projected[t]['refs'][r]['uuid']
                same(f'baseline {t}/{r} notes/navigation',base_ref,projected[t]['refs'][r])
        values=[-3.25,1.75,-2.25,-2.5,2.5,2.0,1.25]
        base_write={'track':0,'ref':1,'target':'ref','mask':0,'floatBits':[bits(x) for x in values],'singers':2,'vdbUri':''}
        cases=[]
        for i,flag in enumerate(FLAGS):
            write=copy.deepcopy(base_write);write['mask']=flag
            if i==2:write['floatBits'][i]=NAN
            cases.append((f'ref-field-{flag}',write,False))
        for value in (0.5,2.0):
            write=copy.deepcopy(base_write);write['mask']=64;write['floatBits'][6]=bits(value);cases.append((f'spacing-{value}',write,True))
        write=copy.deepcopy(base_write);write['mask']=32;cases.append(('singers-2',write,False))
        for target,full,explicit in [('track',False,False),('track',True,True),('ref',True,False)]:
            write=copy.deepcopy(base_write);write.update(target=target,ref=0 if target=='track' else 1,full=full,mask=255,singers=1)
            cases.append((target+('-full' if full else '-all-mask'),write,explicit))
        write=copy.deepcopy(base_write);write.update(mask=2,singers=99);write['floatBits'][5]=bits(-100);write['floatBits'][6]=bits(0.1);cases.append(('unmasked-invalid-ignored',write,False))
        for label,write,explicit in cases:
            t,r=write['track'],write['ref'];mask=255 if write.get('full') else write['mask'];expected=copy.deepcopy(baseline);want=expected[t]['refs'][r]['voiceState']
            for i,flag in enumerate(FLAGS):
                if mask&flag:want['floatBits'][i]=write['floatBits'][i]
            if mask&32:want['singers']=write['singers']
            entry={'label':label,'write':write,'explicit':explicit,'step_begin':len(report['steps'])};report['cases'].append(entry);mutated=True;save()
            value=native('voice',label,write,explicit)
            state(label+' before',value['before'],baseline);state(label+' after',value['after'],expected)
            check(label+' native undo boundary/dirty',value['after']['history']['cursor']==value['before']['history']['cursor']+1 and value['after']['history']['stampMismatch'])
            check(label+' session ownership',value['voiceWrite']['activeAfterCall']==explicit and value['after']['sessionActive']==explicit)
            sdk=dict(want);sdk.pop('inherited');sdk['vdbUri']=resolved_database(fixture['tracks'][t],r)['name']
            same(label+' actual public C readback',value['voiceWrite']['readStatus'],0);same(label+' public C fields',value['voiceWrite']['afterSdk'],sdk)
            official_voice(label,t,r,want)
            for action,content in [('undo',baseline),('redo',expected),('undo',baseline)]:
                h=native(action,label+' '+action);state(label+' '+action+' captured result',h['after'],content);check(label+' history inactive',not h['after']['sessionActive'])
                check(label+' '+action+' cursor',h['after']['history']['cursor']==h['before']['history']['cursor']+(-1 if action=='undo' else 1))
                check(label+' '+action+' dirty token',h['after']['history']['stampMismatch']==(action=='redo'))
                if action=='undo':check(label+' dirty title observed before undo','*' in h['before']['history']['windowTitle'])
                else:check(label+' clean title observed before redo','*' not in h['before']['history']['windowTitle'])
            entry['step_end']=len(report['steps']);mutated=False;save();print(label+' C/read/undo/redo/undo passed',flush=True)
        rejects=[]
        for key,value,label in [('mask',0,'zero-mask'),('mask',256,'bad-mask'),('singers',0,'singers-zero'),('singers',17,'singers-high'),('vdbUri','__unknown__','identity-mismatch'),('unterminatedUri',True,'unterminated-uri'),('invalidUtf8Uri',True,'invalid-utf8'),('target','null','null'),('target','wrong','wrong-type')]:
            write=copy.deepcopy(base_write);write['mask']=32 if key=='singers' else 2;write[key]=value;rejects.append((label,write,-2 if value=='null' else -3))
        for field,flag,number_value,label in [(6,64,0.49,'spacing-low'),(6,64,2.01,'spacing-high'),(5,128,-0.01,'consonant-low'),(5,128,2.01,'consonant-high')]:
            write=copy.deepcopy(base_write);write['mask']=flag;write['floatBits'][field]=bits(number_value);rejects.append((label,write,-3))
        for label,write,status in rejects:
            value=native('voice',label,write,status=status);same(label+' no captured change',value['before'],value['after']);state(label+' baseline',value['after'],baseline)
        check('final inactive',rpc('session.status')['active'] is False);report['status']='checks_passed_cleanup_pending'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        report['pending_remote_completion']=pending
        if process:
            try:
                if mutated and not pending and process.state()==(True,None):
                    report['restoration']=rpc('ui.open_project',{'path':str(fixture_path)})
                    status=rpc('session.status');clean=native('finish' if status['active'] else 'read','failure restoration')
                    expected_restore=copy.deepcopy(report['baseline'])
                    report['restored_main_uuids']=[t['refs'][0]['uuid'] for t in clean['after']['tracks']]
                    for saved,actual in zip(expected_restore,clean['after']['tracks']):saved['refs'][0]['uuid']=actual['refs'][0]['uuid']
                    state('failure restored',clean['after'],expected_restore);check('failure restore inactive',not clean['after']['sessionActive'])
                report['host_after']=dict(zip(('alive','exit_code'),process.state(10000)))
                check('exact host survives',report['host_after']=={'alive':True,'exit_code':None});same('final listener',snapshot(),owned['after'])
                modules=subprocess.run(['powershell.exe','-NoLogo','-NoProfile','-NonInteractive','-Command',f"$ErrorActionPreference='Stop'; @(Get-Process -Id {report['pid']} | Select-Object -ExpandProperty Modules | Select-Object -ExpandProperty FileName) | ConvertTo-Json"],capture_output=True,text=True,encoding='utf-8',check=True,timeout=20)
                report['module_paths']=json.loads(modules.stdout);check('no remaining probe',not any('probe_track_removal_native' in p.casefold() for p in report['module_paths']))
                check('source/copy preserved',sha(fixture_path)==sha(owned['fixture']['source'])==owned['fixture']['sha256'])
            except Exception as exc:report.update(cleanup_failure=repr(exc),status='cleanup_failed')
            finally:process.close()
        if report['status']=='checks_passed_cleanup_pending':report['status']='passed'
        save();print(json.dumps({'status':report['status'],'checks':len(report['checks']),'native_steps':len(report['steps'])}))


if __name__=='__main__':main()
