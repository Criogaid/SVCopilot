"""Adjudicate the retained English-only assertion failure without rewriting it."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/note-attributes-v1'


def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    out=a.out.resolve();assert out.is_relative_to(BATCH) and not out.exists();out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[]}
    def check(label,ok):r['checks'].append({'label':label,'passed':bool(ok)});assert ok,label
    def load(path,digest=None):
        path=Path(path);h=sha(path)
        if digest:check('retained '+str(path),h==digest)
        r['inputs'].append({'path':str(path),'sha256':h});return json.loads(path.read_bytes().rstrip(b'\0'))
    try:
        live=load(BATCH/'rejections-live-v1/report.json')
        check('original failed status preserved',live['status']=='failed' and live['failure']=="AssertionError('arity0 message')" and not live['restored'])
        check('only original English expectation failed',[v for v in live['checks'] if not v['passed']]==[{'label':'arity0 message','passed':False}])
        check('no pending or cleanup failure',not live['pending_remote_completion'] and not live.get('cleanup_failure'))
        check('exact partial order',[s['label'] for s in live['steps']]==['baseline','capability','reject'])
        snapshots=[]
        for step in live['steps']:
            q=load(step['request'],step['request_sha256']);v=load(step['output'],step['output_sha256']);snapshots.append(v)
            check(step['label']+' closed native operation',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check(step['label']+' native status/GUI',v['snapshotValid'] and v['guiBefore']==v['guiAfter']!=v['worker'] and all(v[k]==0 for k in ('setupStatus','status','cleanupStatus')))
            check(step['label']+' exact model/history preservation',v['before']==v['after'])
            if 'lua_output' in step:
                path=Path(step['lua_output']);check(step['label']+' raw Lua hash',sha(path)==step['lua_sha256']);r['inputs'].append({'path':str(path),'sha256':sha(path)})
                rows=[]
                for line in path.read_text(encoding='utf-8').splitlines():
                    fields=line.split('\t');check('raw row7 fields',len(fields)==7)
                    rows.append([*fields[:2],*[bytes.fromhex(s).decode('utf-8') for s in fields[2:]]])
                check(step['label']+' raw decode retained',rows==step['lua_rows'])
                if step['label']=='reject':
                    check('all seven cases executed',[v[0] for v in rows[1:-1]]==['arity0','arity2','nil','false','true','number','string'])
                    for row in rows[1:-1]:
                        message={'arity0':'预期 1 个参数，实际得到 0 个。','arity2':'预期 1 个参数，实际得到 2 个。'}.get(row[0],'无效的输入类型。')
                        check(row[0]+' actual rejection',row[1:6]==['false','table','InvocationError','setAttributes',message])
                    check('actual source continued',rows[-1]==['continued','true','string','nil','nil','nil','all seven caught'])
            check(step['label']+' exact creation',v['pid']==live['pid']==66412 and live['creation_filetime']==134368673029754368)
        check('batch Note attributes retained',all(v['after']['noteAttributes']==snapshots[0]['before']['noteAttributes'] for v in snapshots))
        r['status']='passed_retained_attribute_locale_tool_failure'
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks'])}))


if __name__=='__main__':main()
