"""Exact-owned actual C Mixer/Track scalar setters; no hooks or model writes.

Retains complete requests/results, verifies the file oracle before mutation,
and restores model content and read-created sessions. Never retries a native
call whose remote run/unload has not been observed terminal.
"""
import argparse
import copy
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import shutil
import struct
import subprocess

import probe_track_removal_native as transport
from probe_track_retention import equal, fx_values, resolved_database
from revalidate_live_readonly import snapshot

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/mixer-setters-v1'
FIELDS = ('gainDecibel', 'pan', 'mute', 'solo', 'bounced')

def load(path): return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path): return transport.reads.sha(Path(path))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--owned-report', type=Path, required=True)
    p.add_argument('--helpers', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--boolean-continuation', action='store_true',
                   help='Sample only: direct forward/reverse mute/solo writes in explicit sessions, then six history steps')
    a = p.parse_args()
    out = a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True)
    shutil.copyfile(__file__, out/'tool.py')
    report = {'status': 'incomplete', 'utc': datetime.now(timezone.utc).isoformat(),
              'mode': 'boolean_continuation' if a.boolean_continuation else 'matrix',
              'checks': [], 'calls': [], 'steps': [], 'cases': [],
              'counts': {'changes': 0, 'equal': 0, 'history': 0, 'refusals': 0},
              'limits': ['Build131585 sample/FX-only derivative, borrowed live model lifetime held by project.',
                         'No live pending snapshot manufacture, arbitrary stale/foreign pointers, audio or per-atomic ownership trace.',
                         'History/title/session observations do not individually trace every observer or repaint callback.']}
    process = owner = baseline = fixture_path = current_path = fixture = None
    pending = admitted = mutated = False
    ranges = []
    def save(): (out/'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    def check(label, actual, wanted):
        passed = equal(actual, wanted)
        report['checks'].append({'label': label, 'passed': passed})
        if not passed:
            report['difference'] = {'label': label, 'actual': actual, 'expected': wanted}
            save()
            raise AssertionError(label)
    def rpc(method, params=None):
        if process and process.state() != (True, None): raise RuntimeError('Exact host is not live')
        q = {'jsonrpc': '2.0', 'id': len(report['calls'])+1, 'method': method, 'params': params or {}}
        row = {'request': q}
        report['calls'].append(row)
        conn = http.client.HTTPConnection('127.0.0.1', 28765, timeout=60 if method == 'ui.open_project' else 5)
        try:
            conn.request('POST', '/', json.dumps(q, allow_nan=False).encode('utf-8'), {'Content-Type': 'application/json'})
            response = conn.getresponse()
            raw = response.read(65537)
            row.update(http_status=response.status, response=raw.decode('utf-8'))
            value = json.loads(raw)
            check('RPC envelope '+method, response.status == 200 and len(raw) <= 65536 and value.get('id') == q['id'] and 'error' not in value, True)
            return value['result']
        except Exception as error: row['failure'] = repr(error); raise
        finally:
            conn.close()
            with (out/'rpc.jsonl').open('a', encoding='utf-8') as log: log.write(json.dumps(row, ensure_ascii=False)+'\n')
    def finish(label):
        if rpc('session.status')['active']: check(label+' finish', rpc('session.finish')['ok'], True)
        check(label+' inactive', rpc('session.status')['active'], False)
    def native(action, label, query=None, explicit=False, status=0):
        nonlocal pending
        check(label+' exact identity', snapshot(), owner['after'])
        finish(label+' before')
        n = len(report['steps'])
        request, target = out/f'{n:03d}-request.json', out/f'{n:03d}-native.json'
        q = {'action': action, 'argument': 'project', 'index': 0, 'explicit': explicit,
             'extended': True, 'voiceState': True, 'localDatabase': True,
             'expectedPath': str(current_path), 'output': str(target), 'ranges': ranges}
        if query is not None: q['mixerWrite'] = query
        request.write_text(json.dumps(q, ensure_ascii=False)+'\n', encoding='utf-8')
        row = {'label': label, 'request': str(request), 'request_sha256': sha(request),
               'expected_status': status, 'rpc_cursor': len(report['calls'])}
        report['steps'].append(row)
        pending = True
        save()
        run = subprocess.run([str(helpers/'probe_track_removal_native.exe'), str(report['pid']), str(process.path),
                              str(report['creation_filetime']), str(helpers/'probe_track_removal_native.dll'), str(request)],
                             capture_output=True, text=True, encoding='utf-8', timeout=110)
        row.update(driver_exit=run.returncode, driver_stdout=run.stdout, driver_stderr=run.stderr)
        if 'run terminal ' in run.stdout and run.stdout.endswith('unload terminal 1\n'): pending = False
        check(label+' run/unload', not pending and run.returncode == 0 and 'run terminal 0\n' in run.stdout, True)
        value = load(target)
        row.update(output=str(target), output_sha256=sha(target))
        check(label+' GUI/status', [value['pid'], value['guiBefore'] == value['guiAfter'] != value['worker'],
                                   value['snapshotValid'], value['setupStatus'], value['status'], value['cleanupStatus']],
                                  [report['pid'], True, True, 0, status, 0])
        check(label+' loaded range count', len(value['loadedByteChecks']), len(ranges))
        for actual, source in zip(value['loadedByteChecks'], ranges):
            check(label+' loaded '+source['label'], [actual['match'], actual['actualHex']], [True, source['hex']])
        if action == 'mixer': check(label+' explicit retention', value['mixerWrite']['activeAfterCall'], explicit)
        if action in ('undo', 'redo'):
            check(label+' history cursor', value['after']['history']['cursor']-value['before']['history']['cursor'], -1 if action == 'undo' else 1)
            report['counts']['history'] += 1
        finish(label+' after')
        save()
        return value
    def normalized(tracks):
        result = copy.deepcopy(tracks)
        for i, track in enumerate(result): track['refs'][0]['uuid'] = fixture['tracks'][i]['mainGroup']['uuid']
        return result
    def state(label, value, updates=None):
        expected = copy.deepcopy(baseline)
        for t, field, number in updates or []: expected[t]['mixer'][field] = number
        check(label+' complete captured content', normalized(value['tracks']), normalized(expected))
    def history(value):
        # The title can repaint asynchronously between snapshots. Keep it in
        # raw evidence; transaction identity/cursor are the history oracle.
        return {k: v for k, v in value['history'].items() if k != 'windowTitle'}
    def call(method, handle=None, values=None):
        q = {'method': method, 'args': values or []}
        if handle is not None: q['handle'] = handle
        return rpc('bridge.call', q)
    def obj(method, handle=None, values=None): return call(method, handle, values)['__handle__']
    def free(handle): rpc('bridge.free', {'handle': handle})
    def official_scalars(t, updates=None):
        expected = copy.deepcopy(baseline[t]['mixer'])
        for ti, field, value in updates or []:
            if ti == t: expected[field] = value
        ph = obj('getProject'); th = mh = None
        try:
            th = obj('getTrack', ph, [t+1]); mh = obj('getMixer', th)
            for field, method in zip(FIELDS, ('getGainDecibel', 'getPan', 'isMuted', 'isSolo', 'isBounced')):
                check('official '+field, call(method, th if field == 'bounced' else mh), expected[field])
            check('official FX preservation', fx_values(call('getFxParams', mh)), expected['fxValues'])
        finally:
            for h in (mh, th, ph):
                if h is not None: free(h)
    def group_content(handle, saved, label):
        check(label+' name', call('getName', handle), saved.get('name', ''))
        check(label+' count', call('getNumNotes', handle), len(saved['notes']))
        for i, note in enumerate(saved['notes']):
            nh = obj('getNote', handle, [i+1])
            try: actual = call('getAttributes', nh)
            finally: free(nh)
            expected = copy.deepcopy(note.get('attributes', {}))
            expected.setdefault('phonemes', []); expected.setdefault('languageOverride', ''); expected.setdefault('phonesetOverride', '')
            for phoneme in expected['phonemes']:
                if 'alt' in phoneme: check(label+' file alt only', phoneme.pop('alt'), 0)
            check(label+f' note{i} attributes', actual, expected)
        for name, curve in saved['parameters'].items():
            ah = obj('getParameter', handle, [name])
            try:
                check(label+'/'+name+' points', call('getAllPoints', ah), list(map(list, zip(curve['points'][::2], curve['points'][1::2]))))
                check(label+'/'+name+' type/mode', [call('getType', ah), call('getInterpolationMethod', ah)], [name, curve['mode']])
            finally: free(ah)
    def full_official(label):
        first = len(report['calls']); ph = obj('getProject')
        try:
            library = {g['uuid']: g for g in fixture['library']}
            check(label+' library count', call('getNumNoteGroupsInLibrary', ph), len(library))
            seen = set()
            for i in range(len(library)):
                gh = obj('getNoteGroup', ph, [i+1])
                try:
                    uuid = call('getUUID', gh)
                    check(label+' unique UUID', uuid in library and uuid not in seen, True)
                    seen.add(uuid); group_content(gh, library[uuid], label+'/'+uuid)
                finally: free(gh)
            for t, saved in enumerate(fixture['tracks']):
                official_scalars(t)
                th = obj('getTrack', ph, [t+1])
                try:
                    for j, ref in enumerate([saved['mainRef']]+saved['groups']):
                        rh = obj('getGroupReference', th, [j+1]); gh = None
                        try:
                            check(label+f' t{t}/r{j} voice unchanged', call('getVoice', rh), visible_voices[t][j]) if visible_voices is not None else None
                            gh = obj('getTarget', rh)
                            if j == 0: group_content(gh, saved['mainGroup'], label+f'/t{t}/main')
                            else: check(label+' reference target', call('getUUID', gh), ref['groupID'])
                        finally:
                            if gh is not None: free(gh)
                            free(rh)
                finally: free(th)
        finally: free(ph)
        report.setdefault('official_passes', []).append({'label': label, 'rpc_begin': first, 'rpc_end': len(report['calls'])})
        save(); print(label+' full official reads passed', flush=True)
    def voices():
        result = []; ph = obj('getProject')
        try:
            for t, saved in enumerate(fixture['tracks']):
                th = obj('getTrack', ph, [t+1]); row = []
                try:
                    for j in range(1+len(saved['groups'])):
                        rh = obj('getGroupReference', th, [j+1])
                        try: row.append(call('getVoice', rh))
                        finally: free(rh)
                finally: free(th)
                result.append(row)
        finally: free(ph)
        return result
    def roundtrip(t, field, value, explicit=False, cold=False, is_equal=False):
        nonlocal mutated
        query = {'track': t, 'field': field, 'value': value, 'cold': cold}
        mutated = True
        item = native('mixer', field+('-equal' if is_equal else '-change'), query, explicit)
        state(field+' before', item['before']); state(field+' after', item['after'], [(t, field, value)])
        check(field+' cursor advances', item['after']['history']['cursor'], item['before']['history']['cursor']+1)
        check(field+' history dirty', item['after']['history']['stampMismatch'], True)
        if cold:
            check('cold before NULL', item['mixerWrite']['coldBeforeCall']['env'], 0)
            after = item['mixerWrite']['afterCall']
            check('cold wired/inactive', after['env'] != 0 and after['document'] == item['before']['history']['document'] and not after['active'], True)
        official_scalars(t, [(t, field, value)])
        report['counts']['equal' if is_equal else 'changes'] += 1
        for action, changes in (('undo', []), ('redo', [(t, field, value)]), ('undo', [])):
            item = native(action, field+' '+action); state(field+' '+action, item['after'], changes); official_scalars(t, changes)
            check(field+' dirty '+action, item['after']['history']['stampMismatch'], action == 'redo')
        mutated = False
    def boolean_sequence(t, field):
        nonlocal mutated
        old = baseline[t]['mixer'][field]
        mutated = True
        for label, number, changes in (('forward', not old, [(t, field, not old)]), ('reverse', old, [])):
            item = native('mixer', field+' explicit '+label, {'track': t, 'field': field, 'value': number}, explicit=True)
            state(field+' explicit '+label, item['after'], changes)
            check(field+' explicit '+label+' cursor', item['after']['history']['cursor'], item['before']['history']['cursor']+1)
            check(field+' explicit '+label+' dirty', item['after']['history']['stampMismatch'], True)
            official_scalars(t, changes)
            report['counts']['changes'] += 1
        for action, changes in (('undo', [(t, field, not old)]), ('undo', []),
                                ('redo', [(t, field, not old)]), ('redo', []),
                                ('undo', [(t, field, not old)]), ('undo', [])):
            item = native(action, field+' explicit sequence '+action)
            state(field+' explicit sequence '+action, item['after'], changes)
            check(field+' explicit sequence saved dirty', item['after']['history']['stampMismatch'], item['after']['history']['cursor'] != 0)
            official_scalars(t, changes)
        mutated = False
    try:
        owned_path = a.owned_report.resolve(); owner = load(owned_path)
        check('ownership proof', owned_path.is_relative_to(BATCH) and owner['status'] == 'deployed_and_open_readback_passed' and
              owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP', True)
        check('listener identity', snapshot(), owner['after'])
        process = transport.Process(owner['new_pid']); fixture_path = Path(owner['fixture']['copy']).resolve(); current_path = fixture_path
        report.update(pid=owner['new_pid'], identity=owner['after'], creation_filetime=transport.filetime(process),
                      ownership={'path': str(owned_path), 'sha256': sha(owned_path)})
        for path in (fixture_path, Path(owner['fixture']['source'])): check('fixture '+str(path), sha(path), owner['fixture']['sha256'])
        for path in (ROOT/'adapter/dwmapi.dll', process.path.with_name('dwmapi.dll')): check('DLL '+str(path), sha(path), owner['installed_after_sha256'])
        check('loaded path', str(Path(rpc('sv_get_project_info')['fileName']).resolve()), str(fixture_path))
        helpers = a.helpers.resolve(); build = load(helpers/'report.json')
        check('helper feature', helpers.is_relative_to(BATCH) and build['status'] == 'passed' and build['features'] == ['mixer'], True)
        for row in build['sources']+build['outputs']: check('helper '+row['path'], sha(row.get('snapshot', row['path'])), row['sha256'])
        report['helper_build'] = {'path': str(helpers/'report.json'), 'sha256': sha(helpers/'report.json')}
        report['static_evidence'] = []; image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes(); unique = {}
        for phase in range(1, 7):
            for path in sorted((BATCH/f'static-v{phase}').glob('*.json')):
                if path.stem in ('index', 'methods'): continue
                row = load(path); start, end = int(row['va'], 16), int(row['end_va'], 16)
                check('static '+row['label'], image[start-0x140000000:end-0x140000000].hex(), row['bytes_hex'])
                unique[start] = {'label': row['label'], 'address': start, 'hex': row['bytes_hex']}
                report['static_evidence'].append({'path': str(path), 'sha256': sha(path)})
        ranges = list(unique.values()); check('20 loaded functions', len(ranges), 20)
        source = load(fixture_path)
        varied_source = ROOT/'captures/revalidation-20261018/fx-sdk-v1/sdk-live-v4/fx-varied.svp'
        varied = load(varied_source); restored = copy.deepcopy(varied)
        for old, new in zip(source['tracks'], restored['tracks']): new['mixer']['fxParams'] = copy.deepcopy(old['mixer']['fxParams'])
        check('derived fixture only FX', restored, source)
        varied_path = out/'fx-varied.svp'; shutil.copyfile(varied_source, varied_path)
        report['fixtures'] = [{'path': str(fixture_path), 'sha256': sha(fixture_path)}, {'path': str(varied_path), 'sha256': sha(varied_path)}]
        admitted = True
        for case, path, fixture in (('sample', fixture_path, source), ('fx-varied', varied_path, varied)):
            if a.boolean_continuation and case != 'sample': break
            if case != 'sample': rpc('ui.open_project', {'path': path.as_posix()}); current_path = path
            initial = native('read', case+' initial'); baseline = copy.deepcopy(initial['after']['tracks'])
            report['cases'].append({'name': case, 'path': str(path), 'baseline': baseline})
            ordinary = normalized(baseline)
            for t, track in enumerate(ordinary):
                mix = track.pop('mixer'); saved = fixture['tracks'][t]['mixer']
                for field in FIELDS[:-1]: check('file mixer '+field, mix[field], saved[field])
                check('file full FX', mix['fxValues'], fx_values(saved['fxParams']))
                for j, ref in enumerate(track['refs']):
                    check('file effective database', ref['database'], resolved_database(fixture['tracks'][t], j))
                    for key in ('database', 'localDatabase', 'voiceState'): ref.pop(key)
            check('independent entire Note/reference projection', ordinary, transport.projection(fixture))
            visible_voices = voices(); report['cases'][-1]['visible_voices'] = visible_voices
            full_official(case+' baseline')
            t = 6 if case == 'sample' else 2
            if a.boolean_continuation:
                for field in ('mute', 'solo'): boolean_sequence(t, field)
                full_official(case+' explicit booleans restored')
                print('Explicit mute/solo forward/reverse and six-step history restored', flush=True)
                continue
            for field, values in (('gainDecibel', [-24.0, 24.0, -3.25] if case == 'sample' else [4.125]),
                                  ('pan', [-1.0, 1.0, 0.375] if case == 'sample' else [-0.625]),
                                  ('mute', [not baseline[t]['mixer']['mute']]), ('solo', [not baseline[t]['mixer']['solo']])):
                for i, value in enumerate(values): roundtrip(t, field, value, explicit=bool(i%2), cold=field == 'gainDecibel' and i == 0)
                if case == 'sample': roundtrip(t, field, baseline[t]['mixer'][field], is_equal=True)
            if case == 'sample':
                # A known Mixer history action encloses a nonundoable bounced
                # change. Undo/redo of that action must leave bounced intact.
                old = baseline[t]['mixer']; marker = old['gainDecibel']+0.125 if old['gainDecibel'] < 23 else old['gainDecibel']-0.125
                mutated = True
                native('mixer', 'bounced marker', {'track': t, 'field': 'gainDecibel', 'value': marker})
                flipped = not old['bounced']; bounced = [(t, 'bounced', flipped)]
                for equal_value in (False, True):
                    item = native('mixer', 'bounced '+('equal' if equal_value else 'changed'), {'track': t, 'field': 'bounced', 'value': flipped}, explicit=equal_value)
                    check('bounced history unchanged', history(item['after']), history(item['before']))
                    state('bounced retains marker', item['after'], bounced+[(t, 'gainDecibel', marker)])
                for action, changes in (('undo', bounced), ('redo', bounced+[(t, 'gainDecibel', marker)]), ('undo', bounced)):
                    item = native(action, 'bounced '+action); state('bounced survives '+action, item['after'], changes); official_scalars(t, changes)
                item = native('mixer', 'restore bounced', {'track': t, 'field': 'bounced', 'value': old['bounced'], 'cold': True})
                state('bounced restored', item['after']); check('bounced restore no history', history(item['after']), history(item['before']))
                mutated = False; report['counts']['changes'] += 3; report['counts']['equal'] += 1
                for field in FIELDS:
                    queries = [({'track': t, 'field': field, 'value': 0.25 if field in FIELDS[:2] else True, 'target': kind}, code) for kind, code in (('null', -2), ('wrong', -3))]
                    if field in FIELDS[:2]:
                        bound = 24.0 if field == 'gainDecibel' else 1.0
                        queries += [({'track': t, 'field': field, 'value': v}, -3) for v in (-bound-0.01, bound+0.01)]
                        queries += [({'track': t, 'field': field, 'bits': struct.unpack('<Q', struct.pack('<d', v))[0]}, -3) for v in (float('nan'), float('inf'), -float('inf'))]
                    for query, status in queries:
                        item = native('mixer', field+' refusal', query, status=status)
                        state('refused content', item['after']); check('refused history', history(item['after']), history(item['before'])); report['counts']['refusals'] += 1
            full_official(case+' restored')
            print(case+' setter/history/restoration passed', flush=True)
        report['status'] = 'checks_passed_cleanup_pending'
    except Exception as error: report.update(status='failed', failure=repr(error)); raise
    finally:
        try:
            if process and process.state() == (True, None) and admitted and not pending:
                check('cleanup listener', snapshot(), owner['after'])
                if mutated or current_path != fixture_path:
                    rpc('ui.open_project', {'path': fixture_path.as_posix()}); current_path = fixture_path; fixture = load(fixture_path)
                    baseline = report['cases'][0]['baseline']
                final = native('read', 'final sample restored'); state('final sample restored', final['after'])
                finish('last content read')
                check('10s survival', process.state(10000), (True, None))
                for path in (fixture_path, Path(owner['fixture']['source'])): check('retained source/copy', sha(path), owner['fixture']['sha256'])
            elif process: report['cleanup_unavailable'] = 'Unobserved remote completion or admission failure; no retry/reload.'
        except Exception as error: report.update(status='cleanup_failed', cleanup_failure=repr(error))
        finally:
            report['pending_remote_completion'] = pending
            if process: process.close()
            if report['status'] == 'checks_passed_cleanup_pending': report['status'] = 'passed' if not report.get('cleanup_unavailable') else 'cleanup_unavailable'
            save(); print(json.dumps({'status': report['status'], 'steps': len(report['steps']), 'counts': report['counts']}), flush=True)
    if report['status'] != 'passed': raise SystemExit(1)


if __name__ == '__main__': main()
