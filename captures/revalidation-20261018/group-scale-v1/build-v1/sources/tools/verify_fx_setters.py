"""Offline raw replay of fixed native FX trees and scoped model/history effects.

Does not import the tree builder/controller or contact the host. Input paths,
tags and graph are reconstructed from the retained native observations.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/fx-setters-v1'
BASE = 0x140000000
ALL = (1 << 26)-1
BOOLS = {0, 5, 17, 21}
# Separate path-oriented oracle; no node/edge table from the C builder.
PATHS = ('room.enabled room.positionX room.positionY room.size room.reflectionGain '
         'eq.enabled eq.filters.1.freq eq.filters.1.gain eq.filters.1.q '
         'eq.filters.2.freq eq.filters.2.gain eq.filters.2.q '
         'eq.filters.3.freq eq.filters.3.gain eq.filters.3.q '
         'eq.lowShelf.freq eq.lowShelf.gain compressor.enabled compressor.attack '
         'compressor.ratio compressor.threshold reverb.enabled reverb.type '
         'reverb.preDelay reverb.decay reverb.dryWet').split()
NODES = ('', 'room', 'eq', 'compressor', 'reverb', 'eq.filters',
         'eq.filters.1', 'eq.filters.2', 'eq.filters.3', 'eq.lowShelf')
TAGS = {'object': 0x1415C38B0, 'bool': 0x1415C3930,
        'int': 0x1415C0F80, 'double': 0x1415C1000}


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path): return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def f32(value): return struct.unpack('<f', struct.pack('<f', value))[0]
def bits(value): return struct.unpack('<Q', struct.pack('<d', value))[0]


def file_fx(source):
    room, eq, comp, rev = (source[k] for k in ('room', 'postRoomEq', 'compressor', 'reverb'))
    values = [room[k] for k in ('enabled', 'positionX', 'positionY', 'size', 'reflectionGain')]
    values += [eq['enabled']]
    values += [f[k] for f in eq['filters'] for k in ('freq', 'gain', 'q')]
    values += [eq['lowShelf'][k] for k in ('freq', 'gain')]
    values += [comp[k] for k in ('enabled', 'attack', 'ratio', 'threshold')]
    values += [rev['enabled'], {'clean': 0, 'hall': 1, 'room': 2}[rev['type']]]
    values += [rev[k] for k in ('preDelay', 'decay', 'dryWetRatio')]
    return values


def stored(values):
    return [bool(v) if i in BOOLS else int(v) if i == 22 else f32(v) for i, v in enumerate(values)]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--live', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--failed-prefix', action='store_true', help='Replay preserved v1 bookkeeping assertion failure and recovery')
    a = p.parse_args(); live, out = a.live.resolve(), a.out.resolve()
    assert live.is_relative_to(BATCH) and out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True); shutil.copyfile(__file__, out/'tool.py')
    result = {'status': 'incomplete', 'checks': [], 'inputs': [], 'trees': [],
              'limits': ['Offline replay; no host calls.',
                         'Observed key create/release operations, not global exact refcounts or arbitrary escaping input.',
                         'Captured model/history and official values, not individual notifications, painting or audible DSP.']}
    retained_paths = set()
    def check(label, condition):
        result['checks'].append({'label': label, 'passed': bool(condition)})
        assert condition, label
    def retain(path):
        path = Path(path).resolve()
        if path not in retained_paths:
            result['inputs'].append({'path': str(path), 'sha256': sha(path)})
            retained_paths.add(path)
        return path
    def read(path): return load(retain(path))
    def linked(item):
        value = read(item['path']); check('linked SHA '+item['path'], sha(item['path']) == item['sha256'])
        return value
    def eq(label, value, wanted):
        if isinstance(wanted, dict):
            check(label+' keys', isinstance(value, dict) and value.keys() == wanted.keys())
            for key, item in wanted.items(): eq(label+'.'+key, value[key], item)
        elif isinstance(wanted, list):
            check(label+' length', isinstance(value, list) and len(value) == len(wanted))
            for i, item in enumerate(wanted): eq(label+f'[{i}]', value[i], item)
        elif isinstance(wanted, bool): check(label, type(value) is bool and value == wanted)
        elif isinstance(wanted, float):
            check(label, type(value) in (int, float) and math.isfinite(value) and bits(value) == bits(wanted))
        else: check(label, value == wanted)
    def history(state): return {k: v for k, v in state['history'].items() if k != 'windowTitle'}

    def tree(label, q, native):
        query = q['fxWrite']; info = native['fxWrite']; mask = query['mask']; values = query['values']
        check(label+' fixed query', query['target'] == 'valid' and query['track'] == 0 and
              type(mask) is int and 0 <= mask <= ALL and len(values) == 26)
        check(label+' native type admission', info['gui'] == native['guiBefore'] and info['worker'] == native['worker'])
        check(label+' pending clear', info['pendingBefore'] == info['pendingAfter'] == 0)
        check(label+' success and poison', info['status'] == info['finishStatus'] == 0 and info['callerTreePoisonedAfterRelease'] is True)
        wanted = {path: (TAGS['bool'], int(bool(values[i]))) if i in BOOLS else
                  (TAGS['int'], int(values[i]) & 0xffffffff) if i == 22 else
                  (TAGS['double'], bits(values[i])) for i, path in enumerate(PATHS) if mask & (1 << i)}
        active = {''}
        for path in wanted:
            parts = path.split('.')
            active.update('.'.join(parts[:i]) for i in range(1, len(parts)))
        nodes = info['nodes']; check(label+' active node counts', len(nodes) == info['typedNodes'] == len(active))
        index = {n['address']: n for n in nodes}
        check(label+' unique nodes and indices', len(index) == len(nodes) and len({n['index'] for n in nodes}) == len(nodes))
        root = next(n for n in nodes if n['index'] == 0)
        identifiers = {}; reverse_ids = {}; observed = {}; visited = set(); entries_count = 0
        def visit(address, path):
            nonlocal entries_count
            check(label+' reachable '+path, address in index and address not in visited)
            visited.add(address); node = index[address]
            check(label+' graph index '+path, 0 <= node['index'] < len(NODES) and NODES[node['index']] == path and path in active)
            check(label+' raw header size '+path, len(bytes.fromhex(node['headerHex'])) == 32)
            vt, f8, entries, capacity, count = struct.unpack('<QQQii', bytes.fromhex(node['headerHex']))
            check(label+' actual RTTI result '+path, node['castResult'] == address != 0)
            check(label+' raw header '+path, vt == 0x1415C55F0 and f8 == 0 and capacity == 5 and
                  count == node['count'] == len(node['entries']) and 0 <= count <= 5 and entries != 0)
            check(label+' own contiguous header '+path, address == root['address']+node['index']*32)
            check(label+' own contiguous entries '+path, entries == root['address']+10*32+node['index']*5*24)
            keys = [e['key'] for e in node['entries']]
            check(label+' unique keys '+path, len(keys) == len(set(keys)))
            for entry in node['entries']:
                entries_count += 1; key, identifier = entry['key'], entry['identifier']
                check(label+' nonzero Identifier '+path+'.'+key, identifier > 0)
                if key in identifiers: check(label+' intern identity '+key, identifiers[key] == identifier)
                if identifier in reverse_ids: check(label+' Identifier text '+key, reverse_ids[identifier] == key)
                identifiers[key] = identifier; reverse_ids[identifier] = key
                full = path+'.'+key if path else key
                if entry['tag'] == TAGS['object']:
                    check(label+' expected child '+full, full in active)
                    visit(entry['value'], full)
                else:
                    check(label+' expected leaf '+full, full in wanted and full not in observed)
                    eq(label+' exact Var '+full, [entry['tag'], entry['value']], list(wanted[full]))
                    observed[full] = wanted[full]
        visit(root['address'], '')
        check(label+' graph exhausted', len(visited) == len(nodes) and observed == wanted)
        check(label+' exact owned key balance', entries_count == len(wanted)+len(active)-1 == info['keysCreated'] == info['keysReleased'])
        if query['mode'] == 'admit':
            check(label+' no setter/session', info['called'] is False and info['implicitSessionOwned'] is False and
                  info['activeBefore'] is info['activeAfterCall'] is False and info['commitsBefore'] == info['commitsAfter'] and
                  'resultTag' not in info)
        else:
            check(label+' invoked VOID unchanged tree', info['called'] is True and info['resultTag'] == 0x1415C0CC0 and
                  info['treeUnchangedAcrossCall'] is True and info['activeBefore'] is info['activeAfterCall'] is q['explicit'] and
                  info['implicitSessionOwned'] is (not q['explicit']) and info['commitsAfter']-info['commitsBefore'] == 1+int(not q['explicit']))
        result['trees'].append({'label': label, 'nodes': len(nodes), 'leaves': len(wanted), 'keys': entries_count})

    try:
        row = read(live/'report.json'); retain(live/'tool.py')
        admission = row['mode'] == 'read-only'
        check('no pending and cleanup verified', row['pending_remote_completion'] is False and row['restored'] is True)
        check('controller terminal', row['status'] == ('failed' if a.failed_prefix else 'passed_readonly_fixed_fx_tree' if admission else 'passed_scoped_native_fx_setter_matrix'))
        if a.failed_prefix:
            check('exact preserved assertion', row['difference'] == {'label': 'full-change finish count', 'actual': 2, 'expected': 1})
            cores = retain(ROOT/'sdk/backend/live/sv_cores.c').read_bytes()
            frozen = retain(ROOT/'captures/revalidation-20261018/playback-v1/control-live-final-sources-v2/sdk/backend/live/sv_cores.c').read_bytes()
            check('current cores equals deployed proven source', cores == frozen)
            text = cores.decode('utf-8')
            boundary = text.split('if (call->operation == HISTORY_NEW_RECORD) {', 1)[1].split('} else {', 1)[0]
            callback = text.split('static void sv_observer_on_finish(', 1)[1].split('\n}', 1)[0]
            check('boundary increments same exported counter', 'g_sessionCommitCount++;' in boundary)
            check('finish observer increments same exported counter', 'g_sessionCommitCount++;' in callback)
            check('exported counter source', 'int  sv_session_commit_count(void) { return g_sessionCommitCount; }' in text)
            proof_path = ROOT/'captures/revalidation-20261018/playback-v1/control-live-implementation-replay-v2'
            proof = read(proof_path/'report.json')
            check('closed deployed rebuild proof', proof['status'] == 'passed_frozen_control_implementation_provenance' and all(c['passed'] for c in proof['checks']))
            check('same archive proof', sha(retain(ROOT/'sdk/lib/libsv_live.a')) == proof['archive_sha256'])
            check('compiled cores byte equality', retain(proof_path/'actual/sv_cores.o').read_bytes() == retain(proof_path/'rebuilt/sv_cores.o').read_bytes())
        owner = linked(row['ownership'])
        check('exact detached identity', owner['status'] == 'deployed_and_open_readback_passed' and row['pid'] == owner['new_pid'] and
              row['identity'] == owner['after'] and owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP')
        fixture = read(owner['fixture']['copy']); retain(owner['fixture']['source'])
        check('source and copy retained', all(sha(owner['fixture'][k]) == owner['fixture']['sha256'] for k in ('source', 'copy')))
        for path in (ROOT/'adapter/dwmapi.dll', Path(owner['after']['path']).with_name('dwmapi.dll')):
            check('deployed artifact '+str(path), sha(retain(path)) == owner['installed_after_sha256'])
        helper = linked(row['helper_build'])
        check('FX frozen helper build', helper['status'] == 'passed' and helper['features'] == ['fx'] and
              len(helper['commands']) == 4 and all(command['exit'] == 0 for command in helper['commands']) and
              'failures=0' in helper['commands'][1]['stdout'])
        for item in helper['sources']+helper['outputs']:
            check('frozen helper '+item['path'], sha(retain(item.get('snapshot', item['path']))) == item['sha256'])
        reads = linked(row['reads']); gate = linked(row['read_gate'])
        check('prior read scope identity', reads['status'] == 'passed' and reads['pid'] == row['pid'] and
              reads['creation_filetime'] == row['creation_filetime'] and gate['status'] == 'passed_raw_playback_read_replay' and
              not gate['pending'] and all(c['passed'] for c in gate['checks']))
        for item in gate['inputs']:
            check('retained prior read input '+item['path'], sha(retain(item['path'])) == item['sha256'])
        expected = copy.deepcopy(reads['baseline']); eq('baseline from file-backed gate', row['baseline'], expected)
        check('11 tracks', len(expected) == len(fixture['tracks']) == 11)
        for i, track in enumerate(fixture['tracks']):
            eq(f'file exact float FX t{i}', expected[i]['mixer']['fxValues'], stored(file_fx(track['mixer']['fxParams'])))
        raw = retain(ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes()
        check('authority SHA', hashlib.sha256(raw).hexdigest() == 'a0e35b6a7c899881ea900e93fa461218679809e101a41a373f17e323d064b1f3')
        for item in row['static_evidence']: linked(item)
        calls = [json.loads(line) for line in retain(live/'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
        eq('raw RPC journal', calls, row['calls'])
        fx_getters = []; bridge_sequence = []; bridge_frees = []; bridge_handles = []
        for call in calls:
            q, response = call['request'], json.loads(call['response'])
            check('RPC success '+str(q['id']), call['http_status'] == 200 and response['id'] == q['id'] and 'error' not in response)
            allowed = {'session.status', 'session.finish', 'bridge.call', 'bridge.free'} | (set() if admission else {'ui.open_project'})
            check('RPC permitted '+q['method'], q['method'] in allowed)
            if q['method'] == 'bridge.call':
                check('official read-only route', q['params']['method'] in {'SV.getProject', 'Project.getTrack', 'Track.getMixer', 'TrackMixer.getFxParams'})
                method = q['params']['method']; bridge_sequence.append(method)
                if method == 'SV.getProject':
                    check('fresh official handle chain', not bridge_handles and q['params']['args'] == [])
                else:
                    check('official receiver handle chain', bool(bridge_handles) and q['params']['handle'] == bridge_handles[-1])
                    check('official argument chain', q['params']['args'] == ([1] if method == 'Project.getTrack' else []))
                if method == 'TrackMixer.getFxParams': fx_getters.append(file_fx(response['result']))
                else: bridge_handles.append(response['result']['__handle__'])
            if q['method'] == 'bridge.free':
                check('bridge handle freed', response['result']['freed'] is True and bool(bridge_handles) and q['params']['handle'] == bridge_handles.pop())
                bridge_frees.append(q['params']['handle'])
        eq('official route complete', bridge_sequence, ['SV.getProject', 'Project.getTrack', 'Track.getMixer', 'TrackMixer.getFxParams']*len(fx_getters))
        check('all official handles freed', not bridge_handles and len(bridge_frees) == 3*len(fx_getters))
        labels = ['baseline', 'full-tree', 'room-one', 'filter-one', 'reverb-one', 'empty-tree', 'readonly-restored'] if admission else None
        if labels is not None: eq('admission steps', [s['label'] for s in row['steps']], labels)
        initial_history = None; desired_official = [expected[0]['mixer']['fxValues']]
        state_expected = copy.deepcopy(expected); current_history = None; tree_count = 0
        history_targets = []; active_wanted = None; action_history = baseline_history = None
        mutation_labels = []
        for step in row['steps']:
            label = step['label']; q, value = read(step['request']), read(step['output'])
            check(label+' raw hashes', sha(step['request']) == step['request_sha256'] and sha(step['output']) == step['output_sha256'])
            check(label+' completed native load/run/unload', step['driver_exit'] == 0 and 'load terminal ' in step['driver_stdout'] and
                  'run terminal 0\n' in step['driver_stdout'] and step['driver_stdout'].endswith('unload terminal 1\n'))
            check(label+' raw status identity GUI', value['pid'] == row['pid'] and value['snapshotValid'] is True and
                  value['guiBefore'] == value['guiAfter'] != value['worker'] and value['setupStatus'] == value['cleanupStatus'] == 0)
            check(label+' fixture request', Path(q['expectedPath']).resolve() == Path(owner['fixture']['copy']).resolve() and
                  Path(q['output']).resolve() == Path(step['output']).resolve() and len(Path(step['request']).read_bytes()) <= 131072)
            check(label+' full captured request', q['extended'] is q['voiceState'] is q['localDatabase'] is True)
            ranges = q['ranges']; observed = value['loadedByteChecks']
            check(label+' bounded range count', 0 < len(ranges) <= 64 and len(ranges) == len(observed))
            addresses = {r['address'] for r in ranges}
            check(label+' required loaded functions', {0x140BA42A0, 0x140B8ED20, 0x140A0B4F0, 0x140C11CF0, 0x140C11B30,
                  0x140F3D2F0, 0x140A287D0, 0x14159B5D8}.issubset(addresses))
            for requested, actual in zip(ranges, observed):
                code = bytes.fromhex(requested['hex']); start = requested['address']-BASE
                check(label+' loaded bytes '+requested['label'], 0 <= start < len(raw) and len(code) > 0 and
                      code == raw[start:start+len(code)] == bytes.fromhex(actual['actualHex']) and actual['match'] is True)
            if initial_history is None: initial_history = history(value['before'])
            if current_history is None: current_history = initial_history
            # Reopen is an explicit between-step controller action before final snapshot.
            if label in ('final-restored', 'failure-restored'): state_expected = copy.deepcopy(expected); current_history = initial_history
            for side in ('before', 'after'):
                check(label+side+' path', Path(value[side]['path']).resolve() == Path(owner['fixture']['copy']).resolve())
                check(label+side+' snapshot session', value[side]['sessionActive'] is (q['explicit'] and side == 'after'))
            eq(label+' before complete model', value['before']['tracks'], state_expected)
            if label not in ('final-restored', 'failure-restored'):
                eq(label+' continuous captured history', history(value['before']), current_history)
            if admission:
                check(label+' read/admit only', q['action'] == ('read' if label in ('baseline', 'readonly-restored') else 'fx'))
                eq(label+' retained before history', history(value['before']), initial_history)
            if q['action'] == 'fx':
                query, info = q['fxWrite'], value['fxWrite']
                if query['mode'] != 'legacy': tree(label, q, value); tree_count += 1
                if query['mode'] == 'admit':
                    check(label+' admission status', admission and value['status'] == 0 and query['values'] == expected[0]['mixer']['fxValues'])
                    masks = {'full-tree': ALL, 'room-one': 1 << 3, 'filter-one': 1 << 10, 'reverb-one': 1 << 22, 'empty-tree': 0}
                    check(label+' intended mask', query['mask'] == masks[label])
                elif query['mode'] == 'legacy':
                    check('legacy unsupported no session', not admission and value['status'] == -6 and info['called'] is True and
                          info['commitsBefore'] == info['commitsAfter'])
                    eq('legacy history no effect', history(value['before']), history(value['after']))
                else:
                    check(label+' invoke mode', not admission and query['mode'] == 'invoke' and value['status'] == 0)
                    mutation_labels.append(label); eq(label+' starts at baseline', value['before']['tracks'], expected)
                    active_wanted = copy.deepcopy(expected)
                    for i, number in enumerate(stored(query['values'])):
                        if query['mask'] & (1 << i): active_wanted[0]['mixer']['fxValues'][i] = number
                    state_expected = active_wanted
                    check(label+' new history cursor', value['after']['history']['cursor'] == value['before']['history']['cursor']+1)
                    baseline_history = history(value['before']); action_history = history(value['after'])
                    check(label+' isolated new transaction', action_history['count'] == action_history['cursor'])
                    for field in ('document', 'manager', 'savedStamp'):
                        check(label+' history stable '+field, action_history[field] == baseline_history[field])
                    check(label+' dirty stamp recorded', action_history['stampMismatch'] is True and
                          action_history['currentStamp'] != action_history['savedStamp'])
                    history_targets = ['undo', 'redo', 'undo']
                    if not a.failed_prefix: desired_official.append(state_expected[0]['mixer']['fxValues'])
            elif q['action'] in ('undo', 'redo'):
                action = q['action']; check(label+' ordered history roundtrip', bool(history_targets) and action == history_targets.pop(0))
                state_expected = copy.deepcopy(expected if action == 'undo' else active_wanted)
                check(label+' actual history cursor', value['after']['history']['cursor'] == value['before']['history']['cursor']+(-1 if action == 'undo' else 1))
                h = copy.deepcopy(action_history)
                h['cursor'] = value['before']['history']['cursor']+(-1 if action == 'undo' else 1)
                if action == 'undo':
                    h['currentStamp'] = baseline_history['currentStamp']; h['stampMismatch'] = baseline_history['stampMismatch']
                eq(label+' exact history action and dirty stamps', history(value['after']), h)
                desired_official.append(state_expected[0]['mixer']['fxValues'])
            else: check(label+' read action', q['action'] == 'read' and value['status'] == 0)
            eq(label+' after complete model', value['after']['tracks'], state_expected)
            if admission: eq(label+' after retained history', history(value['after']), initial_history)
            current_history = history(value['after'])
        check('initial empty history', initial_history['count'] == initial_history['cursor'] == 0)
        eq('final complete model', state_expected, expected)
        check('final empty history', current_history['count'] == current_history['cursor'] == 0)
        eq('official complete FX sequence', fx_getters, desired_official)
        check('tree matrix count', tree_count == (1 if a.failed_prefix else 5 if admission else 6))
        if a.failed_prefix:
            eq('preserved failed prefix', [s['label'] for s in row['steps']], ['baseline', 'legacy-unsupported', 'full-change', 'failure-restored'])
            result['status'] = 'confirmed_tool_counter_expectation_failure_and_restoration'
        elif not admission:
            eq('mutation labels', mutation_labels, ['full-change', 'all-lower', 'all-upper', 'equal-full', 'explicit-sparse', 'empty-noop'])
            check('closed roundtrip', not history_targets and len(row['steps']) == 27)
        if not a.failed_prefix:
            result['status'] = 'passed_raw_fixed_fx_tree_admission' if admission else 'passed_raw_scoped_native_fx_setter_matrix'
    except Exception as exc: result.update(status='failed', failure=repr(exc)); raise
    finally:
        (out/'report.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
        print(json.dumps({'status': result['status'], 'checks': len(result['checks']), 'trees': result['trees']}))


if __name__ == '__main__': main()
