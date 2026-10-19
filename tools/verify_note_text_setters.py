"""Replay C text setters, String reference deltas and raw file/official data."""
import argparse
import json
from pathlib import Path
import re
import shutil

import pefile
from audit_c_abi_ida import without_comments
import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot
from verify_note_numeric_setters import current_note_applicability

ROOT=reads.ROOT
BATCH=ROOT/'captures/revalidation-20261018/note-text-setters-v1'
FIELDS=('pitch','onset','duration','lyrics','phonemes')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--live',type=Path,required=True);p.add_argument('--content',type=Path);p.add_argument('--checkpoint',type=Path);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--historical',action='store_true',help='Replay retained raw evidence without calling the old process')
    p.add_argument('--current-scalars',type=Path,help='Current Note numeric/text C representative')
    a=p.parse_args();out=a.out.resolve()
    if out.exists() or not out.is_relative_to(ROOT/'captures'):raise SystemExit('Use new captures output')
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','checks':[],'artifacts':[],'counts':{'setters':0,'rejections':0,'history':0,'C_scalar_reads':0,'C_text_reads':0,'events':0}}
    def check(label,value):report['checks'].append({'path':label,'passed':bool(value)})
    def record(path):
        path=Path(path).resolve();report['artifacts'].append({'path':str(path),'sha256':reads.sha(path)});return path
    def load(path):return json.loads(record(path).read_bytes().rstrip(b'\0'))
    def save():(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    try:
        live=load(a.live/'report.json');source=load(reads.FIXTURE);group=next(g for g in source['library'] if g['uuid']==live['target']['uuid'])
        expected=[{'pitch':n['pitch'],'onset':str(n['onset']),'duration':str(n['duration']),'lyrics':n.get('lyrics',''),'phonemes':n.get('phonemes','')} for n in group['notes']]
        check('independent file values',live['expected']==expected);check('live terminal result',live['status']=='passed' and all(c['passed'] for c in live['checks']) and not live['messages'])
        owned=load(live['ownership']);check('ownership',owned['status']=='deployed_and_open_readback_passed' and owned['after']==live['before']==live['after'] and (a.historical or live['after']==snapshot()) and owned['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        check('ownership hash',reads.sha(Path(live['ownership']))==live['ownership_sha256']);check('source/copy unchanged',reads.sha(reads.FIXTURE)==live['source_sha256']==reads.sha(Path(owned['fixture']['copy'])))
        if not a.historical:check('current DLL',reads.sha(ROOT/'adapter/dwmapi.dll')==reads.sha(Path(live['before']['path']).with_name('dwmapi.dll'))==live['adapter_sha256']==owned['installed_after_sha256'])
        else:check('historical deployed DLL',live['adapter_sha256']==owned['installed_after_sha256'])
        raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        for name,item in live['static_evidence'].items():
            e=load(item['path']);begin,end=int(e['va'],16),int(e['end_va'],16);check('static '+name,reads.sha(Path(item['path']))==item['sha256'] and e['bytes_equal_flat_rva'] and raw[begin-0x140000000:end-0x140000000]==bytes.fromhex(e['bytes_hex']))
            if name=='stringRelease':
                instructions=e['instructions'];points=[i for i,x in enumerate(instructions) if re.search(r'lock\s+xadd',x['text'])];check('atomic release is unique',len(points)==1);i=points[0]
                check('atomic release effective decrement',instructions[i-1]['text'].split()==['mov','eax,','0FFFFFFFFh'] and instructions[i]['text']=='lock xadd [rcx], eax' and instructions[i+1]['text'].split()==['dec','eax'])
                probe=record(a.live/'probe.js').read_text(encoding='utf-8');check('observed at atomic old-count instruction','"atomicAfter": "'+instructions[i+1]['ea']+'"' in probe and 'Interceptor.attach(ptr(evidence.stringRelease.atomicAfter)' in probe)
        current=[dict(n) for n in expected];history=[];cursor=0;pending=False;official_expected=[];variants={};identities=None
        def values(s):return [{k:n[k] for k in FIELDS} for n in s['notes']]
        def state(label,s,wanted):
            check(label+' values',values(s)==wanted);check(label+' thread',s['tid'] in live['gui']);check(label+' pending',s['pending']==int(pending))
            check(label+' active',[n['active'] for n in s['notes']]==[int(pending and i==live['target']['index']) for i in range(len(expected))])
            report['counts']['C_scalar_reads']+=3*len(s['notes']);report['counts']['C_text_reads']+=2*len(s['notes'])
        for i,row in enumerate(live['steps']):
            req=row['request'];action=req['action'];prefix=f'step{i}:{req["label"]}';events=row['events'];report['counts']['events']+=len(events)
            state(prefix+' before',row['before'],current);check(prefix+' worker',row['worker'] not in live['gui'] and row['dropped']==0);check(prefix+' native GUI',all(e['tid'] in live['gui'] for e in events if not e['kind'].startswith('C.')))
            pointers=[n['raw'] for n in row['before']['notes']]
            if identities is None:identities=pointers
            check(prefix+' identities',identities==pointers==[n['raw'] for n in row['after']['notes']])
            if action=='set':
                kind=req['kind'];prop='lyrics' if kind.startswith('lyrics') else 'phonemes';error=None
                if req.get('receiver')=='null' or req.get('group')=='null' or (req.get('nullText') and kind.endswith('Group')):error=-2
                elif req.get('receiver')=='wrong' or req.get('group') in ('wrongType','other') or req.get('invalidUtf8'):error=-3
                elif pending:error=-5
                check(prefix+' typed result',row['status']==(error if error is not None else 0))
                if error is not None:
                    report['counts']['rejections']+=1;check(prefix+' reject no effects',row['before']==row['after'] and events==[])
                else:
                    report['counts']['setters']+=1;variants.setdefault(kind,set()).add(req['index']);value='' if req.get('nullText') else req['value']
                    changed=[dict(n) for n in current];changed[req['index']][prop]=value
                    check(prefix+' changed precondition',changed!=current);history=history[:cursor]+[(current,changed)];cursor+=1;current=changed
                    body=[e for e in events if e['kind']==prop+'Body.enter'];end=[e for e in events if e['kind']==prop+'Body.leave']
                    check(prefix+' BODY',len(body)==len(end)==1 and body[0]['tag']=='0x1415c3a50' and body[0]['argc']==1 and body[0]['value']==value and end[0]['tag']=='0x1415c0cc0')
                    check(prefix+' wired',body[0]['document'] not in (None,'0x0'))
                    bracket=[e for e in events if e['kind'] in ('prepare.enter','commit.enter')]
                    check(prefix+' actual index/group',[(e['kind'],e['index'],e['group']) for e in bracket]==[('prepare.enter',req['index'],row['after']['group']),('commit.enter',req['index'],row['after']['group'])])
                    check(prefix+' bracket flags',bracket[-1]['target']==-1 and bracket[-1]['record']==1)
                    check(prefix+' bracket counters',[e['count'] for e in events if e['kind'] in ('prepare.enter','prepare.leave','commit.enter','commit.leave')]==[0,1,1,0])
                    explicit=row['before']['session']['active'];check(prefix+' session ownership',row['after']['session']['active']==explicit and sum(e['kind']=='finish.enter' for e in events)==int(not explicit))
                    check(prefix+' new transaction',sum(e['kind']=='newUndo.enter' for e in events)==1)
                    strings={e['kind']:e for e in events if e['kind'].startswith('String.')}
                    for k in ('ctor.enter','ctor.leave','copy.enter','copy.leave','release.enter','release.leave'):check(prefix+' one String '+k,sum(e['kind']=='String.'+k for e in events)==1)
                    check(prefix+' copied caller bytes',strings['String.ctor.enter']['value']==strings['String.ctor.leave']['value']==value and strings['String.ctor.enter']['caller']!=strings['String.ctor.leave']['raw'])
                    check(prefix+' native pointer returns',all(strings[k]['slot']==strings[k]['returnSlot'] for k in ('String.ctor.leave','String.copy.leave')))
                    check(prefix+' same owned allocation',len({e['raw'] for e in strings.values() if 'raw' in e}|{body[0]['raw'],end[0]['raw']})==1)
                    check(prefix+' clear borrowed buffer',req.get('nullText') or req.get('callerBufferCleared') is True)
                    if value:
                        check(prefix+' native copy +1',strings['String.copy.leave']['refs']-strings['String.copy.enter']['refs']==1)
                        atomic=[e for e in events if e['kind']=='String.release.atomic'];check(prefix+' SDK atomic release -1',len(atomic)==1 and atomic[0]['oldRefs']>=1 and atomic[0]['delta']==-1 and atomic[0]['raw']==body[0]['raw'])
                    else:check(prefix+' empty singleton refs',all(e.get('refs') is None for e in strings.values()))
                    notify=[e for e in events if e['kind']=='notify.enter' and e['table']=='0x14159cc60'];check(prefix+' text notification',bool(notify))
                    posts=[e for e in events if e['kind']=='post.enter' and e['table']=='0x14159cc60'];check(prefix+' actual Note notification source',bool(posts) and posts[0]['receiver']==row['after']['notes'][req['index']]['raw'])
                    if notify:
                        operation=notify[0]['operation']
                        for stage in ('enter','leave'):check(prefix+' four listeners '+stage,[e['name'] for e in events if e['kind']=='listener.'+stage and e['operation']==operation]==['listener0','listener1','listener2','listener3'])
                    if req['label'].endswith(':set'):official_expected.extend(str(n[k]) for n in current for k in FIELDS)
                    if req['label'].startswith('case0:') and req['label'].endswith(':set'):check('cold ctor then wire',row['before']['session']['env']=='0x0' and [e['document'] for e in events if e['kind']=='luaCtor.leave']==['0x0'])
            elif action in ('undo','redo'):
                report['counts']['history']+=1;check(prefix+' history true',row['status'] is True)
                if action=='undo':cursor-=1;current=history[cursor][0]
                else:current=history[cursor][1];cursor+=1
                check(prefix+' history index',row['after']['history']['index']-row['before']['history']['index']==(-1 if action=='undo' else 1));official_expected.extend(str(n[k]) for n in current for k in FIELDS)
            elif action=='prepare':pending=True
            elif action=='cleanup':pending=False
            elif action in ('begin','finish','end'):check(prefix+' session result',row['status']==0)
            state(prefix+' after',row['after'],current)
        check('file restored',current==expected and not pending)
        check('four variants',set(variants)=={'lyricsBare','lyricsGroup','phonemesBare','phonemesGroup'})
        for k,indices in variants.items():check(k+' two indices',indices==set(live['target']['indices']))
        actual=[]
        for i,row in enumerate(live['calls']):
            frame=json.loads(row['response']);check(f'raw RPC{i}',row['http_status']==200 and frame.get('id')==row['request']['id'] and 'error' not in frame and not row.get('failure'))
            if row['request']['method']=='bridge.call' and row['request']['params']['method'] in {'Note.getPitch','Note.getOnset','Note.getDuration','Note.getLyrics','Note.getPhonemes'}:actual.append(str(frame['result']))
        check('raw official replay',actual==official_expected)
        check('real pending capture',len(live['selection_cast'])==1 and live['selection_cast'][0]['tid'] in live['gui'])
        check('cleanup',not live.get('cleanup_failure') and not live.get('cleanup_failures') and not live['cleanup']['pendingSelection'])
        def macros(path):return {k:v.strip() for k,v in re.findall(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',without_comments(path.read_text(encoding='utf-8-sig')),re.M)}
        old=macros(BATCH/'before-v1/sdk/backend/live/sv_layout.h');new=macros(ROOT/'sdk/backend/live/sv_layout.h')
        if not a.historical:check('layout macro values unchanged',old==new)
        report['layout_macros']=len(new)
        normalize=lambda path:without_comments(path.read_text(encoding='utf-8-sig')).split()
        if not a.historical:check('public signatures unchanged',normalize(ROOT/'sdk/include/sv_sdk.h')==normalize(BATCH/'before-v1/sdk/include/sv_sdk.h'))
        exports=lambda path:set(re.findall(r'^\s+(sv_\w+)\s*$',path.read_text(encoding='utf-8'),re.M))
        added={'sv_note_set_lyrics_in_group','sv_note_set_phonemes_in_group'};olddef=exports(BATCH/'before-v1/adapter/dwmapi.def');newdef=exports(ROOT/'adapter/dwmapi.def')
        check('repaired export additions',added<=newdef and olddef<=newdef if a.historical else newdef-olddef==added and olddef<=newdef)
        pe=pefile.PE(str(ROOT/'adapter/dwmapi.dll'));actual_exports={s.name.decode() for s in pe.DIRECTORY_ENTRY_EXPORT.symbols if s.name};pe.close();check('real new exports',added<=actual_exports)
        public=set(re.findall(r'\b(sv_\w+)\s*\(',without_comments((ROOT/'sdk/include/sv_sdk.h').read_text(encoding='utf-8'))));report['remaining_missing_exports']=sorted(public-actual_exports)
        if a.content:
            content=load(a.content/'report.json');frames=[json.loads(s) for s in record(a.content/'rpc.jsonl').read_text(encoding='utf-8').splitlines()];check('full content terminal',content['status']=='passed' and content['before']==content['after']==live['after'])
            class Replay(reads.Audit):
                def __init__(self):self.report={'checks':[]};self.index=0;self.require_adapter_match=True
                def save(self):pass
                def request(self,method,params=None):
                    row=frames[self.index];self.index+=1;q=row['request'];frame=json.loads(row['response'])
                    check(f'contentRPC{self.index} request',(q['method'],q['params'])==(method,params or {}) and json.loads(row['request_json'])==q)
                    check(f'contentRPC{self.index} response',row['http_status']==200 and frame.get('id')==q['id'] and 'error' not in frame and not row.get('failure'));return frame['result']
            fixture_before,snapshot_before=reads.FIXTURE,reads.snapshot
            try:
                reads.FIXTURE=Path(content['fixture']['path']);reads.snapshot=lambda:content['before'];replay=Replay();replay.run(True);report['checks'].extend({**c,'path':'content.'+c['path']} for c in replay.report['checks']);check('all content frames',replay.index==len(frames)==content['calls'])
            finally:reads.FIXTURE,reads.snapshot=fixture_before,snapshot_before
        if a.checkpoint:
            cp=load(a.checkpoint);check('IDA saved',cp['status']=='saved_and_readback_passed' and reads.sha(Path(cp['idb_path']))==cp['idb_sha256']);check('IDA notes',reads.sha(Path(cp['notes_path']))==cp['notes_sha256'])
        for item,marker in zip(owned['build_logs'],('SDK Build SUCCESS:','Build SUCCESS:')):
            path=record(item['path']);check('deployed build log '+path.name,reads.sha(path)==item['sha256'] and marker in path.read_text(encoding='utf-8',errors='replace'))
        if Path(owned['build_logs'][0]['path']).name=='sdk-build-v3.log':
            for item in load(BATCH/'built-sources-v1/manifest.json'):
                saved=BATCH/'built-sources-v1'/item['path'];check('built snapshot '+item['path'],reads.sha(saved)==item['sha256'])
                if not a.historical:check('built semantics '+item['path'],normalize(saved)==normalize(ROOT/item['path']))
            check('String constructor type centralized','typedef uintptr_t* (*SvHostUtf8StringCtorFn)' in (ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8'))
            for name in (('sv_thunk.c',) if a.historical else ('sv_thunk.c','sv_scalar_setters.cpp','sv_cores.c','sv_live.c')):check('String type consumer '+name,'SvHostUtf8StringCtorFn' in (ROOT/'sdk/backend/live'/name).read_text(encoding='utf-8'))
        check('failed test evidence preserved','Note text production boundaries: 12 failures;' in record(BATCH/'sdk-build-v1.log').read_text(encoding='utf-8',errors='replace'))
        if a.historical:
            if not a.current_scalars:raise ValueError('--historical requires --current-scalars')
            current_note_applicability(BATCH/'built-sources-v1',check,load,report,a.current_scalars,text=True)
        report['sources']=[]
        for rel in ['sdk/backend/live/sv_access.c','sdk/backend/live/sv_layout.h','sdk/backend/live/sv_scalar_setters.cpp','sdk/backend/live/sv_thunk.c','sdk/backend/live/sv_cores.c','sdk/backend/live/sv_live.c','sdk/backend/live/AGENTS.md','sdk/include/sv_sdk.h','sdk/tests/run_native_regressions.py','sdk/tests/test_note_numeric_setters.c','sdk/tests/test_thunk_strings.c','sdk/tests/test_native_names.c','adapter/dwmapi.def','tools/probe_note_text_setters.py','tools/probe_note_numeric_setters.py','tools/verify_note_text_setters.py','tools/annotate_note_text_ida.py','tools/verify_sdk_signature_equivalence.py','docs/C_ABI_REVALIDATION.md','docs/REVALIDATION.md','docs/SESSION_STATE.md']:
            if a.historical:continue
            dest=out/'sources'/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,dest);report['sources'].append({'path':rel,'sha256':reads.sha(dest)})
        report['status']='passed' if all(c['passed'] for c in report['checks']) else 'failed'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:save()
    print(json.dumps({'status':report['status'],'checks':len(report['checks']),'counts':report['counts'],'failed':[c for c in report['checks'] if not c['passed']]}))
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
