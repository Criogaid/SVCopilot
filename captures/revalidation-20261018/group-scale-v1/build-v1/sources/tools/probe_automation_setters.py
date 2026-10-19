"""Exact-owned public C Automation add/upsert/index removal/history matrix.

Expected points come from the unchanged sample and scalar operations below.
Official bridge readback is additional evidence, never the expected value.
No hooks, debugger, input simulation, raw model writes or project edits.
"""
import argparse
import copy
import http.client
import json
from pathlib import Path
import struct
import subprocess
from datetime import datetime,timezone
import probe_track_removal_native as transport
from revalidate_live_readonly import snapshot

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/automation-setters-v1'
def load(path):return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path):return transport.reads.sha(Path(path))
def f32(value):return struct.unpack('<f',struct.pack('<f',value))[0]


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--owned-report',type=Path,required=True)
    p.add_argument('--helpers',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True)
    (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','utc':datetime.now(timezone.utc).isoformat(),'calls':[],'steps':[],'checks':[],
            'counts':{'changed':0,'noops':0,'history':0,'rejected':0},
            'limits':['Sample attached state; no arbitrary lifetime/foreign/detached/real pending state proof.',
                      'No hooks/atomic refcount trace/audible synthesis; invalid float refusal before native clamp.',
                      'Native snapshots cover captured Track/Ref/Note/voice/Mixer-FX fields plus target curve.']}
    process=None;owner=None;pending=False;mutated=False;fixture_path=None;baseline=None;ranges=[]
    def save():(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(label,value):
        report['checks'].append({'label':label,'passed':bool(value)})
        if not value:save();raise AssertionError(label)
    def same(label,actual,expected):
        if actual!=expected:report['difference']={'label':label,'actual':actual,'expected':expected}
        check(label,actual==expected)
    def rpc(method,params=None):
        same('exact process before '+method,process.state(),(True,None))
        request={'jsonrpc':'2.0','id':len(report['calls'])+1,'method':method,'params':params or {}}
        row={'request':request};report['calls'].append(row)
        conn=http.client.HTTPConnection('127.0.0.1',28765,timeout=60 if method=='ui.open_project' else 5)
        try:
            conn.request('POST','/',json.dumps(request,allow_nan=False).encode('utf-8'),{'Content-Type':'application/json'})
            response=conn.getresponse();raw=response.read(65537);row.update(http_status=response.status,response=raw.decode('utf-8'))
            frame=json.loads(raw);check('RPC envelope '+method,response.status==200 and len(raw)<=65536 and frame.get('id')==request['id'] and 'error' not in frame)
            return frame['result']
        except Exception as error:row['failure']=repr(error);raise
        finally:conn.close();save()
    def call(method,handle=None,values=None):
        params={'method':method,'args':values or []}
        if handle is not None:params['handle']=handle
        return rpc('bridge.call',params)
    def official(query,points):
        handles=[]
        def obj(method,handle=None,values=None):
            token=call(method,handle,values)['__handle__'];handles.append(token);return token
        try:
            ph=obj('getProject');th=obj('getTrack',ph,[query['track']+1]);rh=obj('getGroupReference',th,[query['ref']+1])
            gh=obj('getTarget',rh);ah=obj('getParameter',gh,[query['type']])
            same('official exact target points',call('getAllPoints',ah),points)
        finally:
            for handle in reversed(handles):rpc('bridge.free',{'handle':handle})
    def native(action,label,query,explicit=False,wanted=0):
        nonlocal pending
        same(label+' listener',snapshot(),owner['after']);same(label+' alive',process.state(),(True,None))
        index=len(report['steps']);target=out/f'{index:03d}-native.json';request=out/f'{index:03d}-request.json'
        q={'action':action,'argument':'project','index':0,'explicit':explicit,'extended':True,'voiceState':True,
           'localDatabase':True,'automationWrite':query,'expectedPath':str(fixture_path),'output':str(target),'ranges':ranges}
        request.write_text(json.dumps(q,allow_nan=False)+'\n',encoding='utf-8')
        row={'label':label,'request':str(request),'request_sha256':sha(request),'rpc_cursor':len(report['calls'])};report['steps'].append(row)
        pending=True;save()
        result=subprocess.run([str(helpers/'probe_track_removal_native.exe'),str(report['pid']),str(process.path),str(report['creation_filetime']),
                               str(helpers/'probe_track_removal_native.dll'),str(request)],capture_output=True,text=True,encoding='utf-8',timeout=110)
        row.update(driver_exit=result.returncode,driver_stdout=result.stdout,driver_stderr=result.stderr)
        if 'run terminal ' in result.stdout and result.stdout.endswith('unload terminal 1\n'):pending=False
        check(label+' terminal run/unload',result.returncode==0 and not pending and 'run terminal 0\n' in result.stdout)
        value=load(target);row.update(output=str(target),output_sha256=sha(target));save()
        check(label+' GUI snapshot/status',value['pid']==report['pid'] and value['guiBefore']==value['guiAfter']!=value['worker'] and
              value['snapshotValid'] and value['setupStatus']==value['cleanupStatus']==0 and value['status']==wanted)
        check(label+' whole loaded contracts',len(value['loadedByteChecks'])==len(ranges) and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(value['loadedByteChecks'],ranges)))
        return value
    def expected(query):
        track=fixture['tracks'][query['track']]
        group=track['mainGroup'] if query['ref']==0 else library[track['groups'][query['ref']-1]['groupID']]
        flat=group['parameters'][query['type']]['points']
        return [[flat[i],f32(flat[i+1])] for i in range(0,len(flat),2)]
    def state(label,value,query,points):
        same(label+' captured other content',value['tracks'],baseline)
        same(label+' target type',value['automation']['type'],query['type'])
        same(label+' independent target points',value['automation']['points'],points)
    try:
        owner_path=a.owned_report.resolve();owner=load(owner_path)
        check('detached ownership',owner_path.is_relative_to(BATCH) and owner['status']=='deployed_and_open_readback_passed' and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        same('initial exact listener',snapshot(),owner['after']);process=transport.Process(owner['new_pid'])
        fixture_path=Path(owner['fixture']['copy']).resolve();fixture=load(fixture_path);library={g['uuid']:g for g in fixture['library']}
        report.update(pid=owner['new_pid'],identity=owner['after'],creation_filetime=transport.filetime(process),
                      ownership={'path':str(owner_path),'sha256':sha(owner_path)},fixture={'path':str(fixture_path),'sha256':sha(fixture_path)})
        for path in (fixture_path,Path(owner['fixture']['source'])):same('fixture SHA '+str(path),sha(path),owner['fixture']['sha256'])
        for path in (ROOT/'adapter/dwmapi.dll',process.path.with_name('dwmapi.dll')):same('DLL SHA '+str(path),sha(path),owner['installed_after_sha256'])
        same('loaded test copy',str(Path(rpc('sv_get_project_info')['fileName']).resolve()),str(fixture_path))
        helpers=a.helpers.resolve();build=load(helpers/'report.json')
        check('frozen Automation helper',helpers.is_relative_to(BATCH) and build['status']=='passed' and build['features']==['automation'])
        for row in build['sources']+build['outputs']:same('helper provenance '+row['path'],sha(row.get('snapshot',row['path'])),row['sha256'])
        report['helper_build']={'path':str(helpers/'report.json'),'sha256':sha(helpers/'report.json')}
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();report['static_evidence']=[]
        paths=[]
        for folder in range(1,7):
            paths.extend(path for path in sorted((BATCH/f'static-v{folder}').glob('*.json')) if path.stem not in ('index','methods'))
        paths.extend([ROOT/'captures/revalidation-20261018/note-text-setters-v1/string-static-v1'/f'{name}.json' for name in ('utf8_ctor','string_release')])
        for path in paths:
            e=load(path);start,end=int(e['va'],16),int(e['end_va'],16)
            same('static bytes '+e['label'],e['bytes_hex'],image[start-0x140000000:end-0x140000000].hex())
            if not any(row['address']==start for row in ranges):ranges.append({'label':e['label'],'address':start,'hex':e['bytes_hex']})
            report['static_evidence'].append({'path':str(path),'sha256':sha(path)})
        check('bounded whole ranges',0<len(ranges)<=32)
        base_query={'track':6,'ref':1,'type':'mouthOpening','operation':'add','blick':0,'value':0}
        active=rpc('session.status')['active'];initial=native('finish' if active else 'read','initial read/finish',base_query)
        baseline=copy.deepcopy(initial['after']['tracks']);report['baseline']=baseline
        same('baseline target file',initial['after']['automation']['points'],expected(base_query))
        projected=transport.projection(fixture)
        same('file Track count',len(baseline),len(projected))
        for i,(track,wanted) in enumerate(zip(baseline,projected)):
            same(f't{i} name/index',[track['name'],track['index']],[wanted['name'],wanted['index']])
            same(f't{i} Ref count',len(track['refs']),len(wanted['refs']))
            for j,(ref,file_ref) in enumerate(zip(track['refs'],wanted['refs'])):
                ordinary={key:value for key,value in ref.items() if key not in ('database','localDatabase','voiceState')}
                if not j:ordinary['uuid']=file_ref['uuid']
                same(f't{i}/r{j} file Note/navigation',ordinary,file_ref)
        first=expected(base_query)
        cases=[dict(base_query,blick=-1234,value=0.1),dict(base_query,blick=first[1][0],value=0.25),
               *[dict(base_query,operation='remove',index=i) for i in (0,2,3)],
               {'track':0,'ref':0,'type':'pitchDelta','operation':'add','blick':9007199254740993,'value':1200},
               *[{'track':0,'ref':0,'type':kind,'operation':'add','blick':-99,'value':value}
                 for kind,values in [('loudness',(-48,24)),('mouthOpening',(-1,1))] for value in values]]
        for i,query in enumerate(cases):
            label=f'case{i}-{query["operation"]}-{query["type"]}';old=expected(query);new=copy.deepcopy(old)
            if query['operation']=='add':
                updated={int(t):v for t,v in old};updated[query['blick']]=f32(query['value']);new=[[t,v] for t,v in sorted(updated.items())]
            else:new.pop(query['index'])
            mutated=True;step=native('automation',label,query,explicit=bool(i%2))
            state(label+' before',step['before'],query,old);state(label+' after',step['after'],query,new)
            check(label+' history cursor',step['after']['history']['cursor']==step['before']['history']['cursor']+1)
            check(label+' dirty',step['after']['history']['stampMismatch'])
            same(label+' explicit owner',step['automationWrite']['activeAfterCall'],bool(i%2));official(query,new)
            report['counts']['changed']+=1
            if query['operation']=='add':
                for explicit in (False,True):
                    noop=native('automation',label+f'-noop-{explicit}',query,explicit=explicit)
                    state(label+' noop',noop['after'],query,new)
                    for key in ('count','cursor','currentStamp','savedStamp','stampMismatch'):
                        same(label+' noop history '+key,noop['after']['history'][key],noop['before']['history'][key])
                    same(label+' noop explicit owner',noop['automationWrite']['activeAfterCall'],explicit);report['counts']['noops']+=1
            for action,wanted in [('undo',old),('redo',new),('undo',old)]:
                item=native(action,label+'-'+action,query);state(label+' '+action,item['after'],query,wanted)
                same(label+' '+action+' dirty',item['after']['history']['stampMismatch'],action=='redo')
                check(label+' '+action+' cursor',item['after']['history']['cursor']==item['before']['history']['cursor']+(-1 if action=='undo' else 1))
                official(query,wanted);report['counts']['history']+=1
            mutated=False;save();print(label+' change/history/restored passed',flush=True)
        invalid=[(dict(base_query,target='null'),-2),(dict(base_query,target='wrong'),-3),
                 (dict(base_query,special='nan'),-3),(dict(base_query,special='inf'),-3),
                 (dict(base_query,value=1.0000000000000002),-3),(dict(base_query,value=-1.0000000000000002),-3),
                 *[(dict(base_query,operation='remove',index=index),status) for index,status in [(-1,-3),(4,-7),(2147483647,-7)]]]
        for i,(query,wanted) in enumerate(invalid):
            step=native('automation',f'refusal{i}',query,wanted=wanted)
            state('refusal',step['after'],query,expected(query))
            same('refusal history unchanged',step['after']['history'],step['before']['history'])
            check('refusal inactive',not step['after']['sessionActive']);report['counts']['rejected']+=1
        check('final session inactive',rpc('session.status')['active'] is False)
        report['status']='checks_passed_cleanup_pending'
    except Exception as error:report.update(status='failed',failure=repr(error));raise
    finally:
        try:
            if process and process.state()==(True,None):
                if pending:report['cleanup_unavailable']='remote completion unconfirmed; no retry or reload'
                else:
                    same('cleanup listener',snapshot(),owner['after'])
                    if mutated:rpc('ui.open_project',{'path':fixture_path.as_posix()})
                    final=native('read','final restored read',base_query)
                    if baseline is not None:state('final restored',final['after'],base_query,expected(base_query))
                    check('cleanup inactive',rpc('session.status')['active'] is False)
                report['host_after_cleanup']=dict(zip(('alive','exit_code'),process.state(10000)))
                same('10s survival',report['host_after_cleanup'],{'alive':True,'exit_code':None})
                for path in (fixture_path,Path(owner['fixture']['source'])):same('retained fixture '+str(path),sha(path),owner['fixture']['sha256'])
            else:report['cleanup_unavailable']='exact process not alive'
        except Exception as error:report.update(status='cleanup_failed',cleanup_failure=repr(error))
        finally:
            report['pending_remote_completion']=pending
            if process:process.close()
            if report['status']=='checks_passed_cleanup_pending':report['status']='passed' if not report.get('cleanup_unavailable') else 'cleanup_unavailable'
            save();print(json.dumps({'status':report['status'],'counts':report['counts'],'steps':len(report['steps'])}))
    if report['status']!='passed':raise SystemExit(1)


if __name__=='__main__':main()
