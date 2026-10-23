"""Owned exact-process, read-only non-UI bridge acceptance; never launches a host.

Only this runner's HTTP calls are performed. Native history/model snapshots
belong to the outer run. Computed values use the native generic route only. Fixture data establishes
identity/source note count and static evidence establishes field shapes. Computed
arrays may legitimately be empty; no independent computed-value oracle is claimed.
"""
from __future__ import annotations

import argparse
import ctypes
from ctypes import wintypes
from datetime import datetime, timezone
import hashlib
import http.client
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from urllib.parse import urlsplit

from test_bridge_live import Process, handle_value

ROOT = Path(__file__).resolve().parents[2]
QUARTER = 705600000
sys.path.insert(0, str(ROOT / 'tools'))
from revalidate_live_readonly import snapshot


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def same(actual, expected, label):
    if actual != expected or (isinstance(expected, bool) and type(actual) is not bool):
        raise AssertionError(f'{label}: {actual!r} != {expected!r}')


def creation_filetime(process):
    kernel = process.kernel
    kernel.GetProcessTimes.argtypes = [wintypes.HANDLE] + [ctypes.POINTER(wintypes.FILETIME)] * 4
    kernel.GetProcessTimes.restype = wintypes.BOOL
    values = [wintypes.FILETIME() for _ in range(4)]
    if not kernel.GetProcessTimes(process.handle, *map(ctypes.byref, values)):
        raise ctypes.WinError(ctypes.get_last_error())
    return (values[0].dwHighDateTime << 32) | values[0].dwLowDateTime


def started_filetime(text):
    # PowerShell reports seven decimal places; retain the final 100 ns digit.
    text = text.removesuffix('Z')
    whole, _, fraction = text.partition('.')
    stamp = datetime.fromisoformat(whole).replace(tzinfo=timezone.utc)
    epoch = datetime(1601, 1, 1, tzinfo=timezone.utc)
    return int((stamp - epoch).total_seconds()) * 10000000 + int((fraction + '0000000')[:7])


def seconds_at(blick, tempos):
    """Independent piecewise constant tempo integration, for nonnegative probes."""
    assert blick >= 0 and tempos and tempos[0]['position'] == 0
    total = 0.0
    for i, mark in enumerate(tempos):
        begin = mark['position']
        end = min(blick, tempos[i + 1]['position']) if i + 1 < len(tempos) else blick
        if end > begin:
            total += (end - begin) * 60.0 / (mark['bpm'] * QUARTER)
        if end == blick:
            break
    return total


class Runner:
    def __init__(self, process, output, base_url, report):
        self.process, self.output, self.report = process, output, report
        self.url = urlsplit(base_url)
        if self.url.scheme != 'http' or self.url.hostname not in ('127.0.0.1', 'localhost'):
            raise ValueError('Only a local HTTP RPC endpoint is accepted')
        if self.url.username or self.url.password or self.url.query or self.url.fragment:
            raise ValueError('Unexpected URL credentials/query/fragment')
        self.owners = []
        self.results = []
        self.pending = False
        self.admitted = False
        self.defer_full_report = False

    def save(self):
        self.report['pending_remote_completion'] = self.pending
        self.report['remaining_owners'] = self.owners[:]
        self.report['remaining_results'] = self.results[:]
        if self.defer_full_report:
            return
        temporary = None
        try:
            # Stream the report instead of retaining a second complete JSON
            # string and UTF-8 copy. A single encoder token can still be long;
            # bound each text write so its UTF-8 conversion remains bounded.
            with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', newline='\n',
                    dir=self.output.parent, prefix='.' + self.output.name + '.',
                    suffix='.tmp', delete=False) as stream:
                temporary = Path(stream.name)
                encoder = json.JSONEncoder(ensure_ascii=False, allow_nan=False,
                                           separators=(',', ':'))
                for piece in encoder.iterencode(self.report):
                    for start in range(0, len(piece), 65536):
                        stream.write(piece[start:start + 65536])
                stream.write('\n')
                stream.flush()
            # Same-directory replacement publishes only a complete, closed
            # report; serialization/write failure leaves the prior one intact.
            for attempt in range(3):
                try:
                    os.replace(temporary, self.output)
                    break
                except PermissionError as error:
                    if getattr(error, 'winerror', None) not in (5, 32, 33) or attempt == 2:
                        raise
                    # Retry only the local file publication, never host work.
                    time.sleep(.05 * (attempt + 1))
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def rpc(self, method, params, *, expected_error=None):
        if self.pending:
            raise RuntimeError('Prior remote completion is unknown; no follow-up request')
        if not self.process.state()[0]:
            raise RuntimeError('Exact host process exited')
        request = {'jsonrpc': '2.0', 'id': len(self.report['calls']) + 1,
                   'method': method, 'params': params}
        row = {'request': request, 'utc': datetime.now(timezone.utc).isoformat()}
        self.report['calls'].append(row)
        self.pending = True
        self.save()
        connection = http.client.HTTPConnection(self.url.hostname, self.url.port or 80, timeout=30)
        try:
            connection.request('POST', self.url.path or '/',
                               json.dumps(request, ensure_ascii=True, allow_nan=False).encode(),
                               {'Content-Type': 'application/json'})
            response = connection.getresponse()
            raw = response.read(1048577)
            row.update(http_status=response.status, response=raw.decode('utf-8'))
            if response.status != 200 or len(raw) > 1048576:
                raise RuntimeError('Unusable HTTP response; completion remains unknown')
            frame = json.loads(row['response'])
            same(frame.get('id'), request['id'], 'RPC response id')
            if not ('result' in frame) ^ ('error' in frame):
                raise RuntimeError('Malformed RPC response')
            error = frame.get('error', {})
            # A timeout response does not establish cancellation of GUI work.
            if error.get('code') == -32001 or error.get('pendingRemoteCompletion') is True:
                raise RuntimeError('Remote GUI completion is unknown')
            self.pending = False
            self.save()
            if 'error' in frame:
                if expected_error is not None:
                    same(frame['error']['code'], expected_error, 'expected RPC refusal')
                    return frame['error']
                raise AssertionError(frame['error'])
            self.register_returned_owners(frame['result'])
            self.save()
            if expected_error is not None:
                raise AssertionError('Expected RPC refusal was accepted')
            return frame['result']
        except Exception as error:
            row['failure'] = repr(error)
            self.save()
            raise
        finally:
            connection.close()

    def call(self, method, args=(), receiver=None, **extra):
        params = {'method': method, 'args': list(args), **extra}
        if receiver is not None:
            params['handle'] = receiver
        return self.rpc('bridge.call', params)

    def register_returned_owners(self, value):
        # Record owners before the caller can fail a shape/value assertion.
        if isinstance(value, dict):
            token = value.get('__handle__')
            if type(token) is int and token > 0 and token not in self.owners:
                self.owners.append(token)
            cursor = value.get('__result__')
            if type(cursor) is int and cursor > 0 and cursor not in self.results:
                self.results.append(cursor)
            for child in value.values():
                self.register_returned_owners(child)
        elif isinstance(value, list):
            for child in value:
                self.register_returned_owners(child)

    def own(self, value):
        token = handle_value(value)
        if token not in self.owners:
            self.owners.append(token)
        self.save()
        return token

    remember = own

    def release(self, token):
        self.rpc('bridge.free', {'handle': token})
        self.owners.remove(token)
        self.save()

    def begin(self):
        initial = self.rpc('session.status', {})
        same(initial['active'], False, 'initial inactive session')
        self.admitted = True
        self.report['initial_session'] = initial
        self.rpc('session.begin', {})

    def run(self, owner, fixture):
        info = self.rpc('sv_get_project_info', {})
        same(str(Path(info['fileName']).resolve()).casefold(),
             str(Path(owner['fixture']['copy']).resolve()).casefold(), 'loaded owned fixture')
        same(info['trackCount'], len(fixture['tracks']), 'track count')
        self.begin()
        host = self.call('SV.getHostInfo')
        for key, expected in {'osType': 'Windows', 'hostName': 'Synthesizer V Studio 2 Pro',
                              'hostVersion': '2.2.1', 'hostVersionNumber': 131585}.items():
            same(host[key], expected, 'host info ' + key)
        assert isinstance(host['osName'], str) and isinstance(host['languageCode'], str)
        for pitch in range(60, 72):
            same(self.call('SV.blackKey', [pitch]), pitch % 12 in (1, 3, 6, 8, 10), 'blackKey')
        # Positive non-tie inputs avoid the host's special negative rounding rule.
        for blick, grid, expected in [(9007199254740993, 1, 9007199254740993),
                                       (9007199254740993, 8, 9007199254740992),
                                       (2147483649, 1, 2147483649)]:
            value = self.call('SV.blickRoundTo', [blick, grid])
            assert type(value) is int
            same(value, expected, 'exact INT64 blickRoundTo')
        project = self.own(self.call('SV.getProject'))
        axis = self.own(self.call('Project.getTimeAxis', receiver=project))
        self.time_axis(axis, fixture['time'])
        self.computed_group(project, fixture)
        same(self.rpc('sv_get_project_info', {}), info, 'read-only project info')

    def time_axis(self, axis, source):
        meters = source['meter']
        # This acceptance targets the supplied sample, not a guessed multi-meter algorithm.
        same(len(meters), 1, 'single sample meter oracle')
        same(meters[0]['index'], 0, 'initial meter index')
        bar = QUARTER * 4 * meters[0]['numerator'] // meters[0]['denominator']
        expected_meter = {'position': 0, 'positionBlick': 0,
                          'numerator': meters[0]['numerator'], 'denominator': meters[0]['denominator']}
        probes = sorted(set([0, QUARTER, bar - 1, bar, bar + QUARTER] +
                            [mark['position'] for mark in source['tempo']]))
        for blick in probes:
            same(self.call('TimeAxis.getMeasureAt', [blick], axis), blick // bar, 'measure at')
            same(self.call('TimeAxis.getMeasureMarkAtBlick', [blick], axis), expected_meter, 'meter at blick')
            mark = max((m for m in source['tempo'] if m['position'] <= blick), key=lambda m: m['position'])
            actual = self.call('TimeAxis.getTempoMarkAt', [blick], axis)
            same(actual['position'], mark['position'], 'tempo position')
            same(actual['bpm'], mark['bpm'], 'tempo BPM')
            assert math.isclose(actual['positionSeconds'], seconds_at(mark['position'], source['tempo']), abs_tol=1e-9)
            seconds = seconds_at(blick, source['tempo'])
            assert math.isclose(self.call('TimeAxis.getSecondsFromBlick', [blick], axis), seconds, abs_tol=1e-9)
            back = self.call('TimeAxis.getBlickFromSeconds', [seconds], axis)
            assert type(back) is int and abs(back - blick) <= 1
        for measure in (0, 1, 3):
            same(self.call('TimeAxis.getMeasureMarkAt', [measure], axis), expected_meter, 'meter at measure')
        self.report['time_axis_oracle'] = {'file_time': source, 'blick_probes': probes,
                                           'inverse_tolerance_blick': 1}

    def computed_group(self, project, fixture):
        library = {g['uuid']: g for g in fixture['library']}
        candidates = [(len(library[ref['groupID']]['notes']), ti, ri, ref['groupID'])
                      for ti, track in enumerate(fixture['tracks'])
                      for ri, ref in enumerate(track['groups'], 1)
                      if library[ref['groupID']]['notes']]
        count, ti, ri, uuid = min(candidates)
        track = self.own(self.call('Project.getTrack', [ti + 1], project))
        reference = self.own(self.call('Track.getGroupReference', [ri + 1], track))
        group = self.own(self.call('NoteGroupReference.getTarget', receiver=reference))
        same(self.call('NoteGroup.getUUID', receiver=group), uuid, 'computed group file identity')
        same(self.call('NoteGroup.getNumNotes', receiver=group), count, 'computed group note count')
        values = {}
        for method in ('SV.getPhonemesForGroup', 'SV.getComputedAttributesForGroup'):
            cursor = self.call(method, [{'__handle__': reference}], retainResult=True)
            token = cursor.get('__result__') if isinstance(cursor, dict) else None
            assert type(token) is int and token > 0 and set(cursor) == {'__result__'}
            if token not in self.results:
                self.results.append(token)
            self.save()
            # The official BODY returns ARRAY0 if its computation cache cannot
            # supply a complete result. Saved Notes establish object identity,
            # not the current number of computed rows. Never poll for readiness.
            page = self.rpc('bridge.result.read', {'handle': token, 'offset': 0, 'limit': 1})
            total = page['count']
            assert type(total) is int and total >= 0
            same(page['offset'], 0, 'initial computed result offset')
            same(len(page['value']), min(total, 1), 'initial computed result page')
            rows = list(page['value'])
            for index in range(1, total):
                page = self.rpc('bridge.result.read', {'handle': token, 'offset': index, 'limit': 1})
                same(page['count'], total, 'stable cached computed result count')
                same(page['offset'], index, 'result page offset')
                same(len(page['value']), 1, 'one complete row per page')
                rows.extend(page['value'])
            empty = self.rpc('bridge.result.read', {'handle': token, 'offset': total, 'limit': 1})
            same(empty, {'value': [], 'count': total, 'offset': total}, 'complete cursor boundary')
            values[method] = rows
            same(self.rpc('bridge.result.free', {'handle': token}), {'freed': True}, 'result owner release')
            self.results.remove(token)
            self.save()
        phonemes = values['SV.getPhonemesForGroup']
        attrs = values['SV.getComputedAttributesForGroup']
        assert all(isinstance(row, str) for row in phonemes)
        for row in attrs:
            same(set(row), {'accent', 'rapTone', 'rapIntonation', 'phonemes'}, 'computed attribute schema')
            assert isinstance(row['phonemes'], list)
            for phone in row['phonemes']:
                same(set(phone), {'symbol', 'language', 'activity', 'position'}, 'computed phoneme schema')
                assert isinstance(phone['symbol'], str) and isinstance(phone['language'], str)
                for key in ('activity', 'position'):
                    # Official BODY maps NaN computation fields to VOID/null.
                    value = phone[key]
                    assert value is None or (type(value) in (float, int) and math.isfinite(value))
        self.report['computed_group'] = {'track': ti, 'ref': ri, 'groupUUID': uuid,
                                         'notes': count, 'results': values,
                                         'computed_counts': {key: len(rows) for key, rows in values.items()},
                                         'oracle_scope': 'Native generic results: source identity/note count, cached pagination and shapes of present rows only. Official BODY permits empty computed arrays; no nonempty acoustic result or independent computed-value oracle is claimed.'}

    def cleanup(self, *, finish=True):
        if self.pending or not self.admitted:
            return
        for token in self.results[::-1]:
            self.rpc('bridge.result.free', {'handle': token})
            self.results.remove(token)
            self.save()
        for token in self.owners[::-1]:
            self.rpc('bridge.free', {'handle': token})
            self.owners.remove(token)
            self.save()
        if finish:
            self.rpc('session.finish', {})
            final = self.rpc('session.status', {})
            same(final['active'], False, 'final inactive session')
            self.report['final_session'] = final
        self.report['owners_released'] = True


Harness = Runner


def finalize_process(process, report):
    """Record final identity/survival/files and close; preserve the original failure.

    No RPC or recovery is attempted here, including when remote work is pending.
    Each observation can fail independently without preventing the others.
    """
    if process:
        try:
            observed = snapshot()
            report['final_identity'] = observed
            same(observed, report['identity'], 'final listener identity')
        except Exception as error:
            report.update(status='failed', identity_failure=repr(error))
        try:
            report['alive'], report['exit_code'] = process.state(10000)
            if not report['alive']:
                report.update(status='failed', survival_failure='Exact process exited')
        except Exception as error:
            report.update(status='failed', survival_observation_failure=repr(error))
        try:
            process.close()
        except Exception as error:
            report.update(status='failed', process_close_failure=repr(error))
    if 'fixture' in report:
        try:
            report['fixture_unchanged'] = all(
                sha(report['fixture'][key]) == report['fixture']['sha256'] for key in ('source', 'copy'))
            if not report['fixture_unchanged']:
                report.update(status='failed', fixture_failure='Owned fixture bytes changed')
        except Exception as error:
            report.update(status='failed', fixture_unchanged=False, fixture_failure=repr(error))


def admission(args):
    """Read-only OS/file admission. args: pid, owned_report(Path), out(Path), base_url.

    Returns (Process, owner_dict, fixture_dict, report_dict). Caller creates its
    output directory and Runner, then closes the process in its finally block.
    """
    owner = json.loads(Path(args.owned_report).read_text('utf-8'))
    same(owner['status'], 'deployed_and_open_readback_passed', 'owned deployment status')
    same(owner['new_pid'], args.pid, 'owned PID')
    same(owner['creation_flags'], 'DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP', 'detached ownership')
    observed = snapshot()
    same(observed, owner['after'], 'exact listener identity')
    process = Process(args.pid)
    try:
        same(str(process.path).casefold(), owner['after']['path'].casefold(), 'owned executable path')
        created = creation_filetime(process)
        supplied_filetime = owner.get('creation_filetime', owner['after'].get('creation_filetime'))
        if supplied_filetime is not None:
            same(created, supplied_filetime, 'owned exact creation FILETIME')
        else:
            # CIM's CreationDate can truncate the final 100 ns digit. The exact
            # listener tuple is checked above; retain native FILETIME for this run.
            assert abs(created - started_filetime(owner['after']['started'])) < 10
        installed = process.path.with_name('dwmapi.dll')
        for path in (installed, ROOT / 'adapter/dwmapi.dll'):
            same(sha(path), owner['installed_after_sha256'], 'deployed/local adapter hash')
        command = ['powershell.exe', '-NoLogo', '-NoProfile', '-NonInteractive', '-Command',
                   "$ErrorActionPreference='Stop'; @((Get-Process -Id " + str(int(args.pid)) +
                   ").Modules | Where-Object { $_.ModuleName -like '*probe*' -or $_.ModuleName -eq 'dwmapi.dll' } | Select-Object ModuleName,FileName) | ConvertTo-Json -Compress"]
        modules = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', check=True, timeout=20)
        rows = json.loads(modules.stdout)
        if isinstance(rows, dict):
            rows = [rows]
        same(len(rows), 2, 'only adapter and official forwarder are loaded')
        same({Path(row['FileName']).resolve() for row in rows},
             {installed.resolve(), (Path(os.environ['SystemRoot']) / 'System32/dwmapi.dll').resolve()},
             'loaded DLL module paths')
        assert all(row['ModuleName'].lower() == 'dwmapi.dll' for row in rows)
        fixture = owner['fixture']
        for path in (fixture['source'], fixture['copy']):
            same(sha(path), fixture['sha256'], 'owned fixture bytes')
        data = json.loads(Path(fixture['source']).read_text('utf-8-sig').rstrip('\0'))
        report = {'status': 'incomplete', 'calls': [], 'pid': args.pid,
                  'creation_filetime': created, 'identity': observed,
                  'ownership': {'path': str(Path(args.owned_report).resolve()), 'sha256': sha(args.owned_report)},
                  'adapter_sha256': sha(installed), 'fixture': fixture,
                  'module_observation': {'argv': command, 'stdout': modules.stdout, 'stderr': modules.stderr,
                                         'exit_code': modules.returncode},
                  'sources': {str(Path(__file__).resolve()): sha(__file__),
                              str(Path(__file__).with_name('test_bridge_live.py')): sha(Path(__file__).with_name('test_bridge_live.py')),
                              str(ROOT / 'tools/revalidate_live_readonly.py'): sha(ROOT / 'tools/revalidate_live_readonly.py')}}
        return process, owner, data, report
    except Exception:
        process.close()
        raise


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
              'limits': ['No setter, native history snapshot, voice availability, UI or clipboard operation.',
                         'Computed native results are checked for source identity, stable cursor counts and shapes of present rows only; empty arrays are official valid results. No independent computed-value oracle is claimed.']}
    process = runner = None
    try:
        process, owner, data, admitted_report = admission(args)
        report.update(admitted_report)
        runner = Runner(process, output, args.base_url, report)
        runner.run(owner, data)
        report['status'] = 'passed_nonui_readonly_bridge'
    except Exception as error:
        report.update(status='failed', failure=repr(error))
    finally:
        if runner:
            try:
                runner.cleanup()
            except Exception as error:
                report.update(status='failed', cleanup_failure=repr(error))
        finalize_process(process, report)
        try:
            if runner:
                runner.save()
            else:
                output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
        except Exception as error:
            report.update(status='failed', report_write_failure=repr(error))
            print(json.dumps(report, ensure_ascii=True), flush=True)
    print(f"{report['status']}: {output}", flush=True)
    return 0 if report['status'].startswith('passed_') else 1


if __name__ == '__main__':
    raise SystemExit(main())
