"""Offline consolidation of native bridge business evidence; never invokes the host.

Assertion attribution/integrity is distinct from the bounded secondary semantic
oracles implemented here. This is not an independent simulator of 275 APIs.
"""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import shutil
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]


def decode(text):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Duplicate JSON key: ' + key)
            result[key] = value
        return result
    return json.loads(text, object_pairs_hook=unique,
                      parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))


def load(path):
    return decode(Path(path).read_text('utf-8-sig'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def filetime(started):
    seconds, fraction = started.removesuffix('Z').split('.')
    delta = datetime.fromisoformat(seconds).replace(tzinfo=timezone.utc) - datetime(1601, 1, 1, tzinfo=timezone.utc)
    return (delta.days * 86400 + delta.seconds) * 10000000 + int(fraction.ljust(7, '0'))


def equal(a, b):
    """Exact numeric values, with bool distinct from numbers and no tolerance."""
    if isinstance(a, bool) or isinstance(b, bool):
        return type(a) is type(b) and a == b
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return a == b
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(equal(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    return a == b


class Verifier:
    def __init__(self):
        self.checks, self.files, self.runs, self.natives, self.paths = [], {}, {}, {}, {}
        self.literal_mismatches, self.secondary = [], []

    def check(self, condition, label):
        self.checks.append({'label': label, 'passed': bool(condition)})

    def file(self, reference):
        path = Path(reference['path'])
        actual = sha(path)
        self.check(actual == reference['sha256'], 'file SHA256: ' + str(path))
        self.files[str(path.resolve())] = actual
        return load(path)

    def sources(self, path, run):
        snapshots = {row['path']: row for row in run.get('source_snapshots', [])}
        for original, digest in run.get('sources', {}).items():
            row = snapshots.get(original)
            frozen = Path(row['snapshot']) if row else path.parent / Path(original).name
            if not frozen.is_file():
                shared = [Path(p) for p, value in self.files.items()
                          if value == digest and Path(p).name == Path(original).name]
                if shared:
                    frozen = shared[0]  # Exact immutable copy from an earlier verified input.
            # Historical harnesses copied modules flat; never substitute mutable
            # current files for a missing historical source snapshot.
            self.check(frozen.is_file(), 'frozen source exists: ' + str(frozen))
            if frozen.is_file():
                self.check(sha(frozen) == digest, 'frozen source hash: ' + original)
                self.files[str(frozen.resolve())] = sha(frozen)
        for key in ('ownership', 'baseline', 'fixture_reference', 'failed_run'):
            if isinstance(run.get(key), dict) and {'path', 'sha256'} <= run[key].keys():
                self.file(run[key])
        if 'stdout_sink_evidence' in run:
            self.file(run['stdout_sink_evidence'])
        fixture = run.get('fixture')
        if fixture:
            for key in ('source', 'copy'):
                self.check(sha(fixture[key]) == fixture['sha256'], 'fixture bytes: ' + key)

    def native(self, run):
        helper = None
        if 'helper_build' in run:
            helper = self.file(run['helper_build'])
            self.check(helper['status'] == 'passed', 'strict helper build completed')
            for row in helper['sources']:
                self.check(sha(row['snapshot']) == row['sha256'], 'helper frozen source')
            for row in helper['outputs']:
                self.check(sha(row['path']) == row['sha256'], 'helper binary hash')
            self.check(all(row.get('exit') == 0 for row in helper['commands']), 'helper compiler exits')
        gates = {}
        if 'static_evidence' in run:
            index = self.file(run['static_evidence'])
            pe_path = ROOT / 'captures/synthv-unpacked-fixed.exe'
            self.check(sha(pe_path) == index['input_sha256'], 'original PE SHA256')
            pe = pe_path.read_bytes()
            for entry in index['functions']:
                function = self.file(entry)
                start, end = int(function['va'], 0), int(function['end_va'], 0)
                raw = bytes.fromhex(function['bytes_hex'])
                self.check(start == int(entry['va'], 0) and end == int(entry['end_va'], 0)
                           and len(raw) == end - start > 0, 'whole static boundary: ' + entry['label'])
                self.check(pe[start - 0x140000000:end - 0x140000000] == raw,
                           'whole original PE bytes: ' + entry['label'])
                gates[entry['label']] = raw.hex()
        steps = run.get('native_steps', [])
        if 'native' in run and 'request' in run:
            steps = [dict(label='final', request=run['request']['path'],
                          request_sha256=run['request']['sha256'], native=run['native']['path'],
                          native_sha256=run['native']['sha256'], **run['driver'])]
        observed = {}
        for step in steps:
            request = self.file({'path': step['request'], 'sha256': step['request_sha256']})
            data = self.file({'path': step['native'], 'sha256': step['native_sha256']})
            self.check(step['exit_code'] == 0 and 'run terminal 0\n' in step['stdout']
                       and step['stdout'].endswith('unload terminal 1\n') and not step.get('stderr'),
                       'native terminal load/run/unload: ' + step['label'])
            self.check(data['pid'] == run['pid'] and data['snapshotValid'] is True
                       and [data[k] for k in ('setupStatus', 'status', 'cleanupStatus')] == [0, 0, 0]
                       and data['guiBefore'] == data['guiAfter'] != data['worker'],
                       'native complete GUI snapshot: ' + step['label'])
            argv = step['argv']
            self.check(int(argv[1]) == run['pid'] and int(argv[3]) == run['creation_filetime']
                       and Path(argv[-1]).resolve() == Path(step['request']).resolve()
                       and request.get('expectedPath') == run['fixture']['copy'], 'native exact owner/fixture/request admission')
            if helper:
                outputs = {Path(row['path']).suffix: row for row in helper['outputs']}
                self.check(sha(argv[0]) == outputs['.exe']['sha256'] and sha(argv[4]) == outputs['.dll']['sha256'], 'native driver uses frozen helper artifacts')
            expected = request['ranges']
            self.check(0 < len(expected) <= 64 and len(expected) == len(data['loadedByteChecks']),
                       'all native immutable ranges present')
            for actual, wanted in zip(data['loadedByteChecks'], expected):
                self.check(actual['label'] == wanted['label'] and actual['match'] is True
                           and actual['actualHex'] == wanted['hex'] == gates.get(wanted['label']),
                           'loaded whole function: ' + wanted['label'])
            observed[step['label']] = data
        return observed

    def rpc(self, run):
        ids, model, cursors, records = set(), set(), {}, []
        def owners(value):
            if isinstance(value, dict):
                if '__handle__' in value and set(value) <= {'__handle__', '__type__'}:
                    self.check(type(value['__handle__']) is int, 'model token integer')
                    model.add(value['__handle__'])
                else:
                    for child in value.values():
                        owners(child)
            elif isinstance(value, list):
                for child in value:
                    owners(child)
        for i, row in enumerate(run.get('calls', [])):
            q = row['request']
            self.check(type(q['id']) is int and q['id'] not in ids, 'request unique integer ID')
            ids.add(q['id'])
            if 'request_text' in row:
                self.check(equal(decode(row['request_text']), q), 'raw request text matches retained request')
            self.check(row.get('http_status') == 200 and isinstance(row.get('response'), str), 'complete raw HTTP response')
            response = decode(row['response'])
            self.check(response.get('jsonrpc') == '2.0' and type(response.get('id')) is int
                       and response['id'] == q['id'] and (('result' in response) != ('error' in response)),
                       'JSON-RPC response frame and exact ID')
            p, op = q.get('params', {}), q['method']
            if 'error' in response:
                self.check(type(response['error'].get('code')) is int, 'typed RPC error')
                continue
            value = response['result']
            if op == 'bridge.call':
                item = {'method': p['method'], 'args': p.get('args', []), 'receiver': p.get('handle'),
                        'row': i, 'response': value, 'complete': False}
                records.append(item)
                if isinstance(value, dict) and set(value) == {'__result__'}:
                    cursors[value['__result__']] = item
                else:
                    item.update(value=value, complete=True)
                    owners(value)
            elif op == 'bridge.result.read':
                owners(value.get('value'))
                item = cursors.get(p['handle'])
                if item is not None and not p.get('path'):
                    if 'count' in value:
                        offset, page = value['offset'], value['value']
                        if offset == 0:
                            item['value'] = []
                        self.check(offset == len(item.get('value', [])) and isinstance(page, list), 'contiguous retained array page')
                        item['value'].extend(page)
                        item['complete'] = len(item['value']) == value['count']
                    else:
                        item.update(value=value['value'], complete=True)
            elif op == 'bridge.result.free':
                cursors.pop(p['handle'], None)
            elif op == 'bridge.callback.create':
                owners(value)
            elif op == 'bridge.free':
                self.check(value.get('freed') is True, 'published model owner released exactly once')
                model.discard(p['handle'])
        self.check(not model and not cursors, 'raw replay has no unreleased model/result owners')
        self.check(not run.get('remaining_owners') and not run.get('remaining_results'), 'retained owner lists empty')
        return records

    def run(self, role, path):
        path = Path(path).resolve()
        run = self.file({'path': str(path), 'sha256': sha(path)})
        self.sources(path, run)
        self.runs[role] = run
        self.paths[role] = path
        self.natives[role] = self.native(run)
        records = self.rpc(run)
        run['_records'] = records
        if role != 'full':
            self.check(run.get('pending_remote_completion') is False, 'no unknown pending operation: ' + role)
        self.check(run.get('restart_permitted', False) is False and run.get('fixture_unchanged') is True,
                   'no restart and source fixture unchanged: ' + role)
        if 'alive' in run:
            self.check(run['alive'] is True and run['exit_code'] is None
                       and run['final_identity'] == run['identity']
                       and run['final_identity']['pid'] == run['pid']
                       # The identity RPC formats process start at microsecond
                       # precision; retain exact 100ns FILETIME from admission.
                       and filetime(run['identity']['started']) // 10 == run['creation_filetime'] // 10,
                       'same identity RPC and admitted FILETIME microsecond: ' + role)
            owner = self.file(run['ownership'])
            self.check(owner['new_pid'] == run['pid'] and owner['after_spawn'] == run['identity']
                       and owner['installed_after_sha256'] == run['adapter_sha256'],
                       'retained owner PID/start identity and adapter bytes: ' + role)
        return run

    def cache_oracle(self, full):
        ready = [n['computedCache'] for key, n in self.natives['full'].items()
                 if key.startswith('computed-cache-poll-') and n['computedCache'].get('present')]
        self.check(bool(ready), 'nonempty completed computed cache observation')
        cache = ready[-1]
        self.check(cache['stable'] is True and bool(cache['records']), 'stable nonempty cache')
        def raw(row, size):
            data = bytes.fromhex(row['rawHex'])
            self.check(len(data) == size and row['rawHex'] == row['readbackHex'], 'cache full bytes and readback')
            return data
        def text(row, key):
            data = bytes.fromhex(row[key + 'Utf8Hex'])
            self.check(data.endswith(b'\0') and b'\0' not in data[:-1], 'cache exact UTF8 terminator')
            value = data[:-1].decode('utf-8')
            self.check(value == row[key], 'cache UTF8 formatter agrees with raw bytes')
            return value
        def number(data, offset, fmt):
            value = struct.unpack_from(fmt, data, offset)[0]
            self.check(math.isnan(value) or math.isfinite(value), 'cache finite value or official VOID NaN')
            return None if math.isnan(value) else value
        attributes, phonemes = [], []
        for row in cache['records']:
            data = raw(row, 176)
            self.check(struct.unpack_from('<ii', data, 168) == (1, 1), 'both cache completion conditions')
            self.check(struct.unpack_from('<i', data, 148)[0] == len(row['variants']) > 0, 'cache variant count')
            variant = row['variants'][0]
            vr = raw(variant, 40)
            self.check(struct.unpack_from('<i', vr, 36)[0] == len(variant['phonemes']) > 0, 'first variant nonempty phonemes')
            phones = []
            for phone in variant['phonemes']:
                pr = raw(phone, 40)
                phones.append({'symbol': text(phone, 'symbol'), 'language': text(phone, 'language'),
                               'activity': number(pr, 24, '<d'), 'position': number(pr, 32, '<d')})
            attributes.append({'accent': text(variant, 'accent'), 'rapTone': number(data, 128, '<f'),
                               'rapIntonation': number(data, 132, '<f'), 'phonemes': phones})
            phonemes.append(' '.join(p['symbol'] for p in phones))
        for name, expected in [('SV.getComputedAttributesForGroup', attributes), ('SV.getPhonemesForGroup', phonemes)]:
            actual = [r['value'] for r in full['_records'] if r['method'] == name and r['complete']]
            self.check(any(equal(value, expected) for value in actual), 'secondary raw-cache byte oracle: ' + name)
        after = self.natives['full']['computed-cache-after-bridge']['computedCache']
        self.check(equal(cache, after), 'complete raw cache preserved across bridge reads')
        pitch_records = [r for r in full['_records'] if r['method'] == 'SV.getComputedPitchForGroup' and r['complete']]
        for kind, count in [('voiced', 17), ('void', 3)]:
            native = self.natives['full']['computed-c-sampler-' + kind]['f0']
            samples = native['samples']
            expected = [x['pitch'] if x['hasVoice'] else None for x in samples]
            matching = [r for r in pitch_records if len(r['value']) == count]
            self.check(native['status'] == 0 and native['count'] == len(samples) == count
                       and all(x['hasVoice'] is (kind == 'voiced') for x in samples), 'actual C sampler ' + kind)
            self.check(any(equal([None if x is None else struct.unpack('<f', struct.pack('<f', x))[0]
                                  for x in r['value']], expected)
                           and [x['blick'] for x in samples] == [r['args'][1] + i * r['args'][2] for i in range(count)]
                           for r in matching), 'C sampler / official route float32 and exact coordinates: ' + kind)
        self.secondary.append('Stable raw computed-cache bytes, first variant UTF8/float projection; C F0 voiced17/VOID3 parity (not acoustic-quality independence)')

    def metadata_oracle(self, run):
        state, count = {}, 0
        for row in run['_records']:
            if not row['complete'] or '.' not in row['method']:
                continue
            method, handle, args = row['method'].split('.')[-1], row['receiver'], row['args']
            if method == 'clearScriptData':
                state[handle] = {}
                self.check(row['value'] is None, 'metadata clear official VOID')
            elif method == 'setScriptData':
                state.setdefault(handle, {})[args[0]] = args[1]
                self.check(row['value'] is None, 'metadata set official VOID')
            elif handle in state:
                if method == 'removeScriptData':
                    state[handle].pop(args[0], None)
                    self.check(row['value'] is None, 'metadata remove official VOID')
                elif method == 'getScriptData':
                    self.check(equal(row['value'], state[handle].get(args[0])), 'secondary exact explicit recursive metadata readback')
                    count += 1
                elif method == 'hasScriptData':
                    self.check(type(row['value']) is bool and row['value'] == (args[0] in state[handle]),
                               'secondary metadata membership distinct from null/false value')
                    count += 1
        self.check(count > 0, 'metadata input/state oracle exercised')
        self.secondary.append('Metadata explicit set/remove/clear state, recursive values and membership (same published receiver token)')

    def print_oracle(self, run):
        native = self.natives['print-live']
        before = native['business-print-before']['after']
        after = native['business-print-after']['before']
        def console(snapshot):
            value = snapshot['consoleRead']
            self.check(all(value.get(k) is True for k in ('modeSuccess', 'screenSuccess', 'boundsValid', 'headerStable', 'readComplete'))
                       and value['fileType'] == 2 and value['mode'] & 1 and not value['clippedWidth'], 'native complete processed console buffer')
            self.check(value['readHandleClosed'] is True and value['readHandleCloseError'] == 0
                       and value['readHandle'] != value['handle'], 'ephemeral read-only console handle closed; host write handle preserved')
            raw = bytes.fromhex(value['infoHex'])
            info = struct.unpack('<hhhhHhhhhhh', raw)
            self.check(list(info[:4]) == [value[k] for k in ('width', 'height', 'cursorX', 'cursorY')], 'WinAPI raw console dimensions/cursor')
            rows = {}
            for row in value['tailRows']:
                raw = bytes.fromhex(row['utf16Hex'])
                text = raw.decode('utf-16-le')
                self.check(row['success'] is True and row['error'] == 0
                           and len(raw) == 2 * row['count'] == 2 * value['columnsRead']
                           and row['text'] == text and row['y'] not in rows, 'complete raw UTF16 console row')
                rows[row['y']] = text
            return value, rows
        b, old = console(before)
        a, new = console(after)
        # Both sides of each helper operation own and close their own read handle.
        console(native['business-print-before']['before'])
        console(native['business-print-after']['after'])
        sink = self.file(run['stdout_sink_evidence'])
        self.check(b['handle'] == a['handle'] == sink['before']['handle']
                   and sink['before']['handle'] == sink['after']['handle'], 'console oracle bound to actual stable native ostream FILE handle')
        calls = [r for r in run['_records'] if r['method'] == 'SV.print']
        self.check(len(calls) == 1 and calls[0]['complete'] and calls[0]['value'] is None, 'exactly one native print / official VOID')
        marker = calls[0]['args'][0]
        x, y = b['cursorX'], b['cursorY']
        self.check(len(calls[0]['args']) == 1 and isinstance(marker, str) and marker.isascii()
                   and marker.startswith('SV2_BIZ_') and all(marker not in text for text in old.values()), 'fresh literal print input absent before call')
        self.check(x + len(marker) < b['width'] and y + 1 < b['height'], 'print fits without wrapping or scrolling')
        self.check(a['handle'] == b['handle'] and a['width'] == b['width'] and a['height'] == b['height']
                   and [a['cursorX'], a['cursorY']] == [0, y + 1]
                   and new[y] == old[y][:x] + marker + old[y][x + len(marker):], 'secondary exact native console text delivery and newline')
        self.check(all(old[k] == new[k] for k in old.keys() & new.keys() - {y}), 'print preserves surrounding console rows')
        self.check(all(equal(before[k], after[k]) for k in ('tracks', 'timeaxis', 'current', 'history')), 'print preserves full model/timeaxis/current/history')
        self.secondary.append('One actual SV.print input vs native Windows console UTF16 bytes/cursor; no redirect or input')

    def completion_data_oracle(self, role):
        run = self.runs[role]
        stores = [r for r in run['_records'] if r['complete'] and r['method'].endswith('.setScriptData')
                  and len(r['args']) == 2 and isinstance(r['args'][1], dict)
                  and r['args'][1].get('pendingRemoteCompletion') is True
                  and isinstance(r['args'][1].get('nested'), dict)
                  and r['args'][1]['nested'].get('pending_remote_completion') is True]
        self.check(bool(stores), 'actual successful ordinary completion-word business input: ' + role)
        for store in stores:
            getter = store['method'].replace('.setScriptData', '.getScriptData')
            self.check(store['value'] is None and any(r['method'] == getter and r['receiver'] == store['receiver']
                       and r['row'] > store['row'] and r['args'] == [store['args'][0]] and r['complete']
                       and equal(r['value'], store['args'][1]) for r in run['_records']),
                       'successful ordinary flags round-trip without pending latch: ' + role)
        self.check(run['pending_remote_completion'] is False and not run.get('remaining_owners') and not run.get('remaining_results'),
                   'completion-word test leaves transport resolved and owners released: ' + role)
        self.secondary.append('Successful metadata completion-word flags are ordinary recursive data: ' + role)

    def finish_oracle(self, role):
        before = self.natives[role]['focused-finish-before']['before']['businessState']
        after = self.natives[role]['business-immediate-finish']['before']['businessState']
        self.check(before['sdkActive'] is True and after['environment'] == before['environment']
                   and after['finished'] is True and after['sdkActive'] is False
                   and after['commitCount'] == before['commitCount'] + 1,
                   'secondary immediate finish flag/observer/commit oracle: ' + role)
        self.check(any(r['method'] == 'SV.finish' and r['complete'] and r['value'] is None
                       for r in self.runs[role]['_records']), 'actual native finish request VOID: ' + role)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('full', 'recovery', 'focused', 'native-final', 'typescript-live', 'codec-replay', 'print-live', 'client-live'):
        parser.add_argument('--' + name, type=Path, required=name in ('full', 'recovery', 'focused'))
    parser.add_argument('--corrected', type=Path, action='append', default=[])
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    shutil.copyfile(__file__, args.out / Path(__file__).name)
    v = Verifier()
    result = {'status': 'incomplete', 'limits': [
        'Chosen-case assertion attribution and raw integrity do not independently simulate all 275 methods.',
        'Only explicitly listed secondary semantic oracles are independently recomputed.',
        'Original failed reports and mismatched mutable assertion snapshots remain retained.'], 'inputs': {}}
    try:
        manifest_path = ROOT / 'sdk/contracts/native_methods.json'
        manifest = v.file({'path': str(manifest_path), 'sha256': sha(manifest_path)})
        names = set(manifest['methods'])
        v.check(len(names) == 275 and manifest['scope']['methods'] == 275, 'canonical exact native-only 275 names')
        for role in ('full', 'recovery', 'focused'):
            v.run(role, getattr(args, role))
            result['inputs'][role] = {'path': str(getattr(args, role).resolve()), 'sha256': sha(getattr(args, role))}
        full, recovery, focused = (v.runs[k] for k in ('full', 'recovery', 'focused'))
        for i, path in enumerate(args.corrected):
            v.run('corrected-' + str(i), path)
            result['inputs']['corrected-' + str(i)] = {'path': str(path.resolve()), 'sha256': sha(path)}
        business = [full, focused] + [v.runs['corrected-' + str(i)] for i in range(len(args.corrected))]
        if args.print_live:
            print_run = v.run('print-live', args.print_live)
            business.append(print_run)
            v.print_oracle(print_run)
        if args.client_live:
            business.append(v.run('client-live', args.client_live))
            v.completion_data_oracle('client-live')
            v.finish_oracle('client-live')
        identity = {(r['pid'], r['creation_filetime'], r['adapter_sha256']) for r in v.runs.values()}
        v.check(len(identity) == 1, 'same exact PID/creation/DLL across evidence')
        v.check(all(p['status'] == 'completed' for p in full['phases'])
                and {p['phase'] for p in full['phases']} == {'note', 'curves', 'structure', 'globals', 'computed'}, 'all five full domains completed')
        last = full['calls'][-1]
        v.check(last['request']['method'] == 'session.finish' and json.loads(last['response'])['result']['ok'] is False
                and 'Invalid session.finish response' in full['failure'], 'full failure is retained known synchronous finish refusal')
        v.check(Path(recovery['failed_run']['path']).resolve() == args.full.resolve(), 'recovery binds exact failed full run')
        v.check(recovery['pending_remote_completion'] is False and recovery['native_reopened'] is True
                and json.loads(recovery['calls'][-1]['response'])['result']['active'] is False, 'known refusal resolved, reopened and inactive')
        v.check(focused['pending_remote_completion'] is False and focused['owners_released'] is True
                and focused['native_reopened'] is True, 'focused scopes cleaned and reopened')
        cases = [c['method'] for p in focused['phases'] if p['phase'] == 'identity' and p['status'] == 'completed'
                 for c in p['result']['cases']]
        required_identity = {'TimeAxis.clone', 'RetakeList.getParent', 'TrackMixer.getParent', 'NoteGroup.clone', 'Track.clone'}
        v.check(set(cases) == required_identity and len(cases) == 5, 'all five focused identity cases explicitly present')
        for method in required_identity:
            v.check(any(r['method'] == method and r['complete'] for r in focused['_records']), 'focused actual native identity request: ' + method)
        v.finish_oracle('focused')
        v.secondary.append('Immediate native finish flag, same environment and exactly one observer commit')
        loop = v.natives['full']['business-playback-looping']['before']['businessState']
        v.check(loop['loopEnabled'] == 1 and loop['loopBeginBlick'] == 0 and loop['loopEndBlick'] == 705600000
                and any(r['method'] == 'PlaybackControl.loop' and r['args'] == [0, .25] for r in full['_records']), 'secondary raw minimum-quarter loop range')
        v.secondary.append('Playback loop(0,.25): raw begin0/end705600000/loop flag1')
        os_version = full['independent_os_version']
        v.check(os_version['major'] == 10 and os_version['minor'] == 0 and os_version['platform'] == 2,
                'captured independent Windows version takes verified host name branch')
        state = v.natives['full']['business-initial']['before']['businessState']
        language = bytes.fromhex(state['languageUtf8Hex'])
        v.check(language.endswith(b'\0') and b'\0' not in language[:-1], 'raw configuration language UTF8')
        expected_info = {'hostName': 'Synthesizer V Studio 2 Pro', 'hostVersion': '2.2.1',
                         'hostVersionNumber': 131585, 'osType': 'Windows',
                         'osName': 'Windows 11' if os_version['build'] >= 22000 else 'Windows 10',
                         'languageCode': language[:-1].decode('utf-8')}
        v.check(any(r['method'] == 'SV.getHostInfo' and r['complete'] and equal(r['value'], expected_info)
                    for r in full['_records']), 'secondary complete6 hostInfo PE constants/raw config/OS branch')
        v.secondary.append('HostInfo6 fields from PE constants, native raw preference UTF8 and captured independent OS version branch')
        v.cache_oracle(full)
        v.metadata_oracle(full)
        fixture = json.loads(Path(full['fixture']['source']).read_text('utf-8-sig').rstrip('\0'))
        groups = [g for g in fixture['library'] if g['uuid'] == '6c9b52ac-793e-41c3-91f3-65841d485a9f']
        curves = [c for g in groups for c in g['pitchControls'] if c['type'] == 'curve' and len(c.get('points', [])) == 416]
        v.check(len(curves) == 1, 'fixture independently selects unique nonempty208 Curve')
        flat = curves[0]['points']
        points = [[flat[i], struct.unpack('<f', struct.pack('<f', flat[i + 1]))[0]] for i in range(0, len(flat), 2)]
        complete_curves = [r['value'] for r in full['_records'] if r['method'] == 'PitchControlCurve.getPoints' and r['complete']]
        v.check(sum(equal(value, points) for value in complete_curves) >= 2, 'secondary full208 source/copy/source-preservation file oracle')
        v.secondary.append('Unique file Curve208 pairs projected exactly to float32, complete retained pages compared')
        invalid = set()
        dimensions = defaultdict(set)
        attribution = []
        for index, run in enumerate(business):
            bad = set()
            for i, row in enumerate(run.get('business_assertions', [])):
                if row['method'] not in names or row.get('passed') is not True or not equal(row['actual'], row['expected']):
                    bad.add(row['method'])
                    v.literal_mismatches.append({'run': index, 'row': i, 'method': row['method'], 'label': row['label']})
            if index == 0:
                invalid |= bad
            else:
                v.check(not bad, 'replacement/focused frozen literal assertions agree')
            for row in run.get('business_assertions', []):
                if row['method'] not in bad and row['method'] in names and row.get('passed') is True:
                    dimensions[row['method']].add(row['dimension'])
            for i, row in enumerate(run.get('business_assertions', [])):
                if row['method'] not in bad and row['method'] in names and row.get('passed') is True:
                    attribution.append({'business_input': index, 'row': i, 'method': row['method'],
                                        'dimension': row['dimension'], 'label': row['label']})
            if index >= 2:
                invalid -= {row['method'] for row in run.get('business_assertions', []) if row['method'] not in bad}
        successful = {r['method'] for run in business for r in run['_records']}
        v.check(names <= successful, 'all275 actual successful native requests independently derived')
        v.check(successful <= names, 'business native requests stay within canonical non-UI275 scope')
        remaining = {}
        for name, spec in manifest['methods'].items():
            needed = {'return_value'} | ({'effect'} if spec['cases'][0].get('effects') is not None else set())
            if not needed <= dimensions[name] or name in invalid:
                remaining[name] = {'missing_dimensions': sorted(needed - dimensions[name]), 'invalid_old_assertion_requires_replacement': name in invalid}
        result['chosen_cases'] = {'canonical': 275, 'successful_native_methods': sorted(names & successful),
                                  'remaining': remaining, 'dimensions': {k: sorted(val) for k, val in dimensions.items()}}
        result['assertion_integrity_attribution'] = attribution
        result['business_input_order'] = [str(v.paths[role]) for role, run in v.runs.items() if any(run is item for item in business)]
        result['missing_inputs'] = [name for name in ('native_final', 'typescript_live', 'codec_replay', 'print_live') if getattr(args, name) is None]
        # Additional terminal/codec/print schemas are intentionally checked here,
        # rather than treating a producer's status string as sufficient proof.
        if args.native_final:
            final = v.run('native-final', args.native_final)
            base = v.file(final['baseline'])
            base_native = v.file(base['native'])
            v.check(equal(base['before'], base_native['before']) and equal(base['after'], base_native['after']),
                    'baseline copied state equals original hashed native artifact')
            for side in ('before', 'after'):
                v.check(equal(final[side], v.natives['native-final']['final'][side]), 'final copied state equals hashed native artifact: ' + side)
                v.check(all(equal(final[side][k], base['before'][k]) for k in ('path', 'tracks', 'timeaxis', 'current')), 'native final four-field complete fixture restore: ' + side)
                v.check(final[side]['history']['count'] == final[side]['history']['cursor'] == 0
                        and final[side]['history']['stampMismatch'] is False, 'native final clean history: ' + side)
            v.check(final['restored'] is True and final['pending_remote_completion'] is False
                    and final['final_session']['active'] is False, 'native final inactive/restored')
        if args.typescript_live:
            ts = v.run('typescript-live', args.typescript_live)
            v.check(ts['child']['exit_code'] == 0 and ts['pending_remote_completion'] is False and ts['owners_released'] is True, 'real TypeScript process and cleanup')
            child_report = v.file(ts['client_report'])
            v.check(len(child_report['checks']) == ts['client_checks'] and all(c['passed'] is True for c in child_report['checks']), 'retained TypeScript chosen checks and count')
            ts_curves = [r['value'] for r in ts['_records'] if r['method'] == 'PitchControlCurve.getPoints' and r['complete']]
            v.check(any(equal(value, points) for value in ts_curves), 'real TypeScript full208 file oracle')
            v.check(any(r['method'] == 'SV.finish' and r['complete'] and r['value'] is None for r in ts['_records'])
                    and decode(ts['calls'][-1]['response'])['result']['active'] is False, 'TypeScript actual native finish and inactive cleanup')
            v.metadata_oracle(ts)
            if args.client_live:
                v.completion_data_oracle('typescript-live')
        if args.codec_replay:
            codec = v.file({'path': str(args.codec_replay), 'sha256': sha(args.codec_replay)})
            for row in codec['inputs']:
                v.file(row)
            for row in codec['codec'].values():
                v.check(sha(row['snapshot']) == row['sha256'], 'retained actual TypeScript codec source/runtime hash')
            codec_inputs = {}
            for frame in codec['frames']:
                if frame['report'] not in codec_inputs:
                    codec_inputs[frame['report']] = load(frame['report'])
                source = codec_inputs[frame['report']]['calls'][frame['row']]['response']
                v.check(source == frame['raw_response'] and hashlib.sha256(source.encode()).hexdigest() == frame['raw_utf8_sha256']
                        and hashlib.sha256(frame['reencoded_response'].encode()).hexdigest() == frame['reencoded_utf8_sha256']
                        and equal(json.loads(source), json.loads(frame['reencoded_response']))
                        and equal(json.loads(source), frame['decoded_response']), 'independent complete codec tree/int64 replay')
        v.check(len({(r['pid'], r['creation_filetime'], r['adapter_sha256']) for r in v.runs.values()}) == 1,
                'all final/TypeScript/print roles use same exact host and adapter')
        for role, run in v.runs.items():
            result['inputs'][role] = {'path': str(v.paths[role]), 'sha256': sha(v.paths[role]),
                                     'rpc_frames': len(run.get('calls', []))}
        result['status'] = ('failed_bridge_business_evidence' if any(not c['passed'] for c in v.checks)
                            else 'partial_bridge_business_evidence' if remaining or result['missing_inputs']
                            else 'passed_bridge_business_evidence')
    except Exception as error:
        result.update(status='failed_bridge_business_evidence', error=repr(error))
    result.update(checks=v.checks, files=v.files, literal_mismatches=v.literal_mismatches,
                  secondary_semantic_oracles=v.secondary)
    (args.out / 'report.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': result['status'], 'checks': len(v.checks), 'failed_checks': sum(not c['passed'] for c in v.checks),
                      'report': str(args.out / 'report.json'), 'error': result.get('error')}))
    return 1 if result['status'].startswith('failed') else 0


if __name__ == '__main__':
    sys.exit(main())
