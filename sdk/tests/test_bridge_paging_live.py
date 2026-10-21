"""Owned-process result paging acceptance; no host launch or model mutation.

Uses the saved sample Curve as an independent full-value oracle. The outer
controller owns native full-model/history snapshots and deployment lifecycle.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import struct

from test_bridge_nonui_live import Runner, admission, finalize_process, same, sha


CURVE_GROUP = '6c9b52ac-793e-41c3-91f3-65841d485a9f'


def float32(value):
    return struct.unpack('<f', struct.pack('<f', value))[0]


class PagingRunner(Runner):
    def cursor(self, result):
        assert isinstance(result, dict) and set(result) == {'__result__'}
        token = result['__result__']
        assert type(token) is int and 0 < token <= 2147483647
        assert token in self.results  # registered before any shape assertion
        return token

    def free_result(self, token):
        same(self.rpc('bridge.result.free', {'handle': token}), {'freed': True}, 'cursor release')
        self.results.remove(token)
        self.save()
        same(self.rpc('bridge.result.free', {'handle': token}), {'freed': False}, 'stale free idempotence')
        self.rpc('bridge.result.read', {'handle': token}, expected_error=-32004)

    def pages(self, token, expected, *, path=(), limit=16):
        rows = []
        for offset in range(0, len(expected), limit):
            page = self.rpc('bridge.result.read', {'handle': token, 'path': list(path),
                                                  'offset': offset, 'limit': limit})
            count = min(limit, len(expected) - offset)
            same(set(page), {'value', 'count', 'offset'}, 'page schema')
            same(page['count'], len(expected), 'complete result count')
            same(page['offset'], offset, 'page offset')
            same(len(page['value']), count, 'complete requested page')
            same(page['value'], expected[offset:offset + count], 'independent page values')
            rows.extend(page['value'])
        same(rows, expected, 'complete ordered result reconstruction')
        same(self.rpc('bridge.result.read', {'handle': token, 'path': list(path),
                                             'offset': len(expected), 'limit': 64}),
             {'value': [], 'count': len(expected), 'offset': len(expected)}, 'empty end boundary')
        return rows

    def curve(self, project, fixture):
        groups = [group for group in fixture['library'] if group['uuid'] == CURVE_GROUP]
        same(len(groups), 1, 'unique saved Curve Group')
        group_file = groups[0]
        candidates = [(index, control) for index, control in enumerate(group_file['pitchControls'])
                      if control['type'] == 'curve' and len(control['points']) == 416]
        same(len(candidates), 1, 'unique saved 208-point Curve')
        control_index, source = candidates[0]
        locations = [(ti, ri) for ti, track in enumerate(fixture['tracks'])
                     for ri, ref in enumerate(track['groups']) if ref['groupID'] == CURVE_GROUP]
        same(len(locations), 1, 'unique saved Curve reference')
        ti, ri = locations[0]
        track = self.own(self.call('Project.getTrack', [ti + 1], project))
        reference = self.own(self.call('Track.getGroupReference', [ri + 2], track))
        group = self.own(self.call('NoteGroupReference.getTarget', receiver=reference))
        same(self.call('NoteGroup.getUUID', receiver=group), CURVE_GROUP, 'actual target Group UUID')
        same(self.call('NoteGroup.getNumPitchControls', receiver=group),
             len(group_file['pitchControls']), 'saved Control count')
        result = self.call('NoteGroup.getPitchControl', [control_index + 1], group)
        curve = self.own(result)
        same(result['__type__'], 'PitchControlCurve', 'actual Curve result class')
        same(self.call('PitchControlCurve.getPosition', receiver=curve), source['pos'], 'saved Curve position')
        same(self.call('PitchControlCurve.getPitch', receiver=curve), float32(source['pitch']), 'saved Curve pitch')
        flat = source['points']
        expected = [[flat[index], float32(flat[index + 1])] for index in range(0, len(flat), 2)]
        same(len(expected), 208, 'full saved Curve pair count')
        self.rpc('bridge.call', {'handle': curve, 'method': 'PitchControlCurve.getPoints', 'args': []},
                 expected_error=-32006)
        cursor = self.cursor(self.call('PitchControlCurve.getPoints', receiver=curve, retainResult=True))
        rows = self.pages(cursor, expected)
        same(self.rpc('bridge.result.read', {'handle': cursor, 'path': [207, 1]}),
             {'value': expected[207][1]}, 'single cached Curve scalar')
        for extra in ({'offset': 209}, {'limit': 0}, {'limit': 65}, {'offset': 0.0},
                      {'path': [-1]}, {'path': [208]}, {'path': [0, 0], 'limit': 1},
                      {'unexpected': True}):
            self.rpc('bridge.result.read', {'handle': cursor, **extra}, expected_error=-32602)
        # Refusals leave the same immutable cached result available.
        same(self.rpc('bridge.result.read', {'handle': cursor, 'path': [0, 0]}),
             {'value': expected[0][0]}, 'cursor usable after refusals')
        self.report['curve'] = {'groupUUID': CURVE_GROUP, 'track': ti, 'extra_file_index': ri,
                                'control_file_index': control_index, 'pair_count': len(rows),
                                'points': rows, 'value_oracle': 'Saved relative positions and IEEE float32 point values.',
                                'cursor': cursor}
        self.save()
        self.free_result(cursor)
        return cursor

    def retained_contracts(self, fixture):
        dictionary = self.cursor(self.call('SV.getHostInfo', retainResult=True))
        fields = {'osType': 'Windows', 'hostName': 'Synthesizer V Studio 2 Pro',
                  'hostVersion': '2.2.1', 'hostVersionNumber': 131585}
        for key, expected in fields.items():
            same(self.rpc('bridge.result.read', {'handle': dictionary, 'path': [key]}),
                 {'value': expected}, 'native retained dictionary ' + key)
        self.rpc('bridge.result.read', {'handle': dictionary, 'path': ['missing-paging-property']},
                 expected_error=-32602)
        self.free_result(dictionary)

        # Remove all earlier model owners so an existing Project handle cannot
        # conceal a missing retained-result publication reference.
        for token in self.owners[::-1]:
            self.release(token)
        same(self.owners, [], 'no earlier model owner before retained Project')
        model_cursor = self.cursor(self.call('SV.getProject', retainResult=True))
        published = self.rpc('bridge.result.read', {'handle': model_cursor})
        same(set(published), {'value'}, 'retained model envelope')
        project_value = published['value']
        project = self.own(project_value)
        same(project_value['__type__'], 'Project', 'retained model class')
        self.free_result(model_cursor)
        same(self.call('Project.getNumTracks', receiver=project), len(fixture['tracks']),
             'published model usable after its cursor was released')
        self.release(project)
        same(self.owners, [], 'all model owners released before finish')
        same(self.results, [], 'prior result owners released before expiry test')

        scalar = self.cursor(self.call('SV.blackKey', [61], retainResult=True))
        same(self.rpc('bridge.result.read', {'handle': scalar}), {'value': True}, 'native retained scalar')
        same(self.rpc('session.status', {})['active'], True, 'active session before explicit expiry')
        same(self.rpc('session.finish', {})['ok'], True, 'finish active paging session')
        same(self.rpc('session.status', {})['active'], False, 'inactive session before stale cursor read')
        self.rpc('bridge.result.read', {'handle': scalar}, expected_error=-32004)
        same(self.rpc('bridge.result.free', {'handle': scalar}), {'freed': False},
             'expired cursor read released cached scalar')
        self.results.remove(scalar)
        self.report['retained_contracts'] = {
            'dictionary_fields': fields, 'dictionary_cursor': dictionary,
            'model_cursor': model_cursor, 'published_project': project,
            'published_project_tracks': len(fixture['tracks']),
            'model_owner_survived_cursor_release': True,
            'scalar_cursor': scalar, 'scalar_value': True,
            'finish_expired_cursor': True, 'expired_cursor_released': True}
        self.save()

    def run(self, owner, fixture):
        info = self.rpc('sv_get_project_info', {})
        same(str(Path(info['fileName']).resolve()).casefold(),
             str(Path(owner['fixture']['copy']).resolve()).casefold(), 'loaded owned fixture')
        same(info['trackCount'], len(fixture['tracks']), 'sample track count')
        self.begin()
        same(self.rpc('session.status', {})['active'], True, 'SDK session active before cursor calls')
        project = self.own(self.call('SV.getProject'))
        self.curve(project, fixture)
        same(self.rpc('session.status', {})['active'], True, 'SDK session remains active through paging')
        same(self.rpc('sv_get_project_info', {}), info, 'read-only project info unchanged')
        self.retained_contracts(fixture)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid', type=int, required=True)
    parser.add_argument('--owned-report', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--base-url', default='http://127.0.0.1:28765/')
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    output = args.out / 'report.json'
    report = {'status': 'incomplete', 'calls': [], 'read_only': True,
              'limits': ['No model setter, voice, UI or clipboard operation.',
                         'Full native model/history preservation belongs to the outer controller.']}
    process = runner = None
    try:
        process, owner, fixture, admitted = admission(args)
        report.update(admitted)
        for path in (Path(__file__), Path(__file__).with_name('test_bridge_nonui_live.py')):
            report['sources'][str(path.resolve())] = sha(path)
        runner = PagingRunner(process, output, args.base_url, report)
        runner.run(owner, fixture)
        report['status'] = 'passed_bridge_result_paging'
    except Exception as error:
        report.update(status='failed', failure=repr(error))
    finally:
        if runner:
            try:
                runner.cleanup()
            except Exception as error:
                report.update(status='failed', cleanup_failure=repr(error))
        finalize_process(process, report)
        if runner:
            runner.save()
        else:
            output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(f"{report['status']}: {output}", flush=True)
    return 0 if report['status'] == 'passed_bridge_result_paging' else 1


if __name__ == '__main__':
    raise SystemExit(main())
