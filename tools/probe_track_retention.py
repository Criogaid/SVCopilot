"""Native C Track removal: history/title, FX/database, attributes/curve retention.

Only an exact ownership-proven test host. No restart, save, input simulation,
Frida, hooks or model memory writes. Full official reads supplement public C
snapshots, and both are compared with the source fixture before deletion.
"""
import argparse
import copy
from datetime import datetime, timezone
import http.client
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess

import probe_track_removal_native as transport
import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot

ROOT=reads.ROOT
BATCH=ROOT/'captures/revalidation-20261018/track-retention-v1'
SOURCE=ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp'


def fx_values(fx):
    room,eq,comp,rev=(fx[key] for key in ('room','postRoomEq','compressor','reverb'))
    return [room[k] for k in ('enabled','positionX','positionY','size','reflectionGain')]+[eq['enabled']]+[
        f[k] for f in eq['filters'] for k in ('freq','gain','q')]+[eq['lowShelf'][k] for k in ('freq','gain')]+[
        comp[k] for k in ('enabled','attack','ratio','threshold')]+[rev['enabled'],{'clean':0,'hall':1,'room':2}[rev['type']]]+[
        rev[k] for k in ('preDelay','decay','dryWetRatio')]


def equal(actual,expected):
    if isinstance(expected,bool):return type(actual) is bool and actual==expected
    if type(expected) is int:return type(actual) in (int,float) and actual==expected
    if isinstance(expected,float) and type(actual) in (int,float):
        return math.isfinite(actual) and math.isfinite(expected) and math.isclose(actual,expected,rel_tol=1e-7,abs_tol=1e-7)
    if isinstance(expected,dict):return isinstance(actual,dict) and actual.keys()==expected.keys() and all(equal(actual[k],v) for k,v in expected.items())
    if isinstance(expected,list):return isinstance(actual,list) and len(actual)==len(expected) and all(equal(x,y) for x,y in zip(actual,expected))
    return actual==expected


def resolved_database(track,index):
    """File oracle for C13070, not a readback-derived expected value.

    Empty-name non-main refs inherit the complete main descriptor. Local
    nonempty languageOverride replaces both override strings; version -2
    inherits, otherwise the local version replaces it. Final -2 becomes -1.
    """
    local=copy.deepcopy(([track['mainRef']]+track['groups'])[index]['database'])
    if index and not local['name']:
        result=copy.deepcopy(track['mainRef']['database'])
        if local['languageOverride']:
            result['languageOverride']=local['languageOverride']
            result['phonesetOverride']=local['phonesetOverride']
        if local['version']!='-2':result['version']=local['version']
    else:result=local
    if result['version']=='-2':result['version']='-1'
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--pid',type=int,required=True);p.add_argument('--owned-report',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--helpers',type=Path,default=BATCH/'native-build-v1');p.add_argument('--read-only',action='store_true')
    a=p.parse_args();out=a.out.resolve()
    if not out.is_relative_to(BATCH) or out.exists():raise ValueError('Use NEW output below retention batch')
    out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    report={'utc':datetime.now(timezone.utc).isoformat(),'status':'incomplete','steps':[],'calls':[],'checks':[],'cases':[],
            'limits':['Normal sample/FX-only derivative, not all Track clone/save/render/lifetime topologies.',
                      'History stamp mismatch and observed title, not universal dirty behavior during pending edits.',
                      'Database identity readings do not prove installed/activated inventory.',
                      'Voice dictionaries compared for retention; scalar default/inheritance semantics not fully adjudicated.',
                      'Official getVoice omits vocalModePreset/vocalModeInherited; their live retention is not proved.']}
    process=None;restore=None;pending=False;need_restore=False;current_path=None;fixture=None;allowed=set()
    def save():
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(label,actual,wanted):
        passed=equal(actual,wanted);report['checks'].append({'label':label,'passed':passed,'actual':actual,'expected':wanted})
        if not passed:raise AssertionError(label)
    def rpc(method,params=None):
        if process and not process.state()[0]:raise RuntimeError('Exact host exited')
        q={'jsonrpc':'2.0','id':len(report['calls'])+1,'method':method,'params':params or {}};row={'request':q};report['calls'].append(row)
        conn=http.client.HTTPConnection('127.0.0.1',28765,timeout=60 if method=='ui.open_project' else 5)
        try:
            conn.request('POST','/',json.dumps(q).encode('utf-8'),{'Content-Type':'application/json'});response=conn.getresponse();raw=response.read(65537)
            row.update(http_status=response.status,response=raw.decode('utf-8'));frame=json.loads(raw)
            if len(raw)>65536 or response.status!=200 or frame.get('id')!=q['id'] or 'error' in frame:raise RuntimeError(frame)
            return frame['result']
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
    def native(action,label,index=0,status=0):
        nonlocal pending
        check(label+' live',list(process.state()),[True,None])
        i=len(report['steps']);target=out/f'{i:03d}-native.json';request=out/f'{i:03d}-request.json'
        q={'action':action,'argument':'project','index':index,'explicit':False,'extended':True,'expectedPath':current_path,'output':str(target),'ranges':ranges}
        request.write_text(json.dumps(q)+'\n',encoding='utf-8');row={'label':label,'request':str(request),'request_sha256':reads.sha(request),'rpc_cursor':len(report['calls'])};report['steps'].append(row);save()
        pending=True
        result=subprocess.run([str(driver),str(a.pid),str(process.path),str(created),str(dll),str(request)],capture_output=True,text=True,encoding='utf-8',timeout=110)
        row.update(driver_exit=result.returncode,driver_stdout=result.stdout,driver_stderr=result.stderr)
        (out/f'{i:03d}-driver.log').write_text(result.stdout+result.stderr,encoding='utf-8')
        if result.returncode:raise RuntimeError('Native thread/module not confirmed complete; do not retry/reload')
        pending=False;value=json.loads(target.read_text(encoding='utf-8'));row.update(output=str(target),output_sha256=reads.sha(target))
        check(label+' native completion',[value['snapshotValid'],value['status'],value['setupStatus'],value['cleanupStatus']],[True,status,0,0])
        check(label+' identity',value['pid']==a.pid and value['guiBefore']==value['guiAfter'] and value['worker']!=value['guiBefore'],True)
        check(label+' loaded bytes',[x['match'] for x in value['loadedByteChecks']],[True]*len(ranges))
        save();return value
    def settle(label,dirty):
        for attempt in range(6):
            value=native('read',label+f' observe{attempt}');s=value['after'];h=s['history']
            check(label+' stamp mismatch',h['stampMismatch'],dirty)
            if h['windowTitle'].endswith('*')==dirty:return s
        raise AssertionError(label+' title did not match history in bounded observations')
    def expected_native(s,expected_tracks,regenerated=()):
        actual=copy.deepcopy(s['tracks']);basic=transport.projection({**fixture,'tracks':expected_tracks})
        check('native count',len(actual),len(basic))
        for i,(track,wanted,saved) in enumerate(zip(actual,basic,expected_tracks)):
            mixer=track.pop('mixer');check(f'native track{i} FX',mixer.pop('fxValues'),fx_values(saved['mixer']['fxParams']))
            check(f'native track{i} mixer',mixer,{**{k:saved['mixer'][k] for k in ('gainDecibel','pan','mute','solo')},'bounced':saved.get('bounced',False)})
            for j,ref in enumerate(track['refs']):
                check(f'native track{i}/ref{j} effective descriptor',ref.pop('database'),resolved_database(saved,j))
            if i in regenerated:
                check(f'native track{i} fresh main UUID',track['refs'][0]['uuid']!=wanted['refs'][0]['uuid'],True)
                track['refs'][0]['uuid']=wanted['refs'][0]['uuid']
        check('native complete attached note content',actual,basic)
    def group_read(handle,saved,label):
        result={'name':call('getName',handle),'notes':[],'curves':{}}
        check(label+' group name',result['name'],saved.get('name',''))
        count=call('getNumNotes',handle);check(label+' note count',count,len(saved['notes']))
        for i,note in enumerate(saved['notes']):
            nh=obj('getNote',handle,[i+1])
            try:attrs=call('getAttributes',nh)
            finally:free(nh)
            expected=copy.deepcopy(note.get('attributes',{}))
            # BCCCE0 always emits these containers/strings even when omitted
            # from the saved sparse attributes; numeric NaN overrides stay absent.
            expected.setdefault('phonemes',[])
            expected.setdefault('languageOverride','')
            expected.setdefault('phonesetOverride','')
            for phoneme in expected.get('phonemes',[]):
                if 'alt' in phoneme:
                    check(label+f'/note{i} file-only alt',phoneme.pop('alt'),0)
            check(label+f'/note{i} attributes',attrs,expected);result['notes'].append(attrs)
        for name,curve in saved['parameters'].items():
            ah=obj('getParameter',handle,[name])
            try:
                points=call('getAllPoints',ah);kind=call('getType',ah);mode=call('getInterpolationMethod',ah)
            finally:free(ah)
            expected_points=[[curve['points'][i],curve['points'][i+1]] for i in range(0,len(curve['points']),2)]
            check(label+'/'+name+' complete points',points,expected_points)
            check(label+'/'+name+' type/mode',[kind,mode],[name,curve['mode']])
            result['curves'][name]={'points':points,'mode':mode,'type':kind}
        return result
    def official_read(label,expected_tracks,native_state):
        first=len(report['calls']);result={'tracks':[],'library':{}};ph=obj('getProject')
        try:
            check(label+' official track count',call('getNumTracks',ph),len(expected_tracks))
            library={g['uuid']:g for g in fixture['library']};count=call('getNumNoteGroupsInLibrary',ph);check(label+' library count',count,len(library))
            for i in range(count):
                gh=obj('getNoteGroup',ph,[i+1])
                try:
                    uuid=call('getUUID',gh);check(label+' library UUID known',uuid in library and uuid not in result['library'],True)
                    result['library'][uuid]=group_read(gh,library[uuid],label+'/library/'+uuid)
                finally:free(gh)
            for i,saved in enumerate(expected_tracks):
                th=obj('getTrack',ph,[i+1]);mh=None;track={'name':call('getName',th),'refs':[]}
                try:
                    check(label+f'/t{i} name',track['name'],saved['name']);mh=obj('getMixer',th);track['fx']=call('getFxParams',mh)
                    check(label+f'/t{i} official FX',track['fx'],saved['mixer']['fxParams'])
                    check(label+f'/t{i} C/official FX',fx_values(track['fx']),native_state['tracks'][i]['mixer']['fxValues'])
                    refs=[saved['mainRef']]+saved['groups'];check(label+f'/t{i} Ref count',call('getNumGroups',th),len(refs))
                    for j,ref in enumerate(refs):
                        rh=obj('getGroupReference',th,[j+1]);gh=None
                        try:
                            voice=call('getVoice',rh);gh=obj('getTarget',rh);uuid=call('getUUID',gh)
                            check(label+f'/t{i}/r{j} C/official UUID',uuid,native_state['tracks'][i]['refs'][j]['uuid'])
                            item={'voice':voice}
                            if j==0:item['main']=group_read(gh,saved['mainGroup'],label+f'/t{i}/main')
                            else:check(label+f'/t{i}/r{j} UUID',uuid,ref['groupID'])
                            track['refs'].append(item)
                        finally:
                            if gh is not None:free(gh)
                            free(rh)
                    result['tracks'].append(track)
                finally:
                    if mh is not None:free(mh)
                    free(th)
        finally:free(ph)
        path=out/(label+'.json');path.write_text(json.dumps(result,ensure_ascii=False)+'\n',encoding='utf-8')
        report.setdefault('official',[]).append({'label':label,'path':str(path),'sha256':reads.sha(path),'rpc_begin':first,'rpc_end':len(report['calls'])})
        save();print(label+' full official content checked',flush=True);return result
    def open_case(path,data):
        nonlocal need_restore,current_path,fixture
        check('open ownership',snapshot(),owned['after']);current=rpc('sv_get_project_info')
        check('current path owned',Path(current['fileName']).resolve() in allowed,True)
        need_restore=True;rpc('ui.open_project',{'path':path.as_posix()});info=rpc('sv_get_project_info');current_path=info['fileName'];fixture=data
        check('opened path',str(Path(current_path).resolve()),str(path));check('opened count',info['trackCount'],len(data['tracks']))
        native('finish','finish cold environment')
    try:
        owned_path=a.owned_report.resolve();owned=json.loads(owned_path.read_text(encoding='utf-8'))
        check('ownership proof',owned_path.is_relative_to(ROOT/'captures') and owned['new_pid']==a.pid and owned['status']=='deployed_and_open_readback_passed' and owned['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP',True)
        check('live identity',snapshot(),owned['after']);process=transport.Process(a.pid);created=transport.filetime(process);restore=Path(owned['fixture']['copy']).resolve();allowed={restore}
        report.update(pid=a.pid,identity=owned['after'],creation_filetime=created,ownership={'path':str(owned_path),'sha256':reads.sha(owned_path)})
        check('source/copy/DLL',[reads.sha(SOURCE),reads.sha(restore),reads.sha(process.path.with_name('dwmapi.dll')),reads.sha(ROOT/'adapter/dwmapi.dll')],[owned['fixture']['sha256']]*2+[owned['installed_after_sha256']]*2)
        helpers=a.helpers.resolve();build=json.loads((helpers/'report.json').read_text(encoding='utf-8'));check('native build',helpers.is_relative_to(BATCH) and build['status']=='passed',True)
        for item in build['outputs']:check('built helper '+item['path'],reads.sha(Path(item['path'])),item['sha256'])
        driver=helpers/'probe_track_removal_native.exe';dll=helpers/'probe_track_removal_native.dll';report['helper_build']={'path':str(helpers/'report.json'),'sha256':reads.sha(helpers/'report.json')}
        paths=list((BATCH/'dirty-static-v1').glob('*.json'))+list((BATCH/'copy-static-v1').glob('*.json'))
        paths=[path for path in paths if path.name!='index.json']
        original=ROOT/'captures/revalidation-20261018/track-removal-v1'
        paths += [original/'static-v1/removeBody.json',original/'static-v1/removeCore.json',BATCH/'dirty-static-v2/undoPerform.json']
        ranges=[];report['static_evidence']=[];image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        for path in paths:
            e=json.loads(path.read_text(encoding='utf-8'));address=int(e['va'],16)
            check('static bytes '+e['label'],e['bytes_hex'],image[address-0x140000000:int(e['end_va'],16)-0x140000000].hex())
            ranges.append({'label':e['label'],'address':address,'hex':e['bytes_hex']});report['static_evidence'].append({'path':str(path),'sha256':reads.sha(path)})
        source=json.loads(SOURCE.read_bytes().rstrip(b'\0'))
        varied_path=ROOT/'captures/revalidation-20261018/fx-sdk-v1/sdk-live-v4/fx-varied.svp';varied=json.loads(varied_path.read_bytes().rstrip(b'\0'))
        restored=copy.deepcopy(varied)
        for before,after in zip(source['tracks'],restored['tracks']):after['mixer']['fxParams']=copy.deepcopy(before['mixer']['fxParams'])
        check('varied fixture FX only',restored,source);varied_copy=out/'fx-varied.svp';shutil.copyfile(varied_path,varied_copy);allowed.add(varied_copy)
        report['fixtures']=[{'path':str(restore),'sha256':reads.sha(restore),'name':'sample'},{'path':str(varied_copy),'sha256':reads.sha(varied_copy),'name':'fx-varied'}]
        for label,path,data in [('sample',restore,source),('fx-varied',varied_copy,varied)]:
            if a.read_only and label!='sample':break
            open_case(path,data);base=settle(label+' baseline',False);expected_native(base,data['tracks']);baseline=official_read(label+'-baseline',data['tracks'],base)
            if a.read_only:continue
            rejected=native('remove',label+' reject count',len(data['tracks']),-7)
            check(label+' reject unchanged',rejected['after'],rejected['before'])
            native('remove',label+' remove6',6);after=settle(label+' removed',True);remaining=copy.deepcopy(data['tracks']);remaining.pop(6);expected_native(after,remaining)
            removed=official_read(label+'-removed',remaining,after);wanted=copy.deepcopy(baseline);wanted['tracks'].pop(6);check(label+' official delete projection',removed,wanted)
            native('undo',label+' undo');undone=settle(label+' undone',False);expected_native(undone,data['tracks'],[6]);back=official_read(label+'-undone',data['tracks'],undone);check(label+' full official undo retention',back,baseline)
            native('redo',label+' redo');redone=settle(label+' redone',True);expected_native(redone,remaining);again=official_read(label+'-redone',remaining,redone);check(label+' full official redo retention',again,removed)
            native('undo',label+' final undo');final=settle(label+' final',False);expected_native(final,data['tracks'],[6]);last=official_read(label+'-final',data['tracks'],final);check(label+' full official final retention',last,baseline)
            report['cases'].append({'fixture':label,'index':6,'baseline_stamp':base['history'],'removed_stamp':after['history'],'undone_stamp':undone['history'],'redone_stamp':redone['history'],'final_stamp':final['history']});save()
        report['status']='checks_passed_cleanup_pending'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:
        if process:
            try:
                report['host_before_cleanup']=dict(zip(('alive','exit_code'),process.state()))
                if need_restore and not pending and report['host_before_cleanup']['alive']:
                    check('restore identity',snapshot(),owned['after']);check('restore allowed path',Path(rpc('sv_get_project_info')['fileName']).resolve() in allowed,True)
                    rpc('ui.open_project',{'path':restore.as_posix()});check('restored path',str(Path(rpc('sv_get_project_info')['fileName']).resolve()),str(restore))
                elif need_restore:report.update(status='restore_unavailable',restore_unavailable='pending remote thread or exact process exited')
            except Exception as exc:report.update(status='restore_failed',restore_failure=repr(exc))
            finally:
                try:report['host_after_cleanup']=dict(zip(('alive','exit_code'),process.state(10000)))
                except Exception as exc:report['final_process_observation_failure']=repr(exc)
                finally:process.close()
        try:
            if restore:check('retained source/copy',[reads.sha(SOURCE),reads.sha(restore)],[owned['fixture']['sha256']]*2)
            for item in report.get('fixtures',[]):check('retained fixture '+item['name'],reads.sha(Path(item['path'])),item['sha256'])
        except Exception as exc:report.update(status='retention_failed',retention_failure=repr(exc))
        if report['status']=='checks_passed_cleanup_pending':report['status']='passed'
        save();print(json.dumps({'status':report['status'],'steps':len(report['steps']),'checks':len(report['checks']),'calls':len(report['calls'])}))


if __name__=='__main__':main()
