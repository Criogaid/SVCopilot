"""Canonical voice reads, then optional preset-bearing Track removal retention.

Uses the identity-gated native C driver. Optional public C checks require a
corrected, ownership-proven deployment. Never writes fields, edits voice files,
attaches Frida/debugger or controls UI.
No mutation is attempted before file/native/official baseline reads pass.
"""
import argparse
import copy
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import re
import struct
import subprocess

import probe_track_removal_native as transport
from probe_track_retention import equal
from probe_track_retention import resolved_database
from revalidate_live_readonly import snapshot

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/voice-reads-v1'
SCALARS=('paramLoudness','paramTension','paramBreathiness','paramGender','paramToneShift','consonantStrength')

def load(path):return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path):return transport.reads.sha(Path(path))
def bits(value):return struct.unpack('<I',struct.pack('<f',value))[0]
def canonical(voice):
    return {'floatBits':[bits(voice[k]) if k in voice else 0x7FC00000 for k in SCALARS]+[bits(voice.get('choirSeatingSeparation',0.7))],
            'singers':voice.get('choirNumStems',1),'inherited':voice.get('vocalModeInherited',True),
            'preset':voice.get('vocalModePreset','')}
def official(voice):
    v={k:copy.deepcopy(voice[k]) for k in SCALARS if k in voice}
    v.update(vocalModeParams=copy.deepcopy(voice.get('vocalModeParams',{})),singers=voice.get('choirNumStems',1),
             spacing=struct.unpack('<f',struct.pack('<f',voice.get('choirSeatingSeparation',0.7)))[0])
    return v


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--owned-report',type=Path,required=True);p.add_argument('--exercise-retention',action='store_true')
    p.add_argument('--batch',type=Path,default=BATCH);p.add_argument('--helpers',type=Path);p.add_argument('--sdk-voice',action='store_true')
    a=p.parse_args();out=a.out.resolve();batch=a.batch.resolve()
    if not batch.is_relative_to(ROOT/'captures') or out.exists() or not out.is_relative_to(batch):raise ValueError('Use NEW voice batch output')
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','utc':datetime.now(timezone.utc).isoformat(),'checks':[],'steps':[],'calls':[],'official':[],
            'limits':['Canonical local voice values, not inherited audible parameters or installed/activated inventory.',
                      'Preset diagnostic copy limited to4095 UTF-8 bytes; sample coverage only.',
                      'Optional public C read checks require corrected deployment; no deployment/restart in this runner.'],
            'sdk_voice':a.sdk_voice}
    process=None;pending=False;mutated=False;restore=None;owned=None;current_tracks=None
    def save():(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(label,condition):
        report['checks'].append({'label':label,'passed':bool(condition)})
        if not condition:raise AssertionError(label)
    def compare(label,x,y):
        if not equal(x,y):report['difference']={'label':label,'actual':x,'expected':y}
        check(label,equal(x,y))
    def rpc(method,params=None,expect_error=None):
        if not process.state()[0]:raise RuntimeError('Exact host exited')
        q={'jsonrpc':'2.0','id':len(report['calls'])+1,'method':method,'params':params or {}};row={'request':q};report['calls'].append(row)
        conn=http.client.HTTPConnection('127.0.0.1',28765,timeout=60 if method=='ui.open_project' else 5)
        try:
            conn.request('POST','/',json.dumps(q).encode('utf-8'),{'Content-Type':'application/json'});response=conn.getresponse();raw=response.read(65537)
            row.update(http_status=response.status,response=raw.decode('utf-8'));v=json.loads(raw)
            if response.status!=200 or len(raw)>65536 or v.get('id')!=q['id'] or ('error' in v and expect_error is None):raise RuntimeError(v)
            if expect_error is not None:
                compare('expected rejection '+method,v.get('error',{}).get('code'),expect_error)
                check('rejection has no result','result' not in v);return v['error']
            return v['result']
        except Exception as exc:row['failure']=repr(exc);raise
        finally:
            conn.close()
            with (out/'rpc.jsonl').open('a',encoding='utf-8') as log:log.write(json.dumps(row,ensure_ascii=False)+'\n')
    def call(method,handle=None,args=None):
        params={'method':method,'args':args or []}
        if handle is not None:params['handle']=handle
        return rpc('bridge.call',params)
    def obj(method,handle=None,args=None):return call(method,handle,args)['__handle__']
    def free(handle):rpc('bridge.free',{'handle':handle})
    def native(action,label,index=0):
        nonlocal pending
        compare(label+' listener',snapshot(),owned['after']);check(label+' exact alive',process.state()==(True,None))
        i=len(report['steps']);request=out/f'{i:03d}-request.json';target=out/f'{i:03d}-native.json'
        q={'action':action,'argument':'project','index':index,'explicit':False,'extended':False,'voiceState':True,
           'expectedPath':str(restore),'output':str(target),'ranges':ranges,
           'sdkVoice':a.sdk_voice and action=='read' and label=='baseline'}
        request.write_text(json.dumps(q)+'\n',encoding='utf-8');row={'label':label,'request':str(request),'request_sha256':sha(request),'rpc_cursor':len(report['calls'])};report['steps'].append(row)
        pending=True;save()
        result=subprocess.run([str(driver),str(report['pid']),str(process.path),str(created),str(dll),str(request)],capture_output=True,text=True,encoding='utf-8',timeout=110)
        row.update(driver_exit=result.returncode,driver_stdout=result.stdout,driver_stderr=result.stderr)
        (out/f'{i:03d}-driver.log').write_text(result.stdout+result.stderr,encoding='utf-8')
        check(label+' driver terminal/unload',result.returncode==0 and 'run terminal 0\nunload thread ' in result.stdout and result.stdout.endswith('unload terminal 1\n'))
        pending=False;value=load(target);row.update(output=str(target),output_sha256=sha(target))
        check(label+' C status and GUI identity',value['pid']==report['pid'] and value['guiBefore']==value['guiAfter'] and value['worker']!=value['guiBefore'] and value['snapshotValid'] and value['status']==value['setupStatus']==value['cleanupStatus']==0)
        check(label+' complete loaded bytes',len(value['loadedByteChecks'])==len(ranges) and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(value['loadedByteChecks'],ranges)))
        if q['sdkVoice']:sdk_check(label,value)
        save();return value
    def sdk_check(label,value):
        check(label+' public SDK complete',value.get('sdkValid') is True and value['sdkVoices']['worker']==value['worker'])
        result=value['sdkVoices'];compare(label+' SDK Track count',len(result['tracks']),len(fixture['tracks']))
        for i,(t,saved) in enumerate(zip(result['tracks'],fixture['tracks'])):
            compare(label+f'/SDK t{i} index',t['index'],i)
            refs=[saved['mainRef']]+saved['groups'];compare(label+f'/SDK t{i} Ref count',len(t['refs']),len(refs))
            for j,(r,ref) in enumerate(zip([t]+t['refs'],[saved['mainRef']]+refs)):
                index=max(0,j-1);expected=canonical(ref['voice']);expected.pop('inherited');database=resolved_database(saved,index);expected['vdbUri']=database['name']
                compare(label+f'/SDK t{i}/{j} statuses',[r['voiceStatus'],r['databaseStatus']],[0,0])
                compare(label+f'/SDK t{i}/{j} local voice',r['voice'],expected);compare(label+f'/SDK t{i}/{j} effective database',r['database'],database)
        names=('sv_group_ref_get_voice','sv_track_get_voice','sv_group_ref_get_database','sv_track_get_database')
        compare(label+' twelve SDK rejections',len(result['rejections']),12)
        for i,r in enumerate(result['rejections']):
            op,kind=divmod(i,3);compare(label+f'/rejection{i} request',[r['api'],r['kind']],[names[op],kind])
            compare(label+f'/rejection{i} typed status',r['status'],-3 if kind==1 else -2)
            if kind!=2:
                size=struct.calcsize('256s32s6fif' if op<2 else '64s32s32s32s32s32s32s')
                compare(label+f'/rejection{i} full canary',[r['outputBytes'],r['beforeHex'],r['afterHex']],[size,'a5'*size,'a5'*size])
    def state(label,state,tracks):
        compare(label+' exact path',str(Path(state['path']).resolve()),str(restore))
        actual=copy.deepcopy(state['tracks']);expected=transport.projection({**fixture,'tracks':tracks})
        compare(label+' count',len(actual),len(tracks))
        for i,(t,saved) in enumerate(zip(actual,tracks)):
            compare(label+f'/t{i} refs',len(t['refs']),1+len(saved['groups']))
            for j,(r,ref) in enumerate(zip(t['refs'],[saved['mainRef']]+saved['groups'])):
                compare(label+f'/t{i}/r{j} canonical voice',r.pop('voiceState'),canonical(ref['voice']))
            check(label+f'/t{i} main UUID valid',re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',t['refs'][0]['uuid']) is not None)
            t['refs'][0]['uuid']=expected[i]['refs'][0]['uuid']
        compare(label+' complete attached C content',actual,expected)
    def voices(label,tracks):
        begin=len(report['calls']);result=[];ph=obj('getProject')
        try:
            compare(label+' official Track count',call('getNumTracks',ph),len(tracks))
            for i,t in enumerate(tracks):
                th=obj('getTrack',ph,[i+1]);items=[]
                try:
                    compare(label+f'/t{i} name',call('getName',th),t['name'])
                    refs=[t['mainRef']]+t['groups'];compare(label+f'/t{i} Ref count',call('getNumGroups',th),len(refs))
                    for j,ref in enumerate(refs):
                        rh=obj('getGroupReference',th,[j+1])
                        try:v=call('getVoice',rh)
                        finally:free(rh)
                        compare(label+f'/t{i}/r{j} official sparse voice',v,official(ref['voice']));items.append(v)
                    if a.sdk_voice:
                        db=resolved_database(t,0);wire_db={('backend' if k=='backendType' else k):v for k,v in db.items()}
                        expected={'status':'ok','vdbUri':db['name'],'vocalMode':t['mainRef']['voice'].get('vocalModePreset',''),
                                  'database':wire_db,'singers':1,'spacing':official(t['mainRef']['voice'])['spacing']}
                        for source,key in zip(SCALARS,('loudness','tension','breathiness','gender','toneShift','consonantStrength')):
                            if source in t['mainRef']['voice']:expected[key]=t['mainRef']['voice'][source]
                        compare(label+f'/t{i} legacy voice JSON',rpc('sv_get_voice',{'trackIndex':i}),expected)
                finally:free(th)
                result.append(items)
        finally:free(ph)
        target=out/(label+'.json');target.write_text(json.dumps(result,ensure_ascii=False)+'\n',encoding='utf-8')
        report['official'].append({'label':label,'path':str(target),'sha256':sha(target),'rpc_begin':begin,'rpc_end':len(report['calls']),'track_names':[t['name'] for t in tracks]});save()
    def observe(label,tracks):
        v=native('read',label);state(label+' before',v['before'],tracks);state(label+' after',v['after'],tracks)
        voices(label,tracks);finish(label+' final',tracks)
        print(label+' native/file/official passed',flush=True)
    def finish(label,tracks):
        status=rpc('session.status');check(label+' session status typed',type(status.get('active')) is bool)
        v=native('finish' if status['active'] else 'read',label+' finish if active')
        check(label+' observed requested session state',v['before']['sessionActive']==status['active'])
        state(label+' before',v['before'],tracks);state(label+' after',v['after'],tracks)
        check(label+' session inactive',not v['after']['sessionActive'])
    try:
        owner_path=a.owned_report.resolve();owned=load(owner_path)
        check('test ownership',owner_path.is_relative_to(ROOT/'captures') and owned['status']=='deployed_and_open_readback_passed' and owned['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        compare('current listener',snapshot(),owned['after']);process=transport.Process(owned['new_pid']);created=transport.filetime(process)
        restore=Path(owned['fixture']['copy']).resolve();fixture=load(restore);current_tracks=fixture['tracks']
        report.update(pid=owned['new_pid'],identity=owned['after'],creation_filetime=created,ownership={'path':str(owner_path),'sha256':sha(owner_path)},fixture={'path':str(restore),'sha256':sha(restore)})
        for path in (restore,Path(owned['fixture']['source'])):compare('source/copy SHA '+str(path),sha(path),owned['fixture']['sha256'])
        for path in (process.path.with_name('dwmapi.dll'),ROOT/'adapter/dwmapi.dll'):compare('DLL SHA '+str(path),sha(path),owned['installed_after_sha256'])
        check('owned currently loaded fixture',Path(rpc('sv_get_project_info')['fileName']).resolve()==restore)
        helpers=(a.helpers or batch/'native-build-v1').resolve();check('helpers below selected batch',helpers.is_relative_to(batch))
        build=load(helpers/'report.json');check('frozen helper build',build['status']=='passed')
        for item in build['sources']+build['outputs']:compare('helper provenance '+item['path'],sha(item.get('snapshot',item['path'])),item['sha256'])
        driver,dll=helpers/'probe_track_removal_native.exe',helpers/'probe_track_removal_native.dll'
        report['helper_build']={'path':str(helpers/'report.json'),'sha256':sha(helpers/'report.json')}
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();ranges=[];report['static_evidence']=[]
        paths=[BATCH/relative for relative in ('static-v1/voiceBody.json','static-v1/voiceBuilder.json','static-v1/acousticFileReader.json',
                         'static-v1/acousticFileWriter.json','static-v2/acousticCtor.json')]
        if a.sdk_voice:paths += [batch/'static-v1/resolvedDescriptor.json',batch/'static-v1/releaseDescriptor.json']
        for path in paths:
            e=load(path);start,end=int(e['va'],16),int(e['end_va'],16)
            compare('static complete bytes '+e['label'],e['bytes_hex'],image[start-0x140000000:end-0x140000000].hex())
            ranges.append({'label':e['label'],'address':start,'hex':e['bytes_hex']});report['static_evidence'].append({'path':str(path),'sha256':sha(path)})
        observe('baseline',current_tracks)
        if a.sdk_voice:
            for invalid in (-1,True,0.5,'0',2147483648):rpc('sv_get_voice',{'trackIndex':invalid},expect_error=-32602)
            rpc('sv_get_voice',{'trackIndex':len(fixture['tracks'])},expect_error=-32004)
        if a.exercise_retention:
            for index in (0,8):
                label=f'track{index}';remaining=copy.deepcopy(fixture['tracks']);removed=remaining.pop(index)
                check(label+' exercises nonempty preset',bool(removed['mainRef']['voice']['vocalModePreset']))
                mutated=True;v=native('remove',label+' remove',index);state(label+' remove before',v['before'],fixture['tracks']);state(label+' remove after',v['after'],remaining);current_tracks=remaining
                observe(label+'-removed',remaining)
                v=native('undo',label+' undo');state(label+' undo after',v['after'],fixture['tracks']);current_tracks=fixture['tracks'];observe(label+'-undone',current_tracks)
                v=native('redo',label+' redo');state(label+' redo after',v['after'],remaining);current_tracks=remaining;observe(label+'-redone',current_tracks)
                v=native('undo',label+' final undo');state(label+' final undo after',v['after'],fixture['tracks']);current_tracks=fixture['tracks'];observe(label+'-final',current_tracks)
        report['status']='checks_passed_cleanup_pending'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        if process:
            try:
                report['host_before_cleanup']=dict(zip(('alive','exit_code'),process.state()))
                if pending:report['cleanup_unavailable']='remote completion unconfirmed; do not retry or reload'
                elif report['host_before_cleanup']['alive'] and restore:
                    if mutated:
                        compare('cleanup exact listener',snapshot(),owned['after']);check('cleanup owned path',Path(rpc('sv_get_project_info')['fileName']).resolve()==restore)
                        rpc('ui.open_project',{'path':restore.as_posix()});current_tracks=fixture['tracks']
                    if current_tracks is not None:
                        finish('cleanup canonical restored',current_tracks)
                else:report['cleanup_unavailable']='exact process not alive'
                report['host_after_cleanup']=dict(zip(('alive','exit_code'),process.state(10000)))
                check('survives cleanup',report['host_after_cleanup']=={'alive':True,'exit_code':None})
                modules=subprocess.run(['powershell.exe','-NoLogo','-NoProfile','-NonInteractive','-Command',
                        f"$ErrorActionPreference='Stop'; @(Get-Process -Id {report['pid']} | Select-Object -ExpandProperty Modules | Select-Object -ExpandProperty FileName) | ConvertTo-Json"],
                        capture_output=True,text=True,encoding='utf-8',timeout=20,check=True)
                report['module_paths']=json.loads(modules.stdout)
                check('no probe module remains',not any('probe_track_removal_native' in path.casefold() for path in report['module_paths']))
                if restore:
                    for path in (restore,Path(owned['fixture']['source'])):compare('retained source/copy '+str(path),sha(path),owned['fixture']['sha256'])
            except Exception as exc:report.update(status='cleanup_failed',cleanup_failure=repr(exc))
            finally:process.close()
        if report['status']=='checks_passed_cleanup_pending':report['status']='passed' if not report.get('cleanup_unavailable') else 'cleanup_unavailable'
        save();print(json.dumps({'status':report['status'],'steps':len(report['steps']),'calls':len(report['calls']),'checks':len(report['checks'])}))


if __name__=='__main__':main()
