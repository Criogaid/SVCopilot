"""Replay original failure, no-op history and terminal native recovery."""
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(r'E:\Github\SV2');OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'tools'))
from probe_note_attributes_write import model_semantic,semantic
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path):return json.loads(Path(path).read_bytes().rstrip(b'\0'))
r={'status':'incomplete','checks':[],'inputs':[]}
def check(label,ok):r['checks'].append({'label':label,'passed':bool(ok)});assert ok,label
try:
    path=ROOT/'captures/revalidation-20261018/note-attributes-v1/write-live-v1/report.json';live=load(path)
    r['inputs'].append({'path':str(path),'sha256':sha(path)})
    check('original failure preserved',live['status']=='failed' and live['failure']=="AssertionError('empty-object history')" and not live['pending_remote_completion'])
    for row in live['steps']:
        check('raw request hash',sha(row['request'])==row['request_sha256']);check('raw output hash',sha(row['output'])==row['output_sha256'])
        check('native terminal/unload',row['driver_exit']==0 and 'run terminal 0\n' in row['driver_stdout'] and row['driver_stdout'].endswith('unload terminal 1\n'))
    noop=load(live['steps'][-2]['output']);check('empty object successful VOID',noop['attributeWrite']['called'] and noop['attributeWrite']['resultTag']==0x1415C0CC0 and noop['status']==0)
    check('empty object unchanged state/history',noop['before']['history']==noop['after']['history'] and noop['before']['tracks']==noop['after']['tracks'] and noop['before']['noteAttributes']==noop['after']['noteAttributes'])
    final=load(live['steps'][-1]['output']);check('native recovery valid',live['steps'][-1]['label']=='failure-restored' and final['snapshotValid'] and final['status']==final['setupStatus']==final['cleanupStatus']==0)
    check('native recovered attrs',semantic(final['after']['noteAttributes'])==live['file_expected'])
    check('all semantic model restored',model_semantic(final['after']['tracks'])==model_semantic(live['baseline']))
    check('clean history',final['after']['history']['count']==final['after']['history']['cursor']==0 and final['after']['history']['stampMismatch'] is False)
    owner=load(ROOT/'captures/revalidation-20261018/group-scale-v1/deployment-v1/report.json')
    for name in ('source','copy'):check('fixture unchanged '+name,sha(owner['fixture'][name])==owner['fixture']['sha256'])
    r['status']='passed_failed_matrix_noop_and_terminal_recovery_replay'
finally:(OUT/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'status':r['status'],'checks':len(r['checks'])}))
