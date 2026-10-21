"""Serial request coverage of all non-UI native methods, without host restart.

Uses an exactly owned, already running sample-copy host. No build, deployment,
process termination, external Lua, desktop input or voice inventory operations.
The native baseline/final snapshots and history exercise belong to the outer
controller. Each request and partial coverage is persisted before proceeding.
"""
from __future__ import annotations

import argparse
import importlib
import json
import math
from pathlib import Path
import sys
import time

from test_bridge_nonui_live import Runner, admission, finalize_process, same, sha

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from report_bridge_coverage import catalogue, UI_CLASSES, UI_GLOBALS


class Sweep(Runner):
    def __init__(self, *args):
        super().__init__(*args)
        self.expected = {r['method'] for r in catalogue()
                         if r['method'].split('.')[0] not in UI_CLASSES
                         and r['method'] not in UI_GLOBALS}
        same(len(self.expected), 275, 'frozen non-UI scope')
        self.phase = 'admission'

    def save(self):
        methods = {name: {'calls': [], 'successful_calls': [], 'errors': []}
                   for name in sorted(self.expected)}
        for index, row in enumerate(self.report['calls']):
            request = row['request']
            if request['method'] != 'bridge.call':
                continue
            name = request['params'].get('method')
            if name not in methods:
                raise AssertionError('Out-of-scope native method: ' + str(name))
            item = methods[name]
            item['calls'].append(index)
            if 'response' in row:
                frame = json.loads(row['response'])
                if 'result' in frame:
                    item['successful_calls'].append(index)
                elif 'error' in frame:
                    item['errors'].append({'call': index, **frame['error']})
        self.report['methods'] = methods
        self.report['coverage'] = {
            'expected': len(methods),
            'requested': sum(bool(v['calls']) for v in methods.values()),
            'successful': sum(bool(v['successful_calls']) for v in methods.values()),
            'not_requested': [k for k, v in methods.items() if not v['calls']],
            'without_success': [k for k, v in methods.items() if not v['successful_calls']]}
        super().save()

    def rpc(self, method, params, **kwargs):
        before = len(self.report['calls'])
        try:
            return super().rpc(method, params, **kwargs)
        finally:
            for row in self.report['calls'][before:]:
                row['phase'] = self.phase
            self.save()

    def check(self, condition, label):
        self.report.setdefault('checks', []).append({'label': label, 'passed': bool(condition)})
        self.save()
        if not condition:
            raise AssertionError(label)

    def read_result(self, receiver, method, args=()):
        result = self.call(method, args, receiver, retainResult=True)
        token = result['__result__']
        try:
            try:
                page = self.rpc('bridge.result.read', {'handle': token})
            except AssertionError:
                last = json.loads(self.report['calls'][-1].get('response', '{}'))
                if last.get('error', {}).get('code') != -32006:
                    raise
                page = self.rpc('bridge.result.read', {'handle': token, 'limit': 1})
            if 'count' not in page:
                return page['value']
            total = page['count']
            rows = list(page['value'])
            while len(rows) < total:
                page = self.rpc('bridge.result.read', {'handle': token,
                                                      'offset': len(rows), 'limit': 1})
                self.check(page['count'] == total and len(page['value']) == 1,
                           method + ' retained page count')
                rows.extend(page['value'])
            self.check(len(rows) == total, method + ' complete retained array')
            return rows
        finally:
            if not self.pending and self.process.state()[0]:
                self.rpc('bridge.result.free', {'handle': token})
                self.results.remove(token)
                self.save()

    def metadata(self, cls, handle):
        prefix = cls + '.'
        keys = self.read_result(handle, prefix + 'getScriptDataKeys')
        self.check(isinstance(keys, list) and all(isinstance(k, str) for k in keys),
                   cls + ' script keys schema')
        original = {key: self.read_result(handle, prefix + 'getScriptData', [key]) for key in keys}
        key = 'sv2.catalogue.sweep.' + cls
        self.check(key not in keys, cls + ' dedicated temporary metadata key')
        value = {'enabled': True, 'number': 17, 'items': [1, None, '测试']}
        self.call(prefix + 'setScriptData', [key, value], handle)
        self.check(self.call(prefix + 'hasScriptData', [key], handle) is True,
                   cls + ' temporary metadata present')
        self.check(self.read_result(handle, prefix + 'getScriptData', [key]) == value,
                   cls + ' metadata exact readback')
        self.call(prefix + 'removeScriptData', [key], handle)
        self.check(self.call(prefix + 'hasScriptData', [key], handle) is False,
                   cls + ' temporary metadata removed')
        self.call(prefix + 'setScriptData', [key, value], handle)
        self.call(prefix + 'clearScriptData', receiver=handle)
        self.check(self.read_result(handle, prefix + 'getScriptDataKeys') == [],
                   cls + ' clear metadata')
        for old_key, old_value in original.items():
            self.call(prefix + 'setScriptData', [old_key, old_value], handle)
        restored = self.read_result(handle, prefix + 'getScriptDataKeys')
        self.check(set(restored) == set(keys), cls + ' original metadata keys restored')
        for old_key, old_value in original.items():
            self.check(self.read_result(handle, prefix + 'getScriptData', [old_key]) == old_value,
                       cls + ' original metadata value restored')

    def fixture(self, data):
        p = self.own(self.call('SV.getProject'))
        axis = self.own(self.call('Project.getTimeAxis', receiver=p))
        library = {g['uuid']: g for g in data['library']}
        ti, ri, source = next((ti, ri, library[r['groupID']])
                              for ti, t in enumerate(data['tracks'])
                              for ri, r in enumerate(t['groups']) if library[r['groupID']]['notes'])
        track = self.own(self.call('Project.getTrack', [ti + 1], p))
        ref = self.own(self.call('Track.getGroupReference', [ri + 2], track))
        group = self.own(self.call('NoteGroupReference.getTarget', receiver=ref))
        self.check(self.call('NoteGroup.getUUID', receiver=group) == source['uuid'], 'source Group identity')
        note = self.own(self.call('NoteGroup.getNote', [1], group))
        f = dict(project=p, track=track, ref=ref, group=group, note=note, axis=axis)
        for kind, name in [('curve', 'curve'), ('point', 'point')]:
            ti, ri, g, ci = next((ti, ri, library[r['groupID']], ci)
                                 for ti, t in enumerate(data['tracks']) for ri, r in enumerate(t['groups'])
                                 for ci, c in enumerate(library[r['groupID']].get('pitchControls', []))
                                 if c['type'] == kind)
            tr = self.own(self.call('Project.getTrack', [ti + 1], p))
            rf = self.own(self.call('Track.getGroupReference', [ri + 2], tr))
            gr = self.own(self.call('NoteGroupReference.getTarget', receiver=rf))
            self.check(self.call('NoteGroup.getUUID', receiver=gr) == g['uuid'], name + ' Group identity')
            f[name] = self.own(self.call('NoteGroup.getPitchControl', [ci + 1], gr))
        # A real, referenced scratch Note gives RetakeList a legitimate parent
        # chain without changing any original Note or singer assignment.
        sg = self.own(self.call('SV.create', ['NoteGroup']))
        self.call('Project.addNoteGroup', [{'__handle__': sg}], p)
        sn = self.own(self.call('Note.clone', receiver=note))
        self.call('NoteGroup.addNote', [{'__handle__': sn}], sg)
        st = self.own(self.call('SV.create', ['Track']))
        self.call('Track.setName', ['Native API request sweep'], st)
        self.call('Project.addTrack', [{'__handle__': st}], p)
        sr = self.own(self.call('SV.create', ['NoteGroupReference', {'__handle__': sg}]))
        self.call('Track.addGroupReference', [{'__handle__': sr}], st)
        f.update(scratch_group=sg, scratch_note=sn, scratch_track=st, scratch_ref=sr)
        self.report['fixture_handles'] = f
        self.save()
        return f

    def globals(self, f):
        self.check(self.call('SV.blackKey', [61]) is True, 'SV.blackKey')
        checks = [('blick2Quarter', [705600000], 1), ('quarter2Blick', [1.25], 882000000),
                  ('blick2Seconds', [705600000, 120], .5), ('seconds2Blick', [.5, 120], 705600000),
                  ('blickRoundDiv', [705600001, 705600000], 1),
                  ('blickRoundTo', [9007199254740993, 1], 9007199254740993),
                  ('freq2Pitch', [440], 69), ('pitch2Freq', [69], 440)]
        for method, args, expected in checks:
            value = self.call('SV.' + method, args)
            self.check(type(value) in (int, float) and math.isclose(value, expected, abs_tol=1e-9),
                       'SV.' + method + ' numerical readback')
        host = self.call('SV.getHostInfo')
        self.check(host['hostVersionNumber'] == 131585, 'host build')
        for method in ('SV.scaleTypes', 'SV.scaleNotes'):
            values = self.read_result(None, method)
            self.check(isinstance(values, list) and bool(values), method + ' array')
        self.call('SV.print', ['SV2 native catalogue request sweep'])
        for method in ('SV.getComputedAttributesForGroup', 'SV.getPhonemesForGroup'):
            values = self.read_result(None, method, [{'__handle__': f['ref']}])
            self.check(isinstance(values, list), method + ' valid result array (possibly empty)')
        values = self.read_result(None, 'SV.getComputedPitchForGroup',
                                  [{'__handle__': f['ref']}, 0, 22050000, 3])
        self.check(isinstance(values, list) and len(values) in (0, 3), 'computed pitch valid array')
        callback = self.own(self.rpc('bridge.callback.create', {}))
        self.call('SV.setTimeout', [1, {'__handle__': callback}])
        for _ in range(10):
            events = self.rpc('bridge.callback.poll', {'handle': callback, 'limit': 8})['events']
            if events:
                break
            time.sleep(.02)
        self.check(bool(events), 'fixed timeout collector actually fired')
        self.release(callback)

    def mixer(self, f):
        mixer = self.own(self.call('Track.getMixer', receiver=f['scratch_track']))
        parent = self.call('TrackMixer.getParent', receiver=mixer)
        if parent is not None:
            self.own(parent)
        self.call('TrackMixer.getIndexInParent', receiver=mixer)
        self.call('TrackMixer.isMemoryManaged', receiver=mixer)
        self.metadata('TrackMixer', mixer)
        for setter, getter, target in [('setGainDecibel', 'getGainDecibel', 1.5),
                                       ('setPan', 'getPan', .25),
                                       ('setMuted', 'isMuted', True), ('setSolo', 'isSolo', True)]:
            old = self.call('TrackMixer.' + getter, receiver=mixer)
            self.call('TrackMixer.' + setter, [target], mixer)
            self.check(self.call('TrackMixer.' + getter, receiver=mixer) == target, setter + ' readback')
            self.call('TrackMixer.' + setter, [old], mixer)
        fx = self.read_result(mixer, 'TrackMixer.getFxParams')
        old = fx['reverb']['enabled']
        self.call('TrackMixer.setFxParams', [{'reverb': {'enabled': not old}}], mixer)
        changed = self.read_result(mixer, 'TrackMixer.getFxParams')
        self.check(changed['reverb']['enabled'] is not old, 'FX enabled change')
        self.call('TrackMixer.setFxParams', [{'reverb': {'enabled': old}}], mixer)
        self.check(self.read_result(mixer, 'TrackMixer.getFxParams') == fx, 'FX full restoration')
        self.release(mixer)

    def playback(self, f):
        playback = self.own(self.call('SV.getPlayback'))
        parent = self.call('PlaybackControl.getParent', receiver=playback)
        if parent is not None:
            self.own(parent)
        self.call('PlaybackControl.isMemoryManaged', receiver=playback)
        status = self.call('PlaybackControl.getStatus', receiver=playback)
        head = self.call('PlaybackControl.getPlayhead', receiver=playback)
        self.report['initial_playback'] = {'status': status, 'head': head}
        self.save()
        self.call('PlaybackControl.seek', [.25], playback)
        self.call('PlaybackControl.play', receiver=playback)
        self.call('PlaybackControl.pause', receiver=playback)
        self.call('PlaybackControl.loop', [0.0, .25], playback)
        self.call('PlaybackControl.stop', receiver=playback)
        self.call('PlaybackControl.seek', [head], playback)
        if status == 'playing':
            self.call('PlaybackControl.play', receiver=playback)
        self.report['final_playback'] = {
            'status': self.call('PlaybackControl.getStatus', receiver=playback),
            'head': self.call('PlaybackControl.getPlayhead', receiver=playback)}
        self.release(playback)

    def phase_run(self, name, function, f):
        if self.pending or not self.process.state()[0]:
            raise RuntimeError('Do not proceed after unknown completion or host exit')
        self.phase = name
        print('phase ' + name, flush=True)
        try:
            result = function(self, f) if name in ('curves', 'note', 'structure') else function(f)
            self.report.setdefault('phases', []).append({'phase': name, 'status': 'completed', 'result': result})
        except Exception as error:
            self.report.setdefault('phases', []).append({'phase': name, 'status': 'failed', 'failure': repr(error)})
            if self.pending or not self.process.state()[0]:
                raise
        self.save()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--pid', type=int, required=True)
    p.add_argument('--owned-report', type=Path, required=True)
    p.add_argument('--baseline', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--phases', nargs='+', choices=('globals', 'curves', 'note', 'structure', 'mixer', 'playback'),
                   default=['globals', 'curves', 'note', 'structure', 'mixer', 'playback'])
    args = p.parse_args()
    args.base_url = 'http://127.0.0.1:28765/'
    args.out.mkdir(parents=True, exist_ok=False)
    path = args.out / 'report.json'
    report = {'status': 'incomplete', 'calls': [], 'restart_permitted': False,
              'restored': False, 'pending_remote_completion': False}
    process = s = None
    try:
        baseline = json.loads(args.baseline.read_text('utf-8'))
        same(baseline['status'], 'passed_bridge_native_state', 'closed native baseline')
        same(baseline['restored'], True, 'baseline restored')
        process, owner, data, admitted = admission(args)
        report.update(admitted)
        same(report['creation_filetime'], baseline['creation_filetime'], 'baseline exact FILETIME')
        for module in ('test_bridge_catalogue_live', 'bridge_sweep_curves', 'bridge_sweep_note', 'bridge_sweep_structure'):
            source = Path(__file__).with_name(module + '.py')
            report['sources'][str(source.resolve())] = sha(source)
            (args.out / source.name).write_bytes(source.read_bytes())
        report['baseline'] = {'path': str(args.baseline.resolve()), 'sha256': sha(args.baseline)}
        s = Sweep(process, path, args.base_url, report)
        s.begin()
        s.phase = 'fixture'
        f = s.fixture(data)
        for name in args.phases:
            function = importlib.import_module('bridge_sweep_' + name).run if name in ('curves', 'note', 'structure') else getattr(s, name)
            s.phase_run(name, function, f)
        s.phase = 'finish'
        # All cursors and fixed callbacks have been released by their callers.
        s.call('SV.finish')
        s.save()
        report['status'] = 'completed_request_sweep' if report['coverage']['requested'] == 275 else 'partial_request_sweep'
    except Exception as error:
        report.update(status='failed', failure=repr(error))
    finally:
        if s and not s.pending and process.state()[0]:
            try:
                s.phase = 'cleanup'
                s.cleanup()
            except Exception as error:
                report.update(status='failed', cleanup_failure=repr(error))
        finalize_process(process, report)
        if s:
            s.save()
        else:
            path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': report['status'], 'coverage': report.get('coverage'), 'report': str(path)}), flush=True)
    return 0 if report['status'] == 'completed_request_sweep' else 1


if __name__ == '__main__':
    raise SystemExit(main())
