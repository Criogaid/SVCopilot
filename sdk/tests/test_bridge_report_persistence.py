"""Offline report persistence regression; no HTTP or host process operation."""
from contextlib import contextmanager
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import test_bridge_nonui_live as harness
import test_bridge_business_live as business
from test_bridge_business_live import BusinessRunner
from verify_bridge_business_evidence import decode as decode_evidence


class ReportPersistenceTests(unittest.TestCase):
    def runner(self, path, report):
        return harness.Runner(None, path, 'http://127.0.0.1:28765/', report)

    def test_multimegabyte_unicode_and_wide_integers_round_trip(self):
        payload = '汉字🎼\n"\\\x01' * 160000
        report = {'calls': [{'request_text': payload, 'response': payload}],
                  'wide': [9007199254740993, -(2**63), 2**63 - 1],
                  'source_sha256': 'unchanged-source-provenance'}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'report.json'
            runner = self.runner(path, report)
            runner.owners = [9007199254740993]
            original = harness.tempfile.NamedTemporaryFile
            writes = []

            @contextmanager
            def tracked_file(*args, **kwargs):
                with original(*args, **kwargs) as stream:
                    class TrackedWriter:
                        def __getattr__(self, name):
                            return getattr(stream, name)

                        def write(self, value):
                            writes.append(len(value))
                            return stream.write(value)
                    yield TrackedWriter()
            # The original full-report allocation pattern must not return.
            with patch.object(harness.json, 'dumps', side_effect=AssertionError('whole report encoding')), \
                    patch.object(harness.tempfile, 'NamedTemporaryFile', tracked_file):
                runner.save()
            self.assertLessEqual(max(writes), 65536)
            self.assertGreater(path.stat().st_size, 4 * 1024 * 1024)
            self.assertEqual(json.loads(path.read_text('utf-8')), report)
            self.assertEqual(decode_evidence(path.read_text('utf-8')), report)
            self.assertTrue(path.read_bytes().endswith(b'\n'))
            self.assertEqual(list(Path(directory).iterdir()), [path])

    def test_write_failure_preserves_previous_valid_report_and_removes_temp(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'report.json'
            runner = self.runner(path, {'calls': [], 'stable': '原始🎼'})
            runner.save()
            previous = path.read_bytes()
            runner.report['calls'].append({'request_text': 'new incomplete evidence'})
            original = harness.tempfile.NamedTemporaryFile
            writes = []

            @contextmanager
            def failing_file(*args, **kwargs):
                with original(*args, **kwargs) as stream:
                    class FailingWriter:
                        def __getattr__(self, name):
                            return getattr(stream, name)

                        def write(self, value):
                            writes.append(len(value))
                            if len(writes) == 5:
                                raise OSError('injected report write failure')
                            return stream.write(value)
                    yield FailingWriter()

            with patch.object(harness.tempfile, 'NamedTemporaryFile', failing_file):
                with self.assertRaisesRegex(OSError, 'injected report write failure'):
                    runner.save()
            self.assertTrue(writes)
            self.assertEqual(path.read_bytes(), previous)
            self.assertEqual(json.loads(previous)['calls'], [])
            self.assertEqual(list(Path(directory).iterdir()), [path])

    def test_nonfinite_value_is_rejected_without_replacing_previous_report(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'report.json'
            runner = self.runner(path, {'calls': [], 'finite': 1})
            runner.save()
            previous = path.read_bytes()
            runner.report['invalid'] = float('nan')
            with self.assertRaises(ValueError):
                runner.save()
            self.assertEqual(path.read_bytes(), previous)
            self.assertEqual(list(Path(directory).iterdir()), [path])

    def test_replace_failure_preserves_previous_report_and_removes_temp(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'report.json'
            runner = self.runner(path, {'calls': [], 'version': 1})
            runner.save()
            previous = path.read_bytes()
            runner.report['version'] = 2
            with patch.object(harness.os, 'replace', side_effect=PermissionError('injected replace failure')):
                with self.assertRaises(PermissionError):
                    runner.save()
            self.assertEqual(path.read_bytes(), previous)
            self.assertEqual(list(Path(directory).iterdir()), [path])

    def test_deferred_save_updates_state_without_creating_a_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'report.json'
            runner = self.runner(path, {'calls': []})
            runner.defer_full_report = True
            runner.pending = True
            runner.owners = [9007199254740993]
            runner.results = [17]
            with patch.object(harness.tempfile, 'NamedTemporaryFile', side_effect=AssertionError('unexpected disk write')):
                runner.save()
            self.assertEqual(runner.report['remaining_owners'], runner.owners)
            self.assertEqual(runner.report['remaining_results'], runner.results)
            self.assertIs(runner.report['pending_remote_completion'], True)
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_windows_file_publication_retry_is_bounded(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'report.json'
            runner = self.runner(path, {'calls': [], 'version': 1})
            runner.save()
            previous = path.read_bytes()
            denied = PermissionError('sharing or access denial')
            denied.winerror = 5
            with patch.object(harness.os, 'replace', side_effect=denied) as replace, \
                    patch.object(harness.time, 'sleep') as pause:
                with self.assertRaises(PermissionError):
                    runner.save()
            self.assertEqual(replace.call_count, 3)
            self.assertEqual(pause.call_count, 2)
            self.assertEqual(path.read_bytes(), previous)
            self.assertEqual(list(Path(directory).iterdir()), [path])

    def business_runner(self, path):
        # Exercise actual persistence/counter methods without constructing a
        # Process, helper, HTTP client or native fixture.
        runner = BusinessRunner.__new__(BusinessRunner)
        harness.Runner.__init__(runner, None, path, 'http://127.0.0.1:28765/',
                                {'calls': [], 'business_assertions': [],
                                 'negative_checks_requested': True, 'sources': {'fixture.py': 'frozen-hash'}})
        runner.client = runner.proxy = None
        runner.expected = {'Note.getPitch', 'Note.setPitch'}
        runner.contracts = {
            'Note.getPitch': {'cases': [{'effects': None}]},
            'Note.setPitch': {'cases': [{'effects': ['pitch changed']}]},
        }
        runner.phase = 'offline-fixture'
        runner.defer_full_report = True
        runner._checkpoint_sequence = 0
        runner._final_report_written = False
        return runner

    def test_business_checkpoints_are_immutable_and_final_keeps_all_records(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'report.json'
            runner = self.business_runner(path)
            report = runner.report
            report['calls'].append({'request': {'method': 'bridge.call', 'params': {'method': 'Note.getPitch'}},
                                    'response': '{"result":9007199254740993}'})
            report['business_assertions'].append({'method': 'Note.getPitch', 'dimension': 'return_value',
                                                   'actual': 9007199254740993, 'expected': 9007199254740993, 'passed': True})
            report['negative_assertions'] = [{'method': 'Note.getPitch', 'passed': True}]
            runner.save()
            self.assertFalse(path.exists())
            first = runner.checkpoint('phase-note')
            first_bytes = first.read_bytes()
            first_report = decode_evidence(first_bytes.decode('utf-8'))
            self.assertEqual(first_report['business_coverage']['verified_chosen_cases'], 1)
            for index in range(30):
                report['calls'].append({'request': {'method': 'bridge.call', 'params': {'method': 'Note.setPitch', 'args': [index]}},
                                        'response': '{"result":null}'})
                runner.save()
            report['business_assertions'].extend([
                {'method': 'Note.setPitch', 'dimension': 'return_value', 'actual': None, 'expected': None, 'passed': True},
                {'method': 'Note.setPitch', 'dimension': 'effect', 'actual': 29, 'expected': 29, 'passed': True},
            ])
            report['negative_assertions'].append({'method': 'Note.setPitch', 'passed': True})
            second = runner.checkpoint('phase-note')
            self.assertNotEqual(first, second)
            self.assertEqual(first.read_bytes(), first_bytes)
            self.assertFalse(path.exists())
            report['status'] = 'offline-complete'
            report['wire_journals'] = [{'closed': True, 'sha256': 'closed-journal-hash', 'call_count': 31}]
            with patch.object(harness.os, 'replace', wraps=harness.os.replace) as replace:
                runner.final_report()
                runner.final_report()
                runner.save()
            self.assertEqual(replace.call_count, 1)
            final = decode_evidence(path.read_text('utf-8'))
            self.assertEqual(final, report)
            self.assertEqual(len(final['calls']), 31)
            self.assertEqual(final['business_coverage']['verified_chosen_cases'], 2)
            self.assertEqual(final['negative_coverage']['verified'], 2)
            self.assertEqual(final['coverage']['successful'], 2)
            self.assertEqual(final['sources'], {'fixture.py': 'frozen-hash'})
            self.assertEqual(first.read_bytes(), first_bytes)

    def test_failed_business_checkpoint_restores_writer_and_finalizes_full_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'report.json'
            runner = self.business_runner(path)
            first = runner.checkpoint('admitted')
            first_bytes = first.read_bytes()
            runner.report['calls'].append({'request': {'method': 'session.status', 'params': {}},
                                           'response': '{"result":{"active":false,"commits":7}}'})
            with patch.object(harness.os, 'replace', side_effect=PermissionError('injected checkpoint failure')):
                with self.assertRaises(PermissionError):
                    runner.checkpoint('phase-failed')
            self.assertEqual(runner.output, path)
            self.assertIs(runner.defer_full_report, True)
            self.assertEqual(first.read_bytes(), first_bytes)
            self.assertFalse(list(Path(directory).glob('*.tmp')))
            runner.report.update(status='failed', failure='injected checkpoint failure')
            runner.final_report()
            final = decode_evidence(path.read_text('utf-8'))
            self.assertEqual(final['status'], 'failed')
            self.assertEqual(final['calls'], runner.report['calls'])
            self.assertIn('failure', final['checkpoints'][-1])
            self.assertEqual(first.read_bytes(), first_bytes)

    def test_business_main_finally_publishes_after_proxy_close_on_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / 'run'
            baseline = root / 'baseline.json'
            identity = {'pid': 123, 'creation_filetime': 7, 'adapter_sha256': 'same-adapter', 'identity': {}}
            baseline.write_text(json.dumps(dict(identity, status='passed_bridge_native_state')), encoding='utf-8')
            lifecycle = []

            class OfflineProxy:
                def __init__(self, *args, **kwargs):
                    self.journal_manifest = None
                    self.url = 'http://127.0.0.1:1/'
                    self.pending = self.failed = False

                def __enter__(self):
                    return self

                def __exit__(self, *args):
                    lifecycle.append('proxy-closed')
                    self.journal_manifest = {'closed': True, 'record_count': 1, 'byte_count': 12,
                                             'write_failed': False, 'path': 'offline-journal-fixture'}

            def admitted(_):
                return None, {'fixture': {'copy': 'offline-fixture'}}, {'tracks': []}, dict(identity, sources={})

            def runner_factory(process, path, report, *args):
                runner = self.business_runner(path)
                runner.report = report
                return runner

            def finalize(process, report):
                lifecycle.append('finalized')

            argv = ['runner', '--pid', '123', '--owned-report', str(root/'owner.json'),
                    '--baseline', str(baseline), '--helpers', str(root/'helpers'),
                    '--static-index', str(root/'index.json'), '--out', str(output), '--phases', 'finish']
            with patch.object(business.sys, 'argv', argv), \
                    patch.object(business.sys, 'stdout', io.StringIO()), \
                    patch.object(business, 'admission', admitted), \
                    patch.object(business, 'BusinessRunner', runner_factory), \
                    patch.object(business, 'EvidenceProxy', OfflineProxy), \
                    patch.object(business, 'BridgeClient', side_effect=RuntimeError('injected client startup failure')), \
                    patch.object(business, 'finalize_process', finalize):
                result = business.main()
            self.assertEqual(result, 1)
            self.assertEqual(lifecycle, ['proxy-closed', 'finalized'])
            final = decode_evidence((output/'report.json').read_text('utf-8'))
            self.assertEqual(final['status'], 'failed')
            self.assertIn('injected client startup failure', final['failure'])
            self.assertIs(final['wire_journals'][0]['closed'], True)
            self.assertFalse(list(output.glob('*.tmp')))


if __name__ == '__main__':
    unittest.main()
