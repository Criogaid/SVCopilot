"""Independently replay raw pitch-control native and RPC evidence, offline."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import re
from audit_c_abi_ida import without_comments
from verify_track_removal_native import function_tokens

ROOT=Path(__file__).resolve().parents[1]
BATCH=ROOT/'captures/revalidation-20261018/pitch-controls-v1'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_bytes().rstrip(b'\0'))


def verify_current_consumers(check, retained, live):
    """Retain the actual compiled producer and compare its current read path."""
    frozen=BATCH/'build-v1/sources'
    built=retained(BATCH/'build-v1/report.json')
    owner=retained(BATCH/'deployment-v1/report.json')
    check('matching built/deployed/live producer',built['status']=='passed_sdk_and_adapter_builds_sources_frozen' and
          next(x['sha256'] for x in built['outputs'] if x['path']=='adapter/dwmapi.dll')==owner['installed_after_sha256']==owner['built_sha256'] and owner['new_pid']==live['pid'])
    def text(path):
        path=Path(path);retained_source=path.read_text(encoding='utf-8-sig')
        if path.is_relative_to(frozen):
            relative=path.relative_to(frozen).as_posix()
            expected=next(x['sha256'] for x in built['sources'] if x['path']==relative)
            check('frozen compiled source '+relative,sha(path)==expected)
        return without_comments(retained_source)
    def tokens(value):return re.findall(r'"(?:\\.|[^"\\])*"|\w+|[^\w\s]',value)
    def substitute_once(value,old,new):
        old,new=tokens(old),tokens(new)
        positions=[i for i in range(len(value)) if value[i:i+len(old)]==old]
        check('unique reviewed source substitution '+str(old[:5]),len(positions)==1)
        i=positions[0];return value[:i]+new+value[i+len(old):]
    used=set()
    for name in ('bridge_result_value','bridge_encode_result','bridge_handle_lookup','bridge_handle_new',
                 'bridge_handle_free_slot','bridge_handle_free','bridge_parse_args','bridge_ensure_session_ready',
                 'bridge_dispatch_main','bridge_dispatch_main_cb','bridge_dispatch_parsed'):
        old=function_tokens(frozen/'sdk/backend/live/bridge.c',name)
        new=function_tokens(ROOT/'sdk/backend/live/bridge.c',name)
        check('unchanged complete bridge consumer '+name,old==new);used.update(old)
    old=function_tokens(frozen/'sdk/backend/live/bridge.c','bridge_call_main_cb')
    expected=substitute_once(old,'if (!entry)','if (!entry || !sv_thunk_flat_args_allowed(entry->name))')
    expected=substitute_once(expected,'if (entry->arity >= 0 && bc->argc != entry->arity)',
                             'if (!sv_thunk_arity_accepts(entry, bc->argc))')
    expected=substitute_once(expected,
        'snprintf(bc->rc_msg, sizeof(bc->rc_msg), "%s wants %d args, got %d", bc->method, entry->arity, bc->argc);',
        '''if (entry->arity_min == entry->arity_max)
            snprintf(bc->rc_msg, sizeof(bc->rc_msg), "%s wants %d args, got %d", bc->method, entry->arity_min, bc->argc);
           else snprintf(bc->rc_msg, sizeof(bc->rc_msg), "%s wants %d..%d args, got %d", bc->method, entry->arity_min, entry->arity_max, bc->argc);''')
    check('complete callback with only reviewed admission changes',expected==function_tokens(ROOT/'sdk/backend/live/bridge.c','bridge_call_main_cb'));used.update(old)
    before=text(frozen/'sdk/backend/live/sv_thunk.c');now=text(ROOT/'sdk/backend/live/sv_thunk.c')
    expected=substitute_once(tokens(before),'static uintptr_t sv_thunk_intern_id(', 'uintptr_t sv_thunk_intern_id(')
    check('complete thunk only intern helper linkage changed',expected==tokens(now));used.update(tokens(before))
    native=retained(BATCH/'native-build-v3/report.json')
    diagnostic=next(x for x in native['sources'] if x['path']=='adapter/tests/probe_pitch_control_reads.h')
    check('compiled diagnostic snapshot',sha(diagnostic['snapshot'])==diagnostic['sha256'])
    old=tokens(without_comments(Path(diagnostic['snapshot']).read_text(encoding='utf8')))
    expected=substitute_once(old,'sv_memory_readable((void*)outer->elements,(size_t)outer->count*sizeof(SvThunkVar))',
                             '(!outer->count || sv_memory_readable((void*)outer->elements,(size_t)outer->count*sizeof(SvThunkVar)))')
    check('normal diagnostic only adds empty-array admission',expected==tokens(without_comments((ROOT/'adapter/tests/probe_pitch_control_reads.h').read_text(encoding='utf8'))));used.update(old)
    fixture=retained(Path(owner['fixture']['source']))
    curves=[c for g in fixture['library']+[t['mainGroup'] for t in fixture['tracks']] for c in g['pitchControls'] if c['type']=='curve']
    check('reused curve arrays are nonempty',bool(curves) and all(c['points'] for c in curves))
    for name in ('bridge_handle_slot','bridge_handle_next_token'):
        old=function_tokens(frozen/'sdk/core/sv_bridge_json.c',name)
        check('unchanged shared registry '+name,old==function_tokens(ROOT/'sdk/core/sv_bridge_json.c',name));used.update(old)
    index=retained(BATCH/'static-v2/index.json')
    table=text(ROOT/'sdk/backend/live/sv_thunk_tables.c')
    for name,row in index['methods'].items():
        arity=1 if name.endswith('.getPitchControl') else 0
        ret='"PitchControl"' if arity else 'NULL'
        pattern=r'\{\s*"'+re.escape(name)+r'"\s*,\s*'+row['table']+r'ULL\s*,\s*'+str(arity)+r'\s*,\s*'+str(arity)+r'\s*,\s*'+ret+r'\s*\}'
        check('current table/arity/result '+name,len(re.findall(pattern,table,re.I))==1)
    check('flat predicate excludes only unrelated FX input',function_tokens(ROOT/'sdk/backend/live/sv_internal.h','sv_thunk_flat_args_allowed')==tokens('sv_thunk_flat_args_allowed(const char* method) { return strcmp(method, "TrackMixer.setFxParams") != 0; }'))
    for name,body in {
        'sv_thunk_arity_known_accepts':'''sv_thunk_arity_known_accepts(const SvThunkTableEntry* e, int count) {
            return e && count >= 0 && e->arity_min >= 0 && count >= e->arity_min && count <= e->arity_max; }''',
        'sv_thunk_arity_accepts':'''sv_thunk_arity_accepts(const SvThunkTableEntry* e, int count) {
            return e && count >= 0 && ((e->arity_min == -1 && e->arity_max == -1) || sv_thunk_arity_known_accepts(e, count)); }''',
    }.items():
        check('exact current admission helper '+name,function_tokens(ROOT/'sdk/backend/live/sv_thunk_tables.h',name)==tokens(body))
    for relative in ('sdk/backend/live/bridge.c','sdk/backend/live/sv_layout.h','sdk/backend/live/sv_internal.h','sdk/core/sv_bridge_json.h'):
        previous,current=text(frozen/relative),text(ROOT/relative)
        names=('BridgeHandle','BridgeCallCtx') if relative.endswith('bridge.c') else ('SvThunkVar','SvThunkBorrowedArray','SvThunkEntry','SvThunkRawWrapper','SvThunkHandle','SvThunkContext','SvThunkClosure') if relative.endswith('sv_layout.h') else ('SvThunkKind',) if relative.endswith('sv_internal.h') else ()
        for name in names:
            def declaration(source):
                end=re.search(r'\}\s*'+name+r'\s*;',source).end();start=source.rfind('typedef ',0,end)
                return tokens(source[start:end])
            check('unchanged used context/type '+name,declaration(previous)==declaration(current))
        macros=lambda source:dict(re.findall(r'^#define[ \t]+((?:SV_|BRIDGE_)\w+)[ \t]+([^\r\n]+)',source,re.M))
        a,b=macros(previous),macros(current)
        for name in sorted(used&a.keys()):check('unchanged used ABI/wire '+name,tokens(a[name])==tokens(b[name]))
        fn=lambda source:dict((m[1],m[0]) for m in re.finditer(r'typedef[^;]*\(\s*\*\s*(Sv\w+)\s*\)[^;]*;',source))
        a,b=fn(previous),fn(current)
        for name in sorted(used&a.keys()):check('unchanged native signature '+name,tokens(a[name])==tokens(b[name]))
    proof=retained(ROOT/'captures/revalidation-20261019/pitch-controls-current/ida-current.json')
    check('current authoritative IDA bodies',proof['status']=='complete_retained_pitch_read_functions_match_current_IDA' and Path(proof['idb']).resolve()==ROOT/'captures/synthv-unpacked-fixed.exe.i64')
    return {'sources':{relative:sha(ROOT/relative) for relative in (
        'sdk/backend/live/bridge.c','sdk/backend/live/sv_thunk.c','sdk/backend/live/sv_thunk_tables.c',
        'sdk/backend/live/sv_thunk_tables.h','sdk/backend/live/sv_layout.h','sdk/backend/live/sv_internal.h',
        'sdk/core/sv_bridge_json.c','sdk/core/sv_bridge_json.h','adapter/tests/probe_pitch_control_reads.h')},
        'limits':['Whole encoder, handle owners and dispatcher preserved; callback differs only at the exactly checked guards.',
                  'Native thunk code preserved except intern helper linkage; original model lifetime/normal-read scope retained.']}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--live',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--reuse-current',action='store_true',help='Verify the compiled producer and unchanged current bridge/type consumers')
    a=p.parse_args();out=a.out.resolve();scope=ROOT/'captures/revalidation-20261019/pitch-controls-current' if a.reuse_current else BATCH
    assert out.is_relative_to(scope) and not out.exists()
    out.mkdir(parents=True);shutil.copyfile(__file__,out/'tool.py')
    r={'status':'incomplete','checks':[],'inputs':[],'counts':{},'limits':['Normal saved sample; no mutation, interpolation, ID or pending-state proof.','Bridge curve overflow is retained, not declared ABI failure.']}
    def check(s,v):r['checks'].append({'label':s,'passed':bool(v)});assert v,s
    def retained(p):p=Path(p);r['inputs'].append({'path':str(p.resolve()),'sha256':sha(p)});return load(p)
    def f32(v):return struct.unpack('<f',struct.pack('<f',v))[0]
    def controls(g):return [{'type':x['type'],'pos':x['pos'],'pitch':f32(x['pitch'])}|({'points':[[x['points'][i],f32(x['points'][i+1])] for i in range(0,len(x['points']),2)]} if 'points' in x else {}) for x in g['pitchControls']]
    try:
        live=retained(a.live);check('terminal report',live['status']=='passed_pitch_control_reads_'+live['expect'] and live['restored'] and not live['pending_remote_completion'])
        if a.reuse_current:r['current_consumer_reuse']=verify_current_consumers(check,retained,live)
        check('controller checks',all(x['passed'] for x in live['checks']))
        for row in live['inputs']:check('retained input '+row['path'],sha(row['path'])==row['sha256'])
        owner=load(live['inputs'][0]['path']);fixture=retained(owner['fixture']['source']);library={g['uuid']:g for g in fixture['library']}
        check('fixture source/copy',sha(owner['fixture']['source'])==sha(owner['fixture']['copy'])==owner['fixture']['sha256'])
        expected_groups=fixture['library']+[t['mainGroup'] if i==0 else library[ref['groupID']] for t in fixture['tracks'] for i,ref in enumerate([t['mainRef']]+t['groups'])]
        counts={'native_curve_getters':0,'native_point_reads':0,'bridge_controls':0,'bridge_curve_overflows':0,'safe_legacy_lookup_errors':0}
        native=[]
        for step in live['steps']:
            check('request hash',sha(step['request'])==step['request_sha256']);req=retained(step['request'])
            check('read only request',req['action']=='read' and req['pitchControlsRead'] and req['extended'] and req['voiceState'] and req['localDatabase'])
            check('output hash',sha(step['output'])==step['output_sha256']);v=retained(step['output']);native.append(v)
            check('native terminal and GUI',step['driver_exit']==0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n') and v['snapshotValid'] and v['pid']==live['pid'] and v['guiBefore']==v['guiAfter']!=v['worker'])
            check('native read preserved',v['before']==v['after']);check('native statuses',[v[k] for k in ('setupStatus','status','cleanupStatus')]==[0,0,0])
            check('loaded image ranges',len(req['ranges'])==len(v['loadedByteChecks']) and all(x['match'] and x['actualHex']==y['hex'] for x,y in zip(v['loadedByteChecks'],req['ranges'])))
            for phase in ('before','after'):
                for ti,t in enumerate(v[phase]['tracks']):
                    saved=fixture['tracks'][ti]
                    for ri,ref in enumerate(t['refs']):
                        g=saved['mainGroup'] if ri==0 else library[saved['groups'][ri-1]['groupID']]
                        expected=controls(g);actual=ref['pitchControlsRaw'];check('native count file',len(actual)==len(expected))
                        for x,y in zip(actual,expected):
                            check('native fields file',x['object']!=0 and all(x[k]==val for k,val in y.items()))
                            counts['native_point_reads']+=1
                            if y['type']=='curve':
                                check('owned official getter full curve file',x['officialStatus']==x['officialReleaseStatus']==0 and x['officialTag']==0x1415C0E50 and x['officialPoints']==y['points'])
                                counts['native_curve_getters']+=1
        check('two unchanged snapshots',len(native)==2 and native[0]['after']==native[1]['after'])
        handles={};group_order=[];current_controls=[]
        for index,row in enumerate(live['calls'],1):
            req=row['request'];v=json.loads(row['response']);check('raw RPC envelope',row['http_status']==200 and req['id']==v['id']==index)
            if req['method']=='bridge.free':check('free known handle',req['params']['handle'] in handles);del handles[req['params']['handle']];continue
            if req['method']!='bridge.call':continue
            q=req['params'];name=q['method'];h=q.get('handle');args=q['args'];method=name.split('.')[-1]
            target=handles.get(h);result=v.get('result')
            if 'error' in v:
                check('only expected curve errors',target and target[0]=='control' and target[1]['type']=='curve' and method=='getPoints')
                code=v['error']['code']
                if code==-32601:check('legacy lookup only',live['expect']=='legacy' and name=='getPoints');counts['safe_legacy_lookup_errors']+=1
                else:check('bounded curve response',code==-32006);counts['bridge_curve_overflows']+=1
                continue
            if method=='getProject':model=('project',fixture)
            elif method=='getNoteGroup':model=('group',fixture['library'][args[0]-1])
            elif method=='getTrack':model=('track',fixture['tracks'][args[0]-1])
            elif method=='getGroupReference':model=('ref',(target[1],args[0]-1))
            elif method=='getTarget':
                t,ri=target[1];model=('group',t['mainGroup'] if ri==0 else library[t['groups'][ri-1]['groupID']])
            elif method=='getPitchControl':
                pc=controls(target[1])[args[0]-1];model=('control',pc);counts['bridge_controls']+=1
                expected_type='PitchControlCurve' if pc['type']=='curve' and live['expect']=='fixed' else 'PitchControlPoint'
                check('raw returned class',result['__type__']==expected_type)
            else:
                if method=='getNumPitchControls':
                    group_order.append(target[1]);check('official count file',result==len(target[1]['pitchControls']))
                elif method=='getUUID':check('official UUID file',result==target[1]['uuid'])
                elif method in ('getPitch','getPosition'):check('official control field file',result==target[1]['pitch' if method=='getPitch' else 'pos'])
                elif method=='getNumNoteGroupsInLibrary':check('official library count',result==len(fixture['library']))
                else:raise AssertionError('unexpected raw getter '+name)
                continue
            check('new handle record',isinstance(result,dict) and result['__handle__'] not in handles);handles[result['__handle__']]=model
        check('all handles freed',not handles);check('complete library/reference group order',group_order==expected_groups and len(live['groups'])==len(expected_groups))
        expected_controls=sum(len(g['pitchControls']) for g in expected_groups);expected_curves=sum(x['type']=='curve' for g in expected_groups for x in g['pitchControls'])
        check('complete bridge objects',counts['bridge_controls']==expected_controls and counts['bridge_curve_overflows']==expected_curves and counts['safe_legacy_lookup_errors']==(expected_curves if live['expect']=='legacy' else 0))
        r.update(status='passed_raw_pitch_control_reads_'+live['expect']+('_current_consumers' if a.reuse_current else ''),counts=counts,groups=len(expected_groups),rpc_calls=len(live['calls']))
    finally:(out/'report.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':r['status'],'checks':len(r['checks']),'counts':r['counts']}))
if __name__=='__main__':main()
