"""Exact-owned, read-only file/native/bridge pitch-control comparison.

Never invoke a Point getter on a known Curve. The legacy mistype is tested by
bare getPoints catalogue lookup (no native entry), then verified qualified reads.
No project open, model mutation, hooks, simulated input or unsupported ABI calls.
"""
import argparse
import copy
import http.client
import json
from pathlib import Path
import shutil
import subprocess
import time
import probe_track_removal_native as transport
from probe_track_retention import equal, fx_values, resolved_database
from revalidate_live_readonly import snapshot

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/pitch-controls-v1'
def load(p):return json.loads(Path(p).read_bytes().rstrip(b'\0'))
def sha(p):return transport.reads.sha(Path(p))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('owned-report','helpers','out'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--reference-report',type=Path,help='Prior completed native report for an existing process; fresh deployment bootstraps FILETIME from its held process handle')
    p.add_argument('--expect',choices=('legacy','fixed'),required=True)
    a=p.parse_args();out=a.out.resolve();helpers=a.helpers.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','expect':a.expect,'checks':[],'calls':[],'steps':[],'groups':[],
       'inputs':[],'restored':False,'pending_remote_completion':False,
       'limits':['Normal sample state only, no setter/undo/pending/invalid-handle proof.',
                 'Private C native fields and official bridge getters, no new public typed C interface.',
                 'getValueAt/interpolation, control IDs and script metadata outside this milestone.']}
    process=None;owner=None;handles=[];session_observed=False;active_before=None
    def save():(out/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});save();assert v,s
    def same(s,x,y):
        if not equal(x,y):r['difference']={'label':s,'actual':x,'expected':y}
        check(s,equal(x,y))
    def retained(p):p=Path(p).resolve();r['inputs'].append({'path':str(p),'sha256':sha(p)});return load(p)
    def rpc(method,params=None,expected_error=None):
        same('alive before '+method,process.state(),(True,None))
        req={'jsonrpc':'2.0','id':len(r['calls'])+1,'method':method,'params':params or {}}
        row={'request':req};r['calls'].append(row);save()
        conn=http.client.HTTPConnection('127.0.0.1',28765,timeout=15)
        try:
            conn.request('POST','/',json.dumps(req).encode('utf-8'),{'Content-Type':'application/json'})
            response=conn.getresponse();raw=response.read(262145);row.update(http_status=response.status,response=raw.decode('utf-8'))
            v=json.loads(raw);check('RPC envelope '+method,response.status==200 and v.get('id')==req['id'] and len(raw)<=262144)
            if expected_error is not None:same('expected safe lookup error',v['error']['code'],expected_error);return v['error']
            check('RPC success '+method,'error' not in v);return v['result']
        finally:conn.close();save()
    def call(method,h=None,args=None,expected_error=None):
        params={'method':method,'args':args or []}
        if h is not None:params['handle']=h
        return rpc('bridge.call',params,expected_error)
    def obj(method,h=None,args=None):
        v=call(method,h,args);handles.append(v['__handle__']);return v
    def free(h):rpc('bridge.free',{'handle':h});handles.remove(h)
    def native(label):
        same(label+' identity',snapshot(),owner['after'])
        request=out/(label+'-request.json');output=out/(label+'-native.json')
        query={'action':'read','argument':'project','index':0,'extended':True,'voiceState':True,
               'localDatabase':True,'pitchControlsRead':True,'expectedPath':str(copy_path),'output':str(output),'ranges':gate['ranges']}
        request.write_text(json.dumps(query)+'\n',encoding='utf-8')
        step={'label':label,'request':str(request),'request_sha256':sha(request)};r['steps'].append(step)
        r['pending_remote_completion']=True;save()
        run=subprocess.run([str(helpers/'probe_track_removal_native.exe'),str(r['pid']),str(process.path),str(r['creation_filetime']),
                            str(helpers/'probe_track_removal_native.dll'),str(request)],capture_output=True,text=True,encoding='utf-8',timeout=110)
        step.update(driver_exit=run.returncode,driver_stdout=run.stdout,driver_stderr=run.stderr)
        if 'run terminal ' in run.stdout and run.stdout.endswith('unload terminal 1\n'):r['pending_remote_completion']=False
        check(label+' terminal',run.returncode==0 and not r['pending_remote_completion'] and 'run terminal 0\n' in run.stdout)
        v=load(output);step.update(output=str(output),output_sha256=sha(output))
        check(label+' valid GUI',v['snapshotValid'] and v['pid']==r['pid'] and v['guiBefore']==v['guiAfter']!=v['worker'])
        same(label+' statuses',[v[k] for k in ('setupStatus','status','cleanupStatus')],[0,0,0])
        same(label+' loaded ranges',len(v['loadedByteChecks']),len(gate['ranges']))
        for x,y in zip(gate['ranges'],v['loadedByteChecks']):check(label+' bytes '+x['label'],y['match'] and y['actualHex']==x['hex'])
        same(label+' read keeps full model',v['before'],v['after']);return v['after']
    def expected_controls(g):return [{k:v for k,v in pc.items() if k!='id' and k!='points'} |
        ({'points':list(map(list,zip(pc['points'][::2],pc['points'][1::2])))} if 'points' in pc else {}) for pc in g['pitchControls']]
    def official_group(h,saved,location):
        controls=expected_controls(saved);row={'location':location,'uuid':saved['uuid'],'controls':[]};r['groups'].append(row)
        same(location+' count',call('getNumPitchControls',h),len(controls))
        for i,expected in enumerate(controls):
            v=obj('getPitchControl',h,[i+1]);token=v['__handle__'];typ='PitchControlCurve' if expected['type']=='curve' else 'PitchControlPoint'
            row['controls'].append({'index':i,'reported_type':v['__type__'],'expected_type':typ})
            same(location+' return type',v['__type__'],'PitchControlPoint' if a.expect=='legacy' else typ)
            # The legacy Curve is mistyped; bare getPoints fails safely during
            # lookup. Qualified getters below have the verified correct self.
            if expected['type']=='curve' and a.expect=='legacy':call('getPoints',token,expected_error=-32601)
            prefix=typ+'.' if a.expect=='legacy' else ''
            same(location+' position',call(prefix+'getPosition',token),expected['pos'])
            same(location+' pitch',call(prefix+'getPitch',token),expected['pitch'])
            if expected['type']=='curve':call(prefix+'getPoints',token,expected_error=-32006)
            free(token)
    try:
        owner=retained(a.owned_report);reference=retained(a.reference_report) if a.reference_report else None
        check('detached closed ownership',owner['status']=='deployed_and_open_readback_passed' and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        if reference:check('closed prior native reference',reference['restored'] and reference['pending_remote_completion'] is False and reference['identity']==owner['after'])
        same('exact identity',snapshot(),owner['after']);process=transport.Process(owner['new_pid'])
        r.update(pid=owner['new_pid'],identity=owner['after'],creation_filetime=transport.filetime(process))
        if reference:same('exact FILETIME',r['creation_filetime'],reference['creation_filetime'])
        else:check('fresh deployment bootstrap',a.expect=='fixed' and owner['deployment_utc'] and owner['after_spawn']==owner['after'])
        for path in (ROOT/'adapter/dwmapi.dll',process.path.with_name('dwmapi.dll')):same('adapter hash',sha(path),owner['installed_after_sha256'])
        source=Path(owner['fixture']['source']);copy_path=Path(owner['fixture']['copy']);fixture=load(source)
        for path in (source,copy_path):same('fixture hash',sha(path),owner['fixture']['sha256'])
        gate=retained(BATCH/'static-replay-v2/report.json');check('static gate',gate['status']=='passed_pitch_control_read_static' and all(x['passed'] for x in gate['checks']))
        for x in gate['inputs']:same('retained static '+x['path'],sha(x['path']),x['sha256'])
        helper=retained(helpers/'report.json');same('read-only helper',helper['features'],['pitch-controls-read']);same('helper built',helper['status'],'passed')
        for x in helper['sources']+helper['outputs']:same('helper hash '+x['path'],sha(x.get('snapshot',x['path'])),x['sha256'])
        active_before=rpc('session.status')['active'];r['active_at_entry']=active_before
        if active_before and reference is None:
            same('finish fresh deployment-owned session',rpc('session.finish')['ok'],True)
            active_before=rpc('session.status')['active']
        same('starts inactive',active_before,False);session_observed=True
        same('loaded copy',str(Path(rpc('sv_get_project_info')['fileName']).resolve()),str(copy_path.resolve()))
        baseline=native('baseline');library={g['uuid']:g for g in fixture['library']}
        actual=copy.deepcopy(baseline['tracks'])
        for t,track in enumerate(actual):
            saved=fixture['tracks'][t];mixer=track.pop('mixer')
            for k in ('gainDecibel','pan','mute','solo'):same('file mixer '+k,mixer[k],saved['mixer'][k])
            same('file FX',mixer['fxValues'],fx_values(saved['mixer']['fxParams']))
            for ri,ref in enumerate(track['refs']):
                group=saved['mainGroup'] if ri==0 else library[saved['groups'][ri-1]['groupID']]
                raw=ref.pop('pitchControlsRaw')
                for ci,item in enumerate(raw):
                    item.pop('object')
                    if item['type']=='curve':
                        same('native official full curve vs file',item.pop('officialPoints'),expected_controls(group)[ci]['points'])
                        same('native official status',item.pop('officialStatus'),0)
                        same('native official tag',item.pop('officialTag'),0x1415C0E50)
                        same('native official cleanup',item.pop('officialReleaseStatus'),0)
                same('native file controls',raw,expected_controls(group))
                same('file effective DB',ref.pop('database'),resolved_database(saved,ri))
                same('file local DB',ref.pop('localDatabase'),([saved['mainRef']]+saved['groups'])[ri]['database'])
                ref.pop('voiceState')
            track['refs'][0]['uuid']=saved['mainGroup']['uuid']
        same('full file baseline',actual,transport.projection(fixture))
        project=obj('getProject')['__handle__']
        same('library count',call('getNumNoteGroupsInLibrary',project),len(fixture['library']))
        for i,g in enumerate(fixture['library']):
            h=obj('getNoteGroup',project,[i+1])['__handle__'];same('library UUID',call('getUUID',h),g['uuid'])
            official_group(h,g,'library'+str(i));free(h)
        for ti,t in enumerate(fixture['tracks']):
            h=obj('getTrack',project,[ti+1])['__handle__']
            for ri,ref in enumerate([t['mainRef']]+t['groups']):
                rh=obj('getGroupReference',h,[ri+1])['__handle__'];gh=obj('getTarget',rh)['__handle__']
                official_group(gh,t['mainGroup'] if ri==0 else library[ref['groupID']],f'track{ti}/ref{ri}');free(gh);free(rh)
            free(h)
        free(project);final=native('final');same('whole capture across official reads',final,baseline)
        if rpc('session.status')['active']:same('finish owned read session',rpc('session.finish')['ok'],True)
        same('ends inactive',rpc('session.status')['active'],False)
        for path in (source,copy_path):same('final fixture',sha(path),owner['fixture']['sha256'])
        time.sleep(10);same('10s survival',process.state(),(True,None))
        r.update(status='passed_pitch_control_reads_'+a.expect,restored=True)
    except Exception as exc:r['failure']=repr(exc);raise
    finally:
        if process and not r['pending_remote_completion']:
            for h in reversed(handles[:]):free(h)
            if session_observed and active_before is False and rpc('session.status')['active']:rpc('session.finish')
        if process:process.close()
        save()
    print(json.dumps({'status':r['status'],'groups':len(r['groups']),'calls':len(r['calls']),'steps':len(r['steps'])}))


if __name__=='__main__':main()
