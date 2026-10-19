"""Exact-owned C DB bind/history matrix on the unchanged sample test copy.

Uses only validated SDK setters and native read snapshots. No hooks, debugger,
input simulation, model writes, voice/recovery-file edits or catalogue lookup.
"""
import argparse
import copy
from datetime import datetime,timezone
import http.client
import json
from pathlib import Path
import subprocess
import probe_track_removal_native as transport
from probe_voice_state import canonical
from probe_track_retention import resolved_database
from revalidate_live_readonly import snapshot

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/database-setters-v1'
KEYS=('name','language','phoneset','languageOverride','phonesetOverride','backendType','version')
def load(path):return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path):return transport.reads.sha(Path(path))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--owned-report',type=Path,required=True)
    p.add_argument('--helpers',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert not out.exists() and out.is_relative_to(BATCH)
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','utc':datetime.now(timezone.utc).isoformat(),'checks':[],'steps':[],'calls':[],
            'counts':{'changed':0,'noops':0,'history':0,'rejected':0},
            'limits':['Known sample descriptors, not installed/activated inventory or audible synthesis.',
                      'No per-atomic live ownership trace; caller overwrite and complete value/history readback only.',
                      'Arbitrary stale/foreign/detached and pending host objects, allocation failures and all UTF8 lengths unproved.']}
    process=None;pending=False;mutated=False;owned=None;fixture_path=None;baseline=None
    def save():(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(label,value):
        report['checks'].append({'label':label,'passed':bool(value)});save()
        if not value:raise AssertionError(label)
    def same(label,x,y):
        if x!=y:report['difference']={'label':label,'actual':x,'expected':y}
        check(label,x==y)
    def rpc(method,params=None):
        check('exact host before '+method,process.state()==(True,None))
        q={'jsonrpc':'2.0','id':len(report['calls'])+1,'method':method,'params':params or {}}
        row={'request':q};report['calls'].append(row);save()
        connection=http.client.HTTPConnection('127.0.0.1',28765,timeout=60 if method=='ui.open_project' else 5)
        try:
            connection.request('POST','/',json.dumps(q).encode('utf-8'),{'Content-Type':'application/json'})
            response=connection.getresponse();raw=response.read(65537);row.update(http_status=response.status,response=raw.decode('utf-8'))
            value=json.loads(raw);check('RPC envelope '+method,response.status==200 and len(raw)<=65536 and value.get('id')==q['id'] and 'error' not in value)
            return value['result']
        except Exception as exc:row['failure']=repr(exc);raise
        finally:connection.close();save()
    def native(action,label,write=None,explicit=False,status=0):
        nonlocal pending
        same(label+' listener',snapshot(),owned['after']);check(label+' alive',process.state()==(True,None))
        index=len(report['steps']);target=out/f'{index:03d}-native.json'
        q={'action':action,'argument':'project','index':0,'explicit':explicit,'extended':True,'voiceState':True,'localDatabase':True,
           'expectedPath':str(fixture_path),'output':str(target),'ranges':ranges}
        if write is not None:q['databaseWrite']=write
        request=out/f'{index:03d}-request.json';request.write_text(json.dumps(q)+'\n',encoding='utf-8')
        row={'label':label,'request':str(request),'request_sha256':sha(request),'rpc_cursor':len(report['calls'])};report['steps'].append(row)
        pending=True;save()
        result=subprocess.run([str(helpers/'probe_track_removal_native.exe'),str(report['pid']),str(process.path),str(report['creation_filetime']),
                               str(helpers/'probe_track_removal_native.dll'),str(request)],capture_output=True,text=True,encoding='utf-8',timeout=110)
        row.update(driver_exit=result.returncode,driver_stdout=result.stdout,driver_stderr=result.stderr)
        check(label+' terminal unload',result.returncode==0 and 'run terminal 0\nunload thread ' in result.stdout and result.stdout.endswith('unload terminal 1\n'))
        pending=False;value=load(target);row.update(output=str(target),output_sha256=sha(target));save()
        check(label+' native GUI/status',value['pid']==report['pid'] and value['guiBefore']==value['guiAfter']!=value['worker'] and value['snapshotValid'] and value['setupStatus']==value['cleanupStatus']==0 and value['status']==status)
        check(label+' whole loaded contracts',len(value['loadedByteChecks'])==len(ranges) and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(value['loadedByteChecks'],ranges)))
        return value
    def state(label,value,expected):
        same(label+' path',str(Path(value['path']).resolve()),str(fixture_path))
        same(label+' complete captured content',value['tracks'],expected)
    def effective(tracks,t,r):
        local=tracks[t]['refs'][r]['localDatabase'];main=tracks[t]['refs'][0]['localDatabase'];result=copy.deepcopy(local)
        if r and not local['name']:
            result=copy.deepcopy(main)
            if local['languageOverride']:result.update(languageOverride=local['languageOverride'],phonesetOverride=local['phonesetOverride'])
            if local['version']!='-2':result['version']=local['version']
        if result['version']=='-2':result['version']='-1'
        return result
    def apply(tracks,write):
        changed=copy.deepcopy(tracks);t,r=write['track'],write['ref']
        changed[t]['refs'][r]['localDatabase']=dict(zip(KEYS,write['fields']))
        for j,ref in enumerate(changed[t]['refs']):ref['database']=effective(changed,t,j)
        return changed
    def written(label,value,expected,write,explicit):
        state(label+' after',value['after'],expected)
        result=value['databaseWrite'];same(label+' C read success',result['readStatus'],0)
        same(label+' C readback',result['afterSdk'],expected[write['track']]['refs'][write['ref']]['database'])
        same(label+' explicit owner',result['activeAfterCall'],explicit)
        same(label+' session snapshot',value['after']['sessionActive'],explicit)
        same(label+' entire caller overwritten',result['callerAfterHex'],'dd'*256)
    try:
        owner_path=a.owned_report.resolve();owned=load(owner_path)
        check('detached ownership',owner_path.is_relative_to(ROOT/'captures') and owned['status']=='deployed_and_open_readback_passed' and owned['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        same('initial listener',snapshot(),owned['after']);process=transport.Process(owned['new_pid'])
        fixture_path=Path(owned['fixture']['copy']).resolve();fixture=load(fixture_path)
        report.update(pid=owned['new_pid'],identity=owned['after'],creation_filetime=transport.filetime(process),
                      ownership={'path':str(owner_path),'sha256':sha(owner_path)},fixture={'path':str(fixture_path),'sha256':sha(fixture_path)})
        check('source/copy identity',sha(fixture_path)==sha(owned['fixture']['source'])==owned['fixture']['sha256'])
        for path in (ROOT/'adapter/dwmapi.dll',process.path.with_name('dwmapi.dll')):check('DLL '+str(path),sha(path)==owned['installed_after_sha256'])
        helpers=a.helpers.resolve();build=load(helpers/'report.json');check('frozen helper build',helpers.is_relative_to(BATCH) and build['status']=='passed')
        for row in build['sources']+build['outputs']:check('helper provenance '+row['path'],sha(row.get('snapshot',row['path']))==row['sha256'])
        report['helper_build']={'path':str(helpers/'report.json'),'sha256':sha(helpers/'report.json')}
        raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();ranges=[];report['static_evidence']=[]
        for directory,labels in [('static-v1',['databaseSetter','descriptorEqual','descriptorAssign','descriptorCopy','databaseActionUndo','databaseActionPerform']),('static-v2',['actionPerformBridge'])]:
            for label in labels:
                path=BATCH/directory/(label+'.json');evidence=load(path);start,end=int(evidence['va'],16),int(evidence['end_va'],16)
                check('static '+label,bytes.fromhex(evidence['bytes_hex'])==raw[start-0x140000000:end-0x140000000])
                ranges.append({'label':label,'address':start,'hex':evidence['bytes_hex']})
                report['static_evidence'].append({'path':str(path),'sha256':sha(path)})
        for folder,labels in [('voice-c-v1/static-v1',('resolvedDescriptor','releaseDescriptor')),
                              ('note-text-setters-v1/string-static-v1',('utf8_ctor','string_release'))]:
            for label in labels:
                path=ROOT/'captures/revalidation-20261018'/folder/(label+'.json');evidence=load(path)
                start,end=int(evidence['va'],16),int(evidence['end_va'],16)
                check('retained shared static '+label,bytes.fromhex(evidence['bytes_hex'])==raw[start-0x140000000:end-0x140000000])
                ranges.append({'label':label,'address':start,'hex':evidence['bytes_hex']})
                report['static_evidence'].append({'path':str(path),'sha256':sha(path)})
        same('loaded test path',str(Path(rpc('sv_get_project_info')['fileName']).resolve()),str(fixture_path))
        active=rpc('session.status')['active'];value=native('finish' if active else 'read','initial finish if active')
        check('initial inactive',not value['after']['sessionActive']);baseline=copy.deepcopy(value['after']['tracks']);report['baseline']=baseline;save()
        projected=transport.projection(fixture);same('file Track count',len(baseline),len(projected))
        for t,(actual,saved) in enumerate(zip(baseline,fixture['tracks'])):
            same(f't{t} names',actual['name'],saved['name']);same(f't{t} Ref count',len(actual['refs']),1+len(saved['groups']))
            for r,(ref,file_ref) in enumerate(zip(actual['refs'],[saved['mainRef']]+saved['groups'])):
                same(f't{t}/r{r} raw local descriptor',ref['localDatabase'],file_ref['database'])
                same(f't{t}/r{r} effective descriptor',ref['database'],resolved_database(saved,r))
                same(f't{t}/r{r} canonical voice',ref['voiceState'],canonical(file_ref['voice']))
                ordinary={k:v for k,v in ref.items() if k not in ('database','localDatabase','voiceState')}
                if not r:ordinary['uuid']=projected[t]['refs'][r]['uuid']
                same(f't{t}/r{r} complete Note/navigation',ordinary,projected[t]['refs'][r])
        donor=next(i for i,track in enumerate(fixture['tracks']) if track['mainRef']['database']['name']!=fixture['tracks'][0]['mainRef']['database']['name'])
        fields=[resolved_database(fixture['tracks'][donor],0)[key] for key in KEYS]
        report['donor']={'track':donor,'fields':fields};save()
        for target,r,explicit in [('track',0,False),('ref',0,True),('ref',1,False),('ref',2,True)]:
            label=f'{target}-ref{r}';write={'target':target,'track':0,'ref':r,'fields':fields}
            expected=apply(baseline,write);check(label+' actual change',expected!=baseline);mutated=True;save()
            value=native('database',label,write,explicit);state(label+' before',value['before'],baseline);written(label,value,expected,write,explicit)
            check(label+' history increment',value['after']['history']['cursor']==value['before']['history']['cursor']+1 and value['after']['history']['stampMismatch'])
            report['counts']['changed']+=1
            for no_op_explicit in (False,True):
                no_op=native('database',label+f' no-op {no_op_explicit}',write,no_op_explicit);state(label+' no-op before',no_op['before'],expected)
                written(label+' no-op',no_op,expected,write,no_op_explicit)
                same(label+' no-op native history',{k:v for k,v in no_op['after']['history'].items() if k!='windowTitle'},
                     {k:v for k,v in no_op['before']['history'].items() if k!='windowTitle'});report['counts']['noops']+=1
            for action,expected_state in [('undo',baseline),('redo',expected),('undo',baseline)]:
                step=native(action,label+' '+action);state(label+' '+action,step['after'],expected_state)
                check(label+' '+action+' cursor',step['after']['history']['cursor']==step['before']['history']['cursor']+(-1 if action=='undo' else 1))
                same(label+' '+action+' dirty',step['after']['history']['stampMismatch'],action=='redo')
                check(label+' history inactive',not step['after']['sessionActive']);report['counts']['history']+=1
            mutated=False;save();print(label+' change/no-op/undo/redo/undo passed',flush=True)
        for label,extra,status in [('null-ref',{'target':'null-ref'},-2),('null-track',{'target':'null-track'},-2),
                                   ('wrong-ref',{'target':'wrong-ref'},-3),('wrong-track',{'target':'wrong-track'},-3),
                                   ('null-descriptor',{'nullDescriptor':True},-2),('empty-name',{'fields':['']+fields[1:]},-3)]+[
                                   (f'{kind}-{i}',{kind:i},-3) for kind in ('unterminatedField','invalidUtf8Field') for i in range(7)]:
            write={'target':'ref','track':0,'ref':1,'fields':fields,**extra}
            if write['target'] in ('track','null-track','wrong-track'):write['ref']=0
            step=native('database',label,write,status=status)
            same(label+' entire state unchanged',step['after'],step['before']);written(label,step,baseline,write,False);report['counts']['rejected']+=1
        check('final session inactive',rpc('session.status')['active'] is False);report['status']='checks_passed_cleanup_pending'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        report['pending_remote_completion']=pending
        if process:
            try:
                if mutated and not pending and baseline is not None and process.state()==(True,None):
                    report['restoration']=rpc('ui.open_project',{'path':str(fixture_path)})
                    active=rpc('session.status')['active'];clean=native('finish' if active else 'read','failure restore')
                    restored=copy.deepcopy(baseline)
                    for track,actual in zip(restored,clean['after']['tracks']):track['refs'][0]['uuid']=actual['refs'][0]['uuid']
                    state('failure restored content',clean['after'],restored);check('failure restore inactive',not clean['after']['sessionActive'])
                report['host_after']=dict(zip(('alive','exit_code'),process.state(10000)))
                check('survival',report['host_after']=={'alive':True,'exit_code':None});same('final listener',snapshot(),owned['after'])
                command=f"$ErrorActionPreference='Stop'; @(Get-Process -Id {report['pid']} | Select-Object -ExpandProperty Modules | Select-Object -ExpandProperty FileName) | ConvertTo-Json"
                modules=subprocess.run(['powershell.exe','-NoLogo','-NoProfile','-NonInteractive','-Command',command],capture_output=True,text=True,encoding='utf-8',check=True,timeout=20)
                report['module_paths']=json.loads(modules.stdout);check('unloaded probe',not any('probe_track_removal_native' in path.casefold() for path in report['module_paths']))
                check('unchanged files',sha(fixture_path)==sha(owned['fixture']['source'])==owned['fixture']['sha256'])
            except Exception as exc:report.update(status='cleanup_failed',cleanup_failure=repr(exc))
            finally:process.close()
        if report['status']=='checks_passed_cleanup_pending':report['status']='passed'
        save();print(json.dumps({'status':report['status'],'counts':report['counts'],'checks':len(report['checks']),'steps':len(report['steps'])}))


if __name__=='__main__':main()
