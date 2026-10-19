"""Reconstruct Note CRUD/history from file + raw requests and responses.

Does not import the live controller or use its expected arrays/green flags as
the oracle. Native voice/FX fields are preservation-only evidence here.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import re
from audit_c_abi_ida import without_comments

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/note-collection-setters-v1'
def load(path): return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--live', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--cold', type=Path, help='Optional separate cold factory/discard continuation')
    p.add_argument('--cleanup', type=Path, help='Separate exact-owned reopen/read/clean-history continuation')
    a = p.parse_args()
    out = a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    (out/'tool.py').write_bytes(Path(__file__).read_bytes())
    report = {'status': 'incomplete', 'checks': [], 'counts': {'changes': 0, 'history': 0, 'refusals': 0},
              'limits': ['Only exercised sample/native cases; no arbitrary pending/stale/foreign/atomic lifetime/audible proof.',
                         'Voice/FX preservation uses baseline captured state, not a new full voice/FX oracle.']}
    def check(label, condition):
        report['checks'].append({'label': label, 'passed': bool(condition)})
        if not condition: raise AssertionError(label)
    def same(label, actual, expected):
        if actual != expected: report['difference'] = {'label': label, 'actual': actual, 'expected': expected}
        check(label, actual == expected)
    try:
        live = a.live.resolve()
        run = load(live/'report.json')
        scalars = run.get('mode') == 'scalar_setters'
        representative = scalars or run.get('mode') == 'representative'
        check('terminal live matrix', run['status'] == 'passed' and run.get('mode') in ('matrix','representative','scalar_setters') and not run['pending_remote_completion'])
        frozen = BATCH/'final-implementation-v1'
        manifest = {row['path']: row['sha256'] for row in load(frozen/'manifest.json')}
        if representative:
            same('captured representative controller', sha(live/'tool.py'), run['tool_sha256'])
            helper=load(run['helper_build']['path'])
            same('representative helper provenance',sha(run['helper_build']['path']),run['helper_build']['sha256'])
            for path,digest in run['product_sources'].items():
                if sha(ROOT/path)==digest: same('current representative consumer '+path,sha(ROOT/path),digest)
                else:
                    # Helper headers retain the exact executed declarations.
                    # Permit later evidence comments only, preserving literals.
                    item=next(row for row in helper['sources'] if row['path']==path)
                    same('retained representative header '+path,sha(item['snapshot']),digest)
                    def tokens(file):return re.findall(r'"(?:\\.|[^"\\])*"|\w+|[^\w\s]',without_comments(Path(file).read_text(encoding='utf-8')))
                    same('unchanged representative header code '+path,tokens(ROOT/path),tokens(item['snapshot']))
            report['limits'].append('Representative current C paths only; original full-matrix edge coverage is a separate historical result.')
        else:
            same('captured matrix controller version', sha(live/'tool.py'), manifest['tools/probe_note_collection_setters.py'])
            same('frozen matrix controller version', sha(frozen/'tools/probe_note_collection_setters.py'), sha(live/'tool.py'))
        owner = load(run['ownership']['path'])
        fixture = load(run['fixture']['path'])
        same('ownership report hash', sha(run['ownership']['path']), run['ownership']['sha256'])
        check('exact owned process', owner['status'] == 'deployed_and_open_readback_passed' and owner['after'] == run['identity'] and owner['new_pid'] == run['pid'] and
              owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        same('unchanged source/copy', [sha(owner['fixture']['source']), sha(run['fixture']['path'])], [owner['fixture']['sha256']]*2)
        for path in (ROOT/'adapter/dwmapi.dll', Path(run['identity']['path']).with_name('dwmapi.dll')):
            same('actual DLL '+str(path), sha(path), owner['installed_after_sha256'])
        library = {g['uuid']: g for g in fixture['library']}
        keys, metadata, initial = {}, {}, {}
        for t, track in enumerate(fixture['tracks']):
            for r, ref in enumerate([track['mainRef']]+track['groups']):
                key = f'main:{t}' if r == 0 else ref['groupID']
                group = track['mainGroup'] if r == 0 else library[key]
                keys[t, r] = key
                metadata[t, r] = {'name': group['name'], 'offset': ref.get('blickOffset', 0), 'pitchOffset': ref.get('pitchOffset', 0)}
                if r: metadata[t, r]['uuid'] = group['uuid']
                notes = []
                for source in group['notes']:
                    note = {name: source.get(name, default) for name, default in (
                        ('pitch', None), ('onset', None), ('duration', None), ('lyrics', ''), ('phonemes', ''), ('detune', 0))}
                    note['language'] = source.get('attributes', {}).get('languageOverride', '')
                    notes.append(note)
                if key in initial: same('shared group file content '+key, initial[key], notes)
                initial[key] = notes
        current = copy.deepcopy(initial)
        undo, redo = [], []
        cursor = 0
        raw = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        if representative:
            report['reader_static_inputs']=[]
            for relative in (
                'navigation-v1/static-v2/noteCount.json','navigation-v1/static-v2/noteCountInvoker.json',
                'navigation-v1/static-v2/note.json','navigation-v1/static-v2/noteInvoker.json',
                'navigation-pointers-v1/helper-static-v1/noteIndexedHelper.json',
            ):
                path=ROOT/'captures/revalidation-20261018'/relative;e=load(path)
                same('shared Note reader original bytes '+relative,e['bytes_hex'],raw[int(e['va'],16)-0x140000000:int(e['end_va'],16)-0x140000000].hex())
                report['reader_static_inputs'].append({'path':str(path),'sha256':sha(path)})
        contracts = {}
        for row in run['static_evidence']:
            evidence = load(row['path'])
            start, end = int(evidence['va'], 16), int(evidence['end_va'], 16)
            check('full static contract '+evidence.get('label',Path(row['path']).stem), sha(row['path']) == row['sha256'] and evidence['bytes_hex'] == raw[start-0x140000000:end-0x140000000].hex())
            contracts[start] = evidence['bytes_hex']
        same('unique native ranges', len(contracts), 18 if scalars else 32)
        baseline = run['baseline']
        handles = {}
        official_fields = {'getPitch': 'pitch', 'getOnset': 'onset', 'getDuration': 'duration', 'getLyrics': 'lyrics',
                           'getPhonemes': 'phonemes', 'getDetune': 'detune', 'getLanguageOverride': 'language'}
        def content(label, value, expected):
            same(label+' loaded fixture path', str(Path(value['path']).resolve()), str(Path(run['fixture']['path']).resolve()))
            same(label+' Track count', len(value['tracks']), len(fixture['tracks']))
            for t, track in enumerate(value['tracks']):
                same(label+f' t{t} name/index', [track['name'], track['index']], [fixture['tracks'][t]['name'], t])
                same(label+f' t{t} Ref count', len(track['refs']), 1+len(fixture['tracks'][t]['groups']))
                same(label+f' t{t} mixer preservation', track['mixer'], baseline[t]['mixer'])
                for r, ref in enumerate(track['refs']):
                    for field, wanted in metadata[t, r].items(): same(label+f' t{t}/r{r} '+field, ref[field], wanted)
                    for field in ('database', 'localDatabase', 'voiceState'):
                        same(label+f' t{t}/r{r} preserved '+field, ref[field], baseline[t]['refs'][r][field])
                    same(label+f' t{t}/r{r} seven Note fields', ref['notes'], expected[keys[t, r]])
        def rpc_rows(begin, end):
            for row in run['calls'][begin:end]:
                request, response = row['request'], json.loads(row['response'])
                check('RPC envelope '+str(request['id']), row['http_status'] == 200 and response.get('id') == request['id'] and 'error' not in response)
                if request['method'] != 'bridge.call':
                    if request['method'] == 'bridge.free': check('free owned bridge token', handles.pop(request['params']['handle'], None) is not None)
                    continue
                params, value = request['params'], response['result']
                method, args = params['method'], params.get('args', [])
                parent = handles.get(params.get('handle'))
                if method == 'getProject': target = ('Project',)
                elif method == 'getTrack':
                    check('Track parent', parent == ('Project',))
                    target = ('Track', args[0]-1)
                elif method == 'getGroupReference':
                    check('Ref parent', parent and parent[0] == 'Track')
                    target = ('Ref', parent[1], args[0]-1)
                elif method == 'getTarget':
                    check('Group parent', parent and parent[0] == 'Ref')
                    target = ('Group', keys[parent[1], parent[2]])
                elif method == 'getNote':
                    check('Note parent', parent and parent[0] == 'Group' and 0 <= args[0]-1 < len(current[parent[1]]))
                    target = ('Note', parent[1], args[0]-1)
                elif method == 'getNumNotes':
                    check('Count parent', parent and parent[0] == 'Group')
                    same('official count vs reconstructed state', value, len(current[parent[1]]))
                    continue
                elif method in official_fields:
                    check('scalar parent', parent and parent[0] == 'Note')
                    same('official '+method+' vs reconstructed state', value, current[parent[1]][parent[2]][official_fields[method]])
                    continue
                else: raise AssertionError('Unexpected official method '+method)
                token = value['__handle__']
                check('distinct active bridge token', token not in handles)
                handles[token] = target
        first_rpc = run['steps'][0]['rpc_cursor']
        rpc_rows(0, first_rpc)
        for n, step in enumerate(run['steps']):
            q, value = load(step['request']), load(step['output'])
            label, action = f'{n}/{step["label"]}', q['action']
            same(label+' request fixture', str(Path(q['expectedPath']).resolve()), str(Path(run['fixture']['path']).resolve()))
            check(label+' frozen raw inputs', sha(step['request']) == step['request_sha256'] and sha(step['output']) == step['output_sha256'])
            check(label+' observed terminal/GUI', step['driver_exit'] == 0 and 'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n') and
                  value['pid'] == run['pid'] and value['guiBefore'] == value['guiAfter'] != value['worker'] and value['snapshotValid'] and value['setupStatus'] == value['cleanupStatus'] == 0)
            same(label+' complete loaded contracts', len(value['loadedByteChecks']), len(contracts))
            for code, wanted in zip(value['loadedByteChecks'], q['ranges']):
                check(label+' loaded '+wanted['label'], code['match'] and code['actualHex'] == wanted['hex'] == contracts[wanted['address']])
            content(label+' before', value['before'], current)
            same(label+' before history cursor', value['before']['history']['cursor'], cursor)
            status = 0
            if action == 'note':
                query = q['noteWrite']
                key = keys[query['track'], query['ref']]
                operation = query['operation']
                before = copy.deepcopy(current)
                if query.get('target') == 'null' or query.get('noteTarget') == 'null': status = -2
                elif query.get('target') == 'wrong' or query.get('noteTarget') in ('wrong', 'attached'): status = -3
                elif operation == 'remove':
                    index = query['index']
                    if index < 0: status = -3
                    elif index >= len(current[key]): status = -7
                    else: current[key].pop(index)
                elif operation == 'add':
                    new = copy.deepcopy(query['values'])
                    new['pitch'] = int(new['pitch'])
                    new.update(detune=0, language='')
                    current[key].append(new)
                    current[key].sort(key=lambda note: (note['onset'], note['duration']))
                    same(label+' configured detached input', value['noteWrite']['configured'], dict(new, detached=True))
                elif operation == 'set':
                    field,scalar=query['field'],query['value']
                    index=query['index']
                    if field=='pitch' and not 0<=scalar<=127:status=-3
                    elif field=='onset' and scalar<0:status=-3
                    elif field=='duration' and scalar<=0:status=-3
                    else:current[key][index][field]=int(scalar) if field in ('pitch','onset','duration') else scalar
                elif operation != 'discard': raise AssertionError('Unknown operation '+operation)
                if operation == 'discard' or 'created' in value['noteWrite']:
                    same(label+' factory canonical defaults', value['noteWrite']['created'], {'pitch': 60, 'onset': 0, 'duration': 0, 'lyrics': '', 'phonemes': '', 'detune': 0, 'language': '', 'detached': True})
                same(label+' owner cleanup', value['noteWrite']['ownerCleanupStatus'], 0)
                same(label+' actual C status matches outer', value['noteWrite']['callStatus'], status)
                if operation == 'discard':
                    same(label+' detached factory implicit finish', value['noteWrite']['activeAfterCall'], False)
                if status == 0 and operation in ('add', 'remove','set'):
                    undo.append((before, copy.deepcopy(current)))
                    redo.clear()
                    cursor += 1
                    report['counts']['changes'] += 1
                    same(label+' C explicit retention', value['noteWrite']['activeAfterCall'], q['explicit'])
                elif status:
                    report['counts']['refusals'] += 1
                    same(label+' refusal full history unchanged', value['after']['history'], value['before']['history'])
            elif action in ('undo', 'redo'):
                source, destination = (undo, redo) if action == 'undo' else (redo, undo)
                check(label+' independent history available', bool(source))
                old, new = source.pop()
                current = copy.deepcopy(old if action == 'undo' else new)
                destination.append((old, new))
                cursor += -1 if action == 'undo' else 1
                report['counts']['history'] += 1
            elif action not in ('read', 'finish'): raise AssertionError('Unknown action '+action)
            same(label+' typed C status', value['status'], status)
            content(label+' after', value['after'], current)
            same(label+' after history cursor', value['after']['history']['cursor'], cursor)
            same(label+' dirty reflects history', value['after']['history']['stampMismatch'], cursor != 0)
            end = run['steps'][n+1]['rpc_cursor'] if n+1 < len(run['steps']) else len(run['calls'])
            rpc_rows(step['rpc_cursor'], end)
        same('complete final Note content restored', current, initial)
        same('final history cursor', cursor, 0)
        same('no retained bridge tokens', handles, {})
        same('independent transition counts', report['counts'], run['counts'])
        same('required exercised matrix scope', report['counts'], {'changes':2,'history':6,'refusals':1} if scalars else {'changes': 2, 'history': 6, 'refusals': 2} if representative else {'changes': 6, 'history': 16, 'refusals': 8})
        if scalars:
            final=load(run['steps'][-1]['output'])['after']
            same('scalar final clean history',[final['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
        check('cleanup finishes read-created session', any(
            row['request']['method'] == 'session.finish' and json.loads(row['response'])['result']['ok'] is True
            for row in run['calls'][run['steps'][-2]['rpc_cursor']:]))
        final = run['calls'][-1]
        check('final inactive RPC', final['request']['method'] == 'session.status' and json.loads(final['response'])['result']['active'] is False)
        if a.cold:
            cold_path = a.cold.resolve()
            check('cold evidence below batch', cold_path.is_relative_to(BATCH))
            cold = load(cold_path/'report.json')
            check('terminal cold continuation', cold['status'] == 'passed' and cold['mode'] == 'cold_factory_only' and
                  not cold['pending_remote_completion'] and len(cold['steps']) == 3)
            same('cold unchanged matrix identity', [cold['identity'], cold['ownership'], cold['fixture']],
                 [run['identity'], run['ownership'], run['fixture']])
            same('cold zero collection transitions', cold['counts'], {'changes': 0, 'history': 0, 'refusals': 0})
            same('captured cold controller version', sha(cold_path/'tool.py'), sha(ROOT/'tools/probe_note_collection_setters.py'))
            helper = load(cold['helper_build']['path'])
            same('cold helper build hash', sha(cold['helper_build']['path']), cold['helper_build']['sha256'])
            check('cold Notes helper built', helper['status'] == 'passed' and helper['features'] == ['notes'])
            for row in helper['sources']+helper['outputs']:
                same('cold helper retained '+row['path'], sha(row.get('snapshot', row['path'])), row['sha256'])
            exercises = []
            for step in cold['steps']:
                query, value = load(step['request']), load(step['output'])
                same('cold request hash', sha(step['request']), step['request_sha256'])
                same('cold output hash', sha(step['output']), step['output_sha256'])
                check('cold native terminal/GUI', step['driver_exit'] == 0 and 'run terminal 0\n' in step['driver_stdout'] and
                      step['driver_stdout'].endswith('unload terminal 1\n') and value['pid'] == cold['pid'] and
                      value['guiBefore'] == value['guiAfter'] != value['worker'] and value['snapshotValid'] and
                      value['status'] == value['setupStatus'] == value['cleanupStatus'] == 0)
                content('cold before', value['before'], initial)
                content('cold after', value['after'], initial)
                same('cold full history preserved', value['before']['history'], value['after']['history'])
                same('cold loaded range count', len(value['loadedByteChecks']), len(contracts))
                for actual, wanted in zip(value['loadedByteChecks'], query['ranges']):
                    check('cold whole loaded '+wanted['label'], actual['match'] and actual['actualHex'] == wanted['hex'] == contracts[wanted['address']])
                if query['action'] == 'note':
                    exercises.append(value)
                    same('cold exact discard request', query['noteWrite'], {'track': 0, 'ref': 0, 'operation': 'discard', 'coldFactory': True})
                    same('cold implicit request', query['explicit'], False)
                    result = value['noteWrite']
                    same('cold C lifecycle statuses', [result[k] for k in ('coldResetStatus', 'configurationStatus', 'callStatus', 'ownerCleanupStatus')], [0]*4)
                    for key in ('coldBeforeFactory', 'coldAfterDiscard'):
                        same('cold NULL env '+key, result[key], {'gui': value['guiBefore'], 'env': 0, 'document': 0, 'active': False})
                    created = result['coldAfterFactory']
                    check('cold factory creates/wires/finishes env', created['gui'] == value['guiBefore'] and created['env'] != 0 and
                          created['document'] == value['before']['history']['document'] and created['active'] is False)
                    defaults = {'pitch': 60, 'onset': 0, 'duration': 0, 'lyrics': '', 'phonemes': '', 'detune': 0, 'language': '', 'detached': True}
                    same('cold canonical default Note', result['created'], defaults)
                    same('cold unconfigured default Note', result['configured'], defaults)
                    same('cold implicit finish before discard', result['activeAfterCall'], False)
                else: check('cold only read/finish siblings', query['action'] in ('read', 'finish'))
            same('exactly one cold factory exercise', len(exercises), 1)
            for row in cold['calls']:
                response = json.loads(row['response'])
                check('cold raw RPC', row['http_status'] == 200 and response.get('id') == row['request']['id'] and
                      'result' in response and 'error' not in response and row['request']['method'] in ('session.status', 'session.finish', 'sv_get_project_info'))
            final = cold['calls'][-1]
            check('cold final inactive', final['request']['method'] == 'session.status' and json.loads(final['response'])['result']['active'] is False)
            report['cold_factory'] = 'passed_NULL_env_create_wire_implicit_finish_discard'
        if a.cleanup:
            cleanup_path=a.cleanup.resolve();cleanup=load(cleanup_path/'report.json')
            check('closed cleanup continuation',cleanup['status']=='passed' and cleanup['mode']=='cleanup_only' and
                  cleanup['history_reset'] and cleanup['restored'] and not cleanup['pending_remote_completion'])
            same('cleanup exact identity/fixture',[cleanup['identity'],cleanup['ownership'],cleanup['fixture']],[run['identity'],run['ownership'],run['fixture']])
            same('cleanup controller provenance',sha(cleanup_path/'tool.py'),cleanup['tool_sha256'])
            same('cleanup zero mutations',cleanup['counts'],{'changes':0,'history':0,'refusals':0})
            for step in cleanup['steps']:
                query,value=load(step['request']),load(step['output'])
                same('cleanup retained request',sha(step['request']),step['request_sha256'])
                same('cleanup retained output',sha(step['output']),step['output_sha256'])
                same('cleanup exact fixture request',Path(query['expectedPath']).resolve(),Path(run['fixture']['path']).resolve())
                check('cleanup only GUI reads/finish',query['action'] in ('read','finish') and step['driver_exit']==0 and
                      'run terminal 0\n' in step['driver_stdout'] and
                      step['driver_stdout'].endswith('unload terminal 1\n') and value['guiBefore']==value['guiAfter']!=value['worker'] and
                      value['pid']==cleanup['pid'] and value['snapshotValid'] and value['status']==value['setupStatus']==value['cleanupStatus']==0)
                same('cleanup loaded contract count',len(value['loadedByteChecks']),len(contracts))
                for actual,wanted in zip(value['loadedByteChecks'],query['ranges']):
                    check('cleanup loaded original '+wanted['label'],actual['match'] and actual['actualHex']==wanted['hex']==contracts[wanted['address']])
                content('cleanup full file before',value['before'],initial)
                content('cleanup full file content',value['after'],initial)
                same('cleanup clean history',[value['after']['history'][k] for k in ('count','cursor','stampMismatch')],[0,0,False])
            opens=[]
            for row in cleanup['calls']:
                response=json.loads(row['response']);q=row['request']
                check('cleanup raw RPC',row['http_status']==200 and response.get('id')==q['id'] and 'result' in response and 'error' not in response)
                if q['method']=='ui.open_project':opens.append(q['params'])
            same('cleanup exact owned native reopen',opens,[{'path':Path(run['fixture']['path']).as_posix()}])
            last=cleanup['calls'][-1]
            check('cleanup final inactive',last['request']['method']=='session.status' and json.loads(last['response'])['result']['active'] is False)
            report['clean_history_continuation']='passed_exact_owned_reopen_and_full_model_history_restoration'
        report['status'] = 'passed_sample_note_scalar_C_and_history' if scalars else 'passed_sample_note_collection_C_and_history'
    except Exception as error:
        report.update(status='failed', failure=repr(error))
        raise
    finally:
        (out/'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'checks': len(report['checks']), 'counts': report['counts']}))


if __name__ == '__main__': main()
