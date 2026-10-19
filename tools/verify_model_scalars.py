"""Replay scalar C/native/file evidence, original failures and final snapshots."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
import shutil
import revalidate_sample_reads as reads
from revalidate_live_readonly import snapshot
from audit_c_abi_ida import without_comments
from verify_track_removal_native import function_tokens

ROOT,sha=reads.ROOT,reads.sha
BATCH=ROOT/'captures/revalidation-20261018/model-scalars-v1'


def load(path):return json.loads(path.read_bytes().rstrip(b'\0'))


def compare_scalar_consumers(frozen, selected, check):
    """Compare the actual scalar consumers, their ABI and public declarations."""
    used=set()
    for relative,names in selected.items():
        for name in names:
            previous=function_tokens(frozen/relative,name)
            current=function_tokens(ROOT/relative,name)
            check('unchanged scalar consumer '+name,current,previous)
            used.update(previous)
            if relative in ('sdk/backend/live/sv_access.c','sdk/backend/live/sv_live.c','sdk/backend/live/sv_voice.c','sdk/backend/live/sv_cores.c') and name.startswith('sv_'):
                def declaration(path):
                    code=without_comments(path.read_text(encoding='utf-8-sig'))
                    return re.search(r'^[^\r\n;{}]*\b'+name+r'\s*\([^;{}]*\)',code,re.M).group().split()
                check('public scalar declaration '+name,declaration(ROOT/'sdk/include/sv_sdk.h'),declaration(frozen/'sdk/include/sv_sdk.h'))
    compare_scalar_abi(frozen,used,check)


def compare_scalar_abi(frozen,used,check):
    def macros(path):return dict(re.findall(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',without_comments(path.read_text(encoding='utf-8-sig')),re.M))
    layout='sdk/backend/live/sv_layout.h';old,new=macros(frozen/layout),macros(ROOT/layout)
    for name in sorted(used & old.keys()):check('used scalar ABI '+name,new.get(name,'').split(),old[name].split())
    for name in sorted(t for t in used if t.startswith('SvHost') and t.endswith('Fn')):
        def declaration(path):
            return re.search(r'typedef[^;]*\(\*'+name+r'\)[^;]*;',without_comments(path.read_text(encoding='utf-8-sig'))).group().split()
        check('used scalar signature '+name,declaration(ROOT/layout),declaration(frozen/layout))


def drop_guard_tokens(tokens,prefix):
    """Discard one explicitly reviewed conditional block, preserving neighbors."""
    needle=re.findall(r'"(?:\\.|[^"\\])*"|\w+|[^\w\s]',prefix)
    starts=[i for i in range(len(tokens)) if tokens[i:i+len(needle)]==needle]
    if not starts:return
    if len(starts)!=1:raise ValueError('Ambiguous model guard '+prefix)
    start=starts[0];body=tokens.index('{',start);depth=1;end=body+1
    while depth:
        if tokens[end]=='{':depth+=1
        elif tokens[end]=='}':depth-=1
        end+=1
    del tokens[start:end]


def model_setter_owner_tokens(path, mixer=False):
    """Reachable common callback for Track/Group names or Track/Mixer scalars.

    Only Playback and TimeAxis guards are discarded for these fixed receivers.
    Mixer callers may also discard the Group-only span guard. Their wrappers
    and HostSetter defaults must be checked separately before using this.
    """
    tokens=function_tokens(path,'set_main')
    # Remove only this known pure declaration. An intervening reachable
    # statement must survive comparison, even if a future edit adds one.
    declaration='const bool playback_seek = type = = SV_TD_PLAYBACK & & call . method & & ! std : : strcmp ( call . method , "PlaybackControl.seek" ) ;'.split()
    if 'playback_seek' in tokens:
        start=tokens.index('playback_seek')-2
        if tokens[start:start+len(declaration)]!=declaration:raise ValueError('Changed playback discriminator')
        del tokens[start:start+len(declaration)]
    drop_guard_tokens(tokens,'if (playback_seek)')
    drop_guard_tokens(tokens,'if (type == SV_TD_TIMEAXIS && call.method &&')
    if mixer:drop_guard_tokens(tokens,'if (type == SV_TD_NOTE_GROUP && !sv_memory_readable(object, SV_GROUP_ACCESS_BYTES))')
    body=' '.join(tokens)
    body=body.replace('bounced | | playback_seek ?','bounced ?')
    return body.replace('! sv_thunk_arity_known_accepts ( entry , call . count )','entry - > arity ! = call . count')


def compare_model_setter_owner(frozen,methods,check,mixer=False):
    """The fixed Track/Group/Mixer callers share this unchanged reachable path."""
    relative='sdk/backend/live/sv_scalar_setters.cpp'
    old,current=frozen/relative,ROOT/relative
    check('reachable scalar owner',model_setter_owner_tokens(current,mixer),model_setter_owner_tokens(old,mixer))
    for kind,name in (('class','SessionFinish'),('struct','HostSetter')):
        def aggregate(path):
            return re.search(kind+r' '+name+r'\s*\{.*?\n\};',without_comments(path.read_text(encoding='utf-8-sig')),re.S).group().split()
        check('scalar ownership defaults '+name,aggregate(current),aggregate(old))
    compare_scalar_abi(frozen,set(function_tokens(old,'set_main')),check)
    raw=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    catalogue=load(ROOT/'captures/thunk-tables.json');arities=load(ROOT/'captures/thunk-arities.json')
    generated=(ROOT/'sdk/backend/live/sv_thunk_tables.c').read_text()
    for name,method in methods.items():
        table=int(method['table'],16);offset=table-0x140000000
        check('same scalar catalogue '+name,catalogue[name],method['table'])
        check('fixed scalar arity '+name,arities[name],1)
        check('verified scalar slot2 '+name,int.from_bytes(raw[offset+16:offset+24],'little'),int(method['closure'],16))
        check('compiled fixed scalar catalogue '+name,re.search(r'\{ "'+name+r'", '+re.escape(method['table'])+r'ULL, 1, 1, NULL \}',generated) is not None,True)


def verify_offsets(directory, out):
    """Replay raw production calls and C snapshots without controller checks."""
    import copy
    run = load(directory / 'report.json')
    checks = []
    def check(label, actual, expected=True):
        checks.append(dict(path=label, passed=actual == expected))
    owner = load(Path(run['inputs'][0]['path']))
    preflight = load(directory.parent / 'preflight')
    check('held Ref process incarnation', run['creation_filetime'], preflight['creation_filetime'])
    check('closed Ref product run', [run['status'], run['restored'], run['pending_remote_completion']],
          ['passed_production_C_reference_offsets_and_history', True, False])
    check('owned identity', [run['identity'], run['pid']], [owner['after'], owner['new_pid']])
    for row in run['inputs']:
        check('retained Ref input ' + row['path'], sha(Path(row['path'])), row['sha256'])
    for relative, digest in run['sources'].items():
        path = directory / 'tool.py' if relative == 'tools/probe_sdk_product.py' else ROOT / relative
        if relative == 'sdk/backend/live/sv_layout.h':
            # ABI annotations may be added after acceptance; compare all code
            # to the strict helper's retained header, whose hash is retained.
            build = next(load(Path(x['path'])) for x in run['inputs'] if x['path'].endswith('helpers\\report.json') or x['path'].endswith('helpers/report.json'))
            original = next(x for x in build['sources'] if x['path'] == relative)
            check('retained Ref header', sha(Path(original['snapshot'])), digest)
            check('Ref header code', without_comments(path.read_text(encoding='utf-8-sig')).split(),
                  without_comments(Path(original['snapshot']).read_text(encoding='utf-8-sig')).split())
        else:
            check('Ref current source ' + relative, sha(path), digest)
    build = next(load(Path(x['path'])) for x in run['inputs'] if Path(x['path']).parent.name == 'helpers')
    for row in build['sources'] + build['outputs']:
        check('retained strict Ref observer', sha(Path(row.get('snapshot', row['path']))), row['sha256'])
    # Compile the two actual C setter owners with production flags and compare
    # their complete objects to the SDK archive; do not replace product files.
    import subprocess
    objdir = out / 'objects'; objdir.mkdir()
    archive = ROOT / 'sdk/lib/libsv_live.a'
    names = ('sv_access.o', 'sv_ref_offsets.o')
    subprocess.run(['ar', 'x', str(archive), *names], cwd=objdir, check=True, capture_output=True)
    for name, source, compiler, extra in (
        ('sv_access.o', 'sv_access.c', 'gcc', []),
        ('sv_ref_offsets.o', 'sv_scalar_setters.cpp', 'g++', ['-std=c++20', '-fno-exceptions', '-fno-rtti'])):
        target = objdir / ('current-' + name)
        command = [compiler, '-c', *extra, '-O2', '-Wall', '-Wextra', '-I', 'include', '-I', 'backend/live',
                   'backend/live/' + source, '-o', str(target)]
        subprocess.run(command, cwd=ROOT/'sdk', check=True, capture_output=True)
        check('compiled Ref owner ' + source, sha(target), sha(objdir/name))
    for path in (ROOT / 'adapter/dwmapi.dll', Path(run['identity']['path']).with_name('dwmapi.dll')):
        check('current deployed Ref product', sha(path), owner['installed_after_sha256'])
    fixture = load(Path(owner['fixture']['source']))
    for key in ('source', 'copy'):
        check('unchanged Ref fixture ' + key, sha(Path(owner['fixture'][key])), owner['fixture']['sha256'])
    # Independently inspect the official closure catalogue and complete bytes.
    static = ROOT / 'captures/revalidation-20261019/ref-offsets/static'
    index = load(static / 'index.json'); methods = load(static / 'methods.json')
    image = (ROOT / 'captures/synthv-unpacked-fixed.exe').read_bytes()
    ranges = []
    for row in index['functions']:
        body = load(static / (row['label'] + '.json')); a, b = int(body['va'], 16), int(body['end_va'], 16)
        check('complete Ref original ' + row['label'], body['bytes_hex'], image[a-0x140000000:b-0x140000000].hex())
        ranges.append((a, body['bytes_hex']))
    catalogue = load(ROOT / 'captures/thunk-tables.json'); arities = load(ROOT / 'captures/thunk-arities.json')
    generated = (ROOT / 'sdk/backend/live/sv_thunk_tables.c').read_text()
    for method in methods.values():
        check('Ref fixed arity', arities[method['name']], 1)
        check('Ref catalogue', catalogue[method['name']], method['table'])
        check('Ref generated fixed one argument', re.search(r'\{ "' + method['name'] + '", ' + method['table'] + r'ULL, 1, 1, NULL \}', generated) is not None)
    for row in index['tables']:
        a, body = int(row['va'], 16), row['bytes_hex']
        check('Ref original closure table', body, image[a-0x140000000:a-0x140000000+len(body)//2].hex())
        check('Ref slot2 invoker', row['slots'][2], next(x['invoker'] for x in methods.values() if x['table'] == row['va']))
        ranges.append((a, body))
    labels = ['ref-baseline', 'ref-rejected']
    for kind in ('time', 'pitch'):
        labels += ['ref-' + kind + '-changed'] + ['ref-' + kind + '-history-' + str(i) + '-' + action
                    for i, action in enumerate(('undo', 'redo', 'undo'))]
    labels += ['ref-final']
    check('Ref native sequence', [x['label'] for x in run['steps']], labels)
    states = {}
    baseline = None
    for i, step in enumerate(run['steps']):
        q, v = load(Path(step['request'])), load(Path(step['output']))
        for key in ('request', 'output'):
            check('Ref native retained ' + key, sha(Path(step[key])), step[key + '_sha256'])
        check('Ref terminal unload', step['driver_exit'] == 0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
        check('Ref statuses/GUI', all(v[k] == 0 for k in ('setupStatus', 'status', 'cleanupStatus')) and
              v['snapshotValid'] and v['pid'] == run['pid'] and v['guiBefore'] == v['guiAfter'] != v['worker'])
        check('Ref native exact fixture', str(Path(q['expectedPath']).resolve()), str(Path(owner['fixture']['copy']).resolve()))
        check('Ref native action', q['action'], 'read' if i in (0, 1, 2, 6, 10) else ('redo' if i in (4, 8) else 'undo'))
        check('Ref gated full ranges', [(x['address'], x['hex']) for x in q['ranges']], ranges)
        check('Ref loaded byte ranges', [x['actualHex'] for x in v['loadedByteChecks']], [x[1] for x in ranges])
        check('Ref loaded original matches', all(x['match'] for x in v['loadedByteChecks']))
        if baseline is None:
            baseline = v['before']
            from probe_factory_arities import file_projection
            file_projection(baseline, fixture, lambda label, condition: check('Ref fixture ' + label, condition))
        states[step['label']] = v
        if i in (0, 1, 10):
            conditions = [(None, None), (None, None)]
        else:
            phase = (i - 2) % 4; field = 'offset' if i < 6 else 'pitchOffset'; value = 4294967297 if i < 6 else 2
            conditions = [(field, value), (field, value)] if phase == 0 else (
                [(field, value), (None, None)] if phase in (1, 3) else [(None, None), (field, value)])
        for phase, (field, value) in zip(('before', 'after'), conditions):
            expected = copy.deepcopy(baseline['tracks'])
            if field: expected[0]['refs'][1][field] = value
            state = v[phase]
            check(step['label'] + '/' + phase + ' complete model', state['tracks'], expected)
            check(step['label'] + '/' + phase + ' history/dirty',
                  [state['history']['cursor'], state['history']['stampMismatch']], [int(field is not None), field is not None])
            check(step['label'] + '/' + phase + ' history count', state['history']['count'], 0 if i in (0, 1, 10) else 1)
        if i in (0, 1): check('Ref refusal no history', v['after']['history'], baseline['history'])
        if i == 10: check('Ref final clean history', [v['after']['history'][k] for k in ('count', 'cursor', 'stampMismatch')], [0, 0, False])
    mutations, observed, opened, active = [], [], [], set()
    for row in run['calls']:
        q = row['request']; frame = json.loads(row['response']); method = q['method']; p = q['params']
        check('Ref raw RPC envelope', [row['http_status'], frame['id']], [200, q['id']])
        if method.startswith('sv_set_group_ref_'):
            mutations.append((method, p, frame))
        else:
            check('Ref other RPC success', 'error' not in frame)
        if method == 'bridge.call':
            value = frame['result']; op = p['method']
            if isinstance(value, dict) and '__handle__' in value:
                check('Ref distinct owned handle', value['__handle__'] not in active); active.add(value['__handle__'])
            elif op in ('getTimeOffset', 'getPitchOffset'): observed.append((op, value))
            elif op == 'getUUID': check('Ref official target identity', value, baseline['tracks'][0]['refs'][1]['uuid'])
        elif method == 'bridge.free':
            check('Ref observation released', p['handle'] in active and frame['result']['freed']); active.discard(p['handle'])
        elif method == 'ui.open_project': opened.append(p)
    check('Ref mutation count', len(mutations), 4)
    for (method, params, frame), (kind, value, result) in zip(mutations, [('time', .5, None), ('pitch', 2147483648, None), ('time', 4294967297, 4294967297), ('pitch', 2.75, 2)]):
        check('Ref wire request', [method, params], ['sv_set_group_ref_' + kind + '_offset', dict(trackIndex=0, refIndex=1, value=value)])
        check('Ref wire reply', frame['error']['code'] if result is None else frame['result'], -32602 if result is None else {'value': result})
    expected_reads = []
    for kind in ('time', 'pitch'):
        for suffix in ('changed', 'history-0-undo', 'history-1-redo', 'history-2-undo'):
            ref = states['ref-' + kind + '-' + suffix]['after']['tracks'][0]['refs'][1]
            expected_reads.extend([('getTimeOffset', ref['offset']), ('getPitchOffset', ref['pitchOffset'])])
    check('Ref independent official readback sequence', observed, expected_reads)
    check('Ref no retained handles', not active)
    check('Ref one clean reopen', opened, [{'path': owner['fixture']['copy']}])
    check('Ref final inactive', json.loads(run['calls'][-1]['response'])['result']['active'], False)
    result = dict(status='passed_reference_offsets_product_replay' if all(x['passed'] for x in checks) else 'failed', checks=checks,
                  live_sha256=sha(directory/'report.json'), tool_sha256=sha(Path(__file__)),
                  archive_sha256=sha(archive),
                  limits=run['limits'])
    (out/'report.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(dict(status=result['status'], failures=[x for x in checks if not x['passed']])))
    return int(result['status'] == 'failed')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True,type=Path);p.add_argument('--live',action='store_true')
    p.add_argument('--checkpoint',action='store_true')
    p.add_argument('--historical',action='store_true',help='Replay old actual C reads and require current consumer applicability')
    p.add_argument('--offset-live',type=Path,help='Replay current production Ref setter evidence')
    args=p.parse_args();out=args.out.resolve()
    if args.historical and (not args.live or args.checkpoint):p.error('--historical requires --live and excludes --checkpoint')
    if out.exists() or not out.is_relative_to(ROOT/'captures'):raise SystemExit('Use NEW output below captures')
    out.mkdir(parents=True);(out/'tool.py').write_bytes(Path(__file__).read_bytes());checks=[];runs=[]
    if args.offset_live:
        if args.live or args.historical or args.checkpoint:p.error('--offset-live is a separate replay')
        return verify_offsets(args.offset_live.resolve(), out)
    def check(label,actual,expected):checks.append(dict(path=label,actual=actual,expected=expected,passed=actual==expected))
    source=ROOT/'Synthesizer V Studio 2 Pro - Sample Project.svp';fixture=load(source)
    image=(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
    header=(ROOT/'sdk/backend/live/sv_layout.h').read_text(encoding='utf-8')
    def macros(s):return {m[1]:m[2].split('/*')[0].strip() for m in re.finditer(r'^#define[ \t]+(SV_\w+)[ \t]+([^\r\n]+)',s,re.M)}
    if not args.historical:check('layout constants unchanged',macros(header),macros((BATCH/'before-v1/sv_layout.h').read_text(encoding='utf-8')))
    for item in load(BATCH/'before-v1/manifest.json'):
        check('before '+item['path'],sha(BATCH/'before-v1'/item['path']),item['sha256'])
    from audit_c_abi_ida import without_comments
    if not args.historical:
        check('public header code unchanged',re.sub(r'\s+','',without_comments((ROOT/'sdk/include/sv_sdk.h').read_text(encoding='utf-8'))),
              re.sub(r'\s+','',without_comments((BATCH/'before-v1/sv_sdk.h').read_text(encoding='utf-8'))))
    if args.historical:
        frozen=BATCH/'verification-live-v1/sources'
        for row in load(BATCH/'verification-live-v1/report.json')['snapshots']:
            check('retained compiled scalar source '+row['path'],sha(frozen/row['path']),row['sha256'])
        compare_scalar_consumers(frozen,{'sdk/backend/live/sv_access.c':[
            'nav_typed','model_scalar_main','model_scalar_read','sv_group_ref_get_time_offset','sv_group_ref_get_pitch_offset',
            'sv_mixer_get_gain_db','sv_mixer_get_pan','sv_track_is_bounced','sv_track_is_muted','sv_track_is_solo'],
            'sdk/backend/live/sv_layout.h':['sv_memory_readable','sv_is_host_object']},check)
        for name in ('ModelScalarOp','ModelScalarValue','ModelScalarRead'):
            def aggregate(path):
                source=without_comments(path.read_text(encoding='utf-8-sig'))
                return re.search(r'typedef\s+(?:enum|struct|union)\s*\{[^}]*\}\s*'+name+r'\s*;',source).group().split()
            check('scalar callback layout '+name,aggregate(ROOT/'sdk/backend/live/sv_access.c'),aggregate(frozen/'sdk/backend/live/sv_access.c'))
    td={k:hex(int(re.search(r'^#define[ \t]+SV_TD_'+v+r'[ \t]+(0x[0-9a-fA-F]+)',header,re.M)[1],16))
        for k,v in {'source':'NESTED_OBJECT','ref':'GROUP_REF','track':'TRACK','mixer':'MIXER'}.items()}
    keytype={'refTime':'ref','refPitch':'ref','mixerGain':'mixer','mixerPan':'mixer','mixerMute':'track','mixerSolo':'track','trackBounced':'track'}
    counts={'refTime':42,'refPitch':42,'mixerGain':11,'mixerPan':11,'mixerMute':11,'mixerSolo':11,'trackBounced':11}
    for file in (BATCH/'static-v1').glob('*.json'):
        data=load(file)
        if 'bytes_hex' in data:
            lo,hi=int(data['va'],16)-0x140000000,int(data['end_va'],16)-0x140000000
            check('static '+file.stem,data['bytes_hex'],image[lo:hi].hex())
    for name,baseline in [('baseline-v2',True)]+([('sdk-live-v1',False)] if args.live else []):
        directory=BATCH/name;flow=load(directory/'report.json');prefix=name+':'
        check(prefix+'status',flow['status'],'scalar_baseline' if baseline else 'scalar_reads_passed')
        check(prefix+'recorded checks',all(c['passed'] for c in flow['checks']),True)
        check(prefix+'identity',flow['after'],flow['before']);check(prefix+'messages',flow['instrumentation_messages'],[])
        check(prefix+'source',flow['source_after_sha256'],sha(source));check(prefix+'copy',sha(Path(flow['fixture']['path'])),sha(source))
        owned=load(Path(flow['ownership']['path']));check(prefix+'ownership hash',sha(Path(flow['ownership']['path'])),flow['ownership']['sha256'])
        check(prefix+'owned identity',flow['before'],owned['after'])
        check(prefix+'DLLs',[e['sha256'] for e in flow['disk_files']],[owned['installed_after_sha256']]*2)
        check(prefix+'tool snapshot',sha(directory/'tool.py'),flow['tool_sha256'])
        check(prefix+'coverage',dict(Counter(r['key'] for r in flow['reads'])),counts)
        guards=json.JSONDecoder().raw_decode((directory/'probe.js').read_text(encoding='utf-8').split('const evidence=',1)[1])[0]
        check(prefix+'loaded byte guards',sorted(guards),sorted([*keytype,'dynamicCast']))
        for key,row in guards.items():
            check(prefix+'guard '+key,row['hex'],image[int(row['va'],16)-0x140000000:int(row['end'],16)-0x140000000].hex())
        frames=[json.loads(r) for r in (directory/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        official_values=[]
        for frame in frames:
            if frame['request']['method']=='bridge.call' and frame['request']['params']['method'] in {'getTimeOffset','getPitchOffset','getGainDecibel','getPan','isMuted','isSolo','isBounced'}:
                official_values.append(json.loads(frame['response'])['result'])
        check(prefix+'raw RPC sequence',official_values,[r['official'] for r in flow['reads']])
        for row in flow['reads']:
            label=prefix+row['label'];key=row['key'];ti=int(re.search(r'tracks\[(\d+)\]',row['label'])[1]);t=fixture['tracks'][ti]
            if key.startswith('ref'):
                ri=int(re.search(r'refs\[(\d+)\]',row['label'])[1]);ref=[t['mainRef'],*t['groups']][ri]
                expected=ref.get('blickOffset' if key=='refTime' else 'pitchOffset',0)
            elif key=='trackBounced':expected=None
            else:expected=t['mixer'].get({'mixerGain':'gainDecibel','mixerPan':'pan','mixerMute':'mute','mixerSolo':'solo'}[key],False if key in ('mixerMute','mixerSolo') else 0)
            check(label+'.oracle scope',row['file_oracle'],key!='trackBounced')
            if key!='trackBounced':check(label+'.file',row['official'],expected);check(label+'.recorded expectation',row['expected'],expected)
            capture=row['capture'];worker=row['worker'];check(label+'.one event',len(capture['rows']),1);guirow=capture['rows'][0]
            result=str(row['official']) if key=='refTime' else row['official']
            check(label+'.GUI C',guirow['C'],result);check(label+'.worker C',worker['C'],result)
            check(label+'.worker receiver',worker['receiver'],guirow['receiver'])
            check(label+'.GUI caller',guirow['tid'] in flow['identity']['gui'],True);check(label+'.worker caller',worker['tid'] not in flow['identity']['gui'],True)
            chain=[td['track'],td['mixer']] if key in ('mixerMute','mixerSolo') else [] if baseline else [td[keytype[key]]]
            check(label+'.worker casts',[e['target'] for e in worker['events']],chain)
            for i,e in enumerate(worker['events']):
                check(label+f'.cast{i}.thread',e['tid'] in flow['identity']['gui'],True)
                check(label+f'.cast{i}.ABI',[e['source'],e['delta'],e['flags']],[td['source'],0,0])
                check(label+f'.cast{i}.receiver',e['raw'],guirow['receiver'] if i==0 else guirow['raw'])
                check(label+f'.cast{i}.typed',e['typed'],guirow['raw'] if i==len(chain)-1 else guirow['receiver'])
            check(label+'.drops',worker['dropped'],0)
        check(prefix+'bounds',len(flow['bounds']),0 if baseline else 14)
        for i,row in enumerate(flow['bounds']):
            check(prefix+f'bound{i}.zero',row['C'],'0' if row['key']=='refTime' else 0)
            check(prefix+f'bound{i}.GUI',all(e['tid'] in flow['identity']['gui'] for e in row['events']),True)
            check(prefix+f'bound{i}.reject RTTI',[e['target'] for e in row['events']],[] if row['reason']=='NULL' else [td[keytype[row['key']]]])
            if row['reason']=='wrong type':check(prefix+f'bound{i}.cast NULL',row['events'][0]['typed'],'0x0')
        runs.append({'path':str(directory),'sha256':sha(directory/'report.json'),'RPC':flow['calls'],'C':2*len(flow['reads'])+len(flow['bounds']),'checks':len(flow['checks'])})
    failure=load(BATCH/'baseline-v1/report.json')
    check('preserve tool failure',failure['status'],'failed');check('failure scope',[c['path'] for c in failure['checks'] if not c['passed']],['tracks[0].mute.GUI.targets'])
    if args.live:
        deploy=load(BATCH/'deployment-v1/report.json')
        if not args.historical:
            check('current identity',snapshot(),deploy['after'])
            check('current DLLs',[sha(ROOT/'adapter/dwmapi.dll'),sha(Path(deploy['after']['path']).with_name('dwmapi.dll'))],[deploy['installed_after_sha256']]*2)
        for file,marker in [('sdk-build-v1.log','SDK Build SUCCESS:'),('adapter-build-v1.log','Build SUCCESS:')]:check(file,marker in (BATCH/file).read_text(encoding='utf-8',errors='replace'),True)
        check('production scalar boundaries','Model scalar boundaries: 0 failures' in (BATCH/'sdk-build-v1.log').read_text(encoding='utf-8',errors='replace'),True)
    if args.checkpoint:
        from verify_structured_boundary_evidence import exports
        check('export names unchanged',exports(ROOT/'adapter/dwmapi.dll'),exports(BATCH/'deployment-v1/installed-before.dll'))
        checkpoint=load(BATCH/'ida-checkpoint-v1.json')
        check('IDA saved',[checkpoint['status'],checkpoint['readback_count']],['saved_and_readback_passed',7])
        check('IDA disk',sha(Path(checkpoint['idb_path'])),checkpoint['idb_sha256'])
        check('IDA notes',sha(BATCH/'ida-notes-v1.json'),checkpoint['notes_sha256'])
        flow=load(BATCH/'content-live-v1/report.json');frames=[json.loads(r) for r in (BATCH/'content-live-v1/rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        check('content status',[flow['status'],flow['calls'],len(flow['checks'])],['passed',4907,3770])
        check('content identity',[flow['before'],flow['after']],[deploy['after']]*2)
        class Replay(reads.Audit):
            def __init__(self):self.report={'checks':[]};self.require_adapter_match=True;self.index=0
            def save(self):pass
            def request(self,method,params=None):
                row=frames[self.index];self.index+=1;q,response=row['request'],json.loads(row['response'])
                check('contentRPC'+str(self.index)+'.request',[q['method'],q['params']],[method,params or {}])
                check('contentRPC'+str(self.index)+'.transport',[row['http_status'],response.get('id'),response.get('error'),row.get('failure')],[200,q['id'],None,None])
                return response['result']
        original_fixture,original_snapshot=reads.FIXTURE,reads.snapshot
        try:
            reads.FIXTURE=Path(flow['fixture']['path']);reads.snapshot=lambda:flow['before']
            replay=Replay();replay.run(True);checks.extend({**c,'path':'content.'+c['path']} for c in replay.report['checks'])
            check('content replay coverage',replay.index,len(frames));check('content file comparisons',len(replay.report['checks']),3770)
        finally:reads.FIXTURE,reads.snapshot=original_fixture,original_snapshot
    files=['sdk/backend/live/sv_access.c','sdk/backend/live/sv_live.c','sdk/backend/live/sv_layout.h','sdk/include/sv_sdk.h','sdk/tests/test_layout_semantics.c','tools/probe_model_scalars.py','tools/extract_model_scalars_ida.py','tools/verify_model_scalars.py','docs/C_ABI_REVALIDATION.md','docs/REVALIDATION.md','docs/SESSION_STATE.md']
    snapshots=[]
    for name in ([] if args.historical else files):
        dest=out/'sources'/name;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(ROOT/name,dest);snapshots.append({'path':name,'sha256':sha(dest)})
    result={'status':'passed' if all(c['passed'] for c in checks) else 'failed','checks':checks,'runs':runs,'snapshots':snapshots,'tool_sha256':sha(Path(__file__))}
    if args.historical:result['limits']=['Retained actual C normal/NULL/wrong-type + GUI/worker evidence reused after unchanged callback/ABI checks; current process identity is observed separately.',
        'Bounced is not serialized in the fixture: official/C agreement only; no invented file value, deletion/concurrent mutation/transient-edit/audio or new setter proof.']
    (out/'report.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'status':result['status'],'checks':len(checks),'failures':[c for c in checks if not c['passed']]}))
    return 0 if result['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
