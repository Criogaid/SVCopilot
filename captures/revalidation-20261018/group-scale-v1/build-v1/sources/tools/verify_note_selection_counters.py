"""Replay Note-selection snapshots/counters against the untouched SVP file."""
import argparse
import json
from pathlib import Path
import re
import shutil

import revalidate_sample_reads as reads
from audit_c_abi_ida import without_comments
from revalidate_live_readonly import snapshot

ROOT=reads.ROOT
BATCH=ROOT/'captures/revalidation-20261018/selection-parent-counters-v1'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run',type=Path,required=True);parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--check-live',action='store_true');parser.add_argument('--checkpoint',action='store_true')
    args=parser.parse_args();run=args.run.resolve();out=args.out.resolve()
    if out.exists() or not out.is_relative_to(BATCH) or not run.is_relative_to(BATCH):raise SystemExit('Use new output')
    report={'status':'incomplete','checks':[],'evidence':[],'C_scalar_reads':0,'history_calls':0,
            'limits':['Real Note-selection subcontroller positive1/2 Notes +16 local blick/+1 semitone; not full event controller.',
                      'Other group-child snapshot counter and Track reference-edit counter remain unexercised, observed zero only.']}
    def check(label,value):report['checks'].append({'path':label,'passed':bool(value)})
    def load(path):
        report['evidence'].append({'path':str(path),'sha256':reads.sha(path)})
        return json.loads(path.read_text(encoding='utf-8'))
    def values(label,actual,wanted):
        check(label+'.count',len(actual)==len(wanted))
        for i,(a,b) in enumerate(zip(actual,wanted)):
            for key in ('pitch','onset','duration'):check(f'{label}.{i}.{key}',str(a[key])==str(b[key]))
    def state(label,s,canonical,visible,pending,indices):
        check(label+'.GUI',s['tid'] in live['gui'])
        check(label+'.editor_selection',int(s['selection'],16)==int(s['editor'],16)+live['layout']['embedded'])
        check(label+'.note_selection',int(s['noteSelection'],16)==int(s['selection'],16)+live['layout']['notes'])
        check(label+'.selected_identity',sorted(s['selected'])==sorted(s['notes'][i]['raw'] for i in indices))
        check(label+'.counters',s['groupCount']==(len(indices) if pending else 0) and s['childCount']==s['trackCount']==0)
        check(label+'.unfinished',s['unfinished']==int(pending))
        values(label+'.canonical',[n['canonical'] for n in s['notes']],canonical)
        values(label+'.C',[n['publicC'] for n in s['notes']],visible);report['C_scalar_reads']+=len(s['notes'])*3
        for i,n in enumerate(s['notes']):
            active=pending and i in indices
            check(f'{label}.snapshot{i}',n['active']==int(active) and (n['clone']!='0x0')==active)
            if active:check(f'{label}.saved{i}',n['savedOnset']==expected[i]['onset'] and n['savedDuration']==expected[i]['duration'])
    try:
        live=load(run/'report.json');fixture_path=ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp';fixture=json.loads(fixture_path.read_bytes().rstrip(b'\0'))
        group=next(g for g in fixture['library'] if g['uuid']==live['target']['uuid']);expected=[{'pitch':n['pitch'],'onset':str(n['onset']),'duration':str(n['duration'])} for n in group['notes']]
        owned=load(Path(live['ownership']));copy=Path(owned['fixture']['copy'])
        check('source identity',reads.sha(fixture_path)==reads.sha(copy)==live['source_sha256']==owned['fixture']['sha256'])
        check('owned process identity',live['before']==live['after']==owned['after'])
        check('live status',live['status']=='passed' and not live.get('failure') and not live.get('messages') and not live.get('cleanup_failure') and not live.get('cleanup_failures') and all(c['passed'] for c in live['checks']))
        check('file reference',fixture['tracks'][live['target']['ti']]['groups'][live['target']['ri']-1]['groupID']==group['uuid'])
        raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        for part in ['static-v1','static-v3','static-v4','static-v5']:
            index=load(BATCH/part/'index.json')
            for item in index['functions']:
                row=load(BATCH/part/(item['label']+'.json'));a,b=int(row['va'],16),int(row['end_va'],16)
                check(part+'.'+item['label'],bytes.fromhex(row['bytes_hex'])==raw[a-0x140000000:b-0x140000000])
        for key,item in live['static_evidence'].items():
            path=Path(item['path']);check('static evidence hash '+key,reads.sha(path)==item['sha256'])
            row=load(path);a,b=int(row['va'],16),int(row['end_va'],16);check('static input bytes '+key,bytes.fromhex(row['bytes_hex'])==raw[a-0x140000000:b-0x140000000])
        check('two cases',[c['label'] for c in live['cases']]==['single','pair']);expected_official=[]
        for case in live['cases']:
            indices=case['indices'];label=case['label'];moved=[dict(n) for n in expected]
            check(label+'.indices',indices==live['target']['indices'][:1 if label=='single' else 2])
            for i in indices:
                moved[i].update(pitch=expected[i]['pitch']+1,onset=str(int(expected[i]['onset'])+16))
                check(label+f'.no_overlap{i}',i+1==len(expected) or int(moved[i]['onset'])+int(moved[i]['duration'])<int(expected[i+1]['onset']))
            check(label+'.selection_cast',len(case['selection_cast'])==1 and case['selection_cast'][0]['tid'] in live['gui'])
            values(label+'.official_selection',case['official_selected'],[expected[i] for i in indices]);expected_official.extend(case['official_selected'])
            canonical=visible=expected;pending=False
            rows=case['states']+case['history'];check(label+'.sequence',[r['action'] for r in rows]==['before','prepare','move','commit','undo','redo','undo'])
            for j,row in enumerate(rows):
                action=row['action'];response=row['response'];prefix=label+'.'+str(j)+'.'+action
                check(prefix+'.complete',not response.get('failure') and response['dropped']==0)
                state(prefix+'.before',response['before'],canonical,visible,pending,indices)
                if action=='prepare':pending=True;check(prefix+'.boundary',response['boundary']==0)
                elif action=='move':canonical=moved
                elif action=='commit':pending=False;visible=moved
                elif action in {'undo','redo'}:
                    canonical=visible=moved if action=='redo' else expected;report['history_calls']+=1;check(prefix+'.history_return',bool(response['history']))
                state(prefix+'.after',response['after'],canonical,visible,pending,indices)
                values(prefix+'.official',row['official'],visible);expected_official.extend(row['official'])
                if action in {'before','prepare','move','commit'}:check(prefix+'.official_unfinished',row['official_unfinished']==pending)
                events=response['events'];check(prefix+'.native_threads',all(e['tid'] in live['gui'] for e in events))
                if action in {'prepare','move','commit'}:
                    high=[e for e in events if e['kind']=='selection.'+action]
                    check(prefix+'.controller_entry',len(high)==1 and high[0]['self']==response['after']['noteSelection'])
                    if action=='prepare':check(prefix+'.prepare_flag',high[0]['flag']==0)
                    if action=='move':check(prefix+'.move_args',int(high[0]['delta'],16)==16 and high[0]['pitchDelta']==1 and high[0]['ref']==response['after']['ref'])
                kind={'prepare':'notePrepare','commit':'noteCommit'}.get(action)
                if kind:
                    enters=[e for e in events if e['kind']==kind+'.enter'];leaves=[e for e in events if e['kind']==kind+'.leave']
                    check(prefix+'.item_calls',len(enters)==len(leaves)==len(indices) and sorted(e['index'] for e in enters)==sorted(indices))
                    for k,(a,b) in enumerate(zip(enters,leaves)):
                        check(prefix+f'.item{k}.receiver',a['group']==b['group']==response['after']['group'] and a['index']==b['index'])
                        check(prefix+f'.item{k}.count',a['count']==(k if action=='prepare' else len(indices)-k) and b['count']==(k+1 if action=='prepare' else len(indices)-k-1))
                        if action=='commit':check(prefix+f'.item{k}.record',a['target']==-1 and a['record']==1)
                if action=='move':
                    for i in indices:
                        check(prefix+f'.notify{i}',any(e['kind']=='notify' and e['source']==response['after']['notes'][i]['raw'] and e['async']==0 for e in events))
        actual_official=[]
        for i,row in enumerate(live['calls']):
            frame=json.loads(row['response']);check(f'rpc{i}',row['http_status']==200 and not row.get('failure') and 'error' not in frame and frame.get('id')==row['request']['id'])
            if row['request']['method']=='bridge.call' and row['request']['params']['method'] in {'Note.getPitch','Note.getOnset','Note.getDuration'}:actual_official.append(frame['result'])
        flatten=[str(n[k]) for n in expected_official for k in ('pitch','onset','duration')]
        check('raw official RPC replay',[str(v) for v in actual_official]==flatten)
        def macros(text):return dict(re.findall(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',without_comments(text),re.M))
        old=macros((BATCH/'before-v1/sdk/backend/live/sv_layout.h').read_text(encoding='utf-8'));new=macros((ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8'))
        check('original macro values',all(new.get(k)==v for k,v in old.items()));report.update(original_layout_macros=len(old),added_layout_macros=len(new)-len(old))
        if args.check_live:
            check('current process',snapshot()==live['after']);check('current DLLs',reads.sha(ROOT/'adapter/dwmapi.dll')==reads.sha(Path(live['after']['path']).with_name('dwmapi.dll'))==live['adapter_sha256'])
            restored=out.with_suffix('');restored.mkdir();audit=reads.Audit(restored);reads.FIXTURE=copy;held=[]
            reads.GETTERS|={'getMainEditor','getSelection','hasSelectedNotes','hasUnfinishedEdits'}
            def obj(*a):h=audit.obj(*a);held.append(h);return h
            try:
                audit.require_adapter_match=True;audit.run(False);p=obj('getProject');gh=obj('getNoteGroup',p,[next(i for i,g in enumerate(fixture['library']) if g['uuid']==group['uuid'])+1])
                check('restored UUID',audit.call('getUUID',gh)==group['uuid'])
                restored_notes=[]
                for i in range(len(expected)):
                    n=obj('getNote',gh,[i+1]);restored_notes.append({k:audit.call(method,n) for k,method in [('pitch','getPitch'),('onset','getOnset'),('duration','getDuration')]})
                values('restored file Notes',restored_notes,expected)
                sel=obj('getSelection',obj('getMainEditor'))
                check('restored selection idle',audit.call('hasSelectedNotes',sel) is False and audit.call('hasUnfinishedEdits',sel) is False)
            finally:
                for h in reversed(held):audit.free(h)
                audit.report['status']='passed' if all(c['passed'] for c in audit.report['checks']) else 'failed';audit.save();audit.log.close()
        if args.checkpoint:
            checkpoint=load(BATCH/'ida-checkpoint-v1.json');check('saved IDA hash',reads.sha(Path(checkpoint['idb_path']))==checkpoint['idb_sha256'] and checkpoint['readback_count']>0 and checkpoint['status']=='saved_and_readback_passed')
            check('saved IDA notes',reads.sha(Path(checkpoint['notes_path']))==checkpoint['notes_sha256'])
            old_code=(BATCH/'before-v1/sdk/backend/live/sv_layout.h').read_text(encoding='utf-8');new_code=(ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')
            check('layout only new macros/comments',re.sub(r'^#define[ \t]+SV_\w+[^\n]*','',without_comments(old_code),flags=re.M).split()==re.sub(r'^#define[ \t]+SV_\w+[^\n]*','',without_comments(new_code),flags=re.M).split())
            for path in (ROOT/'sdk/backend/live').glob('*'):
                if path.suffix in {'.c','.cpp','.h'} and path.name!='sv_layout.h':check('unused new macro '+path.name,not(set(re.findall(r'\bSV_\w+\b',without_comments(path.read_text(encoding='utf-8-sig'))))&(set(new)-set(old))))
            for item in load(BATCH/'before-v1/manifest.json'):
                if item['path'] in {'sdk/backend/live/sv_scalar_setters.cpp','sdk/include/sv_sdk.h'}:check('unchanged '+item['path'],reads.sha(ROOT/item['path'])==item['sha256'])
                if item['path']=='sdk/backend/live/sv_cores.c':check('comment-only legacy consumers',without_comments((ROOT/item['path']).read_text(encoding='utf-8')).split()==without_comments((BATCH/'before-v1'/item['path']).read_text(encoding='utf-8')).split())
            check('probe current source',reads.sha(run/'tool.py')==reads.sha(ROOT/'tools/probe_note_selection_counters.py'))
            dest=out.with_name(out.stem+'-sources');dest.mkdir();manifest=[]
            for relative in ['sdk/backend/live/sv_layout.h','sdk/backend/live/sv_cores.c','sdk/backend/live/sv_scalar_setters.cpp','sdk/include/sv_sdk.h','tools/probe_note_selection_counters.py','tools/verify_note_selection_counters.py','tools/annotate_note_selection_ida.py','docs/C_ABI_REVALIDATION.md','docs/REVALIDATION.md','docs/SESSION_STATE.md']:
                target=dest/relative;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/relative,target);manifest.append({'path':relative,'sha256':reads.sha(target)})
            (dest/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8');report['sources']=str(dest)
        report['status']='passed' if all(c['passed'] for c in report['checks']) else 'failed'
    except Exception as exc:report.update(status='error',failure=repr(exc));raise
    finally:out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'checks':len(report['checks']),'C_reads':report['C_scalar_reads'],'history':report['history_calls'],'failures':[c for c in report['checks'] if not c['passed']]}),flush=True)
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
