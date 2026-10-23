"""Offline fault injection for the recorder; only the local proxy is contacted."""
import http.client
import base64
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
from urllib.parse import urlsplit

from bridge_live_evidence import EvidenceProxy


HTTPConnection = http.client.HTTPConnection
REQUEST = b'{ "jsonrpc": "2.0", "id": 4362, "method": "bridge.call", "params": {"method":"Note.getPitch"} }\n'
RESPONSE = b'{ "jsonrpc":"2.0", "id":4362, "result":{"value":60} }\n'


class EvidenceProxyTests(unittest.TestCase):
    def exchange(self, proxy):
        address = urlsplit(proxy.url)
        connection = HTTPConnection(address.hostname, address.port, timeout=3)
        try:
            connection.request('POST', '/', REQUEST, {'Content-Type': 'application/json'})
            response = connection.getresponse()
            return response.status, dict(response.getheaders()), response.read()
        finally:
            connection.close()

    def test_preforward_save_failure_never_constructs_upstream_and_blocks(self):
        report = {'calls': []}
        save = Mock(side_effect=MemoryError('injected report serialization failure'))
        with tempfile.TemporaryDirectory() as directory:
            emergency = Path(directory) / 'failure.json'
            with patch('bridge_live_evidence.http.client.HTTPConnection') as upstream, \
                    patch('bridge_live_evidence.os.write') as stderr:
                with EvidenceProxy(report, save, emergency_path=emergency) as proxy:
                    status, headers, body = self.exchange(proxy)
                    self.assertEqual(status, 503)
                    self.assertEqual(headers['X-Evidence-Proxy-Forwarding-Attempted'], 'false')
                    self.assertIn(b'local recording failure; request was not forwarded', body)
                    with self.assertRaises(json.JSONDecodeError):
                        json.loads(body)
                    self.assertFalse(proxy.pending)
                    self.assertTrue(proxy.failed)
                    self.assertEqual(self.exchange(proxy)[0], 409)
                upstream.assert_not_called()
                save.assert_called_once()
                self.assertTrue(stderr.called)
            self.assertEqual(len(report['calls']), 1)
            row = report['calls'][0]
            self.assertEqual(row['request_text'].encode(), REQUEST)
            self.assertFalse(row['forwarding_attempted'])
            self.assertTrue(row['known_local_failure'])
            record = json.loads(emergency.read_bytes())
            self.assertEqual(record['completion'], 'not_forwarded')
            self.assertEqual(record['request_id'], 4362)
            self.assertEqual(record['error_type'], 'MemoryError')
            self.assertEqual(report['evidence_proxy_failure'], record)
            self.assertEqual(record['failure_stage'], 'pre-forward-save')
            self.assertEqual(proxy.journal_manifest['record_count'], 0)
            self.assertIsNone(proxy.journal_manifest['sha256'])

    def test_success_forwards_original_request_and_response_once(self):
        report = {'calls': []}
        save = Mock()
        response = Mock(status=200)
        response.read.return_value = RESPONSE
        connection = Mock()
        connection.getresponse.return_value = response
        with patch('bridge_live_evidence.http.client.HTTPConnection', return_value=connection) as upstream:
            with EvidenceProxy(report, save) as proxy:
                status, headers, body = self.exchange(proxy)
                self.assertEqual(status, 200)
                self.assertEqual(body, RESPONSE)
                self.assertFalse(proxy.pending)
                self.assertFalse(proxy.failed)
                self.assertIsNone(proxy.failure_record)
            upstream.assert_called_once_with('127.0.0.1', 28765, timeout=30)
        connection.request.assert_called_once_with('POST', '/', REQUEST, {'Content-Type': 'application/json'})
        connection.close.assert_called_once()
        self.assertEqual(save.call_count, 2)
        self.assertEqual(report['calls'][0]['response'].encode(), RESPONSE)
        self.assertTrue(report['calls'][0]['forwarding_attempted'])

    def test_after_forward_failure_is_unknown_and_never_retried(self):
        report = {'calls': []}
        connection = Mock()
        connection.request.side_effect = ConnectionResetError('injected upstream failure')
        with tempfile.TemporaryDirectory() as directory:
            emergency = Path(directory) / 'failure.json'
            with patch('bridge_live_evidence.http.client.HTTPConnection', return_value=connection), \
                    patch('bridge_live_evidence.os.write'):
                with EvidenceProxy(report, Mock(), emergency_path=emergency) as proxy:
                    with self.assertRaises(http.client.RemoteDisconnected):
                        self.exchange(proxy)
                    self.assertTrue(proxy.pending)
                    self.assertTrue(proxy.failed)
                    self.assertEqual(self.exchange(proxy)[0], 409)
            connection.request.assert_called_once()
            connection.close.assert_called_once()
            record = json.loads(emergency.read_bytes())
            self.assertTrue(record['forwarding_attempted'])
            self.assertFalse(record['known_local_failure'])
            self.assertEqual(record['completion'], 'blocked_after_forward_boundary')

    def test_unwritable_emergency_file_falls_back_to_bounded_stderr(self):
        report = {'calls': []}
        with patch('bridge_live_evidence.http.client.HTTPConnection') as upstream, \
                patch('bridge_live_evidence.tempfile.mkstemp', side_effect=OSError('injected disk failure')), \
                patch('bridge_live_evidence.os.write') as stderr:
            with EvidenceProxy(report, Mock(side_effect=MemoryError())) as proxy:
                self.assertEqual(self.exchange(proxy)[0], 503)
            upstream.assert_not_called()
            record = json.loads(stderr.call_args.args[1].split(b' ', 1)[1])
            self.assertTrue(record['known_local_failure'])
            self.assertFalse(record['forwarding_attempted'])
            self.assertEqual(record['emergency_write_error_type'], 'OSError')
            self.assertLess(len(stderr.call_args.args[1]), 2048)

    def test_response_save_failure_stays_blocked_after_one_forward(self):
        report = {'calls': []}
        response = Mock(status=200)
        response.read.return_value = RESPONSE
        connection = Mock()
        connection.getresponse.return_value = response
        failure = PermissionError(13, 'injected response recording failure')
        failure.winerror = 5
        save = Mock(side_effect=[None, failure])
        with tempfile.TemporaryDirectory() as directory:
            emergency = Path(directory) / 'failure.json'
            with patch('bridge_live_evidence.http.client.HTTPConnection', return_value=connection), \
                    patch('bridge_live_evidence.os.write'):
                journal = Path(directory) / 'wire.ndjson'
                with EvidenceProxy(report, save, emergency_path=emergency, journal_path=journal) as proxy:
                    with self.assertRaises(http.client.RemoteDisconnected):
                        self.exchange(proxy)
                    self.assertTrue(proxy.pending)
                    self.assertTrue(proxy.failed)
                    self.assertEqual(self.exchange(proxy)[0], 409)
            connection.request.assert_called_once()
            self.assertEqual(save.call_count, 2)
            self.assertEqual(report['calls'][0]['response'].encode(), RESPONSE)
            record = json.loads(emergency.read_bytes())
            self.assertTrue(record['forwarding_attempted'])
            self.assertFalse(record['known_local_failure'])
            self.assertEqual(record['error_type'], 'PermissionError')
            self.assertEqual(record['failure_stage'], 'response-save')
            self.assertEqual((record['errno'], record['winerror']), (13, 5))
            self.assertTrue(record['response_journaled'])
            records = [json.loads(line) for line in journal.read_bytes().splitlines()]
            self.assertEqual([r['event'] for r in records], ['REQUEST', 'ATTEMPT', 'RESPONSE'])
            self.assertEqual(base64.b64decode(records[-1]['body_base64']), RESPONSE)
            self.assertEqual(records[-1]['http_status'], 200)
            self.assertEqual(proxy.journal_manifest['record_count'], 3)

    def test_journal_matches_every_exchange_and_closed_manifest(self):
        report = {'calls': [{}, {}]}
        response = Mock(status=200)
        response.read.return_value = RESPONSE
        connection = Mock()
        connection.getresponse.return_value = response
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'wire.ndjson'
            def upstream(*args, **kwargs):
                # Both records must already be flushed before any upstream
                # object, let alone a network request, can be created.
                records = [json.loads(line) for line in path.read_bytes().splitlines()]
                self.assertEqual([r['event'] for r in records[-2:]], ['REQUEST', 'ATTEMPT'])
                return connection

            original_send = http.server.BaseHTTPRequestHandler.send_response

            def deliver(handler, status, *args):
                # Recording the reply must precede even its HTTP status line.
                last = json.loads(path.read_bytes().splitlines()[-1])
                self.assertEqual(last['event'], 'RESPONSE')
                self.assertEqual(last['response_text'].encode(), RESPONSE)
                return original_send(handler, status, *args)

            with patch('bridge_live_evidence.http.client.HTTPConnection', side_effect=upstream), \
                    patch('bridge_live_evidence.BaseHTTPRequestHandler.send_response', deliver):
                with EvidenceProxy(report, Mock(), journal_path=path) as proxy:
                    self.assertEqual(self.exchange(proxy)[2], RESPONSE)
                    self.assertEqual(self.exchange(proxy)[2], RESPONSE)
                    self.assertIsNone(proxy.journal_manifest)
            raw = path.read_bytes()
            records = [json.loads(line) for line in raw.splitlines()]
            self.assertEqual([r['event'] for r in records], ['REQUEST', 'ATTEMPT', 'RESPONSE'] * 2)
            self.assertEqual([r['call_index'] for r in records], [2] * 3 + [3] * 3)
            self.assertEqual([r['exchange'] for r in records], [1] * 3 + [2] * 3)
            for r in records:
                self.assertEqual(r['schema_version'], 1)
                self.assertEqual(r['request_id'], 4362)
                if r['event'] != 'ATTEMPT':
                    body = REQUEST if r['event'] == 'REQUEST' else RESPONSE
                    self.assertEqual(base64.b64decode(r['body_base64']), body)
                    self.assertEqual(r['body_bytes'], len(body))
                    self.assertEqual(r['body_sha256'], hashlib.sha256(body).hexdigest())
                    key = 'request_text' if r['event'] == 'REQUEST' else 'response_text'
                    self.assertEqual(r[key].encode(), body)
            manifest = proxy.journal_manifest
            self.assertTrue(manifest['closed'])
            self.assertFalse(manifest['write_failed'])
            self.assertEqual(manifest['path'], str(path.resolve()))
            self.assertEqual(manifest['sha256'], hashlib.sha256(raw).hexdigest())
            self.assertEqual(manifest['byte_count'], len(raw))
            self.assertEqual(manifest['record_count'], 6)
            self.assertEqual((manifest['call_start_index'], manifest['call_count']), (2, 2))
            self.assertEqual(connection.request.call_count, 2)

    def test_journal_creation_failure_does_not_overwrite_or_attempt_upstream(self):
        report = {'calls': []}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'existing.ndjson'
            path.write_bytes(b'preserved original evidence\n')
            with patch('bridge_live_evidence.http.client.HTTPConnection') as upstream, \
                    patch('bridge_live_evidence.os.write'):
                with EvidenceProxy(report, Mock(), journal_path=path,
                                   emergency_path=Path(directory) / 'failure.json') as proxy:
                    self.assertEqual(self.exchange(proxy)[0], 503)
                    self.assertFalse(proxy.pending)
                    self.assertTrue(proxy.failed)
                upstream.assert_not_called()
            self.assertEqual(path.read_bytes(), b'preserved original evidence\n')
            self.assertTrue(proxy.journal_manifest['write_failed'])
            self.assertEqual(proxy.failure_record['failure_stage'], 'request-journal')
            self.assertTrue(proxy.failure_record['known_local_failure'])

    def test_delivery_failure_preserves_response_journal(self):
        report = {'calls': []}
        response = Mock(status=200)
        response.read.return_value = RESPONSE
        connection = Mock()
        connection.getresponse.return_value = response
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'wire.ndjson'
            with patch('bridge_live_evidence.http.client.HTTPConnection', return_value=connection), \
                    patch('bridge_live_evidence.BaseHTTPRequestHandler.send_response',
                          side_effect=BrokenPipeError(32, 'injected delivery failure')), \
                    patch('bridge_live_evidence.os.write'):
                with EvidenceProxy(report, Mock(), journal_path=path,
                                   emergency_path=Path(directory) / 'failure.json') as proxy:
                    with self.assertRaises(http.client.RemoteDisconnected):
                        self.exchange(proxy)
                    self.assertTrue(proxy.failed)
                    self.assertTrue(proxy.pending)
            self.assertEqual(proxy.failure_record['failure_stage'], 'delivery')
            self.assertTrue(proxy.failure_record['response_journaled'])
            self.assertFalse(proxy.failure_record['known_local_failure'])
            self.assertEqual(json.loads(path.read_bytes().splitlines()[-1])['response_text'].encode(), RESPONSE)
            connection.request.assert_called_once()


if __name__ == '__main__':
    unittest.main()
