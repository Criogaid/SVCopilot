"""Replay retained native outputs against fixture files and C action semantics.

Independent expected values/transition checks; never imports the live probe or
trusts its check labels/projection. No host calls, build or IDB changes.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import revalidate_sample_reads as reads
from audit_c_abi_ida import without_comments

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/track-removal-v1'


def load(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def function_tokens(path,name):
    source=without_comments(Path(path).read_text(encoding='utf-8'))
    match=re.search(r'\b'+re.escape(name)+r'\s*\([^;{}]*\)\s*\{',source)
    if not match:raise ValueError('Missing function '+name)
    tokens=re.findall(r'"(?:\\.|[^"\\])*"|\w+|[^\w\s]',source[match.start():])
    depth=0;started=False
    for index,token in enumerate(tokens):
        if token=='{':depth+=1;started=True
        elif token=='}':
            depth-=1
            if started and depth==0:return tokens[:index+1]
    raise ValueError('Unclosed function '+name)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--content',type=Path);p.add_argument('--built-sources',type=Path);p.add_argument('--sources',type=Path);p.add_argument('--checkpoint',type=Path)
    p.add_argument('--reuse-current-removal',action='store_true',help='Require unchanged removal functions and equivalent catalogue admission for the two used methods')
    a=p.parse_args();live=a.live.resolve();out=a.out.resolve()
    if not live.is_relative_to(BATCH) or not out.is_relative_to(BATCH) or out.exists():raise ValueError('Use retained live evidence and NEW output below batch')
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report={'status':'incomplete','checks':[],'counts':{'snapshots':0,'tracks':0,'notes':0,'removals':0,'rejections':0,'history':0},'inputs':[]}
    def check(label,passed):
        report['checks'].append({'label':label,'passed':bool(passed)})
        if not passed:raise AssertionError(label)
    def retained(path):
        path=Path(path).resolve();check('evidence path '+str(path),path.is_relative_to(ROOT/'captures'))
        report['inputs'].append({'path':str(path),'sha256':sha(path)})
        return load(path)
    try:
        r=retained(live/'report.json');check('runner complete',r['status']=='passed')
        check('runner snapshot hash',sha(live/'tool.py')==sha(ROOT/'tools/probe_track_removal_native.py'))
        ownership=retained(r['ownership']['path']);check('ownership hash',sha(r['ownership']['path'])==r['ownership']['sha256'])
        check('exact dedicated identity',r['identity']==ownership['after'] and r['pid']==ownership['new_pid'] and ownership['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        source_path=ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp'
        source=json.loads(source_path.read_bytes().rstrip(b'\0'))
        original=Path(ownership['fixture']['copy']).resolve()
        check('unchanged source/copy',sha(source_path)==sha(original)==ownership['fixture']['sha256'])
        fixtures={str(original):source}
        for f in r['fixtures']:
            path=Path(f['path']).resolve();fixture=retained(path)
            expected=copy.deepcopy(source);expected['tracks']=[copy.deepcopy(source['tracks'][i]) for i in f['track_source_indices']]
            check('derivative source-only selection '+f['name'],fixture==expected and sha(path)==f['sha256'])
            fixtures[str(path)]=fixture
        builder=retained(Path(r['helpers'][0]['path']).parent/'report.json')
        check('native build complete',builder['status']=='passed' and all(c['exit']==0 for c in builder['commands']))
        # Source paths in the old runner identify what was compiled then;
        # maintenance since that run must not substitute today's source.
        frozen={str((ROOT/item['path']).resolve()):item for item in builder['sources']}
        report['executed_helper_sources']=[]
        for h in r['helpers']:
            source=frozen.get(str(Path(h['path']).resolve()))
            if source:
                check('executed helper source '+h['path'],source['sha256']==h['sha256'] and sha(source['snapshot'])==h['sha256'])
                report['executed_helper_sources'].append(source)
            else:check('helper binary hash '+h['path'],sha(h['path'])==h['sha256'])
        for item in builder['sources']:
            check('native frozen source '+item['path'],sha(item['snapshot'])==item['sha256'])
        for item in builder['outputs']:check('native binary '+item['path'],sha(item['path'])==item['sha256'])
        if a.reuse_current_removal:
            built=BATCH/'last-track-built-sources-v1'
            manifest=retained(built/'manifest.json')
            for name in ('sv_track.c','sv_thunk_tables.c'):
                relative='sdk/backend/live/'+name
                expected=next(item['sha256'] for item in manifest if item['path']==relative)
                check('built historical source '+relative,sha(built/relative)==expected)
            old=built/'sdk/backend/live/sv_track.c';current=ROOT/'sdk/backend/live/sv_track.c'
            for name in ('track_removal_ready','track_remove_main','sv_project_remove_track','track_instrumental',
                         'track_typed','track_invoke','track_release','track_session_begin','track_session_finish'):
                check('unchanged removal consumer '+name,function_tokens(old,name)==function_tokens(current,name))
            # The factory work changed catalogue arity storage to inclusive
            # bounds. These fixed removal/getter calls remain exactly1/0.
            previous=(built/'sdk/backend/live/sv_thunk_tables.c').read_text(encoding='utf-8')
            present=(ROOT/'sdk/backend/live/sv_thunk_tables.c').read_text(encoding='utf-8')
            for name,argc in (('Project.removeTrack',1),('NoteGroupReference.isInstrumental',0)):
                row=re.search(r'\{\s*"'+re.escape(name)+r'",\s*(0x[0-9a-f]+)ULL,\s*(\d+),\s*NULL\s*\}',previous,re.I)
                now=re.search(r'\{\s*"'+re.escape(name)+r'",\s*(0x[0-9a-f]+)ULL,\s*(\d+),\s*(\d+),\s*NULL\s*\}',present,re.I)
                check('equivalent generated method '+name,row and now and int(row[1],16)==int(now[1],16) and int(row[2])==int(now[2])==int(now[3])==argc)
            check('catalogue admission consumer', 'sv_thunk_arity_known_accepts' in function_tokens(current,'track_method'))
            helper=(ROOT/'sdk/backend/live/sv_thunk_tables.h').read_text(encoding='utf-8')
            check('known inclusive arity policy','e->arity_min >= 0' in helper and 'count >= e->arity_min' in helper and 'count <= e->arity_max' in helper)
            report['current_removal_applicability']={'source':str(current),'sha256':sha(current),
                'limits':['Removal/getter consumer and catalogue admission equivalence only; not a new host business execution or all Track factories.']}
        image_path=ROOT/'captures/synthv-unpacked-fixed.exe';image=image_path.read_bytes()
        check('static image identity',sha(image_path)=='a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        static={}
        for item in r['static_evidence']:
            e=retained(item['path']);check('static artifact hash '+e['label'],sha(item['path'])==item['sha256'])
            address=int(e['va'],16);body=image[address-0x140000000:int(e['end_va'],16)-0x140000000]
            check('static complete bytes '+e['label'],bytes.fromhex(e['bytes_hex'])==body)
            static[address]=body.hex()

        def state(label,s,fixture):
            report['counts']['snapshots']+=1
            check(label+' schema',set(s)=={'path','sessionActive','current','tracks'})
            names=[t['name'] for t in s['tracks']];file_names=[t['name'] for t in fixture['tracks']]
            check(label+' unique fixture names',len(set(file_names))==len(file_names))
            check(label+' unique projected order',len(set(names))==len(names) and names==[name for name in file_names if name in names])
            check(label+' current index',type(s['current']) is int and 0<=s['current']<len(names))
            library={g['uuid']:g for g in fixture['library']};by_name={t['name']:t for t in fixture['tracks']}
            for i,t in enumerate(s['tracks']):
                report['counts']['tracks']+=1;prefix=label+f'/t{i}'
                check(prefix+' schema',set(t)=={'name','index','refs'} and t['name'] in by_name and t['index']==i)
                saved=by_name[t['name']];refs=[saved['mainRef']]+saved['groups']
                check(prefix+' references',len(t['refs'])==len(refs))
                for j,(ref,offset) in enumerate(zip(t['refs'],refs)):
                    group=saved['mainGroup'] if not j else library[offset['groupID']]
                    check(prefix+f'/r{j} schema',set(ref)=={'offset','pitchOffset','uuid','name','notes'})
                    check(prefix+f'/r{j} scalar fields',ref['offset']==offset.get('blickOffset',0) and ref['pitchOffset']==offset.get('pitchOffset',0) and ref['name']==group.get('name',''))
                    check(prefix+f'/r{j} UUID',bool(re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',ref['uuid'])) and (not j or ref['uuid']==group['uuid']))
                    check(prefix+f'/r{j} count',len(ref['notes'])==len(group['notes']))
                    for k,(note,saved_note) in enumerate(zip(ref['notes'],group['notes'])):
                        report['counts']['notes']+=1
                        wanted={'pitch':saved_note['pitch'],'onset':saved_note['onset'],'duration':saved_note['duration'],
                                'lyrics':saved_note.get('lyrics',''),'phonemes':saved_note.get('phonemes',''),
                                'detune':saved_note.get('detune',0),'language':saved_note.get('attributes',{}).get('languageOverride','')}
                        check(prefix+f'/r{j}/n{k} seven fields',note==wanted)
        removed=None;undone=False;cases=[];scopes=[];previous=None
        for number,row in enumerate(r['steps']):
            label=f'step{number}';q=retained(row['request_path']);v=retained(row['output'])
            check(label+' raw integrity',q==row['request'] and sha(row['request_path'])==row['request_sha256'] and sha(row['output'])==row['output_sha256'])
            check(label+' output request',v['action']==q['action'] and v['argument']==q['argument'] and v['index']==q['index'])
            check(label+' exact process/GUI',v['pid']==r['pid'] and v['guiBefore']==v['guiAfter'] and v['guiBefore']!=v['worker'])
            check(label+' completion',v['snapshotValid'] and v['setupStatus']==0 and v['cleanupStatus']==0 and row['driver_exit']==0)
            driver=(live/f'{number:03d}-driver.log').read_text(encoding='utf-8')
            check(label+' driver raw',driver==row['driver_stdout']+row['driver_stderr'] and re.search(r'load thread \d+\nload terminal \d+\nrun thread \d+\nrun terminal 0\nunload thread \d+\nunload terminal 1\n',driver) is not None)
            check(label+' loaded complete ranges',len(q['ranges'])==len(v['loadedByteChecks'])==len(static))
            for requested,actual in zip(q['ranges'],v['loadedByteChecks']):
                check(label+' byte range '+requested['label'],requested['hex']==static[requested['address']]==actual['actualHex'] and actual['match'] and actual['label']==requested['label'])
            before,after=v['before'],v['after'];path=str(Path(q['expectedPath']).resolve());fixture=fixtures[path]
            check(label+' owned path',str(Path(before['path']).resolve())==str(Path(after['path']).resolve())==path)
            state(label+' before',before,fixture);state(label+' after',after,fixture)
            action=q['action'];index=q['index'];names=[t['name'] for t in before['tracks']];full=[t['name'] for t in fixture['tracks']]
            wanted=copy.deepcopy(before['tracks']);code=0
            if action=='finish':
                check(label+' new-open full state',names==full and all(t['refs'][0]['uuid']==saved['mainGroup']['uuid'] for t,saved in zip(before['tracks'],fixture['tracks'])))
                removed=None;undone=False
            elif action=='remove':
                check(label+' remove starts full fixture',names==full)
                if q['argument'] in ('null','track') or index<0:code=-3
                elif index>=len(names):code=-7
                else:
                    by_name={t['name']:t for t in fixture['tracks']}
                    if index==before['current'] and all(by_name[name]['mainRef']['isInstrumental'] for i,name in enumerate(names) if i!=index):code=-5
                if code:
                    report['counts']['rejections']+=1
                else:
                    removed={'index':index,'track':copy.deepcopy(wanted[index]),'path':path};undone=False
                    wanted.pop(index);report['counts']['removals']+=1;cases.append((path,index,q['explicit']))
            elif action=='redo':
                check(label+' redo valid history',removed is not None and undone and removed['path']==path and names==full)
                index=removed['index'];removed['track']=copy.deepcopy(wanted[index]);wanted.pop(index);undone=False
                report['counts']['history']+=1
            elif action=='undo':
                check(label+' undo valid history',removed is not None and not undone and removed['path']==path and names==[name for i,name in enumerate(full) if i!=removed['index']])
                index=removed['index'];restored=copy.deepcopy(removed['track']);fresh=after['tracks'][index]['refs'][0]['uuid']
                check(label+' reconstructed main UUID',fresh!=restored['refs'][0]['uuid'])
                restored['refs'][0]['uuid']=fresh;wanted.insert(index,restored);undone=True
                report['counts']['history']+=1
            else:check(label+' read action',action=='read')
            for i,t in enumerate(wanted):t['index']=i
            check(label+' action status',v['status']==code)
            check(label+' exact transition',after['tracks']==wanted)
            check(label+' session scope',before['sessionActive']==(action=='finish') and after['sessionActive']==q['explicit'])
            if action=='remove' and code==-5:
                check(label+' rejected vocal remains current',after['current']==before['current'])
                scopes.append((len(full),q['explicit']))
            if previous and action!='finish':
                check(label+' previous state continuity',previous['tracks']==before['tracks'])
            previous=after
        check('required successful C positions',[(i,e) for path,i,e in cases if path==str(original)]==[(0,False),(6,True),(10,False)])
        check('required fatal-boundary rejections',sorted(scopes)==[(1,False),(1,True),(2,False),(2,True)])
        check('four actual C removals / nine rejects / twelve history',report['counts']['removals']==4 and report['counts']['rejections']==9 and report['counts']['history']==12)
        check('final process survives cleanup',r['host_after_cleanup']=={'alive':True,'exit_code':None} and not r.get('restore_unavailable') and not r.get('restore_failure'))
        check('raw RPC retained',[json.loads(line) for line in (live/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]==r['calls'])
        check('last open restores exact copy',next(c for c in reversed(r['calls']) if c['request']['method']=='ui.open_project')['request']['params']['path']==original.as_posix())
        if a.content:
            content=retained(a.content/'report.json')
            check('restored content identity',content['status']=='passed' and content['before']==content['after']==ownership['after'] and all(c['passed'] for c in content['checks']))
            frames=[json.loads(line) for line in (a.content/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
            class Replay(reads.Audit):
                def __init__(self):self.report={'checks':[]};self.index=0;self.require_adapter_match=True
                def save(self):pass
                def request(self,method,params=None):
                    item=frames[self.index];self.index+=1;q=item['request'];reply=json.loads(item['response'])
                    check(f'contentRPC{self.index}',q['method']==method and q['params']==(params or {}) and json.loads(item['request_json'])==q and item['http_status']==200 and not item.get('failure') and reply.get('id')==q['id'] and 'error' not in reply)
                    return reply['result']
            original_fixture,original_snapshot=reads.FIXTURE,reads.snapshot
            try:
                reads.FIXTURE,reads.snapshot=Path(content['fixture']['path']),lambda:content['before']
                replay=Replay();replay.run(True)
                check('all full-content raw consumed',replay.index==len(frames)==content['calls'])
                for item in replay.report['checks']:check('content '+item['path'],item['passed'])
            finally:reads.FIXTURE,reads.snapshot=original_fixture,original_snapshot
        tokens=lambda text:re.findall(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\S',without_comments(text))
        if a.built_sources:
            for item in retained(a.built_sources/'manifest.json'):
                path=Path(item['path']);archived=a.built_sources/path
                check('retained build source '+str(path),sha(archived)==item['sha256'])
                if path.suffix in ('.dll','.a'):
                    check('current build output '+str(path),sha(ROOT/path)==item['sha256'])
                elif path.parts[0]=='sdk' and path.suffix in ('.c','.cpp','.h','.bat','.def'):
                    check('built product noncomment tokens '+str(path),tokens(archived.read_text(encoding='utf-8'))==tokens((ROOT/path).read_text(encoding='utf-8')))
            before=BATCH/'last-track-before-v1'
            for relative in ('sdk/backend/live/sv_layout.h','sdk/include/sv_sdk.h'):
                check('unchanged public/layout noncomment tokens '+relative,tokens((before/relative).read_text(encoding='utf-8'))==tokens((ROOT/relative).read_text(encoding='utf-8')))
            check('generated directory unchanged',sha(before/'sdk/backend/live/sv_thunk_tables.c')==sha(ROOT/'sdk/backend/live/sv_thunk_tables.c'))
            build_check=retained(BATCH/'last-track-build-source-check-v1/report.json')
            check('actual production C object/archive',build_check['status']=='passed' and len(build_check['objects'])==1 and all(item['equal'] and sha(item['archive'])==item['archive_sha256'] and sha(item['member'])==item['built_sha256'] for item in build_check['objects']))
            for item in ownership['build_logs']:check('deployment build log',sha(item['path'])==item['sha256'])
            import pefile
            public=set(re.findall(r'\b(sv_\w+)\s*\(',without_comments((ROOT/'sdk/include/sv_sdk.h').read_text(encoding='utf-8'))))
            with pefile.PE(str(ROOT/'adapter/dwmapi.dll'),fast_load=True) as binary:
                binary.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY['IMAGE_DIRECTORY_ENTRY_EXPORT']])
                exported={e.name.decode('ascii') for e in binary.DIRECTORY_ENTRY_EXPORT.symbols if e.name}
            check('all public declarations exported',not public-exported)
            report['exports']={'public':len(public),'missing':sorted(public-exported)}
        if a.checkpoint:
            cp=retained(a.checkpoint)
            check('saved IDA checkpoint',cp['status']=='saved_and_readback_passed' and cp['readback_count']==6 and sha(cp['idb_path'])==cp['idb_sha256'] and sha(cp['notes_path'])==cp['notes_sha256'])
        if a.sources:
            manifest=retained(a.sources/'manifest.json')
            for item in manifest:
                check('final archived source '+item['path'],sha(a.sources/item['path'])==item['sha256'])
                check('final current source '+item['path'],sha(ROOT/item['path'])==item['sha256'])
            report['final_sources']=len(manifest)
            final=retained(BATCH/'boundary-final-session-v1/finish.json')
            first=load(r['steps'][0]['output'])
            check('final native finish/readback',final['pid']==r['pid'] and final['snapshotValid'] and final['status']==0 and final['before']['sessionActive'] and not final['after']['sessionActive'] and
                  final['before']['tracks']==final['after']['tracks']==first['before']['tracks'] and all(item['match'] for item in final['loadedByteChecks']))
            transport=retained(BATCH/'native-transport-test-v3/report.json')
            check('synthetic driver preflight',transport['status']=='passed' and transport['synthetic_alive_before_cleanup'] and [case['exit'] for case in transport['cases']]==[4,9])
        report['status']='passed'
    except Exception as exc:
        report.update(status='failed',failure=repr(exc));raise
    finally:
        (out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'status':report['status'],'checks':len(report['checks']),'counts':report['counts']}))


if __name__=='__main__':main()
