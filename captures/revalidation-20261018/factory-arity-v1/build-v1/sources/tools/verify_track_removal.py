"""Independent replay of removal requests, native observations and SVP content.

Never invokes a model API. Uses the live ownership snapshot only for identity.
Does not import the probe's projections, expected-state labels or pass verdicts.
"""
import argparse
import copy
import json
from pathlib import Path
import re

import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot
from audit_c_abi_ida import without_comments

ROOT=reads.ROOT
BATCH=ROOT/'captures/revalidation-20261018/track-removal-v1'


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--content',type=Path);p.add_argument('--sources',type=Path);p.add_argument('--built-sources',type=Path);p.add_argument('--checkpoint',type=Path)
    args=p.parse_args();out=args.out.resolve()
    if out.exists() or not out.is_relative_to(BATCH):raise SystemExit('Use NEW output below track-removal batch')
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','checks':[],'artifacts':[],'counts':{'steps':0,'C_calls':0,'events':0,'tracks':0,'notes':0}}
    def check(label,condition):report['checks'].append({'path':label,'passed':bool(condition)})
    def load(path):
        path=Path(path).resolve();report['artifacts'].append({'path':str(path),'sha256':reads.sha(path)});return json.loads(path.read_bytes().rstrip(b'\0'))
    def tokens(text):return re.findall(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\S',without_comments(text))
    try:
        live=load(args.live/'report.json');owned=load(live['ownership']);source=load(ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp')
        last_track=live.get('last_track',False)
        if last_track:
            derived=load(live['derivative']['path']);wanted=copy.deepcopy(source);wanted['tracks']=wanted['tracks'][:1]
            check('independent single-track derivative',derived==wanted and Path(live['derivative']['path']).resolve().is_relative_to(args.live.resolve()) and reads.sha(Path(live['derivative']['path']))==live['derivative']['sha256'])
            source=derived
        check('probe terminal/restored',live['status']=='passed' and not live['messages'] and all(c['passed'] for c in live['checks']) and live['host_after_probe']=={'alive':True,'exit_code':None})
        check('exact current identity',live['before']==live['after']==owned['after']==snapshot() and live['before']['pid']==owned['new_pid'] and owned['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        check('ownership hash',reads.sha(Path(live['ownership']))==live['ownership_sha256'])
        check('exact source/copy',reads.sha(reads.FIXTURE)==owned['fixture']['sha256']==reads.sha(Path(owned['fixture']['copy'])))
        check('exact adapter',reads.sha(ROOT/'adapter/dwmapi.dll')==reads.sha(Path(owned['after']['path']).with_name('dwmapi.dll'))==owned['installed_after_sha256'])
        for name,current,key in [('tool.py','tools/probe_track_removal.py','tool_sha256'),('creation_harness.py','tools/probe_object_factory.py','creation_harness_sha256')]:
            recorded=live.get(key) or reads.sha(BATCH/'built-sources-v1'/current)
            check('executed source retained '+name,reads.sha(args.live/name)==recorded)
        for name in ('tool.py','creation_harness.py','probe.js','rpc.jsonl','native-events.jsonl'):
            path=args.live/name;report['artifacts'].append({'path':str(path.resolve()),'sha256':reads.sha(path)})
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('analysis input',reads.sha(ROOT/'captures/synthv-unpacked-fixed.exe')=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        for key,item in live['static_evidence'].items():
            e=load(item['path']);check('static artifact '+key,reads.sha(Path(item['path']))==item['sha256'])
            check('static bytes '+key,e['bytes_hex']==image[int(e['va'],16)-0x140000000:int(e['end_va'],16)-0x140000000].hex())
        stream=[json.loads(s) for s in (args.live/'native-events.jsonl').read_text(encoding='utf-8').splitlines()]
        check('continuous native raw stream',stream==[{'native_event':e,'phase':r['request']['label'],'sequence':j} for r in live['steps'] for j,e in enumerate(r['events'])])
        library={g['uuid']:g for g in source['library']};expected=copy.deepcopy(source['tracks']);removed=None;removed_index=None
        def state(label,value):
            check(label+' GUI',value['tid'] in live['gui']);check(label+' count',len(value['tracks'])==len(expected))
            for i,(actual,saved) in enumerate(zip(value['tracks'],expected)):
                report['counts']['tracks']+=1;prefix=label+f'/track{i}'
                check(prefix+' name/index/parents',[actual['name'],actual['index'],actual['parent'],actual['mainParent']]==[saved.get('name',''),i,value['project'],actual['raw']])
                wanted=[(saved['mainGroup'],saved['mainRef'])]+[(library[r['groupID']],r) for r in saved['groups']]
                check(prefix+' refs',actual['groups']==len(actual['refs'])==len(wanted))
                check(prefix+' main',actual['mainUUID']==saved['mainGroup']['uuid'] and actual['mainNotes']==len(saved['mainGroup']['notes']) and actual['refs'][0]['target']==actual['mainGroup'])
                for j,(ref,(group,offset)) in enumerate(zip(actual['refs'],wanted)):
                    check(prefix+f'/ref{j} identity',{k:ref[k] for k in ('uuid','name','time','pitch')}=={'uuid':group['uuid'],'name':group['name'],'time':str(offset.get('blickOffset',0)),'pitch':offset.get('pitchOffset',0)})
                    check(prefix+f'/ref{j} Note count',len(ref['notes'])==len(group['notes']))
                    for n,(note,saved_note) in enumerate(zip(ref['notes'],group['notes'])):
                        report['counts']['notes']+=1
                        check(prefix+f'/ref{j}/note{n}',note=={'pitch':saved_note['pitch'],'onset':str(saved_note['onset']),'duration':str(saved_note['duration']),'lyrics':saved_note.get('lyrics',''),'phonemes':saved_note.get('phonemes',''),'detune':saved_note.get('detune',0),'language':saved_note.get('attributes',{}).get('languageOverride','')})
        cases=[]
        for i,row in enumerate(live['steps']):
            q,events=row['request'],row['events'];action=q['action'];label=f'step{i}:{q["label"]}'
            report['counts']['steps']+=1;report['counts']['events']+=len(events)
            state(label+' before',row['before'])
            check(label+' native GUI/loss',row['dropped']==0 and row['worker'] not in live['gui'] and all(e['tid'] in live['gui'] or (e['kind'].startswith('C.') and e['tid']==row['worker']) for e in events))
            c_enter=[e for e in events if e['kind']=='C.remove.enter'];c_leave=[e for e in events if e['kind']=='C.remove.leave'];report['counts']['C_calls']+=len(c_enter)
            core=[e for e in events if e['kind']=='removeCore.enter'];bodies=[e for e in events if e['kind']=='removeBody.leave']
            applying=False;target_index=None;history=1
            if action=='remove':
                index=q['index'];code=-3 if q.get('argument') in ('null','track') or index<0 else -7 if index>=len(expected) else 0
                check(label+' actual C boundary',len(c_enter)==len(c_leave)==1 and c_enter[0]['index']==index and c_leave[0]['value']==row['status']==code)
                if code==0:
                    removed_index=index;removed=copy.deepcopy(expected.pop(index));applying=True;target_index=index
                    cases.append({'index':index,'official':False})
                    check(label+' explicit/implicit active retained',row['after']['session']['active']==row['before']['session']['active'])
                else:check(label+' rejection before host mutation',not core and not bodies and not any(e['kind']=='track.delete.enter' for e in events))
            elif action=='eval':
                match=re.fullmatch(r'SV:getProject\(\):removeTrack\((\d+)\); SV:finish\(\)',q['source'])
                check(label+' exact official reference',match is not None and row['status']==0 and not c_enter)
                index=int(match[1])-1;removed_index=index;removed=copy.deepcopy(expected.pop(index));applying=True;target_index=index
                cases.append({'index':index,'official':True})
            elif action=='redo':
                check(label+' redo result',row['status']==1 and removed is not None and removed_index is not None)
                removed=copy.deepcopy(expected.pop(removed_index));applying=True;target_index=removed_index;history=0
            elif action=='undo':
                check(label+' undo result',row['status']==1 and removed is not None and removed_index is not None)
                fresh=row['after']['tracks'][removed_index]['mainUUID']
                check(label+' fresh reconstructed UUID',fresh!=removed['mainGroup']['uuid'] and bool(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',fresh)))
                restored=copy.deepcopy(removed);restored['mainGroup']['uuid']=fresh;expected.insert(removed_index,restored)
                inserted=[e for e in events if e['kind']=='addTrackCore.enter' and e['receiver']==row['before']['project']]
                check(label+' host reconstructs at correct slot',len(inserted)==1 and inserted[0]['insertion']==removed_index and inserted[0]['undo']==0)
                consumed=[e for e in events if e['kind']=='addTrackCore.leave' and e['receiver']==row['before']['project']]
                check(label+' reconstructed holder consumed',len(consumed)==1 and consumed[0]['holder']=='0x0' and consumed[0]['value']==removed_index)
                inserted_notifies=[e for e in events if e['kind']=='remove.notify.enter']
                check(label+' shared insertion notification',len(inserted_notifies)==1 and inserted_notifies[0]['receiver']==row['before']['project'] and inserted_notifies[0]['index']==removed_index and inserted_notifies[0]['oldTrack']=='0x0' and inserted_notifies[0]['async']==0)
            elif action in ('begin','finish','end','boundary'):
                check(label+' lifecycle result',row['status']==0)
                if action in ('begin','finish','end'):check(label+' active',row['after']['session']['active']==(action=='begin'))
            else:check(label+' supported action',False)
            if applying:
                raw=row['before']['tracks'][target_index]['raw']
                check(label+' native core arguments',len(core)==1 and core[0]['receiver']==row['before']['project'] and core[0]['index']==target_index and core[0]['history']==history)
                if action!='redo':
                    enter=[e for e in events if e['kind']=='removeBody.enter']
                    check(label+' official index/VOID',len(enter)==len(bodies)==1 and enter[0]['argc']==1 and enter[0]['index']==str(target_index+1) and bodies[0]['tag']=='0x1415c0cc0')
                notify=[(j,e) for j,e in enumerate(events) if e['kind']=='remove.notify.enter'];leave=[j for j,e in enumerate(events) if e['kind']=='remove.notify.leave'];destroy=[j for j,e in enumerate(events) if e['kind']=='track.delete.enter' and e['raw']==raw]
                check(label+' removal notification/destruction',len(notify)==len(leave)==len(destroy)==1 and notify[0][1]['receiver']==row['before']['project'] and notify[0][1]['index']==target_index and notify[0][1]['oldTrack']==raw and notify[0][1]['async']==0 and notify[0][0]<leave[0]<destroy[0] and events[destroy[0]]['flags']==1)
            state(label+' after',row['after'])
        wanted_cases=[{'index':0,'official':True},{'index':0,'official':False},{'index':0,'official':False}] if last_track else [{'index':0,'official':True},{'index':0,'official':False},{'index':6,'official':False},{'index':10,'official':False}]
        check('intended official/C cases',cases==wanted_cases)
        if last_track:check('all last-track removals empty the Project',all(not row['after']['tracks'] for row in live['steps'] if row['request']['action'] in ('remove','eval','redo') and row['status']==0 and row['request']['action']!='redo') and sum(not row['after']['tracks'] and row['request']['action']=='redo' for row in live['steps'])==3)
        check('all tracks present before reload',len(expected)==len(source['tracks']))
        frames=[json.loads(s) for s in (args.live/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        class Replay(reads.Audit):
            def __init__(self):self.report={'checks':[]};self.index=0;self.require_adapter_match=True
            def save(self):pass
            def request(self,method,params=None):
                item=frames[self.index];self.index+=1;q=item['request'];reply=json.loads(item['response'])
                check(f'rawRPC{self.index}',q['method']==method and q['params']==(params or {}) and json.loads(item['request_json'])==q and item['http_status']==200 and not item.get('failure') and reply.get('id')==q['id'] and 'error' not in reply)
                return reply['result']
        previous_fixture,previous_snapshot=reads.FIXTURE,reads.snapshot
        try:
            reads.FIXTURE,reads.snapshot=Path(live['fixture']['path']),lambda:live['before']
            replay=Replay()
            if last_track:
                info=replay.request('sv_get_project_info');check('original fixture before boundary load',Path(info['fileName']).resolve()==Path(owned['fixture']['copy']).resolve())
                opened=replay.request('ui.open_project',{'path':reads.FIXTURE.as_posix()});check('single-track fixture internally loaded',opened.get('status')=='ok' and opened['trackCount']==1 and Path(opened['fileName']).resolve()==reads.FIXTURE)
            replay.run(False);ph=replay.obj('getProject')
            check('preReload full library count',replay.call('getNumNoteGroupsInLibrary',ph)==len(source['library']))
            for i,group in enumerate(source['library']):
                gh=replay.obj('getNoteGroup',ph,[i+1]);replay.group(gh,group,f'preReload.library{i}',True);replay.free(gh)
            replay.free(ph)
            replay.request('sv_get_project_info');replay.request('ui.open_project',{'path':Path(owned['fixture']['copy']).as_posix()});replay.request('sv_get_project_info')
            check('all raw frames consumed',replay.index==len(frames)==live['calls'])
            report['checks'].extend(replay.report['checks'])
        finally:reads.FIXTURE,reads.snapshot=previous_fixture,previous_snapshot
        old=(BATCH/'before-v1/sdk/backend/live/sv_layout.h').read_text(encoding='utf-8');new=(ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')
        check('layout noncomment tokens unchanged',tokens(old)==tokens(new))
        check('public ABI tokens unchanged',tokens((BATCH/'before-v1/sdk/include/sv_sdk.h').read_text(encoding='utf-8'))==tokens((ROOT/'sdk/include/sv_sdk.h').read_text(encoding='utf-8')))
        check('generated catalogue unchanged',reads.sha(BATCH/'before-v1/sdk/backend/live/sv_thunk_tables.c')==reads.sha(ROOT/'sdk/backend/live/sv_thunk_tables.c'))
        import pefile
        public=set(re.findall(r'\b(sv_\w+)\s*\(',without_comments((ROOT/'sdk/include/sv_sdk.h').read_text(encoding='utf-8'))))
        with pefile.PE(str(ROOT/'adapter/dwmapi.dll'),fast_load=True) as binary:
            binary.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
            exported={e.name.decode('ascii') for e in binary.DIRECTORY_ENTRY_EXPORT.symbols if e.name}
        report['exports']={'public_count':len(public),'missing':sorted(public-exported)}
        check('all current public exports',not report['exports']['missing'])
        built=load(BATCH/'build-source-check-v1/report.json')
        check('two rebuilt objects equal SDK archive',built['status']=='passed' and len(built['objects'])==2 and
              {Path(row['source']).stem for row in built['objects']}=={'sv_cores','sv_track'} and
              all(row['equal'] and reads.sha(Path(row['archive']))==row['archive_sha256'] and
                  reads.sha(Path(row['member']))==row['built_sha256']==reads.sha(BATCH/'build-source-check-v1'/Path(row['member']).name) for row in built['objects']))
        for row in built['objects']:
            source_path=Path(row['source']);archived=BATCH/'build-source-check-v1/sources/sdk/backend/live'/source_path.name
            check('compiled source retained '+source_path.name,reads.sha(archived)==row['sha256'] and tokens(archived.read_text(encoding='utf-8'))==tokens(source_path.read_text(encoding='utf-8')))
        for log in owned['build_logs']:check('deployment build log '+log['path'],reads.sha(Path(log['path']))==log['sha256'])
        for option in ('sources','built_sources'):
            directory=getattr(args,option)
            if directory:
                for item in load(directory/'manifest.json'):
                    path=Path(item['path']);archived=directory/path
                    check(option+' retained '+str(path),reads.sha(archived)==item['sha256'])
                    if option=='sources' or path.suffix in ('.dll','.a'):check(option+' current '+str(path),reads.sha(ROOT/path)==item['sha256'])
                    elif path.parts[0] in ('sdk','adapter') and path.suffix in ('.c','.cpp','.h','.def','.bat'):check('built product tokens '+str(path),tokens(archived.read_text(encoding='utf-8'))==tokens((ROOT/path).read_text(encoding='utf-8')))
        if args.content:
            content=load(args.content/'report.json');check('final full content',content['status']=='passed' and content['before']==content['after']==live['after'] and all(c['passed'] for c in content['checks']))
            frames=[json.loads(s) for s in (args.content/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
            try:
                reads.FIXTURE,reads.snapshot=Path(content['fixture']['path']),lambda:content['before']
                replay=Replay();replay.run(True);check('full restored raw replay',replay.index==len(frames)==content['calls']);report['checks'].extend(replay.report['checks'])
            finally:reads.FIXTURE,reads.snapshot=previous_fixture,previous_snapshot
        if args.checkpoint:
            cp=load(args.checkpoint);check('IDA saved/readback',cp['status']=='saved_and_readback_passed' and reads.sha(Path(cp['idb_path']))==cp['idb_sha256'] and reads.sha(Path(cp['notes_path']))==cp['notes_sha256'])
        report['status']='passed' if all(c['passed'] for c in report['checks']) else 'failed'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'checks':len(report['checks']),'counts':report['counts']}));return report['status']!='passed'


if __name__=='__main__':raise SystemExit(main())
