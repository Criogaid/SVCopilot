"""Reproduce the safe bridge lookup refusal for a valid one-arg native factory."""
import argparse
import hashlib
import http.client
import json
from pathlib import Path
import shutil
from probe_track_removal_native import Process,filetime
from revalidate_live_readonly import snapshot
ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/pitch-control-mutations-v1'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    owner_path=ROOT/'captures/revalidation-20261018/pitch-controls-v1/deployment-v1/report.json';reference_path=BATCH/'live-v1/report.json'
    owner=json.loads(owner_path.read_bytes());reference=json.loads(reference_path.read_bytes());identity=snapshot()
    assert identity==owner['after']==reference['identity'] and reference['restored'] and not reference['pending_remote_completion']
    process=Process(owner['new_pid']);r={'status':'incomplete','identity':identity,'creation_filetime':filetime(process),'inputs':[],'calls':[],
                                     'limit':'One valid native argc1 request is rejected before invocation; no factory/model mutation attempted through bridge.'}
    def rpc(method,params):
        assert process.state()==(True,None) and filetime(process)==reference['creation_filetime']
        q={'jsonrpc':'2.0','id':len(r['calls'])+1,'method':method,'params':params};c=http.client.HTTPConnection('127.0.0.1',28765,timeout=5)
        try:
            c.request('POST','/',json.dumps(q).encode(),{'Content-Type':'application/json'});v=c.getresponse();raw=v.read(65537)
            r['calls'].append({'request':q,'http_status':v.status,'response':raw.decode('utf-8')});body=json.loads(raw)
            assert v.status==200 and len(raw)<=65536 and body.get('id')==q['id'];return body
        finally:c.close()
    try:
        for path in (owner_path,reference_path,BATCH/'static-replay-v2/report.json'):r['inputs'].append({'path':str(path),'sha256':sha(path)})
        for path in (ROOT/'adapter/dwmapi.dll',process.path.with_name('dwmapi.dll')):assert sha(path)==owner['installed_after_sha256']
        before=rpc('session.status',{})['result'];refusal=rpc('bridge.call',{'method':'SV.create','args':['PitchControlPoint']})
        assert refusal['error']['code']==-32002 and 'wants 2 args, got 1' in refusal['error']['message']
        after=rpc('session.status',{})['result'];assert before==after and snapshot()==identity
        r.update(status='reproduced_bridge_factory_arity_mismatch',session_before=before,session_after=after)
    finally:
        process.close();(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status']}))
if __name__=='__main__':main()
