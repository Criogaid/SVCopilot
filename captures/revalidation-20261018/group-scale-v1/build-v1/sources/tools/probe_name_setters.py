"""Actual C Track/Group names, owned UTF8, sessions and reversible history.

Only an exact-owned test host and byte-identical sample. Reuses the existing
bounded native driver and file projection. No hooks, input or model writes.
"""
import argparse
import copy
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import shutil
import subprocess

import probe_track_removal_native as transport
from probe_track_retention import equal, fx_values, resolved_database
from revalidate_live_readonly import snapshot

ROOT = Path(__file__).resolve().parents[1]
BATCH = ROOT/'captures/revalidation-20261018/name-setters-v1'
FIELDS = ('gainDecibel', 'pan', 'mute', 'solo', 'bounced')

def load(path): return json.loads(Path(path).read_bytes().rstrip(b'\0'))
def sha(path): return transport.reads.sha(Path(path))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('owned-report', 'helpers', 'out'): p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--shared-continuation', action='store_true', help='Use a file-proven library group with multiple references')
    a = p.parse_args(); out = a.out.resolve()
    assert out.is_relative_to(BATCH) and not out.exists()
    out.mkdir(parents=True); shutil.copyfile(__file__, out/'tool.py')
    report = {'status': 'incomplete', 'mode': 'shared_continuation' if a.shared_continuation else 'matrix',
              'utc': datetime.now(timezone.utc).isoformat(), 'checks': [], 'calls': [], 'steps': [],
              'counts': {'changes': 0, 'equal': 0, 'history': 0, 'refusals': 0},
              'limits': ['Build131585 sample: attached Track, empty main Group, nonempty library Group and its references.',
                         'No arbitrary stale/foreign pointers, pending edit manufacture, per-atomic ownership trace or audio proof.',
                         'History/session/content and color observations do not individually trace every repaint/observer callback.']}
    process = owner = fixture_path = fixture = baseline = expected = None
    pending = admitted = mutated = False
    ranges = []; visible_voices = None
    def save(): (out/'report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    def check(label, actual, wanted):
        passed = equal(actual, wanted); report['checks'].append({'label': label, 'passed': passed})
        if not passed:
            report['difference'] = {'label': label, 'actual': actual, 'expected': wanted}; save(); raise AssertionError(label)
    def rpc(method, params=None):
        if process and process.state() != (True, None): raise RuntimeError('Exact owned host is not live')
        q = {'jsonrpc': '2.0', 'id': len(report['calls'])+1, 'method': method, 'params': params or {}}
        row = {'request': q}; report['calls'].append(row)
        conn = http.client.HTTPConnection('127.0.0.1', 28765, timeout=60 if method == 'ui.open_project' else 5)
        try:
            conn.request('POST', '/', json.dumps(q, allow_nan=False).encode('utf-8'), {'Content-Type': 'application/json'})
            response = conn.getresponse(); raw = response.read(65537)
            row.update(http_status=response.status, response=raw.decode('utf-8')); value = json.loads(raw)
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
        check(label+' exact identity', snapshot(), owner['after']); finish(label+' before')
        n = len(report['steps']); request, target = out/f'{n:03d}-request.json', out/f'{n:03d}-native.json'
        q = {'action': action, 'argument': 'project', 'index': 0, 'explicit': explicit,
             'extended': True, 'voiceState': True, 'localDatabase': True,
             'expectedPath': str(fixture_path), 'output': str(target), 'ranges': ranges}
        if query is not None: q['nameWrite'] = query
        request.write_text(json.dumps(q, ensure_ascii=False)+'\n', encoding='utf-8')
        row = {'label': label, 'request': str(request), 'request_sha256': sha(request),
               'expected_status': status, 'rpc_cursor': len(report['calls'])}
        report['steps'].append(row); pending = True; save()
        run = subprocess.run([str(helpers/'probe_track_removal_native.exe'), str(report['pid']), str(process.path),
                              str(report['creation_filetime']), str(helpers/'probe_track_removal_native.dll'), str(request)],
                             capture_output=True, text=True, encoding='utf-8', timeout=110)
        row.update(driver_exit=run.returncode, driver_stdout=run.stdout, driver_stderr=run.stderr)
        if 'run terminal ' in run.stdout and run.stdout.endswith('unload terminal 1\n'): pending = False
        check(label+' run/unload', not pending and run.returncode == 0 and 'run terminal 0\n' in run.stdout, True)
        value = load(target); row.update(output=str(target), output_sha256=sha(target))
        check(label+' GUI/status', [value['pid'], value['guiBefore'] == value['guiAfter'] != value['worker'],
                                   value['snapshotValid'], value['setupStatus'], value['status'], value['cleanupStatus']],
                                  [report['pid'], True, True, 0, status, 0])
        check(label+' loaded range count', len(value['loadedByteChecks']), len(ranges))
        for actual, source in zip(value['loadedByteChecks'], ranges):
            check(label+' loaded '+source['label'], [actual['match'], actual['actualHex']], [True, source['hex']])
        if action == 'name':
            check(label+' explicit retention', value['nameWrite']['activeAfterCall'], explicit)
            check(label+' afterCall GUI', value['nameWrite']['afterCall']['gui'], value['guiBefore'])
        if action in ('undo', 'redo'):
            check(label+' history cursor', value['after']['history']['cursor']-value['before']['history']['cursor'], -1 if action == 'undo' else 1)
            report['counts']['history'] += 1
        finish(label+' after'); save(); return value
    def state(label, value, wanted): check(label+' complete C content', value['tracks'], wanted)
    def history(value): return {k: v for k, v in value['history'].items() if k != 'windowTitle'}
    def call(method, handle=None, values=None):
        q = {'method': method, 'args': values or []}
        if handle is not None: q['handle'] = handle
        return rpc('bridge.call', q)
    def obj(method, handle=None, values=None): return call(method, handle, values)['__handle__']
    def free(handle): rpc('bridge.free', {'handle': handle})
    def official_names(label):
        ph = obj('getProject')
        try:
            for t, saved in enumerate(expected):
                th = obj('getTrack', ph, [t+1])
                try:
                    check(label+f' t{t} name', call('getName', th), saved['name'])
                    check(label+f' t{t} color', call('getDisplayColor', th), fixture['tracks'][t]['dispColor'])
                    for j, ref in enumerate(saved['refs']):
                        rh = obj('getGroupReference', th, [j+1]); gh = None
                        try:
                            gh = obj('getTarget', rh)
                            check(label+f' t{t}/r{j} name', call('getName', gh), ref['name'])
                            check(label+f' t{t}/r{j} UUID', call('getUUID', gh), ref['uuid'])
                        finally:
                            if gh is not None: free(gh)
                            free(rh)
                finally: free(th)
        finally: free(ph)
    def group_content(handle, saved, label):
        check(label+' name', call('getName', handle), saved.get('name', ''))
        check(label+' count', call('getNumNotes', handle), len(saved['notes']))
        for i, note in enumerate(saved['notes']):
            nh = obj('getNote', handle, [i+1])
            try: actual = call('getAttributes', nh)
            finally: free(nh)
            wanted = copy.deepcopy(note.get('attributes', {}))
            wanted.setdefault('phonemes', []); wanted.setdefault('languageOverride', ''); wanted.setdefault('phonesetOverride', '')
            for phoneme in wanted['phonemes']:
                if 'alt' in phoneme: check(label+' file alt only', phoneme.pop('alt'), 0)
            check(label+f' note{i} attributes', actual, wanted)
        for name, curve in saved['parameters'].items():
            ah = obj('getParameter', handle, [name])
            try:
                check(label+'/'+name+' points', call('getAllPoints', ah), list(map(list, zip(curve['points'][::2], curve['points'][1::2]))))
                check(label+'/'+name+' type/mode', [call('getType', ah), call('getInterpolationMethod', ah)], [name, curve['mode']])
            finally: free(ah)
    def full_official(label):
        nonlocal visible_voices
        first = len(report['calls']); ph = obj('getProject'); voices = []
        try:
            library = {g['uuid']: g for g in fixture['library']}; seen = set()
            check(label+' library count', call('getNumNoteGroupsInLibrary', ph), len(library))
            for i in range(len(library)):
                gh = obj('getNoteGroup', ph, [i+1])
                try:
                    uuid = call('getUUID', gh); check(label+' unique library UUID', uuid in library and uuid not in seen, True)
                    seen.add(uuid); group_content(gh, library[uuid], label+'/'+uuid)
                finally: free(gh)
            for t, saved in enumerate(fixture['tracks']):
                th = obj('getTrack', ph, [t+1]); mh = None; row = []
                try:
                    mh = obj('getMixer', th)
                    for field, method in zip(FIELDS, ('getGainDecibel', 'getPan', 'isMuted', 'isSolo', 'isBounced')):
                        check(label+' mixer '+field, call(method, th if field == 'bounced' else mh), baseline[t]['mixer'][field])
                    check(label+' FX', fx_values(call('getFxParams', mh)), fx_values(saved['mixer']['fxParams']))
                    for j, ref in enumerate([saved['mainRef']]+saved['groups']):
                        rh = obj('getGroupReference', th, [j+1]); gh = None
                        try:
                            row.append(call('getVoice', rh)); gh = obj('getTarget', rh)
                            if j == 0: group_content(gh, saved['mainGroup'], label+f'/t{t}/main')
                            else: check(label+' reference target', call('getUUID', gh), ref['groupID'])
                        finally:
                            if gh is not None: free(gh)
                            free(rh)
                    voices.append(row)
                finally:
                    if mh is not None: free(mh)
                    free(th)
        finally: free(ph)
        if visible_voices is None: visible_voices = voices; report['visible_voices'] = voices
        else: check(label+' all visible voices', voices, visible_voices)
        official_names(label)
        report.setdefault('official_passes', []).append({'label': label, 'rpc_begin': first, 'rpc_end': len(report['calls'])})
        save(); print(label+' full official reads passed', flush=True)
    def changed(query, value):
        wanted = copy.deepcopy(baseline); t, r = query['track'], query['ref']
        if query['kind'] == 'track': wanted[t]['name'] = value
        else:
            uuid = baseline[t]['refs'][r]['uuid']
            for track in wanted:
                for ref in track['refs']:
                    if ref['uuid'] == uuid: ref['name'] = value
        return wanted
    def roundtrip(target, value, explicit=False, cold=False):
        nonlocal expected, mutated
        query = dict(target, value=value, receiver='valid', cold=cold)
        text = '' if value is None else value; wanted = changed(query, text)
        is_equal = equal(wanted, baseline); mutated = True
        item = native('name', target['kind']+' '+('equal' if is_equal else 'changed'), query, explicit)
        state('name before', item['before'], baseline); state('name after', item['after'], wanted); expected = wanted
        check('name cursor advances', item['after']['history']['cursor'], item['before']['history']['cursor']+1)
        check('name dirty', item['after']['history']['stampMismatch'], True)
        result = item['nameWrite']; check('fresh C after input freed', result['afterSdk'], text)
        check('NULL text recorded', result['nullText'], value is None)
        if value is not None:
            raw = value.encode('utf-8')+b'\0'
            check('caller original bytes', result['callerBeforeHex'], raw.hex())
            check('caller poisoned bytes', result['callerAfterHex'], (b'\xdd'*len(raw)).hex())
        if cold:
            check('cold reset', result['coldResetStatus'], 0)
            check('cold NULL', [result['coldBeforeCall'][k] for k in ('env', 'document', 'active')], [0, 0, False])
            check('cold rewired/finished', result['afterCall']['env'] != 0 and result['afterCall']['document'] == item['before']['history']['document'] and not result['afterCall']['active'], True)
        official_names('changed names/colors'); report['counts']['equal' if is_equal else 'changes'] += 1
        for action, wanted in (('undo', baseline), ('redo', changed(query, text)), ('undo', baseline)):
            item = native(action, target['kind']+' '+action); expected = copy.deepcopy(wanted)
            state(action, item['after'], wanted); official_names(action+' names/colors')
            check(action+' saved dirty', item['after']['history']['stampMismatch'], action == 'redo')
        mutated = False
    try:
        owned_path = a.owned_report.resolve(); owner = load(owned_path)
        check('ownership proof', owned_path.is_relative_to(BATCH) and owner['status'] == 'deployed_and_open_readback_passed' and owner['creation_flags'] == 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP', True)
        check('listener identity', snapshot(), owner['after']); process = transport.Process(owner['new_pid'])
        fixture_path = Path(owner['fixture']['copy']).resolve(); fixture = load(fixture_path)
        report.update(pid=owner['new_pid'], identity=owner['after'], creation_filetime=transport.filetime(process),
                      ownership={'path': str(owned_path), 'sha256': sha(owned_path)})
        for path in (fixture_path, Path(owner['fixture']['source'])): check('fixture '+str(path), sha(path), owner['fixture']['sha256'])
        for path in (ROOT/'adapter/dwmapi.dll', process.path.with_name('dwmapi.dll')): check('DLL '+str(path), sha(path), owner['installed_after_sha256'])
        check('loaded path', str(Path(rpc('sv_get_project_info')['fileName']).resolve()), str(fixture_path))
        helpers = a.helpers.resolve(); build = load(helpers/'report.json')
        check('helper feature', helpers.is_relative_to(BATCH) and build['status'] == 'passed' and build['features'] == ['names'], True)
        for row in build['sources']+build['outputs']: check('helper '+row['path'], sha(row.get('snapshot', row['path'])), row['sha256'])
        report['helper_build'] = {'path': str(helpers/'report.json'), 'sha256': sha(helpers/'report.json')}
        report['static_evidence'] = []; image = (ROOT/'captures/synthv-unpacked-fixed.exe').read_bytes(); unique = {}
        for phase in range(1, 5):
            folder = BATCH/f'static-v{phase}'; index = load(folder/'index.json')
            for item in index['functions']:
                path = folder/(item['label']+'.json'); row = load(path); start, end = int(row['va'],16), int(row['end_va'],16)
                check('static '+row['label'], row['bytes_hex'], image[start-0x140000000:end-0x140000000].hex())
                unique[start] = {'label': row['label'], 'address': start, 'hex': row['bytes_hex']}
                report['static_evidence'].append({'path': str(path), 'sha256': sha(path)})
        ranges = list(unique.values()); check('16 loaded functions', len(ranges), 16); admitted = True
        initial = native('read', 'initial sample'); baseline = copy.deepcopy(initial['after']['tracks']); expected = copy.deepcopy(baseline); report['baseline'] = baseline
        ordinary = copy.deepcopy(baseline)
        for t, track in enumerate(ordinary):
            track['refs'][0]['uuid'] = fixture['tracks'][t]['mainGroup']['uuid']; mix = track.pop('mixer'); saved = fixture['tracks'][t]
            for field in FIELDS[:-1]: check('file mixer '+field, mix[field], saved['mixer'][field])
            check('file complete FX', mix['fxValues'], fx_values(saved['mixer']['fxParams']))
            for j, ref in enumerate(track['refs']):
                check('file effective database', ref['database'], resolved_database(saved, j))
                for key in ('database', 'localDatabase', 'voiceState'): ref.pop(key)
        check('independent all Note/reference projection', ordinary, transport.projection(fixture)); full_official('baseline')
        targets = [{'kind': 'track', 'track': 6, 'ref': 0}, {'kind': 'group', 'track': 6, 'ref': 0}, {'kind': 'group', 'track': 6, 'ref': 1}]
        if a.shared_continuation:
            occurrences = {}
            for t, saved in enumerate(fixture['tracks']):
                for r, ref in enumerate(saved['groups'], 1): occurrences.setdefault(ref['groupID'], []).append((t, r))
            uuid, positions = max(occurrences.items(), key=lambda item: len(item[1]))
            check('file-proven shared group', len(positions) > 1, True)
            t, r = positions[0]; targets = [{'kind': 'group', 'track': t, 'ref': r}]
            report['shared_group'] = {'uuid': uuid, 'positions': positions}
            check('shared library nonempty', len(baseline[t]['refs'][r]['notes']) > 0, True)
        report['targets'] = targets
        if not a.shared_continuation:
            check('empty main/nonempty library', [len(baseline[6]['refs'][r]['notes']) > 0 for r in (0, 1)], [False, True])
        for target in targets:
            t, r = target['track'], target['ref']; old = baseline[t]['name'] if target['kind'] == 'track' else baseline[t]['refs'][r]['name']
            for i, value in enumerate(('复核🎵 "quoted" /slash\\path\nline', '', None, old, '长'*512)):
                roundtrip(target, value, explicit=i in (1, 3), cold=i == 0)
            for receiver, invalid, code in (('null', False, -2), ('wrong', False, -3), ('valid', True, -3)):
                query = dict(target, receiver=receiver, invalidUtf8=invalid, value='invalid')
                item = native('name', 'name refusal', query, status=code)
                state('refused before', item['before'], baseline); state('refused after', item['after'], baseline)
                check('refused complete history', history(item['after']), history(item['before'])); report['counts']['refusals'] += 1
            print(str(target)+' names/history restored', flush=True)
        full_official('restored'); report['status'] = 'checks_passed_cleanup_pending'
    except Exception as error: report.update(status='failed', failure=repr(error)); raise
    finally:
        try:
            if process and process.state() == (True, None) and admitted and not pending:
                check('cleanup listener', snapshot(), owner['after'])
                if mutated:
                    rpc('ui.open_project', {'path': fixture_path.as_posix()})
                    # Main-group UUIDs regenerate on reload: do not hide this in
                    # a successful path; keep the failed run and recovery explicit.
                    report['recovery_reloaded'] = True
                final = native('read', 'final sample restored')
                if not mutated: state('final sample restored', final['after'], baseline)
                else:
                    recovered, original = copy.deepcopy(final['after']['tracks']), copy.deepcopy(baseline)
                    for t in range(len(original)):
                        recovered[t]['refs'][0]['uuid'] = original[t]['refs'][0]['uuid']
                    check('failed-run reload full content', recovered, original)
                    expected = copy.deepcopy(final['after']['tracks'])
                    full_official('failed-run recovery')
                    report['recovery_content_verified'] = True
                finish('last content read'); check('10s survival', process.state(10000), (True, None))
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
