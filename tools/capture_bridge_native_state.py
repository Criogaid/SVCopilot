"""Capture native read/end state through a supplied frozen helper; never builds/deploys."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'sdk/tests'))
from test_bridge_nonui_live import Runner, admission, same, sha


def static_ranges(index_path):
    index = json.loads(index_path.read_text('utf-8'))
    pe_path = ROOT / 'captures/synthv-unpacked-fixed.exe'
    same(sha(pe_path), index['input_sha256'], 'static original PE hash')
    pe = pe_path.read_bytes()
    ranges = []
    for entry in index['functions']:
        path = Path(entry['path'])
        if not path.is_absolute():
            path = ROOT / path
        same(sha(path), entry['sha256'], 'static function capture hash')
        function = json.loads(path.read_text('utf-8'))
        same(function['bytes_equal_flat_rva'], True, 'complete static original bytes')
        same(function['label'], entry['label'], 'static function label')
        begin, end = int(function['va'], 0), int(function['end_va'], 0)
        same(begin, int(entry['va'], 0), 'static function start')
        same(end, int(entry['end_va'], 0), 'static function end')
        raw = bytes.fromhex(function['bytes_hex'])
        assert 0 < len(raw) < 65536 and end - begin == len(raw)
        offset = begin - 0x140000000
        assert offset >= 0 and offset + len(raw) <= len(pe)
        same(pe[offset:offset + len(raw)], raw, 'original PE complete function bytes')
        ranges.append({'label': entry['label'], 'address': begin, 'hex': raw.hex()})
    assert 0 < len(ranges) <= 64 and len({r['label'] for r in ranges}) == len(ranges)
    return ranges, {'path': str(index_path.resolve()), 'sha256': sha(index_path),
                    'input': {'path': str(pe_path), 'sha256': sha(pe_path)}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pid', type=int, required=True)
    parser.add_argument('--owned-report', type=Path, required=True)
    parser.add_argument('--helpers', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--static-index', type=Path, required=True)
    parser.add_argument('--action', choices=('read', 'end'), default='read')
    parser.add_argument('--baseline', type=Path)
    args = parser.parse_args()
    args.base_url = 'http://127.0.0.1:28765/'
    args.out.mkdir(parents=True, exist_ok=False)
    report_path = args.out / 'report.json'
    report = {'status': 'incomplete', 'restored': False, 'pending_remote_completion': False, 'calls': []}
    process = client = None

    def save():
        if client:
            client.save()
        else:
            report_path.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')

    try:
        ranges, static_evidence = static_ranges(args.static_index)
        process, owner, _, admitted = admission(args)
        report.update(admitted)
        report['static_evidence'] = static_evidence
        client = Runner(process, report_path, args.base_url, report)
        client.admitted = True
        helper_path = args.helpers / 'report.json' if args.helpers.is_dir() else args.helpers
        helpers = json.loads(helper_path.read_text('utf-8'))
        same(helpers['status'], 'passed', 'strict helper build')
        assert 'timeaxis' in helpers['features']
        outputs = {Path(row['path']).suffix.lower(): Path(row['path']) for row in helpers['outputs']}
        same(set(outputs), {'.exe', '.dll'}, 'exact helper outputs')
        for row in helpers['outputs']:
            same(sha(row['path']), row['sha256'], 'frozen helper output hash')
        for row in helpers['sources']:
            same(sha(row['snapshot']), row['sha256'], 'frozen helper source hash')
        report['helper_build'] = {'path': str(helper_path.resolve()), 'sha256': sha(helper_path)}
        report['sources'][str(Path(__file__).resolve())] = sha(__file__)
        report['source_snapshots'] = []
        for source, digest in report['sources'].items():
            original = Path(source)
            snapshot = (args.out / original.name).resolve()
            same(sha(original), digest, 'admitted native capture source unchanged')
            snapshot.write_bytes(original.read_bytes())
            same(sha(snapshot), digest, 'frozen native capture source bytes')
            report['source_snapshots'].append({'path': source, 'snapshot': str(snapshot), 'sha256': digest})
        target = (args.out / 'native.json').resolve()
        request_path = (args.out / 'request.json').resolve()
        request = {'action': args.action, 'argument': 'project', 'index': 0, 'extended': True,
                   'explicit': False, 'inventory': False, 'voiceState': False, 'sdkVoice': False,
                   'localDatabase': False, 'expectedPath': owner['fixture']['copy'],
                   'ranges': ranges, 'output': str(target)}
        request_path.write_text(json.dumps(request) + '\n', encoding='utf-8')
        report['request'] = {'path': str(request_path), 'sha256': sha(request_path)}
        argv = [str(outputs['.exe']), str(args.pid), str(process.path),
                str(report['creation_filetime']), str(outputs['.dll']), str(request_path)]
        report['driver'] = {'argv': argv}
        client.pending = True
        save()
        try:
            run = subprocess.run(argv, capture_output=True, text=True, encoding='utf-8', timeout=110)
        except subprocess.TimeoutExpired as error:
            report['driver'].update(timeout=True, stdout=error.stdout.decode('utf-8', errors='replace') if isinstance(error.stdout, bytes) else error.stdout,
                                    stderr=error.stderr.decode('utf-8', errors='replace') if isinstance(error.stderr, bytes) else error.stderr)
            raise
        report['driver'].update(exit_code=run.returncode, stdout=run.stdout, stderr=run.stderr)
        terminal = 'run terminal ' in run.stdout and run.stdout.endswith('unload terminal 1\n')
        if terminal:
            client.pending = False
        save()
        same(run.returncode, 0, 'native driver exit')
        same(terminal, True, 'terminal native run/unload')
        assert 'run terminal 0\n' in run.stdout
        native = json.loads(target.read_text('utf-8'))
        report.update(native={'path': str(target), 'sha256': sha(target)}, before=native['before'], after=native['after'])
        same([native[k] for k in ('setupStatus', 'status', 'cleanupStatus')], [0, 0, 0], 'native statuses')
        same(native['snapshotValid'], True, 'valid complete snapshot')
        same(native['pid'], args.pid, 'native exact PID')
        assert native['guiBefore'] == native['guiAfter'] != native['worker']
        same(len(native['loadedByteChecks']), len(ranges), 'all complete loaded functions checked')
        for loaded, expected in zip(native['loadedByteChecks'], ranges):
            same(loaded['label'], expected['label'], 'loaded function label')
            same(loaded['match'], True, 'loaded function match')
            same(loaded['actualHex'], expected['hex'], 'loaded complete original function bytes')
        fields = ('tracks', 'timeaxis', 'current', 'history')
        for key in fields:
            same(native['after'][key], native['before'][key], 'native invariant ' + key)
        if args.action == 'end':
            end = native['sessionEndC']
            same(end['status'], 0, 'actual C end status')
            same(end['environmentAfter'], False, 'immediate C end environment')
            same(end['activeAfter'], False, 'immediate C end active')
        if args.baseline:
            baseline = json.loads(args.baseline.read_text('utf-8'))
            assert baseline['status'] == 'passed_bridge_native_state' and baseline['restored'] and not baseline['pending_remote_completion']
            for key in ('pid', 'creation_filetime', 'adapter_sha256', 'identity'):
                same(report[key], baseline[key], 'baseline identity ' + key)
            for key in fields:
                same(native['after'][key], baseline['after'][key], 'baseline native state ' + key)
            report['baseline'] = {'path': str(args.baseline.resolve()), 'sha256': sha(args.baseline)}
        client.cleanup()
        second, _, _, _ = admission(args)
        second.close()
        report['fixture_unchanged'] = True
        same(process.state(10000), (True, None), 'exact process ten-second survival')
        report.update(status='passed_bridge_native_state', restored=True,
                      limits=['Existing complete static function ranges are verified in the loaded host; frozen helper reused without a new ABI call. Immediate C end is distinct from post-call getters, which may recreate an environment.'])
    except Exception as error:
        report.update(status='failed', failure=repr(error))
    finally:
        if client and not client.pending:
            try:
                if not report.get('owners_released'):
                    client.cleanup()
            except Exception as error:
                report.update(status='failed', restored=False, cleanup_failure=repr(error))
        if process:
            process.close()
        save()
    print(f"{report['status']}: {report_path}", flush=True)
    return 0 if report['status'] == 'passed_bridge_native_state' else 1


if __name__ == '__main__':
    raise SystemExit(main())
