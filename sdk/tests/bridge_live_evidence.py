"""Record real language-client HTTP exchanges without replacing their codec.

An ephemeral local proxy forwards each request once to the already-admitted host.
It saves exact UTF-8 request/response texts and the pending marker before I/O.
It neither retries requests nor performs host lifecycle or model operations.
"""
from datetime import datetime, timezone
import base64
import hashlib
import http.client
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import tempfile
import threading


def reported_pending(value):
    if isinstance(value, dict):
        return (value.get('pendingRemoteCompletion') is True
                or value.get('pending_remote_completion') is True
                or any(reported_pending(child) for child in value.values()))
    return isinstance(value, list) and any(reported_pending(child) for child in value)


class EvidenceProxy:
    def __init__(self, report, save, *, port=28765, emergency_path=None, journal_path=None):
        self.report, self.save, self.port = report, save, port
        self.pending = False
        self.failed = False
        self.failure_record = None
        self.emergency_path = Path(emergency_path) if emergency_path is not None else None
        self.journal_path = Path(journal_path).resolve() if journal_path is not None else None
        self.journal_manifest = None
        self._journal = None
        self._journal_failed = False
        self._call_start_index = len(report['calls'])
        self._call_count = 0
        self.lock = threading.RLock()
        proxy = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                with proxy.lock:
                    if proxy.pending or proxy.failed or self.path != '/':
                        self.send_error(409, 'Previous remote completion unresolved or invalid path')
                        return
                    length = int(self.headers.get('Content-Length', '0'))
                    if not 0 < length <= 1024 * 1024:
                        self.send_error(400, 'Invalid request size')
                        return
                    raw = self.rfile.read(length)
                    request = json.loads(raw.decode('utf-8'))
                    row = {'request': request, 'request_text': raw.decode('utf-8'),
                           'utc': datetime.now(timezone.utc).isoformat(),
                           'forwarding_attempted': False}
                    proxy.report['calls'].append(row)
                    row['call_index'] = len(proxy.report['calls']) - 1
                    proxy._call_count += 1
                    row['exchange'] = proxy._call_count
                    proxy.pending = True
                    connection = None
                    stage = 'pre-forward-save'
                    try:
                        proxy.save()
                        stage = 'request-journal'
                        proxy.append_journal('REQUEST', row, request_text=row['request_text'],
                                             **proxy.body_evidence(raw))
                        stage = 'attempt-journal'
                        proxy.append_journal('ATTEMPT', row)
                        stage = 'connection-creation'
                        connection = http.client.HTTPConnection('127.0.0.1', proxy.port, timeout=30)
                        stage = 'forward'
                        row['forwarding_attempted'] = True
                        connection.request('POST', '/', raw, {'Content-Type': 'application/json'})
                        stage = 'response-read'
                        response = connection.getresponse()
                        body = response.read(1024 * 1024 + 1)
                        if len(body) > 1024 * 1024:
                            raise ValueError('Upstream body exceeds recorder limit')
                        try:
                            text = body.decode('utf-8')
                        except UnicodeDecodeError:
                            text = None
                        stage = 'response-journal'
                        proxy.append_journal('RESPONSE', row, http_status=response.status,
                                             response_text=text, **proxy.body_evidence(body))
                        row['response_journaled'] = True
                        row.update(http_status=response.status, response=text)
                        stage = 'response-validation'
                        frame = json.loads(row['response'])
                        valid = (response.status == 200 and type(frame) is dict
                                 and frame.get('jsonrpc') == '2.0' and frame.get('id') == request.get('id')
                                 and ('result' in frame) != ('error' in frame))
                        if (not valid or frame.get('error', {}).get('code') == -32001
                                or reported_pending(frame.get('error', {}))):
                            proxy.failed = True
                        else:
                            proxy.pending = False
                        stage = 'response-save'
                        proxy.save()
                        stage = 'delivery'
                        self.send_response(response.status)
                        self.send_header('Content-Type', 'application/json; charset=utf-8')
                        self.send_header('Content-Length', str(len(body)))
                        self.end_headers()
                        self.wfile.write(body)
                    except BaseException as error:
                        proxy.failed = True
                        known_local = not row['forwarding_attempted']
                        proxy.pending = not known_local
                        proxy.record_failure(row, error, stage, known_local=known_local)
                        if known_local:
                            # Local HTTP failure, never a fabricated JSON-RPC
                            # host reply. No connection/request was attempted.
                            message = b'EvidenceProxy local recording failure; request was not forwarded. Further traffic is blocked.\n'
                            try:
                                self.send_response(503, 'Local evidence recording failure')
                                self.send_header('Content-Type', 'text/plain; charset=utf-8')
                                self.send_header('Content-Length', str(len(message)))
                                self.send_header('X-Evidence-Proxy-Forwarding-Attempted', 'false')
                                self.end_headers()
                                self.wfile.write(message)
                            except BaseException:
                                pass
                        self.close_connection = True
                    finally:
                        if connection is not None:
                            connection.close()

        self.server = HTTPServer(('127.0.0.1', 0), Handler)
        self.url = 'http://127.0.0.1:' + str(self.server.server_port) + '/'
        self.thread = threading.Thread(target=self.server.serve_forever,
                                       kwargs={'poll_interval': .05}, daemon=True)

    @staticmethod
    def body_evidence(body):
        return {'body_bytes': len(body), 'body_sha256': hashlib.sha256(body).hexdigest(),
                'body_base64': base64.b64encode(body).decode('ascii')}

    def append_journal(self, event, row, **fields):
        """Append one bounded exchange record; never serialize the full report."""
        try:
            if self._journal is None:
                if self.journal_path is None:
                    descriptor, path = tempfile.mkstemp(prefix='sv2-wire-', suffix='.ndjson')
                    self.journal_path = Path(path).resolve()
                    self._journal = os.fdopen(descriptor, 'wb', buffering=0)
                else:
                    self._journal = self.journal_path.open('xb', buffering=0)
            record = {'schema_version': 1, 'event': event, 'exchange': row['exchange'],
                      'call_index': row['call_index'], 'request_id': row['request'].get('id'),
                      'utc': datetime.now(timezone.utc).isoformat(), **fields}
            raw = json.dumps(record, ensure_ascii=False, separators=(',', ':')).encode('utf-8') + b'\n'
            remaining = memoryview(raw)
            while remaining:
                written = self._journal.write(remaining)
                if not written:
                    raise OSError('Wire journal write made no progress')
                remaining = remaining[written:]
            self._journal.flush()
        except BaseException:
            self._journal_failed = True
            raise

    def close_journal(self):
        manifest = {'schema_version': 1,
                    'path': str(self.journal_path) if self.journal_path is not None else None,
                    'sha256': None, 'record_count': 0, 'byte_count': 0,
                    'call_start_index': self._call_start_index, 'call_count': self._call_count,
                    'closed': True, 'write_failed': self._journal_failed}
        try:
            if self._journal is not None:
                self._journal.close()
            # Hash the actual file once, including any partial failed write;
            # fixed-size reads keep finalization independent of journal size.
            if self._journal is not None:
                digest = hashlib.sha256()
                with self.journal_path.open('rb') as stream:
                    while chunk := stream.read(65536):
                        digest.update(chunk)
                        manifest['record_count'] += chunk.count(b'\n')
                        manifest['byte_count'] += len(chunk)
                manifest['sha256'] = digest.hexdigest()
        except BaseException as error:
            self.failed = True
            manifest.update(write_failed=True, close_error_type=type(error).__name__)
        self.journal_manifest = manifest

    def record_failure(self, row, error, phase, *, known_local):
        """Persist only bounded failure metadata, independently of report.save."""
        request_id = row['request'].get('id')
        if isinstance(request_id, str):
            request_id = request_id[:80]
        elif type(request_id) is int and not -(1 << 63) <= request_id < (1 << 63):
            request_id = None
        elif type(request_id) not in (int, type(None)):
            request_id = None
        record = {'component': 'EvidenceProxy', 'phase': phase, 'failure_stage': phase,
                  'request_id': request_id,
                  'forwarding_attempted': row['forwarding_attempted'],
                  'known_local_failure': known_local,
                  'pending_remote_completion': not known_local,
                  'completion': 'not_forwarded' if known_local else 'blocked_after_forward_boundary',
                  'error_type': type(error).__name__}
        for field in ('errno', 'winerror'):
            value = getattr(error, field, None)
            record[field] = value if type(value) is int and -(1 << 31) <= value < (1 << 31) else None
        record['response_journaled'] = row.get('response_journaled', False)
        self.failure_record = record
        try:
            row.update(failure=type(error).__name__, known_local_failure=known_local,
                       failure_stage=phase)
            self.report['evidence_proxy_failure'] = record
        except BaseException:
            pass
        try:
            if self.emergency_path is None:
                descriptor, path = tempfile.mkstemp(prefix='sv2-evidence-proxy-failure-', suffix='.json')
                self.emergency_path = Path(path)
                stream = os.fdopen(descriptor, 'wb')
            else:
                stream = self.emergency_path.open('xb')
            record['emergency_record_path'] = str(self.emergency_path)
            with stream:
                stream.write(json.dumps(record, ensure_ascii=True).encode('ascii') + b'\n')
                stream.flush()
                os.fsync(stream.fileno())
        except BaseException as write_error:
            record['emergency_write_error_type'] = type(write_error).__name__
        # Root captures stderr even if the full report or emergency file fails.
        try:
            os.write(2, b'EVIDENCE_PROXY_FAILURE ' + json.dumps(record, ensure_ascii=True).encode('ascii') + b'\n')
        except BaseException:
            try:
                os.write(2, b'EVIDENCE_PROXY_FAILURE: recording failed; proxy blocked; inspect local recorder state.\n')
            except BaseException:
                pass

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.close_journal()
