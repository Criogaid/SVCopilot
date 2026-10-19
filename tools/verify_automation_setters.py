"""Offline independent replay of public C Automation mutations and history.

Rebuilds point state from the SVP, raw C requests/results and an independent
undo stack. It does not import the live controller or accept its green flags
as proof of point values. Existing FX values are preservation-only here.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
import struct
from audit_c_abi_ida import without_comments
ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/automation-setters-v1'
def load(path):return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def f32(value):return struct.unpack('<f',struct.pack('<f',value))[0]


def current_add_consumer(check, same, report):
    """Specialize the shared owner only for the fixed public Automation.add."""
    from verify_track_removal_native import function_tokens
    from verify_model_scalars import compare_scalar_consumers, compare_scalar_abi, model_setter_owner_tokens, drop_guard_tokens
    frozen=BATCH/'build-inputs-v1';relative='sdk/backend/live/sv_scalar_setters.cpp'
    for row in load(frozen/'manifest.json'):same('frozen add build source '+row['path'],sha(frozen/row['path']),row['sha256'])
    compare_scalar_consumers(frozen,{'sdk/backend/live/sv_live.c':['sv_automation_add_point'],
        relative:['set_values','host_set_values'],
        'sdk/core/sv_automation_contract.h':['sv_automation_value_validate'],
        'sdk/backend/live/sv_thunk.c':['sv_thunk_var_double']},same)
    def erase(items,code,replacement=''):
        needle=re.findall(r'"(?:\\.|[^"\\])*"|\w+|[^\w\s]',code)
        positions=[i for i in range(len(items)) if items[i:i+len(needle)]==needle]
        check('one reviewed specialization '+code,len(positions)==1)
        i=positions[0];return items[:i]+re.findall(r'"(?:\\.|[^"\\])*"|\w+|[^\w\s]',replacement)+items[i+len(needle):]
    validator='sdk/backend/live/sv_automation.c'
    current=function_tokens(ROOT/validator,'host_automation_validate_value')
    current=erase(current,'!sv_thunk_arity_is_exact(entry,0)','!entry||entry->arity')
    current=erase(current,'sv_thunk_array_view(&range,&bounds,&count)','automation_array(&range,&bounds,&count)')
    same('same definition validation',current,function_tokens(frozen/validator,'host_automation_validate_value'))
    current=function_tokens(ROOT/'sdk/backend/live/sv_internal.h','sv_thunk_array_view')
    current[0]='automation_array'
    same('same extracted borrowed array decoder',current,function_tokens(frozen/validator,'automation_array'))
    used=set(current)|set(function_tokens(frozen/validator,'host_automation_validate_value'))|set(function_tokens(frozen/relative,'set_main'))
    compare_scalar_abi(frozen,used,same)
    current=model_setter_owner_tokens(ROOT/relative).split();old=model_setter_owner_tokens(frozen/relative).split()
    for label in ('if (type == SV_TD_TRACK && !sv_memory_readable(object, SV_TRACK_ACCESS_BYTES))',
                  'if (type == SV_TD_NOTE_GROUP && !sv_memory_readable(object, SV_GROUP_ACCESS_BYTES))',
                  'if (call.track_mixer)','if(type==SV_TD_MIXER)','if (note_collection)','if (call.note_index >= 0)',
                  'if (call.status == SV_OK && note_argument)'):
        drop_guard_tokens(current,label)
    for body in (old,current):drop_guard_tokens(body,'if((call.voice || call.database) && type==SV_TD_TRACK)')
    current=erase(current,'const bool note_collection=call.note_argument||call.note_index>=0; void* note_argument=nullptr; int32_t note_count=0;')
    # note_argument remains NULL after removing the unreachable Note branch.
    # Keep every token in its else branch (the ordinary scalar invocation).
    start=current.index('if',current.index('result'))
    prefix=['if','(','note_argument',')','{'];check('only optional Note invoke branch',current[start:start+5]==prefix)
    branch=current[start:];drop_guard_tokens(branch,'if(note_argument)')
    check('ordinary scalar else',branch[:2]==['else','{'])
    depth=1;end=2
    while depth:
        depth+=(branch[end]=='{')-(branch[end]=='}');end+=1
    current=current[:start]+branch[2:end-1]+branch[end:]
    current=erase(current,'note_argument ? SV_THUNK_TAG_NUMBER :')
    current=erase(current,'const bool bounced=type==SV_TD_TRACK&&call.method&&!std::strcmp(call.method,"Track.setBounced");')
    current=erase(current,'bounced ? nullptr :')
    same('entire reachable Automation.add callback',current,old)
    def aggregate(root,kind,name):
        return re.findall(r'\w+|[^\w\s]',re.search(kind+r' '+name+r'\s*\{.*?\n\};',without_comments((root/relative).read_text(encoding='utf-8')),re.S)[0])
    current=aggregate(ROOT,'struct','HostSetter')
    current=erase(current,'void* note_argument=nullptr; int note_index=-1; bool track_mixer=false;')
    same('fixed unused owner defaults',current,aggregate(frozen,'struct','HostSetter'))
    same('implicit finish and first error owner',aggregate(ROOT,'class','SessionFinish'),aggregate(frozen,'class','SessionFinish'))
    # The shared thunk itself was signed after its refactor. Reuse that exact
    # current source, including the fixed __ptr__ interner and result cleanup.
    shared=load(ROOT/'captures/revalidation-20261019/editor-current/reuse-final.json')
    check('signed current thunk owner',shared['status']=='passed')
    row=next(r for r in shared['current_sources'] if r['path']=='sdk/backend/live/sv_thunk.c')
    same('same signed thunk source',sha(ROOT/row['path']),row['sha256'])
    guard='sdk/backend/live/sv_thunk_tables.h'
    for name,body in (
        ('sv_thunk_arity_is_exact','return e&&count>=0&&e->arity_min==count&&e->arity_max==count;'),
        ('sv_thunk_arity_known_accepts','return e&&count>=0&&e->arity_min>=0&&count>=e->arity_min&&count<=e->arity_max;')):
        expected=name+'(const SvThunkTableEntry* e,int count){'+body+'}'
        same('known arity guard '+name,function_tokens(ROOT/guard,name),re.findall(r'\w+|[^\w\s]',expected))
    tables=load(ROOT/'captures/thunk-tables.json')
    old=(frozen/'sdk/backend/live/sv_thunk_tables.c').read_text();new=(ROOT/'sdk/backend/live/sv_thunk_tables.c').read_text()
    for name,count in (('Automation.add',2),('Automation.getDefinition',0)):
        prefix=r'\{ "'+name+'", '+tables[name]+'ULL, '+str(count)
        check('unchanged fixed catalogue '+name,re.search(prefix+r', NULL \}',old) is not None and
              re.search(prefix+', '+str(count)+r', NULL \}',new) is not None)
    for name in ('SvThunkRawWrapper','SvThunkVar','SvThunkEntry'):
        def declaration(root):
            return re.search(r'typedef\s+struct\s*\{[^{}]*\}\s*'+name+r'\s*;',without_comments((root/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')))[0].split()
        same('definition owner aggregate '+name,declaration(ROOT),declaration(frozen))
    report['current_add_sources']=[dict(path=p,sha256=sha(ROOT/p)) for p in
        (relative,'sdk/backend/live/sv_automation.c','sdk/backend/live/sv_live.c','sdk/backend/live/sv_thunk.c')]


def verify_clear_product(live, out):
    """Recompute attached clear/empty/history from raw deployed RPC and C reads."""
    from probe_factory_arities import file_projection
    report={'status':'incomplete','inputs':[],'checks':[],
            'limits':['Ordinary attached BASE curve via deployed bridge; actual C reads and history. No overlay or arbitrary lifetime proof.']}
    def check(label,value):
        report['checks'].append(dict(label=label,passed=bool(value)))
        if not value:raise AssertionError(label)
    def retained(path):
        path=Path(path);report['inputs'].append(dict(path=str(path.resolve()),sha256=sha(path)))
        return load(path)
    try:
        runner=retained(live/'report.json')
        check('restored terminal live',runner['status']=='passed_deployed_automation_clear_history' and
              runner['restored'] and not runner['pending_remote_completion'])
        for row in runner['inputs']:check('retained controller input',sha(row['path'])==row['sha256'])
        build=next(retained(row['path']) for row in runner['inputs'] if Path(row['path']).parent.name=='helpers')
        check('strict diagnostic build',build['status']=='passed' and all(c['exit']==0 and '-Werror' in c['argv'] for c in build['commands']))
        for row in build['sources']+build['outputs']:
            check('frozen diagnostic identity',sha(row.get('snapshot',row['path']))==row['sha256'])
        frozen={row['path']:Path(row['snapshot']) for row in build['sources']}
        for path,digest in runner['sources'].items():
            if path=='sdk/backend/live/sv_layout.h':
                check('same layout code after evidence comments',sha(frozen[path])==digest and
                      without_comments(frozen[path].read_text(encoding='utf-8')).split()==without_comments((ROOT/path).read_text(encoding='utf-8')).split())
            else:check('current source '+path,sha(ROOT/path)==digest)
        check('frozen controller',sha(live/'tool.py')==runner['sources']['tools/probe_sdk_product.py'])
        owner=next(retained(row['path']) for row in runner['inputs'] if row['path'].endswith('deployment\\report.json') or row['path'].endswith('deployment/report.json'))
        check('exact owned process',owner['after']==runner['identity'] and owner['new_pid']==runner['pid'] and
              owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        fixture=retained(owner['fixture']['copy'])
        for path in (owner['fixture']['copy'],owner['fixture']['source']):check('unchanged fixture',sha(path)==owner['fixture']['sha256'])
        for path in (ROOT/'adapter/dwmapi.dll',Path(owner['after']['path']).with_name('dwmapi.dll')):
            check('unchanged deployment',sha(path)==owner['installed_after_sha256'])
        flat=fixture['library'][next(i for i,g in enumerate(fixture['library']) if g['uuid']==fixture['tracks'][6]['groups'][0]['groupID'])]['parameters']['mouthOpening']['points']
        original=[[flat[i],f32(flat[i+1])] for i in range(0,len(flat),2)]
        check('nonempty independent file curve',len(original)>=3)
        gate=retained(ROOT/'captures/revalidation-20261018/automation-clone-crud-v1/static-replay-v3/report.json')
        image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        for row in gate['ranges']:
            start=row['address']-0x140000000
            check('complete original gate '+row['label'],image[start:start+len(row['hex'])//2].hex()==row['hex'])
        for va in (0x140BB7240,0x140B8B990,0x140BE3B60):
            check('clear BODY/closure/core loaded coverage',any(r['address']<=va<r['address']+len(r['hex'])//2 for r in gate['ranges']))
        expected=[('baseline',original,0,0,False),('clear',[],1,1,True),('clear-empty',[],1,1,True),
                  ('clear-history-0',original,1,0,False),('clear-history-1',[],1,1,True),
                  ('clear-history-2',original,1,0,False),('clear-final',original,0,0,False)]
        check('only required native phases',[s['label'] for s in runner['steps']]==[e[0] for e in expected])
        baseline=None;states={}
        for step,(label,points,count,cursor,dirty) in zip(runner['steps'],expected):
            check(label+' transport terminal',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check(label+' request identity',sha(step['request'])==step['request_sha256'])
            request=retained(step['request']);value=retained(step['output'])
            check(label+' output identity',sha(step['output'])==step['output_sha256'])
            check(label+' raw statuses',[value[k] for k in ('setupStatus','status','cleanupStatus')]==[0,0,0])
            check(label+' GUI and process',value['snapshotValid'] and value['pid']==runner['pid'] and value['guiBefore']==value['guiAfter']!=value['worker'])
            check(label+' requested complete gates',request['ranges']==gate['ranges'])
            check(label+' actual loaded gates',[v['actualHex'] for v in value['loadedByteChecks']]==[r['hex'] for r in gate['ranges']] and all(v['match'] for v in value['loadedByteChecks']))
            check(label+' requested history operation',request['action']==({'clear-history-0':'undo','clear-history-1':'redo','clear-history-2':'undo'}.get(label,'read')))
            state=value['after'];states[label]=state
            if baseline is None:
                baseline=state;file_projection(baseline,fixture,check)
            check(label+' captured model preserved',state['tracks']==baseline['tracks'])
            check(label+' actual C point state',state['automation']['type']=='mouthOpening' and state['automation']['points']==points)
            check(label+' history/dirty',[state['history'][k] for k in ('count','cursor','stampMismatch')]==[count,cursor,dirty])
        check('empty clear full history unchanged',states['clear-empty']['history']==states['clear']['history'])
        check('final full history restored',states['clear-final']['history']==baseline['history'])
        frames=[]
        for row in runner['calls']:
            q=row['request'];frame=json.loads(row['response']);frames.append((q,frame['result']))
            check('raw RPC envelope',row['http_status']==200 and frame['id']==q['id'] and 'error' not in frame)
        bridge=[(q['params'],v) for q,v in frames if q['method']=='bridge.call']
        chain=[(q['method'],q.get('args',[])) for q,v in bridge if q['method'] in ('getProject','getTrack','getGroupReference','getTarget','getParameter')]
        check('official sample receiver chain',chain==[('getProject',[]),('getTrack',[7]),('getGroupReference',[2]),('getTarget',[]),('getParameter',['mouthOpening'])])
        clear=[(q,v) for q,v in bridge if q['method']=='removeAll']
        check('two official zero-arg VOID clears',len(clear)==2 and all(q['args']==[] and v is None for q,v in clear) and clear[0][0]['handle']==clear[1][0]['handle'])
        check('official empty readback',[v for q,v in bridge if q['method']=='getAllPoints']==[[]])
        created=[v['__handle__'] for q,v in bridge if isinstance(v,dict) and '__handle__' in v]
        freed=[q['params']['handle'] for q,v in frames if q['method']=='bridge.free' and v['freed']]
        check('all observation handles released',freed==list(reversed(created)))
        check('only native sample reload',[q['params']['path'] for q,v in frames if q['method']=='ui.open_project']==[owner['fixture']['copy']])
        check('last session inactive',[v for q,v in frames if q['method']=='session.status'][-1]['active'] is False)
        report['status']='passed_attached_automation_clear_history'
    except Exception as exc:
        report.update(status='failed',failure=repr(exc));raise
    finally:(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status']}))


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--checkpoint',type=Path);p.add_argument('--sources',type=Path)
    p.add_argument('--restoration',type=Path)
    p.add_argument('--clear-product',action='store_true')
    p.add_argument('--historical-add',action='store_true',help='Scoped current add admission; no host calls')
    p.add_argument('--artifact',type=Path,help='Retained DLL matching the old add deployment')
    a=p.parse_args()
    if a.historical_add and (not a.artifact or not a.restoration or a.clear_product or a.checkpoint or a.sources or a.live.resolve()!=BATCH/'live-v1'):
        p.error('Historical add needs original live-v1, --artifact and --restoration, no checkpoint/sources/clear-product')
    out=a.out.resolve();assert out.is_relative_to(ROOT/'captures' if a.clear_product or a.historical_add else BATCH) and not out.exists();out.mkdir(parents=True)
    (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    if a.clear_product:return verify_clear_product(a.live.resolve(),out)
    report={'status':'incomplete','checks':[],'counts':{'changed':0,'noops':0,'history':0,'rejected':0},
            'limits':['Live cases are attached sample curves; no arbitrary lifetime/overlay/detached or audible proof.',
                      'Captured FX preservation, not a new full FX file oracle. No live atomic-refcount tracing.']}
    def check(label,value):
        report['checks'].append({'label':label,'passed':bool(value)})
        if not value:raise AssertionError(label)
    def same(label,x,y):
        def display(value):
            try:json.dumps(value);return value
            except (TypeError,ValueError):return repr(value)
        if x!=y:report['difference']={'label':label,'actual':display(x),'expected':display(y)}
        check(label,x==y)
    def tokens(path):return re.findall(r'\w+|[^\w\s]',without_comments(Path(path).read_text(encoding='utf-8-sig')))
    try:
        live=a.live.resolve();runner=load(live/'report.json');owner=load(runner['ownership']['path']);fixture=load(runner['fixture']['path'])
        check('terminal live report',runner['status']=='passed' and not runner['pending_remote_completion'])
        check('controller source identity',sha(live/'tool.py')==sha(ROOT/'tools/probe_automation_setters.py'))
        check('detached owned identity',owner['status']=='deployed_and_open_readback_passed' and owner['after']==runner['identity'] and owner['new_pid']==runner['pid'] and owner['creation_flags']=='DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        same('retained source/copy',sha(owner['fixture']['source']),sha(runner['fixture']['path']))
        same('fixture frozen hash',sha(runner['fixture']['path']),owner['fixture']['sha256'])
        same('ownership frozen hash',sha(runner['ownership']['path']),runner['ownership']['sha256'])
        if a.historical_add:
            check('retained historical artifact',a.artifact.resolve().is_relative_to(ROOT/'captures'))
            same('historical deployed add DLL',sha(a.artifact),owner['installed_after_sha256'])
            current_add_consumer(check,same,report)
            report['limits'].append('Current applicability is scoped to the public Automation.add path; other raw operations retain their capture-time scope and separate acceptance.')
        else:
            for path in (ROOT/'adapter/dwmapi.dll',Path(runner['identity']['path']).with_name('dwmapi.dll')):same('deployment DLL '+str(path),sha(path),owner['installed_after_sha256'])
        library={g['uuid']:g for g in fixture['library']}
        baseline=runner['baseline'];same('baseline Track count',len(baseline),len(fixture['tracks']))
        for t,(actual,saved) in enumerate(zip(baseline,fixture['tracks'])):
            same(f't{t} name/index',[actual['name'],actual['index']],[saved['name'],t])
            refs=[saved['mainRef']]+saved['groups'];same(f't{t} Ref count',len(actual['refs']),len(refs))
            for r,(ref,source) in enumerate(zip(actual['refs'],refs)):
                same(f't{t}/r{r} local descriptor',ref['localDatabase'],source['database'])
                group=saved['mainGroup'] if r==0 else library[source['groupID']]
                same(f't{t}/r{r} offsets/name',[ref['offset'],ref['pitchOffset'],ref['name']],
                     [source.get('blickOffset',0),source.get('pitchOffset',0),group['name']])
                same(f't{t}/r{r} Note count',len(ref['notes']),len(group['notes']))
                for n,(note,file_note) in enumerate(zip(ref['notes'],group['notes'])):
                    expected={key:file_note.get(key,default) for key,default in [('pitch',None),('onset',None),('duration',None),('lyrics',''),('phonemes',''),('detune',0)]}
                    expected['language']=file_note.get('attributes',{}).get('languageOverride','')
                    same(f't{t}/r{r}/n{n} seven file fields',note,expected)
        all_groups={**library,**{('main',i):t['mainGroup'] for i,t in enumerate(fixture['tracks'])}}
        initial_points={(key,kind):[[curve['points'][i],f32(curve['points'][i+1])] for i in range(0,len(curve['points']),2)]
                        for key,group in all_groups.items() for kind,curve in group['parameters'].items()}
        def key_for(query):
            t,r=query['track'],query['ref']
            return ((('main',t) if r==0 else fixture['tracks'][t]['groups'][r-1]['groupID']),query['type'])
        current=copy.deepcopy(initial_points);undo=[];redo=[];points_at_cursor={0:copy.deepcopy(current)};gui=set()
        raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes();contracts={}
        for row in runner['static_evidence']:
            e=load(row['path']);start,end=int(e['va'],16),int(e['end_va'],16)
            check('static input '+e['label'],sha(row['path'])==row['sha256'] and e['bytes_hex']==raw[start-0x140000000:end-0x140000000].hex())
            contracts[start]=e
        same('twenty-nine unique whole native contracts',len(contracts),29)
        for index,row in enumerate(runner['steps']):
            q,value=load(row['request']),load(row['output']);query=q['automationWrite'];label=f'{index}/{row["label"]}'
            action=q['action'];key=key_for(query)
            check(label+' raw hashes',sha(row['request'])==row['request_sha256'] and sha(row['output'])==row['output_sha256'])
            check(label+' terminal/unload/GUI',row['driver_exit']==0 and 'run terminal 0\n' in row['driver_stdout'] and row['driver_stdout'].endswith('unload terminal 1\n') and
                  value['pid']==runner['pid'] and value['guiBefore']==value['guiAfter']!=value['worker'] and value['snapshotValid'] and value['setupStatus']==value['cleanupStatus']==0)
            gui.add(value['guiBefore'])
            for side in ('before','after'):
                same(label+' '+side+' other captured content',value[side]['tracks'],baseline)
                same(label+' '+side+' fixture',str(Path(value[side]['path']).resolve()),str(Path(runner['fixture']['path']).resolve()))
            same(label+' C before target',value['before']['automation']['points'],current[key])
            for code,wanted in zip(value['loadedByteChecks'],q['ranges']):
                check(label+' loaded '+wanted['label'],code['match'] and code['actualHex']==wanted['hex']==contracts[wanted['address']]['bytes_hex'])
            same(label+' range count',len(value['loadedByteChecks']),len(contracts))
            expected_status=0
            if action=='automation':
                expected=copy.deepcopy(current)
                if query.get('target')=='null':expected_status=-2
                elif query.get('target')=='wrong':expected_status=-3
                elif query['operation']=='add':
                    domains={'mouthOpening':(-1,1),'pitchDelta':(-1200,1200),'loudness':(-48,24)}
                    lo,hi=domains[query['type']]
                    if query.get('special') or not lo<=query['value']<=hi:expected_status=-3
                    else:
                        pairs=dict(expected[key]);pairs[query['blick']]=f32(query['value']);expected[key]=[[t,v] for t,v in sorted(pairs.items())]
                    bits='000000000000f87f' if query.get('special')=='nan' else '000000000000f07f' if query.get('special') else struct.pack('<d',query['value']).hex()
                    # NULL/wrong receivers are checked before this branch above;
                    # their diagnostic caller bytes remain checked below too.
                    same(label+' exact double caller',value['automationWrite']['callerValueHex'],bits)
                elif query['operation']=='remove':
                    position=query['index']
                    if position<0:expected_status=-3
                    elif position>=len(expected[key]):expected_status=-7
                    else:expected[key].pop(position)
                else:raise AssertionError('Unknown operation')
                if query['operation']=='add' and query.get('target') in ('null','wrong'):
                    same(label+' invalid receiver double caller',value['automationWrite']['callerValueHex'],struct.pack('<d',query['value']).hex())
                if expected_status:
                    same(label+' refusal target unchanged',value['after']['automation'],value['before']['automation'])
                    same(label+' refusal history unchanged',value['after']['history'],value['before']['history']);report['counts']['rejected']+=1
                else:
                    same(label+' caller session retained',value['automationWrite']['activeAfterCall'],q['explicit'])
                    same(label+' after session snapshot',value['after']['sessionActive'],q['explicit'])
                    if expected!=current:
                        undo.append(copy.deepcopy(current));redo=[];report['counts']['changed']+=1
                        same(label+' action cursor increment',value['after']['history']['cursor'],value['before']['history']['cursor']+1)
                    else:
                        for field in ('count','cursor','currentStamp','savedStamp','stampMismatch'):
                            same(label+' no-op history '+field,value['after']['history'][field],value['before']['history'][field])
                        report['counts']['noops']+=1
                current=expected
            elif action in ('undo','redo'):
                source,destination=(undo,redo) if action=='undo' else (redo,undo)
                check(label+' independent action stack',bool(source));destination.append(copy.deepcopy(current));current=source.pop()
                same(label+' history cursor',value['after']['history']['cursor'],value['before']['history']['cursor']+(-1 if action=='undo' else 1))
                report['counts']['history']+=1
            else:check(label+' only read/finish',action in ('read','finish'))
            same(label+' native status',value['status'],expected_status)
            same(label+' independent C after target',value['after']['automation']['points'],current[key])
            same(label+' real saved stamp dirty',value['after']['history']['stampMismatch'],current!=initial_points)
            points_at_cursor[row['rpc_cursor']]=copy.deepcopy(current)
        same('all independent points restored',current,initial_points)
        same('matrix counts',report['counts'],{'changed':10,'noops':14,'history':30,'rejected':9})
        same('controller count evidence',runner['counts'],report['counts']);same('one GUI',len(gui),1)
        handles={};official_reads=0
        for index,row in enumerate(runner['calls']):
            frame=json.loads(row['response']);request=row['request'];params=request['params'];value=frame['result']
            check('raw RPC '+str(index),row['http_status']==200 and frame['id']==request['id'] and 'error' not in frame)
            if request['method']=='bridge.free':
                check('known handle free',params['handle'] in handles);del handles[params['handle']]
            elif request['method']=='bridge.call':
                method=params['method'];args_=params['args'];receiver=handles.get(params.get('handle'));binding=None
                if method=='getProject':binding=('Project',)
                elif method=='getTrack':binding=('Track',args_[0]-1)
                elif method=='getGroupReference':binding=('Ref',receiver[1],args_[0]-1)
                elif method=='getTarget':
                    t,r=receiver[1:];binding=('Group',('main',t) if r==0 else fixture['tracks'][t]['groups'][r-1]['groupID'])
                elif method=='getParameter':binding=('Curve',receiver[1],args_[0])
                elif method=='getAllPoints':
                    cursor=max(c for c in points_at_cursor if c<=index)
                    same('independent official points at RPC '+str(index),value,points_at_cursor[cursor][receiver[1:]])
                    official_reads+=1
                else:raise AssertionError('Unexpected bridge method '+method)
                if binding:
                    handle=value['__handle__'];check('unique live handle',handle not in handles);handles[handle]=binding
            else:check('read-only outer RPC',request['method'] in ('sv_get_project_info','session.status'))
        check('all bridge handles freed',not handles);same('forty official forward/history reads',official_reads,40)
        same('10s exact survival',runner['host_after_cleanup'],{'alive':True,'exit_code':None})
        build=load(runner['helper_build']['path']);same('helper report hash',sha(runner['helper_build']['path']),runner['helper_build']['sha256'])
        check('helper build passed',build['status']=='passed' and build['features']==['automation'])
        for row in build['sources']+build['outputs']:same('helper frozen '+row['path'],sha(row.get('snapshot',row['path'])),row['sha256'])
        for kind in ('regressions-v2','sdk-build-v1','adapter-build-v1'):
            result=load(BATCH/kind/'report.json');check('terminal '+kind,result['status']=='passed' and result['exit_code']==0)
        built=load(BATCH/'build-equivalence-v1/report.json');check('six archive members',built['status']=='passed' and len(built['objects'])==6)
        for row in built['objects']:
            check('actual archive equivalence '+row['source'],sha(row['built'])==sha(row['member'])==row['built_sha256']==row['archive_member_sha256'])
            same('actual compiled source '+row['source'],sha(BATCH/'build-inputs-v1/sdk'/row['source']),row['source_sha256'])
        for row in built['objects']:
            relative='sdk/'+row['source']
            if not a.historical_add:same('current implementation matches compiled tokens '+relative,tokens(ROOT/relative),tokens(BATCH/'build-inputs-v1'/relative))
        for relative in ('sdk/backend/live/sv_layout.h','sdk/backend/live/sv_internal.h','sdk/core/sv_automation_contract.h'):
            if not a.historical_add:same('current header matches compiled tokens '+relative,tokens(ROOT/relative),tokens(BATCH/'build-inputs-v1'/relative))
        if not a.historical_add:same('public C tokens retained',tokens(ROOT/'sdk/include/sv_sdk.h'),tokens(BATCH/'implementation-before-v1/sdk/include/sv_sdk.h'))
        def macros(path):return {k:v.strip() for k,v in re.findall(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',without_comments(Path(path).read_text(encoding='utf-8-sig')),re.M)}
        old,new=macros(BATCH/'implementation-before-v1/sdk/backend/live/sv_layout.h'),macros(ROOT/'sdk/backend/live/sv_layout.h')
        check('374 original macro values retained',len(old)==374 and all(new.get(k)==v for k,v in old.items()))
        if not a.historical_add:same('one new span macro',set(new)-set(old),{'SV_AUTO_ACCESS_BYTES'})
        import pefile
        def pe_identity(path):
            with pefile.PE(str(path)) as pe:
                return sorted((s.name or b'',s.ordinal,s.forwarder or b'') for s in pe.DIRECTORY_ENTRY_EXPORT.symbols),sorted(entry.dll for entry in pe.DIRECTORY_ENTRY_IMPORT)
        for relative in ('adapter/dwmapi.dll','sdk/lib/sv_mock.dll'):
            if not a.historical_add:same('actual PE exports/import sets retained '+relative,pe_identity(BATCH/'implementation-before-v1'/relative),pe_identity(ROOT/relative))
        if a.restoration:
            restored=load(a.restoration)
            check('independent full restoration replay',restored['status']=='passed_sample_automation_restoration' and
                  restored['counts']=={'definitions':351,'point_lists':351,'points':84,'voices':42})
            for entry in restored['inputs']:same('restoration retained '+entry['path'],sha(entry['path']),entry['sha256'])
            report['restoration']={'path':str(a.restoration.resolve()),'sha256':sha(a.restoration),'counts':restored['counts']}
        if a.checkpoint:
            checkpoint=load(a.checkpoint);notes=load(checkpoint['notes_path'])
            check('saved/readback checkpoint',checkpoint['status']=='saved_and_readback_passed' and checkpoint['readback_count']==len(notes['rows']) and sha(checkpoint['notes_path'])==checkpoint['notes_sha256'])
        if a.sources:
            for row in load(a.sources/'manifest.json'):same('final source '+row['path'],sha(a.sources/row['path']),sha(ROOT/row['path']))
        report['official_reads']=official_reads;report['status']='passed_sample_automation_setters'
    except Exception as error:report.update(status='failed',failure=repr(error));raise
    finally:(out/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':report['status'],'checks':len(report['checks']),'counts':report['counts']}))


if __name__=='__main__':main()
