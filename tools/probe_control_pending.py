"""Real Control/Note pending reads before protected official setter refusals."""
import argparse,copy,http.client,json,shutil,subprocess,time
from pathlib import Path
import probe_track_removal_native as transport
from probe_factory_arities import file_projection
from probe_pitch_control_collections import semantic
from probe_track_retention import equal
from revalidate_live_readonly import snapshot
ROOT=Path(__file__).resolve().parents[1];BATCH=ROOT/'captures/revalidation-20261018/pending-edit-v1'
def load(p):return json.loads(Path(p).read_bytes().rstrip(b'\0'))
def sha(p):return transport.reads.sha(Path(p))
def model(v):v=semantic(v);v.pop('history');return v

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('owned-report','reference-report','helpers','out'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--reject',action='store_true');p.add_argument('--read-report',type=Path);p.add_argument('--read-gate',type=Path)
    a=p.parse_args();out=a.out.resolve();helpers=a.helpers.resolve()
    if a.reject and not(a.read_report and a.read_gate):p.error('Protected refusals require completed independent pending read gate')
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','rejections':a.reject,'inputs':[],'checks':[],'calls':[],'steps':[],'restored':False,'pending_remote_completion':False,
       'limits':['Single valid attached Point/Curve and first Note in two sample Groups; no nested/invalid index/allocation failure.',
                 'Canonical and clone remain numerically equal; this is real pending ownership, not divergent temporary value proof.',
                 'History for no-change Control brackets is observed separately, not inferred neutral from no field writes. No observer/audio/per-free proof.']}
    process=None;owned=False;changed=False
    def save():(out/'report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});save();assert v,s
    def same(s,x,y):
        if not equal(x,y):r['difference']={'label':s,'actual':x,'expected':y}
        check(s,equal(x,y))
    def retained(path):path=Path(path).resolve();r['inputs'].append({'path':str(path),'sha256':sha(path)});return load(path)
    def rpc(method,params=None):
        same('held process alive',process.state(),(True,None));q={'jsonrpc':'2.0','id':len(r['calls'])+1,'method':method,'params':params or {}};row={'request':q};r['calls'].append(row)
        if method=='ui.open_project':r['pending_remote_completion']=True
        save();c=http.client.HTTPConnection('127.0.0.1',28765,timeout=60 if method=='ui.open_project' else 8)
        try:
            c.request('POST','/',json.dumps(q).encode('utf-8'),{'Content-Type':'application/json'});response=c.getresponse();raw=response.read(262145);row.update(http_status=response.status,response=raw.decode('utf-8'));v=json.loads(raw)
            check('RPC envelope',response.status==200 and len(raw)<=262144 and v.get('id')==q['id'] and 'error' not in v)
            if method=='ui.open_project':r['pending_remote_completion']=False
            return v['result']
        finally:c.close();save()
    def finish():
        if rpc('session.status')['active']:same('finish owned session',rpc('session.finish')['ok'],True)
        same('inactive',rpc('session.status')['active'],False)
    def native(label,query=None):
        nonlocal changed
        same('exact listener',snapshot(),owner['after']);finish()
        req={'action':'pitch-write' if query else 'read','argument':'project','index':0,'extended':True,'voiceState':True,'localDatabase':True,'pitchControlsRead':True,'expectedPath':str(copy_path),'ranges':gate['ranges']}
        if query:
            req['pitchWrite']=query;changed=True
            if query['mode']=='pending-reject':query['luaOutput']=(out/(label+'-lua.tsv')).as_posix()
        path=out/(label+'-request.json');target=out/(label+'-native.json');req['output']=str(target);path.write_text(json.dumps(req)+'\n',encoding='utf-8')
        row={'label':label,'request':str(path),'request_sha256':sha(path)};r['steps'].append(row);r['pending_remote_completion']=True;save()
        v=subprocess.run([str(helpers/'probe_track_removal_native.exe'),str(r['pid']),str(process.path),str(r['creation_filetime']),str(helpers/'probe_track_removal_native.dll'),str(path)],capture_output=True,text=True,encoding='utf-8',timeout=110)
        row.update(driver_exit=v.returncode,driver_stdout=v.stdout,driver_stderr=v.stderr)
        if 'run terminal ' in v.stdout and v.stdout.endswith('unload terminal 1\n'):r['pending_remote_completion']=False
        check(label+' terminal',v.returncode==0 and 'run terminal 0\n' in v.stdout and not r['pending_remote_completion'])
        result=load(target);row.update(output=str(target),output_sha256=sha(target))
        check(label+' GUI',result['snapshotValid'] and result['pid']==r['pid'] and result['guiBefore']==result['guiAfter']!=result['worker'])
        same(label+' statuses',[result[k] for k in ('setupStatus','status','cleanupStatus')],[0,0,0])
        check(label+' loaded bytes',len(req['ranges'])==len(result['loadedByteChecks']) and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(result['loadedByteChecks'],req['ranges'])))
        same(label+' no field mutation',model(result['before']),model(result['after']))
        if query:
            item=result['pitchWrite'];same('callback/finish',[item[k] for k in ('beginStatus','finishStatus','status')],[0,0,0]);same('callback GUI',item['gui'],result['guiBefore']);same('inactive return',item['activeAfter'],False)
            check('exactly one acquired/closed bracket',item['prepareCalled'] and item['commitCalled']);same('commit preserves index',item['committedIndex'],query['controlIndex'])
            child=query['mode']=='pending-child';phases=['beforePrepare','prepared']+(['afterRejection'] if query['mode']=='pending-reject' else [])+['committed']
            for key in phases:
                phase=item[key];pending=key in ('prepared','afterRejection')
                same(key+' counters',[phase['notesPending'],phase['controlsPending'],phase['deferred']],[int(pending and not child),int(pending and child),0])
                same(key+' owned getter cleanup',phase['ownerReleaseStatus'],0)
                same(key+' Note snapshot active',phase['note']['timeActive'],int(pending and not child));same(key+' Note clone presence',bool(phase['note']['clone']),pending and not child)
                same(key+' Control clone presence',bool(phase['control']['clone']),pending and child)
                if child and pending:
                    clone=phase['controlClone'];check('independent typed Control snapshot',clone['object']!=phase['control']['object'] and clone['id']!=phase['control']['id'] and clone['provider']==0 and clone['clone']==0)
                    for field in ('position','pitch','officialPosition','officialPitch'):same('clone saved field '+field,clone[field],phase['control'][field])
                    if query['curve']:same('clone full curve',clone['officialPoints'],phase['control']['officialPoints'])
            r.setdefault('bracket_history',[]).append({'label':label,'before':item['beforePrepare']['history'],'after':item['committed']['history']})
            if query['mode']=='pending-reject':
                same('protected eval',item['evalStatus'],0);path=Path(query['luaOutput']);row.update(lua_output=str(path),lua_sha256=sha(path));decoded=[]
                for line in path.read_text(encoding='utf-8').splitlines():
                    cells=line.split('\t');check('Lua TSV columns',len(cells)==7);decoded.append([*cells[:2],*[bytes.fromhex(s).decode('utf-8') for s in cells[2:]]])
                same('Lua case order',[x[0] for x in decoded],['position','pitch']+(['points'] if query['curve'] else [])+['continued'])
                for cells in decoded[:-1]:
                    same('protected official pending rejection',cells[1:5],['false','table','InvocationError',{'position':'setPosition','pitch':'setPitch','points':'setPoints'}[cells[0]]]);same('pending cause',cells[5],'目标音符组有未完成的编辑操作。')
                same('Lua continues after caught errors',decoded[-1][1:3],['true','string']);row['decoded_lua']=decoded
        finish();return result
    try:
        owner=retained(a.owned_report);reference=retained(a.reference_report)
        check('closed owned process',owner['status']=='deployed_and_open_readback_passed' and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP' and reference['restored'] and not reference['pending_remote_completion'] and reference['identity']==owner['after'])
        same('exact identity',snapshot(),owner['after']);process=transport.Process(owner['new_pid']);r.update(pid=owner['new_pid'],identity=owner['after'],creation_filetime=transport.filetime(process));same('exact FILETIME',r['creation_filetime'],reference['creation_filetime'])
        for path in (ROOT/'adapter/dwmapi.dll',process.path.with_name('dwmapi.dll')):same('product hash',sha(path),owner['installed_after_sha256'])
        source=Path(owner['fixture']['source']);copy_path=Path(owner['fixture']['copy']);fixture=retained(source)
        for path in (source,copy_path):same('fixture hash',sha(path),owner['fixture']['sha256'])
        gate=retained(BATCH/'static-replay-v3/report.json');check('static gate',gate['status']=='passed_control_pending_static' and all(x['passed'] for x in gate['checks']))
        for x in gate['inputs']:same('static retained bytes',sha(x['path']),x['sha256'])
        helper=retained(helpers/'report.json');same('built helper',helper['status'],'passed');same('helper features',helper['features'],['pitch-controls-read','pitch-controls-write','notes','pitch-controls-setters','pitch-controls-pending'])
        for x in helper['sources']+helper['outputs']:same('helper frozen',sha(x.get('snapshot',x['path'])),x['sha256'])
        if a.reject:
            admission=retained(a.read_report);proof=retained(a.read_gate)
            check('independent real pending read gate',admission['status']=='passed_control_pending_reads' and admission['restored'] and not admission['pending_remote_completion'] and admission['identity']==r['identity'] and admission['creation_filetime']==r['creation_filetime'] and proof['status']=='passed_raw_control_pending_reads' and all(x['passed'] for x in proof['checks']))
            check('same helper admission',any(x['path']==str(helpers/'report.json') and x['sha256']==sha(helpers/'report.json') for x in admission['inputs']) and any(x['path']==str(a.read_report.resolve()) and x['sha256']==sha(a.read_report) for x in proof['inputs']))
        same('loaded owned copy',str(Path(rpc('sv_get_project_info')['fileName']).resolve()),str(copy_path.resolve()));finish();owned=True
        baseline=native('baseline')['after'];file_projection(baseline,fixture,check)
        same('initial clean history',[baseline['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
        modes=('pending-reject',) if a.reject else ('pending-child','pending-note')
        for mode in modes:
            for ti,ri,index,curve in ((6,9,0,False),(9,1,1,True)):
                uuid=fixture['tracks'][ti]['groups'][ri-1]['groupID'];query={'mode':mode,'track':ti,'ref':ri,'controlIndex':index,'curve':curve,'uuid':uuid}
                v=native(mode+('-curve' if curve else '-point'),query);same('whole sample remains',model(v['after']),model(baseline))
        finish();rpc('ui.open_project',{'path':str(copy_path)});changed=False;finish();final=native('final-restored')['after'];same('restored full model',model(final),model(baseline));same('restored clean history',[final['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False]);finish()
        for path in (source,copy_path):same('final fixture hash',sha(path),owner['fixture']['sha256'])
        time.sleep(10);same('10s survival',process.state(),(True,None));r.update(status='passed_control_pending_rejections' if a.reject else 'passed_control_pending_reads',restored=True)
    except Exception as exc:r['failure']=repr(exc);raise
    finally:
        if process and owned and not r['pending_remote_completion']:
            if changed:rpc('ui.open_project',{'path':str(copy_path)});r['cleanup_reopened']=True
            finish()
        if process:process.close()
        save()
    print(json.dumps({'status':r['status'],'steps':len(r['steps']),'calls':len(r['calls']),'checks':len(r['checks'])}))
if __name__=='__main__':main()
