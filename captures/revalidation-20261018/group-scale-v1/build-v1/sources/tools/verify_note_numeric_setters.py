"""Independently replay numeric Note C evidence and audit the build boundary."""
import argparse
import json
from pathlib import Path
import re
import shutil

import pefile
import revalidate_sample_reads as reads
from audit_c_abi_ida import without_comments
from revalidate_live_readonly import snapshot

ROOT=reads.ROOT
BATCH=ROOT/'captures/revalidation-20261018/note-numeric-setters-v1'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--live',type=Path,required=True)
    p.add_argument('--content',type=Path)
    p.add_argument('--checkpoint',type=Path)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args();out=a.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT/'captures'):raise SystemExit('Use new captures output')
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','checks':[],'counts':{'successful_setters':0,'rejected_setters':0,'history':0,'actual_C_reads':0,'native_events':0},'artifacts':[]}
    def save():(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    def check(label,value):report['checks'].append({'path':label,'passed':bool(value)})
    def record(path):
        path=Path(path).resolve();report['artifacts'].append({'path':str(path),'sha256':reads.sha(path)});return path
    def load(path):return json.loads(record(path).read_bytes().rstrip(b'\0'))
    try:
        live=load(a.live/'report.json');check('live terminal status',live['status']=='passed')
        check('all claimed checks',all(c['passed'] for c in live['checks']));check('no instrumentation errors',live['messages']==[])
        source=load(reads.FIXTURE);group=next(g for g in source['library'] if g['uuid']==live['target']['uuid'])
        expected=[{'pitch':n['pitch'],'onset':str(n['onset']),'duration':str(n['duration'])} for n in group['notes']]
        check('independent file expected',expected==live['expected'])
        check('fixture hash',reads.sha(reads.FIXTURE)==live['source_sha256'])
        deployment=load(Path(live['ownership']));check('deployment',deployment['status']=='deployed_and_open_readback_passed' and live['before']==live['after']==deployment['after'])
        check('current identity',snapshot()==live['after']);check('DLL identity',reads.sha(ROOT/'adapter/dwmapi.dll')==live['adapter_sha256']==deployment['installed_after_sha256']==reads.sha(Path(live['before']['path']).with_name('dwmapi.dll')))
        check('copy unchanged',reads.sha(Path(deployment['fixture']['copy']))==reads.sha(reads.FIXTURE))
        check('ownership hash',reads.sha(Path(live['ownership']))==live['ownership_sha256'])
        raw=Path(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        for name,e in live['static_evidence'].items():
            row=load(e['path']);check('static '+name,row['bytes_equal_flat_rva'] and reads.sha(Path(e['path']))==e['sha256'])
            begin,end=int(row['va'],16),int(row['end_va'],16)
            check('static input '+name,raw[begin-0x140000000:end-0x140000000]==bytes.fromhex(row['bytes_hex']))
        current=[dict(n) for n in expected];undo=redo=None;pending=False;official_expected=[];variants=set();index_sets={};pointer_order=None
        def values(s):return [{k:n[k] for k in ('pitch','onset','duration')} for n in s['notes']]
        def state(label,s,wanted,is_pending):
            check(label+' values',values(s)==wanted);check(label+' GUI',s['tid'] in live['gui']);check(label+' pending',s['pending']==int(is_pending))
            check(label+' snapshots',[n['active'] for n in s['notes']]==[int(is_pending and i==live['target']['index']) for i in range(len(expected))])
            report['counts']['actual_C_reads']+=3*len(s['notes'])
        for i,row in enumerate(live['steps']):
            r=row['request'];prefix=f'step{i}:{r["label"]}';action=r['action'];events=row['events'];report['counts']['native_events']+=len(events)
            state(prefix+' before',row['before'],current,pending)
            check(prefix+' bounds',0<=r['index']<len(expected));check(prefix+' worker',row['worker'] not in live['gui']);check(prefix+' no drops',row['dropped']==0)
            check(prefix+' native GUI',all(e['tid'] in live['gui'] for e in events if not e['kind'].startswith('C.')))
            order=[n['raw'] for n in row['before']['notes']]
            if pointer_order is None:pointer_order=order
            check(prefix+' stable identities',pointer_order==order==[n['raw'] for n in row['after']['notes']])
            if action=='set':
                kind=r['kind'];prop='pitch' if kind.startswith('pitch') or kind=='direct' else 'onset' if kind.startswith('onset') else 'duration'
                error=None
                if r.get('receiver')=='null' or r.get('group')=='null':error=-2
                elif r.get('receiver')=='wrong' or r.get('group') in ('wrongType','other') or r.get('nonfinite'):error=-3
                elif prop=='pitch' and not 0<=r['value']<=127:error=-3
                elif prop=='onset' and int(r['value'])<0:error=-3
                elif prop=='duration' and int(r['value'])<=0:error=-3
                elif pending:error=-5
                check(prefix+' typed return',row['status']==(error if error is not None else 0))
                if error is not None:
                    report['counts']['rejected_setters']+=1;check(prefix+' rejection no effects',row['before']==row['after'] and events==[])
                else:
                    report['counts']['successful_setters']+=1;variants.add(kind);index_sets.setdefault(kind,set()).add(r['index'])
                    undo=[dict(n) for n in current];current=[dict(n) for n in current];current[r['index']][prop]=int(r['value']) if prop=='pitch' else str(int(r['value']));redo=None
                    body=[e for e in events if e['kind']==prop+'Body.enter'];leave=[e for e in events if e['kind']==prop+'Body.leave']
                    check(prefix+' official body',len(body)==len(leave)==1 and body[0]['argc']==1 and body[0]['value']==str(current[r['index']][prop]))
                    check(prefix+' Var signature',body[0]['tag']==('0x1415c0f80' if prop=='pitch' else '0x1415c39b0') and leave[0]['tag']=='0x1415c0cc0' and body[0]['document'] not in (None,'0x0'))
                    bracket=[e for e in events if e['kind'] in ('prepare.enter','commit.enter')]
                    check(prefix+' actual index',[(e['kind'],e['index'],e['group']) for e in bracket]==[('prepare.enter',r['index'],row['after']['group']),('commit.enter',r['index'],row['after']['group'])])
                    check(prefix+' commit args',bracket[-1]['target']==-1 and bracket[-1]['record']==1)
                    check(prefix+' counters',[e['count'] for e in events if e['kind'] in ('prepare.enter','prepare.leave','commit.enter','commit.leave')]==[0,1,1,0])
                    explicit=row['before']['session']['active'];check(prefix+' session ownership',row['after']['session']['active']==explicit and sum(e['kind']=='finish.enter' for e in events)==int(not explicit))
                    check(prefix+' new history',sum(e['kind']=='newUndo.enter' for e in events)==1)
                    notify=[e for e in events if e['kind']=='notify.enter' and e['table']=='0x14159cc90'];check(prefix+' notify',bool(notify))
                    if notify:
                        op=notify[0]['operation'];check(prefix+' listeners entered',[e['name'] for e in events if e['kind']=='listener.enter' and e['operation']==op]==['listener0','listener1','listener2','listener3'])
                        check(prefix+' listeners returned',[e['name'] for e in events if e['kind']=='listener.leave' and e['operation']==op]==['listener0','listener1','listener2','listener3'])
                    official_expected.extend(str(n[k]) for n in current for k in ('pitch','onset','duration'))
                    if r['label'].startswith('case0:'):check('cold wiring',row['before']['session']['env']=='0x0' and [e['document'] for e in events if e['kind']=='luaCtor.leave']==['0x0'])
            elif action in ('undo','redo'):
                report['counts']['history']+=1;check(prefix+' history return',row['status'] is True)
                if action=='undo':redo=[dict(n) for n in current];current=[dict(n) for n in undo]
                else:current=[dict(n) for n in redo]
                check(prefix+' history cursor',row['after']['history']['index']-row['before']['history']['index']==(-1 if action=='undo' else 1))
                official_expected.extend(str(n[k]) for n in current for k in ('pitch','onset','duration'))
            elif action=='prepare':pending=True
            elif action=='cleanup':pending=False
            elif action in ('begin','finish','end'):check(prefix+' session return',row['status']==0)
            state(prefix+' after',row['after'],current,pending)
        check('seven variants',variants=={'pitchBare','pitchGroup','onsetBare','onsetGroup','durationBare','durationGroup','direct'})
        for k,indices in index_sets.items():check(k+' two indices',indices==set(live['target']['indices']))
        check('final model restored',current==expected and not pending)
        check('final selection cleanup',not live['cleanup']['pendingSelection'] and not live.get('cleanup_failure') and not live.get('cleanup_failures'))
        official_actual=[]
        for i,row in enumerate(live['calls']):
            frame=json.loads(row['response']);check(f'RPC{i}',row['http_status']==200 and not row.get('failure') and 'error' not in frame and frame.get('id')==row['request']['id'])
            if row['request']['method']=='bridge.call' and row['request']['params']['method'] in {'Note.getPitch','Note.getOnset','Note.getDuration'}:official_actual.append(str(frame['result']))
        check('independent raw official replay',official_actual==official_expected)
        def macros(text):return {k:v.strip() for k,v in re.findall(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',without_comments(text),re.M)}
        before=macros((BATCH/'before-v1/sdk/backend/live/sv_layout.h').read_text(encoding='utf-8'));after=macros((ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8'))
        check('layout macro values unchanged',before==after);report['layout_macro_count']=len(after)
        consumer=(ROOT/'sdk/backend/live/sv_scalar_setters.cpp').read_text(encoding='utf-8');access=(ROOT/'sdk/backend/live/sv_access.c').read_text(encoding='utf-8');core=(ROOT/'sdk/backend/live/sv_cores.c').read_text(encoding='utf-8')
        check('legacy raw Note writers removed',not any(t in access+core for t in ('mutate_pitch_cb','mutate_onset_cb','mutate_duration_cb','host_note_mutate_in_group','host_note_mutate_bare')))
        check('parent signature owner','reinterpret_cast<SvHostParentQueryFn>' in consumer and 'typedef void* (*SvHostParentQueryFn)' in (ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8'))
        normalize=lambda path:without_comments(path.read_text(encoding='utf-8')).split()
        check('public signatures unchanged',normalize(ROOT/'sdk/include/sv_sdk.h')==normalize(BATCH/'before-v1/sdk/include/sv_sdk.h'))
        built_sources=load(BATCH/'verification-live-v1/report.json')['sources']
        for item in built_sources:
            rel=item['path'];saved=BATCH/'verification-live-v1/sources'/rel
            check('live snapshot '+rel,reads.sha(saved)==item['sha256'])
            if rel.startswith(('sdk/','adapter/')) and saved.suffix in {'.h','.c','.cpp','.def'}:check('built semantics '+rel,normalize(ROOT/rel)==normalize(saved))
        olddef=(BATCH/'adapter-exports-before-v1.def').read_text(encoding='utf-8');newdef=(ROOT/'adapter/dwmapi.def').read_text(encoding='utf-8')
        def exports(text):return set(re.findall(r'^\s+(sv_\w+)\s*$',text,re.M))
        added={f'sv_note_set_{k}_in_group' for k in ('pitch','onset','duration')};check('exact repaired export additions',exports(newdef)-exports(olddef)==added and exports(olddef)<=exports(newdef))
        pe=pefile.PE(str(ROOT/'adapter/dwmapi.dll'));actual={s.name.decode() for s in pe.DIRECTORY_ENTRY_EXPORT.symbols if s.name};pe.close();check('real DLL repaired exports',added<=actual)
        public=set(re.findall(r'\b(sv_\w+)\s*\(',without_comments((ROOT/'sdk/include/sv_sdk.h').read_text(encoding='utf-8'))));report['remaining_missing_adapter_exports']=sorted(public-actual)
        for rel,marker in [('sdk-build-v2.log','SDK Build SUCCESS:'),('adapter-build-v2.log','Build SUCCESS:')]:check(rel,marker in record(BATCH/rel).read_text(encoding='utf-8',errors='replace'))
        if a.content:
            content=load(a.content/'report.json');check('restored full sample content',content['status']=='passed' and all(c['passed'] for c in content['checks']) and content['before']==content['after']==live['after'])
            frames=[json.loads(line) for line in record(a.content/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
            class Replay(reads.Audit):
                def __init__(self):self.report={'checks':[]};self.index=0;self.require_adapter_match=True
                def save(self):pass
                def request(self,method,params=None):
                    row=frames[self.index];self.index+=1;q=row['request'];response=json.loads(row['response'])
                    check(f'contentRPC{self.index} request',(q['method'],q['params'])==(method,params or {}) and json.loads(row['request_json'])==q)
                    check(f'contentRPC{self.index} response',row['http_status']==200 and response.get('id')==q['id'] and 'error' not in response and not row.get('failure'))
                    return response['result']
            original_fixture,original_snapshot=reads.FIXTURE,reads.snapshot
            try:
                reads.FIXTURE=Path(content['fixture']['path']);reads.snapshot=lambda:content['before'];replay=Replay();replay.run(True)
                report['checks'].extend({**c,'path':'content.'+c['path']} for c in replay.report['checks']);check('all raw content replayed',replay.index==len(frames)==content['calls'])
            finally:reads.FIXTURE,reads.snapshot=original_fixture,original_snapshot
        if a.checkpoint:
            cp=load(a.checkpoint);check('IDA saved checkpoint',cp['status']=='saved_and_readback_passed' and reads.sha(Path(cp['idb_path']))==cp['idb_sha256'])
            check('IDA notes hash',reads.sha(Path(cp['notes_path']))==cp['notes_sha256'] and cp['readback_count']==8)
        snapshots=out/'sources';sources=['sdk/backend/live/sv_layout.h','sdk/backend/live/sv_access.c','sdk/backend/live/sv_cores.c','sdk/backend/live/sv_scalar_setters.cpp','sdk/backend/live/sv_internal.h','sdk/backend/live/AGENTS.md','sdk/include/sv_sdk.h','sdk/tests/run_native_regressions.py','sdk/tests/test_note_numeric_setters.c','adapter/dwmapi.def','tools/probe_note_numeric_setters.py','tools/verify_note_numeric_setters.py','docs/C_ABI_REVALIDATION.md','docs/REVALIDATION.md','docs/SESSION_STATE.md']
        report['sources']=[]
        for rel in sources:
            dest=snapshots/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,dest);report['sources'].append({'path':rel,'sha256':reads.sha(dest)})
        report['status']='passed' if all(c['passed'] for c in report['checks']) else 'failed'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:save()
    print(json.dumps({'status':report['status'],'checks':len(report['checks']),'counts':report['counts'],'failed':[c for c in report['checks'] if not c['passed']]}))
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
