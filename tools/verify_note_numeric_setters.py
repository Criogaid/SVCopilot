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
from verify_track_removal_native import function_tokens

ROOT=reads.ROOT
BATCH=ROOT/'captures/revalidation-20261018/note-numeric-setters-v1'


def numeric_product_replay(live_path,out,build_path,pitch=False):
    """Check raw deployed C/official results against file and signed expectations."""
    import copy
    from probe_factory_arities import file_projection
    out=out.resolve();assert out.is_relative_to(ROOT/'captures') and not out.exists();out.mkdir(parents=True)
    report={'status':'incomplete','inputs':[],'checks':[]}
    def check(label,value):
        report['checks'].append(dict(label=label,passed=bool(value)));assert value,label
    def load(path):
        path=Path(path).resolve();report['inputs'].append(dict(path=str(path),sha256=reads.sha(path)));return json.loads(path.read_bytes().rstrip(b'\0'))
    try:
        live=load(live_path);old_status='observed_old_C_pitch_rejection' if pitch else 'observed_old_C_onset_rejection';new_status='passed_production_C_pitch_conversion' if pitch else 'passed_production_C_signed_onset'
        old=live['status']==old_status;prefix='pitch' if pitch else 'onset';field=prefix
        check('closed numeric controller',live['status'] in (old_status,new_status) and live['restored'] and not live['pending_remote_completion'])
        for row in live['inputs']:check('retained live input',reads.sha(Path(row['path']))==row['sha256'])
        owner=load(live['inputs'][0]['path']);fixture=load(owner['fixture']['source']);case=live[prefix+'_case'];snapshots=[]
        ref=fixture['tracks'][case['track']]['groups'][case['ref']-1];group=next(g for g in fixture['library'] if g['uuid']==ref['groupID'])
        check('source group/value',[case['uuid'],case['original']]==[group['uuid'],group['notes'][0][field]])
        if not pitch:check('signed local coordinate',[case['ref_offset'],case['requested']]==[ref['blickOffset'],-16] and ref['blickOffset']>16)
        if not old:
            check('compiled product provenance supplied',build_path is not None)
            build=load(build_path);check('completed product build',build['status']=='passed' and all(x['exit']==0 for x in build['commands']))
            for row in build['sources']+build['outputs']:check('frozen producer bytes',reads.sha(Path(row['snapshot']))==row['sha256'])
            check('actual installed producer DLL',next(x['sha256'] for x in build['outputs'] if x['path']=='adapter/dwmapi.dll')==owner['installed_after_sha256'])
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        for step in live['steps']:
            check('raw request/output hashes',reads.sha(Path(step['request']))==step['request_sha256'] and reads.sha(Path(step['output']))==step['output_sha256'])
            q=load(step['request']);v=load(step['output']);snapshots.append(v)
            check('actual terminal native operation',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check('GUI/identity',v['snapshotValid'] and v['pid']==owner['new_pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker'])
            check('complete immutable loaded gate',len(v['loadedByteChecks'])==len(q['ranges']) and all(x['match'] and x['actualHex']==r['hex']==image[r['address']-0x140000000:r['address']-0x140000000+len(bytes.fromhex(r['hex']))].hex() for x,r in zip(v['loadedByteChecks'],q['ranges'])))
            label=step['label'];changed=label in (prefix+'-official',prefix+'-official-1-redo') or (not old and label in (prefix+'-bare',prefix+'-group',prefix+'-bare-1-redo',prefix+'-group-1-redo'))
            normalized=(127 if '-group' in label else 0) if pitch else -16
            if len(snapshots)==1:
                baseline=copy.deepcopy(v['after']);file_projection(baseline,fixture,check)
            expected=copy.deepcopy(baseline)
            if changed:
                for track in expected['tracks']:
                    for item in track['refs']:
                        if item['uuid']==group['uuid']:item['notes'][0][field]=normalized
            check('entire C model/current/path vs source',{k:x for k,x in v['after'].items() if k not in ('history','sessionActive')}=={k:x for k,x in expected.items() if k not in ('history','sessionActive')})
            history=v['after']['history'];check('history visibility',[history['cursor'],history['stampMismatch']]==[int(changed),changed])
            if changed:check('one host transaction',history['count']==1)
            rejection='pitch-rejected' if pitch else 'duration-zero'
            wanted=-3 if label==rejection or (old and label in (prefix+'-bare',prefix+'-group')) else 0
            check('typed native statuses',[v[k] for k in ('setupStatus','status','cleanupStatus')]==[0,wanted,0])
            if label in (prefix+'-bare',prefix+'-group'):
                request_value=(127.5 if label==prefix+'-group' else -0.5) if pitch else -16
                check('actual public C request',q['action']=='note' and q['noteWrite']==dict(operation='set',track=case['track'],ref=case['ref'],index=0,field=field,value=request_value,inGroup=label==prefix+'-group'))
                check('caller session preserved',v['noteWrite']['activeAfterCall']==(label==prefix+'-group'))
            if label==rejection:check('refusal preserves full history/model',v['before']==v['after'])
        calls=[(x['request'],json.loads(x['response'])) for x in live['calls'] if x['request']['method']=='bridge.call']
        check('actual official boundary setter',any(q['params']['method']==('setPitch' if pitch else 'setOnset') and q['params']['args']==([-0.5] if pitch else [-16]) and 'error' not in r for q,r in calls))
        check('actual official converted readback',any(q['params']['method']==('getPitch' if pitch else 'getOnset') and r.get('result')==(0 if pitch else -16) for q,r in calls))
        check('final clean history',[snapshots[-1]['after']['history'][k] for k in ('count','cursor','stampMismatch')]==[0,0,False])
        file_projection(snapshots[-1]['after'],fixture,check)
        for key in ('source','copy'):check('fixture remains byte exact',reads.sha(Path(owner['fixture'][key]))==owner['fixture']['sha256'])
        report.update(status=('verified_old_C_pitch_mismatch' if old else 'passed_raw_note_pitch_conversion') if pitch else ('verified_old_C_onset_mismatch' if old else 'passed_raw_signed_note_onset'),limits='Representative attached numeric conversion and original full model/history. Wide/adjacent representable values only isolated; legacy convenience RPC bounds separate.')
    finally:(out/'report.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');shutil.copyfile(__file__,out/'tool.py')
    print(report['status']);return 0


def current_note_applicability(frozen, check, load, report, representative, text=False):
    """Bounded reuse of Note consumers; shared owner is covered by current C.

    The common callback has acquired other model branches. This deliberately
    does not assert that its whole implementation or old instrumentation is
    current. Preserve the old raw edge observations as historical evidence.
    """
    rel='sdk/backend/live/'
    names=['sv_note_get_pitch','note_read_main','note_read_scalar','note_read_text',
           'sv_note_get_onset','sv_note_get_duration','sv_note_get_lyrics',
           'sv_note_get_phonemes','sv_note_get_language_override','sv_note_get_detune']
    fields=('lyrics','phonemes') if text else ('pitch','onset','duration')
    names += ['note_set_text'] if text else ['note_set_pitch','note_set_time','sv_note_set_pitch_direct']
    names += [f'sv_note_set_{field}{suffix}' for field in fields for suffix in ('','_in_group')]
    consumers={'sv_access.c':names,'sv_scalar_setters.cpp':['set_values','host_set_note_value']}
    if text:
        consumers['sv_access.c'].append('copy_host_text_field')
        consumers['sv_thunk.c']=['sv_thunk_invoke','sv_thunk_native_release','sv_thunk_native_operation',
                                'sv_thunk_result_kind','sv_thunk_wrap_object','sv_thunk_wrap_at']
    used=set()
    for name in ('NoteReadOperation','NoteRead'):
        pattern=r'typedef\s+(?:enum|struct)\s*\{[^}]*\}\s*'+name+r'\s*;'
        aggregate=lambda file:re.sub(r'\s+','',re.search(pattern,without_comments(Path(file).read_text(encoding='utf-8-sig'))).group())
        check('unchanged Note callback layout '+name,aggregate(frozen/rel/'sv_access.c')==aggregate(ROOT/rel/'sv_access.c'))
    if text:
        check('unchanged caller text lifetime owner',without_comments((frozen/rel/'sv_caller_text.h').read_text())==without_comments((ROOT/rel/'sv_caller_text.h').read_text()))
    for file,functions in consumers.items():
        for name in functions:
            old=function_tokens(frozen/rel/file,name);new=function_tokens(ROOT/rel/file,name)
            if text and name=='sv_thunk_invoke':
                # Only unused pointer return/typed pointer parameters changed;
                # retain every executable token in this shared string owner.
                declaration='typedef void * ( * sv_thunk_invoke_fn ) ( void * , SvThunkVar * , void * ) ;'.split()
                offset=old.index('typedef')
                check('old invoker pointer ABI',old[offset:offset+len(declaration)]==declaration)
                old=old[:offset]+old[offset+len(declaration):]
                old=['SvHostClosureInvokeFn' if t=='sv_thunk_invoke_fn' else t for t in old]
                check('current typed closure ABI',re.search(r'typedef\s+SvThunkVar\*\s*\(\*SvHostClosureInvokeFn\)\(SvThunkClosure\* closure,\s*SvThunkVar\* out,\s*SvThunkContext\* context\)',(ROOT/rel/'sv_layout.h').read_text()) is not None)
            if text and name=='sv_thunk_wrap_at':
                old_call='sv_thunk_intern_ptr_id ( base )'.split()
                offset=old.index('sv_thunk_intern_ptr_id')
                check('old intern call',old[offset:offset+len(old_call)]==old_call)
                old=old[:offset]+['sv_thunk_intern_id','(','"__ptr__"',')']+old[offset+len(old_call):]
            check('unchanged Note consumer '+name,old==new)
            used.update(t for t in old if t.startswith('SV_'))
    # Include the old shared owner's constants. Added model-specific gates
    # are reviewed separately and exercised by the current representative.
    used.update(t for t in function_tokens(frozen/rel/'sv_scalar_setters.cpp','set_main') if t.startswith('SV_'))
    def macros(path):return dict(re.findall(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',without_comments(path.read_text(encoding='utf-8-sig')),re.M))
    old,new=macros(frozen/rel/'sv_layout.h'),macros(ROOT/rel/'sv_layout.h')
    for name in sorted(used & old.keys()):check('unchanged used ABI '+name,old[name].split()==new.get(name,'').split())
    old_header=without_comments((frozen/'sdk/include/sv_sdk.h').read_text(encoding='utf-8-sig'))
    new_header=without_comments((ROOT/'sdk/include/sv_sdk.h').read_text(encoding='utf-8-sig'))
    for name in names:
        if not name.startswith('sv_'):continue
        declaration=lambda source:re.search(r'^[^\r\n;{}]*\b'+name+r'\s*\([^;{}]*\)',source,re.M).group().split()
        check('unchanged public declaration '+name,declaration(old_header)==declaration(new_header))
    old_layout=without_comments((frozen/rel/'sv_layout.h').read_text(encoding='utf-8-sig'))
    new_layout=without_comments((ROOT/rel/'sv_layout.h').read_text(encoding='utf-8-sig'))
    for name in ('SvHostDynamicCastFn','SvHostParentQueryFn','SvHostNotePitchFn','SvHostNoteTimeFn')+(('SvHostUtf8StringCtorFn','SvHostStringReleaseFn') if text else ()):
        declaration=lambda source:re.search(r'typedef[^;]*\(\*'+name+r'\)[^;]*;',source).group().split()
        check('unchanged host signature '+name,declaration(old_layout)==declaration(new_layout))
    tables=json.loads((ROOT/'captures/thunk-tables.json').read_text())
    arities=json.loads((ROOT/'captures/thunk-arities.json').read_text())
    for field in fields:
        name='Note.set'+field.title()
        check('fixed one-argument Note catalogue '+name,name in tables and arities[name]==1)
    current=load(representative/'report.json')
    check('current shared owner C representative',current['status']=='passed' and current['mode']=='scalar_setters' and
          current['restored'] and not current['pending_remote_completion'] and current['counts']=={'changes':2,'history':6,'refusals':1})
    helper=load(current['helper_build']['path'])
    check('current representative helper manifest',reads.sha(Path(current['helper_build']['path']))==current['helper_build']['sha256'])
    for path,digest in current['product_sources'].items():
        if reads.sha(ROOT/path)==digest:check('current representative source '+path,True)
        else:
            retained=next(row for row in helper['sources'] if row['path']==path)
            check('retained executed header '+path,reads.sha(Path(retained['snapshot']))==retained['sha256']==digest)
            tokens=lambda file:re.findall(r'"(?:\\.|[^"\\])*"|\w+|[^\w\s]',without_comments(Path(file).read_text(encoding='utf-8-sig')))
            check('only representative header comments changed '+path,tokens(ROOT/path)==tokens(retained['snapshot']))
    raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    invokers={}
    for row in current['static_evidence']:
        evidence=load(row['path']);begin,end=int(evidence['va'],16),int(evidence['end_va'],16)
        check('current original host bytes '+str(row['path']),reads.sha(Path(row['path']))==row['sha256'] and evidence['bytes_hex']==raw[begin-0x140000000:end-0x140000000].hex())
        if Path(row['path']).stem.endswith('_invoker'):invokers[Path(row['path']).stem.removesuffix('_invoker')]=begin
    generated=(ROOT/rel/'sv_thunk_tables.c').read_text()
    for field in fields:
        name='Note.set'+field.title();table=int(tables[name],16);offset=table-0x140000000
        check('catalogue to verified slot2 '+name,int.from_bytes(raw[offset+16:offset+24],'little')==invokers[field])
        check('generated fixed C catalogue '+name,re.search(r'\{ "'+name+r'", '+re.escape(tables[name])+r'ULL, 1, 1, NULL \}',generated) is not None)
    report['reuse_limits']=[
        'Old raw boundary/pending/notification/String observations retain their original build/time scope; no new hooks are executed.',
        'Shared set_main changed: added Playback/Track/Mixer/TimeAxis/Automation/collection paths are gated away for a Note with default HostSetter fields; fixed Note arity remains one.',
        'Note parent/type/pending validation and official closure dispatch reviewed; current pitch bare + Unicode lyrics in-group verify the changed common owner, sessions and history.',
        'Text invoker only replaces an unused pointer-return function type with the layout-owned typed pointer ABI; wrapper only replaces the constant __ptr__ intern call. New shared intern is exercised by current C, not claimed identical to the old helper.',
        'No current universal pending/stale/detached/atomic lifetime or audible/rendering claim.'
    ]
    report['current_representative']={'path':str(representative/'report.json'),'sha256':reads.sha(representative/'report.json')}
    report['applicability_tool']={'path':str(Path(__file__).resolve()),'sha256':reads.sha(Path(__file__))}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--live',type=Path,required=True)
    p.add_argument('--content',type=Path)
    p.add_argument('--checkpoint',type=Path)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--historical',action='store_true',help='Replay retained raw evidence without calling the old process')
    p.add_argument('--current-scalars',type=Path,help='Current attached Note C representative required for historical reuse')
    p.add_argument('--signed-product',action='store_true',help='Replay the current signed-onset product controller without any host call')
    p.add_argument('--pitch-product',action='store_true')
    p.add_argument('--product-build',type=Path)
    a=p.parse_args()
    if a.pitch_product:return numeric_product_replay(a.live,a.out,a.product_build,pitch=True)
    if a.signed_product:return numeric_product_replay(a.live,a.out,a.product_build)
    out=a.out.resolve()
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
        if not a.historical:
            check('current identity',snapshot()==live['after']);check('DLL identity',reads.sha(ROOT/'adapter/dwmapi.dll')==live['adapter_sha256']==deployment['installed_after_sha256']==reads.sha(Path(live['before']['path']).with_name('dwmapi.dll')))
        else:check('historical deployed DLL',live['adapter_sha256']==deployment['installed_after_sha256'])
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
        if not a.historical:check('layout macro values unchanged',before==after)
        report['layout_macro_count']=len(after)
        consumer=(ROOT/'sdk/backend/live/sv_scalar_setters.cpp').read_text(encoding='utf-8');access=(ROOT/'sdk/backend/live/sv_access.c').read_text(encoding='utf-8');core=(ROOT/'sdk/backend/live/sv_cores.c').read_text(encoding='utf-8')
        check('legacy raw Note writers removed',not any(t in access+core for t in ('mutate_pitch_cb','mutate_onset_cb','mutate_duration_cb','host_note_mutate_in_group','host_note_mutate_bare')))
        check('parent signature owner','reinterpret_cast<SvHostParentQueryFn>' in consumer and 'typedef void* (*SvHostParentQueryFn)' in (ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8'))
        normalize=lambda path:without_comments(path.read_text(encoding='utf-8')).split()
        if not a.historical:check('public signatures unchanged',normalize(ROOT/'sdk/include/sv_sdk.h')==normalize(BATCH/'before-v1/sdk/include/sv_sdk.h'))
        built_sources=load(BATCH/'verification-live-v1/report.json')['sources']
        for item in built_sources:
            rel=item['path'];saved=BATCH/'verification-live-v1/sources'/rel
            check('live snapshot '+rel,reads.sha(saved)==item['sha256'])
            if not a.historical and rel.startswith(('sdk/','adapter/')) and saved.suffix in {'.h','.c','.cpp','.def'}:check('built semantics '+rel,normalize(ROOT/rel)==normalize(saved))
        if a.historical:
            if not a.current_scalars:raise ValueError('--historical requires --current-scalars')
            current_note_applicability(BATCH/'verification-live-v1/sources',check,load,report,a.current_scalars)
        olddef=(BATCH/'adapter-exports-before-v1.def').read_text(encoding='utf-8');newdef=(ROOT/'adapter/dwmapi.def').read_text(encoding='utf-8')
        def exports(text):return set(re.findall(r'^\s+(sv_\w+)\s*$',text,re.M))
        added={f'sv_note_set_{k}_in_group' for k in ('pitch','onset','duration')}
        check('repaired export additions',added<=exports(newdef) and exports(olddef)<=exports(newdef) if a.historical else exports(newdef)-exports(olddef)==added and exports(olddef)<=exports(newdef))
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
        for rel in ([] if a.historical else sources):
            dest=snapshots/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/rel,dest);report['sources'].append({'path':rel,'sha256':reads.sha(dest)})
        report['status']='passed' if all(c['passed'] for c in report['checks']) else 'failed'
    except Exception as exc:report.update(status='failed',failure=repr(exc));raise
    finally:save()
    print(json.dumps({'status':report['status'],'checks':len(report['checks']),'counts':report['counts'],'failed':[c for c in report['checks'] if not c['passed']]}))
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
