"""Independent business expectations through a real language client, no restart.

The exact owned host is admitted before any request. Every wire exchange and
value/effect assertion is retained. Restoration uses the verified internal open
on the same byte-identical copy, followed by a separate full native comparison.
"""
import argparse
import ctypes
from copy import deepcopy
from datetime import datetime, timezone
import importlib
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'sdk/clients/python/src'))
sys.path.insert(0, str(ROOT / 'tools'))
from svbridge import BridgeClient, RPCError
from bridge_live_evidence import EvidenceProxy
from capture_bridge_native_state import static_ranges
from test_bridge_catalogue_live import Sweep
from test_bridge_nonui_live import Runner, admission, finalize_process, same, sha
from generate_bridge_business_contracts import build


def terminal_business_status(report, negative_checks):
    """A failed executed case takes priority over incomplete coverage."""
    if any(p['status'] == 'failed' for p in report.get('phases', [])):
        return 'failed_business_cases'
    if (report['business_coverage']['verified_chosen_cases'] != 275
            or (negative_checks and report.get('negative_coverage', {}).get('remaining'))):
        return 'partial_business_cases'
    return 'completed_business_cases'


def windows_version():
    """Independent OS query used by the host's verified OS-name branch."""
    class Version(ctypes.Structure):
        _fields_ = [('size', ctypes.c_uint32), ('major', ctypes.c_uint32),
                    ('minor', ctypes.c_uint32), ('build', ctypes.c_uint32),
                    ('platform', ctypes.c_uint32), ('service_pack', ctypes.c_wchar * 128)]
    value = Version()
    value.size = ctypes.sizeof(value)
    function = ctypes.WinDLL('ntdll').RtlGetVersion
    function.argtypes = [ctypes.POINTER(Version)]
    function.restype = ctypes.c_long
    if function(ctypes.byref(value)) != 0 or value.major != 10:
        raise RuntimeError('Expected the independently verified Windows 10/11 name branch')
    return {'major': value.major, 'minor': value.minor, 'build': value.build,
            'platform': value.platform, 'name': 'Windows 11' if value.build >= 22000 else 'Windows 10'}


class BusinessRunner(Sweep):
    def __init__(self, process, output, report, fixture, owner, helpers, static_index):
        self.client = self.proxy = None
        super().__init__(process, output, 'http://127.0.0.1:28765/', report)
        self.defer_full_report = True
        self._checkpoint_sequence = 0
        self._final_report_written = False
        self.fixture_data, self.owner = fixture, owner
        self.contracts = build()['methods']
        self.ranges, self.static_evidence = static_ranges(static_index)
        self.helper_path = helpers / 'report.json' if helpers.is_dir() else helpers
        helper = json.loads(self.helper_path.read_text('utf-8'))
        same(helper['status'], 'passed', 'successful diagnostic-only helper build')
        self.helper_features = set(helper['features'])
        same('business-state-read' in self.helper_features, True, 'immediate independent business-state reader')
        self.outputs = {Path(r['path']).suffix: Path(r['path']) for r in helper['outputs']}
        for row in helper['outputs']:
            same(sha(row['path']), row['sha256'], 'helper output frozen bytes')
        for row in helper['sources']:
            same(sha(row['snapshot']), row['sha256'], 'helper frozen sources')
        report['helper_build'] = {'path': str(self.helper_path.resolve()), 'sha256': sha(self.helper_path)}
        report['static_evidence'] = self.static_evidence
        self.baseline = None
        self.negative_verified = set()

    def save(self):
        persistent = self.pending
        if self.client:
            self.owners = list(self.client.owners)
            self.results = list(self.client.result_owners)
            persistent = persistent or self.client.pending
        if self.proxy:
            persistent = persistent or self.proxy.failed
        claims = self.report.get('business_assertions', [])
        gaps = {name: reason for phase in self.report.get('phases', [])
                for name, reason in (phase.get('result') or {}).get('gaps', {}).items()}
        for phase in self.report.get('phases', []):
            if phase.get('status') == 'completed':
                for name in (phase.get('result') or {}).get('closes', []):
                    gaps.pop(name, None)
        methods = {}
        for name, spec in getattr(self, 'contracts', {}).items():
            rows = [r for r in claims if r['method'] == name]
            dimensions = {r['dimension'] for r in rows if r['passed']}
            required = {'return_value'}
            if spec['cases'][0].get('effects') is not None:
                required.add('effect')
            methods[name] = {'assertions': len(rows), 'dimensions': sorted(dimensions),
                             'required': sorted(required), 'failed': any(not r['passed'] for r in rows),
                             'gap': gaps.get(name),
                             'verified': bool(rows) and name not in gaps and required <= dimensions and not any(not r['passed'] for r in rows)}
        if methods:
            self.report['business_methods'] = methods
            self.report['business_coverage'] = {'specified': len(methods),
                'verified_chosen_cases': sum(v['verified'] for v in methods.values()),
                'remaining': [name for name, item in methods.items() if not item['verified']]}
        if self.report.get('negative_checks_requested'):
            negative = self.report.get('negative_assertions', [])
            names = {row['method'] for row in negative if row['passed']}
            self.report['negative_coverage'] = {
                'verified': len(names), 'remaining': sorted(set(getattr(self, 'contracts', {})) - names),
                'scope': '274 per-method excess-argument refusals before native entry; SV.print NUL wire refusal. Not all business bounds/types.'}
        # A proxy persists the pending marker before transmission, then clears
        # it after the complete response. Do not latch that in-flight marker.
        self.pending = persistent or bool(self.proxy and self.proxy.pending)
        try:
            super().save()
        finally:
            self.pending = persistent
        calls = len(self.report.get('calls', []))
        if calls >= getattr(self, '_logged_calls', 0) + 250:
            self._logged_calls = calls
            positive = self.report.get('business_coverage', {}).get('verified_chosen_cases', 0)
            negative = self.report.get('negative_coverage', {}).get('verified', 0)
            print(f'business progress: {calls} recorded RPCs, {positive} positive, {negative} selected negative', flush=True)

    def checkpoint(self, label):
        """Publish a new immutable full snapshot at a deliberate boundary."""
        label = re.sub(r'[^A-Za-z0-9_.-]', '-', label)[:80] or 'checkpoint'
        original_output, original_defer = self.output, self.defer_full_report
        while True:
            self._checkpoint_sequence += 1
            target = original_output.parent / f'checkpoint-{self._checkpoint_sequence:04d}-{label}.json'
            if not target.exists():
                break
        record = {'label': label, 'path': str(target.resolve()),
                  'calls': len(self.report.get('calls', [])), 'phase': self.phase}
        self.report.setdefault('checkpoints', []).append(record)
        try:
            self.output, self.defer_full_report = target, False
            self.save()
        except Exception as error:
            record['failure'] = repr(error)
            raise
        finally:
            self.output, self.defer_full_report = original_output, original_defer
        record['sha256'] = sha(target)
        return target

    def final_report(self):
        """Write canonical report.json once, after transport and host finalization."""
        if self._final_report_written:
            return self.output
        original_defer = self.defer_full_report
        try:
            self.defer_full_report = False
            self.save()
            self._final_report_written = True
        finally:
            self.defer_full_report = original_defer
        return self.output

    def rpc(self, method, params, **kwargs):
        if self.pending or not self.process.state()[0]:
            raise RuntimeError('No request after unknown completion or exact host exit')
        try:
            return self.client.rpc(method, params)
        finally:
            self.pending = self.client.pending
            self.save()

    def call(self, method, args=(), receiver=None, **extra):
        if extra:
            raise ValueError('The language client owns retained-result mechanics')
        if self.pending or not self.process.state()[0]:
            raise RuntimeError('No request after unknown completion or exact host exit')
        try:
            if self.report.get('negative_checks_requested') and method not in self.negative_verified:
                self.check_refusal(method, receiver)
            return self.client.call(method, args=args, receiver=receiver)
        finally:
            self.pending = self.client.pending
            self.save()

    def check_refusal(self, method, receiver):
        """Exercise an admitted rejection that cannot enter the host method BODY."""
        maximum = self.contracts[method]['arity_max']
        params = {'method': method, 'args': [None] * (maximum + 1)}
        expected = -32002
        scope = 'excess argument count rejected by bridge.c before session/native entry'
        if maximum < 0:
            same(method, 'SV.print', 'only unknown-arity method in this catalogue')
            params['args'], expected = ['invalid\0print'], -32602
            scope = 'embedded NUL rejected by shared argument parser before native entry'
        if receiver is not None:
            params['handle'] = receiver['__handle__'] if isinstance(receiver, dict) else receiver
        before = self.client.rpc('session.status', {})
        owners = (tuple(self.client.owners), tuple(self.client.result_owners))
        first = len(self.report['calls'])
        try:
            self.client.rpc('bridge.call', params)
        except RPCError as error:
            code = error.code
        else:
            raise AssertionError('Expected actual host refusal for ' + method)
        after = self.client.rpc('session.status', {})
        passed = (code == expected and before == after and owners ==
                  (tuple(self.client.owners), tuple(self.client.result_owners)) and not self.client.pending)
        self.report.setdefault('negative_assertions', []).append({
            'method': method, 'scope': scope, 'call': first, 'actual_code': code,
            'expected_code': expected, 'before_session': before, 'after_session': after,
            'owners_unchanged': owners == (tuple(self.client.owners), tuple(self.client.result_owners)),
            'passed': passed})
        self.save()
        same(passed, True, method + ' real host rejection and session/owner preservation')
        self.negative_verified.add(method)

    def read_result(self, receiver, method, args=()):
        return self.call(method, args, receiver)

    def release(self, token):
        if self.pending or (self.client and self.client.pending):
            return
        self.client.free(token)
        self.save()

    def expect(self, method, actual, expected, label, oracle, *, dimension='return_value'):
        if method not in self.contracts or dimension not in ('return_value', 'effect') or not oracle:
            raise ValueError('A business assertion needs its exact method, dimension and independent oracle')
        def equal(a, b):
            if isinstance(b, bool) or b is None or isinstance(b, str):
                return type(a) is type(b) and a == b
            if type(b) is int:
                return type(a) in (int, float) and not isinstance(a, bool) and a == b
            if isinstance(b, list):
                return isinstance(a, list) and len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
            if isinstance(b, dict):
                return isinstance(a, dict) and a.keys() == b.keys() and all(equal(a[k], v) for k, v in b.items())
            return type(a) in (int, float) and a == b
        passed = equal(actual, expected)
        self.report.setdefault('business_assertions', []).append({
            'method': method, 'dimension': dimension, 'label': label,
            'actual': deepcopy(actual), 'expected': deepcopy(expected), 'oracle': oracle, 'passed': passed})
        self.save()
        if not passed:
            raise AssertionError(f'{method} {label}: {actual!r} != {expected!r}')

    def metadata_business(self, cls, handle):
        key = 'sv2.business.' + cls
        value = {'enabled': True, 'number': 17, 'items': [1, None, '测试']}
        oracle = 'explicit independent metadata input and empty/singleton-map semantics'
        def call(name, args=()):
            return self.call(cls + '.' + name, args, handle)
        def expect(name, actual, expected, label, effect=False):
            self.expect(cls + '.' + name, actual, expected, label, oracle,
                        dimension='effect' if effect else 'return_value')
        keys = call('getScriptDataKeys')
        original = {k: call('getScriptData', [k]) for k in keys}
        expect('clearScriptData', call('clearScriptData'), None, 'clear VOID')
        expect('clearScriptData', call('getScriptDataKeys'), [], 'all keys cleared', True)
        expect('getScriptData', call('getScriptData', [key]), None, 'missing key null')
        expect('hasScriptData', call('hasScriptData', [key]), False, 'missing key absent')
        expect('setScriptData', call('setScriptData', [key, value]), None, 'store VOID')
        stored = call('getScriptData', [key])
        expect('setScriptData', stored, value, 'full recursive input stored', True)
        expect('getScriptData', stored, value, 'full recursive input returned')
        expect('getScriptDataKeys', call('getScriptDataKeys'), [key], 'complete singleton keys')
        expect('hasScriptData', call('hasScriptData', [key]), True, 'key present')
        expect('setScriptData', call('setScriptData', [key, None]), None, 'store null VOID')
        expect('hasScriptData', call('hasScriptData', [key]), True, 'null is still a present key')
        expect('getScriptData', call('getScriptData', [key]), None, 'explicit stored null')
        expect('removeScriptData', call('removeScriptData', [key]), None, 'remove VOID')
        expect('removeScriptData', call('getScriptDataKeys'), [], 'singleton removed', True)
        call('setScriptData', [key, value])
        expect('clearScriptData', call('clearScriptData'), None, 'nonempty clear VOID')
        expect('clearScriptData', call('getScriptDataKeys'), [], 'nonempty clear effect', True)
        for k, v in original.items():
            call('setScriptData', [k, v])
        same(set(call('getScriptDataKeys')), set(keys), 'original metadata keys restored')
        for k, v in original.items():
            same(call('getScriptData', [k]), v, 'original metadata value restored')

    def native_operation(self, label, action='read', **fields):
        if self.pending or self.client.pending or not self.process.state()[0]:
            raise RuntimeError('No native follow-up after unknown completion or host exit')
        target = self.output.parent / (label + '.native.json')
        request_path = self.output.parent / (label + '.request.json')
        if target.exists() or request_path.exists():
            raise ValueError('Native evidence labels must be unique')
        if action not in ('read', 'database', 'f0-readiness', 'f0'):
            raise ValueError('Unreviewed native diagnostic action')
        if any(fields.get(key) for key in ('inventory', 'installedSingers', 'voiceState', 'sdkVoice', 'localDatabase')):
            raise ValueError('Voice inventory/availability work is outside this goal')
        query = {'action': action, 'argument': 'project', 'index': 0, 'extended': True,
                 'explicit': False, 'inventory': False, 'voiceState': False, 'sdkVoice': False,
                 'localDatabase': False, 'expectedPath': self.owner['fixture']['copy'],
                 'retakesRead': False, 'refRangesRead': True,
                 'businessStateRead': True,
                 'playbackRead': True, 'playbackTransportRead': True,
                 'ranges': self.ranges, 'output': str(target.resolve())}
        query.update(fields)
        request_path.write_text(json.dumps(query) + '\n', encoding='utf-8')
        argv = [str(self.outputs['.exe']), str(self.report['pid']), str(self.process.path),
                str(self.report['creation_filetime']), str(self.outputs['.dll']), str(request_path.resolve())]
        row = {'label': label, 'request': str(request_path), 'request_sha256': sha(request_path), 'argv': argv}
        self.report.setdefault('native_steps', []).append(row)
        self.pending = True
        self.checkpoint('native-before-' + label)
        try:
            run = subprocess.run(argv, capture_output=True, text=True, encoding='utf-8', timeout=55)
        except subprocess.TimeoutExpired as error:
            row['failure'] = repr(error)
            self.save()
            raise
        row.update(exit_code=run.returncode, stdout=run.stdout, stderr=run.stderr)
        terminal = 'run terminal ' in run.stdout and run.stdout.endswith('unload terminal 1\n')
        if terminal:
            self.pending = False
        self.save()
        same(run.returncode, 0, 'native driver exit')
        same(terminal, True, 'terminal native run and unload')
        native = json.loads(target.read_text('utf-8'))
        row.update(native=str(target), native_sha256=sha(target))
        same([native[k] for k in ('setupStatus', 'status', 'cleanupStatus')], [0, 0, 0], 'native read statuses')
        same(native['snapshotValid'], True, 'full native snapshot valid')
        same(native['pid'], self.report['pid'], 'same native PID')
        assert native['guiBefore'] == native['guiAfter'] != native['worker']
        same(len(native['loadedByteChecks']), len(self.ranges), 'all loaded code gates')
        for actual, wanted in zip(native['loadedByteChecks'], self.ranges):
            same(actual['actualHex'], wanted['hex'], 'complete loaded original function bytes')
            same(actual['match'], True, 'loaded original code match')
        if action != 'database':
            for key in ('tracks', 'timeaxis', 'current', 'history'):
                same(native['before'][key], native['after'][key], 'read preserves native ' + key)
        self.save()
        return native

    def native_snapshot(self, label, retakes=False):
        return self.native_operation(label, retakesRead=retakes)['after']

    def finish_observation(self):
        # The first snapshot reads the environment BEFORE any model getter.
        index = sum(row['label'].startswith('business-immediate-finish') for row in self.report.get('native_steps', []))
        label = 'business-immediate-finish' + (('-' + str(index + 1)) if index else '')
        state = self.native_operation(label)['before']['businessState']
        self.report['finish_observation'] = state
        return {'finished': state['finished']}

    def retake_state(self, label, f):
        snapshot = self.native_snapshot(label, retakes=True)
        track = snapshot['tracks'][len(self.fixture_data['tracks'])]
        reference = track['refs'][1]
        same(reference['uuid'], self.call('NoteGroup.getUUID', receiver=f['scratch_group']), 'scratch Retake Group identity')
        same(len(reference['notes']), 1, 'single scratch Retake Note')
        return reference['notes'][0]['retakesRaw']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid', type=int, required=True)
    parser.add_argument('--owned-report', type=Path, required=True)
    parser.add_argument('--baseline', type=Path, required=True)
    parser.add_argument('--helpers', type=Path, required=True)
    parser.add_argument('--static-index', type=Path, required=True)
    parser.add_argument('--stdout-sink-report', type=Path)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--client', choices=('python', 'typescript'), default='python')
    parser.add_argument('--negative-checks', action='store_true')
    parser.add_argument('--phases', nargs='+', choices=('note', 'curves', 'structure', 'globals', 'computed', 'identity', 'finish', 'print', 'timer'),
                        default=['note', 'curves', 'structure', 'globals', 'computed'])
    args = parser.parse_args()
    if 'print' in args.phases and not args.stdout_sink_report:
        parser.error('The print case requires the admitted raw stdout sink report')
    args.base_url = 'http://127.0.0.1:28765/'
    args.out.mkdir(parents=True, exist_ok=False)
    path = args.out / 'report.json'
    report = {'status': 'incomplete', 'calls': [], 'business_assertions': [],
              'pending_remote_completion': False, 'restored': False, 'restart_permitted': False,
              'client_language': args.client, 'negative_checks_requested': args.negative_checks}
    process = runner = None
    proxies = []
    client_factory = BridgeClient
    try:
        process, owner, fixture, admitted = admission(args)
        report.update(admitted)
        closed = json.loads(args.baseline.read_text('utf-8'))
        same(closed['status'], 'passed_bridge_native_state', 'closed native baseline')
        for key in ('pid', 'creation_filetime', 'adapter_sha256', 'identity'):
            same(report[key], closed[key], 'baseline exact identity ' + key)
        report['baseline'] = {'path': str(args.baseline.resolve()), 'sha256': sha(args.baseline)}
        sources = [Path(__file__), Path(__file__).with_name('bridge_live_evidence.py'),
                   ROOT / 'sdk/clients/python/src/svbridge/client.py']
        sources.extend(Path(__file__).with_name('bridge_business_' + name + '.py') for name in args.phases)
        if 'timer' in args.phases:
            sources.append(Path(__file__).with_name('bridge_business_globals.py'))
        sources.extend(Path(__file__).with_name(name + '.py') for name in (
            'bridge_business_contract_common', 'bridge_business_note_contracts',
            'bridge_business_structure_contracts', 'bridge_business_other_contracts',
            'bridge_business_note', 'bridge_business_structure', 'test_bridge_catalogue_live', 'test_bridge_nonui_live', 'test_bridge_live'))
        sources.extend(ROOT / 'tools' / (name + '.py') for name in (
            'generate_bridge_business_contracts', 'report_bridge_coverage',
            'capture_bridge_native_state', 'revalidate_live_readonly', 'automation_interpolation_oracle'))
        sources.append(ROOT / 'sdk/backend/live/sv_thunk_tables.c')
        if args.client == 'typescript':
            from bridge_typescript_client import BridgeClient as TypeScriptClient
            client_factory = lambda url: TypeScriptClient(url, evidence_dir=args.out)
            sources += [Path(__file__).with_name('bridge_typescript_client.py'),
                        ROOT / 'sdk/clients/typescript/test/bridge_worker.mjs']
            sources += list((ROOT / 'sdk/clients/typescript/dist').glob('*.js'))
            sources += [ROOT / 'sdk/clients/typescript/package-lock.json']
        sources = list(dict.fromkeys(sources))
        for source in sources:
            report['sources'][str(source.resolve())] = sha(source)
            (args.out / source.name).write_bytes(source.read_bytes())
        runner = BusinessRunner(process, path, report, fixture, owner, args.helpers, args.static_index)
        if args.stdout_sink_report:
            sink = json.loads(args.stdout_sink_report.read_bytes())
            same(sink['status'], 'passed_stdout_sink_observation', 'actual raw stdout sink observation')
            for key in ('pid', 'creation_filetime', 'adapter_sha256'):
                same(sink[key], report[key], 'same stdout host ' + key)
            same(sink['stable'], True, 'stable actual stream/CRT ownership')
            same(sink['before']['writeSuppressed'], False, 'stdout stream accepts writes')
            same('console-read' in runner.helper_features, True, 'frozen standard WinAPI console reader')
            runner.stdout_sink = sink
            report['stdout_sink_evidence'] = {'path': str(args.stdout_sink_report.resolve()), 'sha256': sha(args.stdout_sink_report)}
        with EvidenceProxy(report, runner.save, emergency_path=args.out / 'proxy-failure.json',
                           journal_path=args.out / 'wire-journal.ndjson') as proxy:
            proxies.append(proxy)
            runner.proxy = proxy
            runner.client = client_factory(proxy.url)
            report['client_runtime'] = {'language': args.client, 'recording_proxy_url': proxy.url,
                'host_url': 'http://127.0.0.1:28765/', 'transport': 'unchanged HTTP forwarding; no fabricated replies',
                'driver': str(Path(__file__).resolve())}
            if args.client == 'typescript':
                report['client_runtime'].update(worker_pid=runner.client.worker_pid,
                    worker_argv=runner.client.worker_argv,
                    stderr_path=str(runner.client.stderr_path))
            else:
                report['client_runtime'].update(interpreter=sys.executable,
                    module=str(ROOT / 'sdk/clients/python/src/svbridge/client.py'))
            runner.checkpoint('admitted')
            same(runner.rpc('session.status', {})['active'], False, 'initial inactive session')
            with runner.client.session():
                runner.baseline = runner.native_snapshot('business-initial')
                os_version = windows_version()
                report['independent_os_version'] = os_version
                runner.host_info_expected = {'hostName': 'Synthesizer V Studio 2 Pro',
                    'hostVersion': '2.2.1', 'hostVersionNumber': 131585,
                    'osType': 'Windows', 'osName': os_version['name'],
                    'languageCode': runner.baseline['businessState']['languageCode']}
                for key in ('tracks', 'timeaxis', 'current', 'history'):
                    actual = runner.baseline[key]
                    if key == 'tracks':
                        actual = json.loads(json.dumps(actual))
                        for track in actual:
                            for ref in track['refs']:
                                ref.pop('timeRangeRaw', None)
                    elif key == 'history':
                        actual = dict(actual)
                        actual.pop('nextTransaction', None)
                    same(actual, closed['after'][key], 'fresh native baseline ' + key)
                runner.phase = 'fixture'
                report['mutations_started'] = True
                f = runner.fixture(fixture)
                for name in args.phases:
                    runner.phase = name
                    print('business phase ' + name, flush=True)
                    row = {'phase': name}
                    report.setdefault('phases', []).append(row)
                    try:
                        module = importlib.import_module('bridge_business_' + name)
                        result = module.run(runner, f, runner.native_operation) if name == 'computed' else module.run(runner, f)
                        row.update(status='completed', result=result)
                    except Exception as error:
                        row.update(status='failed', failure=repr(error))
                        if runner.pending or runner.client.pending or not process.state()[0]:
                            raise
                    runner.checkpoint('phase-' + name)
            runner.save()
            report['owners_released'] = not runner.client.owners and not runner.client.result_owners
            same(report['owners_released'], True, 'all language-client owners released')
            same(runner.rpc('session.status', {})['active'], False, 'inactive after client scope')
            # Project reload is the same-process native operation, not restart.
            runner.rpc('ui.open_project', {'path': owner['fixture']['copy']})
            info = runner.rpc('sv_get_project_info', {})
            same(info['trackCount'], len(fixture['tracks']), 'original fixture tracks restored')
            runner.rpc('session.finish', {})
            same(runner.rpc('session.status', {})['active'], False, 'inactive after native reopen')
            runner.client.close()
            report['native_reopened'] = True
            report['status'] = terminal_business_status(report, args.negative_checks)
    except Exception as error:
        report.update(status='failed', failure=repr(error))
    finally:
        if (runner and report.get('mutations_started') and not report.get('native_reopened')
                and runner.client and not runner.client.pending and not runner.pending
                and not runner.proxy.failed):
            # A known failure may have interrupted fixture/owner cleanup. The
            # original proxy has closed; use a recorded recovery transport only
            # after proving no previous operation remains unresolved.
            report['pre_recovery_owners'] = list(runner.client.owners)
            report['pre_recovery_results'] = list(runner.client.result_owners)
            try:
                if not process.state()[0]:
                    raise RuntimeError('Exact host exited before known-failure recovery')
                with EvidenceProxy(report, runner.save, emergency_path=args.out / 'recovery-proxy-failure.json',
                                   journal_path=args.out / 'recovery-wire-journal.ndjson') as recovery:
                    proxies.append(recovery)
                    runner.proxy = recovery
                    if hasattr(runner.client, 'stop_worker'):
                        runner.client.stop_worker()
                    runner.client = client_factory(recovery.url)
                    runner.phase = 'known-failure-recovery'
                    runner.rpc('ui.open_project', {'path': owner['fixture']['copy']})
                    same(runner.rpc('sv_get_project_info', {})['trackCount'], len(fixture['tracks']),
                         'known-failure recovery original track count')
                    runner.rpc('session.finish', {})
                    same(runner.rpc('session.status', {})['active'], False, 'known-failure recovery inactive')
                    runner.client.close()
                    report['native_reopened'] = True
            except Exception as error:
                report['recovery_failure'] = repr(error)
        if runner and hasattr(runner.client, 'stop_worker'):
            try:
                runner.client.stop_worker()
            except Exception as error:
                report.update(status='failed', worker_cleanup_failure=repr(error))
        report['wire_journals'] = []
        for proxy in proxies:
            manifest = proxy.journal_manifest
            if not isinstance(manifest, dict) or manifest.get('closed') is not True:
                report.update(status='failed', journal_manifest_failure='Proxy journal did not close')
            elif manifest.get('record_count') or manifest.get('byte_count') or manifest.get('write_failed'):
                # Lazy zero-call proxies have no file; failed writes must still
                # retain their real failure manifest in the terminal report.
                report['wire_journals'].append(manifest)
        finalize_process(process, report)
        if runner:
            runner.final_report()
        else:
            Runner(None, path, args.base_url, report).save()
    print(json.dumps({'status': report['status'],
                      'verified': report.get('business_coverage', {}).get('verified_chosen_cases'),
                      'remaining': len(report.get('business_coverage', {}).get('remaining', [])),
                      'report': str(path)}), flush=True)
    return 0 if report['status'] in ('partial_business_cases', 'completed_business_cases') else 1


if __name__ == '__main__':
    raise SystemExit(main())
