"""Drop-in serial Python facade over the actual delivered TS BridgeClient.

Only this module's detached Node worker may be terminated. It never launches,
injects into or terminates the host. JSON integer tokens remain exact end to end.
The facade is an integration driver, not the production Python client or Mock.
"""
from contextlib import contextmanager
import json
import os
from pathlib import Path
import queue
import shutil
import subprocess
import sys
import tempfile
import threading

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'sdk/clients/python/src'))
from svbridge import BridgeError, RPCError, PendingOperationError, ResultTooLargeError
from svbridge.client import _validate, _pairs, _constant

MAX_STDIO_FRAME = 16 * 1024 * 1024


class BridgeClient:
    def __init__(self, url='http://127.0.0.1:28765/', timeout=30.0, *, stderr_path=None, evidence_dir=None):
        if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or not .001 <= timeout <= 300:
            raise ValueError('Worker timeout must be in [.001,300] seconds')
        worker = ROOT / 'sdk/clients/typescript/test/bridge_worker.mjs'
        if not worker.is_file() or not (worker.parent.parent / 'dist/index.js').is_file():
            raise BridgeError('Delivered TS client dist/index.js and stdio worker are required')
        node = shutil.which('node')
        if not node:
            raise BridgeError('Node.js is required for the real TypeScript client')
        self.timeout, self.pending, self.closed = float(timeout), False, False
        self._owners, self._results, self._sequence = [], [], 0
        self._lock, self._queue = threading.RLock(), queue.Queue()
        self._scope = False
        if stderr_path is None and evidence_dir is not None:
            directory = Path(evidence_dir).resolve()
            directory.mkdir(parents=True, exist_ok=True)
            fd, name = tempfile.mkstemp(prefix='typescript-worker-', suffix='.stderr.log', dir=directory)
            os.close(fd)
            self.stderr_path = Path(name)
        elif stderr_path is None:
            fd, name = tempfile.mkstemp(prefix='sv2-ts-client-', suffix='.stderr.log')
            os.close(fd)
            self.stderr_path = Path(name)
        else:
            self.stderr_path = Path(stderr_path).resolve()
        self._stderr = self.stderr_path.open('ab')
        self.worker_argv = [node, str(worker), '--url', url, '--timeout-ms', str(round(timeout * 1000))]
        flags = (subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP) if os.name == 'nt' else 0
        try:
            self.worker = subprocess.Popen(self.worker_argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                           stderr=self._stderr, creationflags=flags,
                                           start_new_session=os.name != 'nt')
        except BaseException:
            self._stderr.close()
            raise
        self.worker_pid = self.worker.pid
        self._reader = threading.Thread(target=self._read_lines, daemon=True)
        self._reader.start()
        if self._receive(0) != {'ready': True}:
            self._unknown('Invalid TypeScript worker readiness response')

    @property
    def owners(self):
        return list(self._owners)

    @property
    def result_owners(self):
        return list(self._results)

    def _read_lines(self):
        try:
            while True:
                line = self.worker.stdout.readline(MAX_STDIO_FRAME + 1)
                if not line:
                    self._queue.put(EOFError('TypeScript worker stdout ended'))
                    return
                if len(line) > MAX_STDIO_FRAME or not line.endswith(b'\n'):
                    raise ValueError('Invalid or oversized TypeScript worker frame')
                self._queue.put(line)
        except BaseException as error:
            self._queue.put(error)

    def abort_worker(self):
        """Terminate only our owned Node process; never send a host request."""
        worker = getattr(self, 'worker', None)
        if worker is not None:
            if worker.poll() is None:
                worker.kill()
            try:
                worker.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
            for stream in (worker.stdin, worker.stdout):
                if stream:
                    stream.close()
        log = getattr(self, '_stderr', None)
        if log and not log.closed:
            log.close()

    def _unknown(self, message, cause=None):
        self.pending = True
        self.abort_worker()
        raise PendingOperationError(message) from cause

    def stop_worker(self):
        """Stop our process only; this is not remote cleanup or session.finish."""
        self.abort_worker()

    def _receive(self, expected_id):
        try:
            item = self._queue.get(timeout=self.timeout + 5)
            if isinstance(item, BaseException):
                raise item
            frame = json.loads(item.decode('utf-8', errors='strict'), object_pairs_hook=_pairs,
                               parse_constant=_constant)
            _validate(frame)
            if (type(frame) is not dict or type(frame.get('id')) is not int or frame['id'] != expected_id or type(frame.get('ok')) is not bool
                    or type(frame.get('state')) is not dict):
                raise ValueError('Invalid TypeScript worker frame/id')
            state = frame['state']
            if (set(state) != {'owners', 'result_owners', 'pending', 'closed'}
                    or type(state['pending']) is not bool or type(state['closed']) is not bool):
                raise ValueError('Invalid TypeScript worker state')
            for key in ('owners', 'result_owners'):
                values = state[key]
                if (type(values) is not list or len(values) != len(set(values))
                        or any(type(v) is not int or not 1 <= v <= 2147483647 for v in values)):
                    raise ValueError('Invalid TypeScript owner list')
            if frame['ok'] and ('value' not in frame or 'error' in frame):
                raise ValueError('Invalid TypeScript success frame')
            if not frame['ok'] and (type(frame.get('error')) is not dict or 'value' in frame):
                raise ValueError('Invalid TypeScript error frame')
        except BaseException as error:
            self._unknown('TypeScript worker completion/ownership is unknown', error)
        self._owners, self._results = state['owners'], state['result_owners']
        self.pending, self.closed = self.pending or state['pending'], state['closed']
        if self.pending:
            message = frame.get('error', {}).get('message', 'TypeScript client reports unknown completion')
            self._unknown(message)
        if frame['ok']:
            return frame['value']
        error = frame['error']
        kind, message = error.get('kind'), error.get('message')
        if type(message) is not str:
            self._unknown('Invalid TypeScript error description')
        if kind == 'RPCError' and type(error.get('code')) is int:
            raise RPCError(error['code'], message, error.get('data'))
        if kind == 'ResultTooLargeError':
            if (type(error.get('cursor')) is not int or not 1 <= error['cursor'] <= 2147483647
                    or type(error.get('path')) is not list):
                self._unknown('Invalid TypeScript retained-result error')
            raise ResultTooLargeError(error['cursor'], error.get('path', []))
        if kind == 'PendingOperationError':
            self._unknown(message)
        if kind != 'BridgeError':
            self._unknown('Unknown TypeScript error class')
        failure = BridgeError(message)
        if error.get('errors'):
            failure.add_note('TypeScript aggregated errors: ' + repr(error['errors']))
        raise failure

    def _command(self, operation, **params):
        with self._lock:
            if self.pending:
                raise PendingOperationError('Prior TypeScript completion is unknown; no further requests')
            if self.closed:
                raise BridgeError('TypeScript client is closed')
            self._sequence += 1
            value = {'id': self._sequence, 'op': operation, **params}
            _validate(value)
            wire = json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(',', ':')).encode('utf-8') + b'\n'
            if len(wire) > MAX_STDIO_FRAME:
                raise ValueError('Worker request exceeds diagnostic frame limit')
            written = queue.Queue()
            def send():
                try:
                    self.worker.stdin.write(wire)
                    self.worker.stdin.flush()
                    written.put(None)
                except BaseException as error:
                    written.put(error)
            threading.Thread(target=send, daemon=True).start()
            try:
                write_error = written.get(timeout=self.timeout + 5)
            except queue.Empty as error:
                self._unknown('TypeScript worker stdin deadline exceeded', error)
            if write_error is not None:
                self._unknown('Could not confirm TypeScript worker request completion', write_error)
            return self._receive(self._sequence)

    def rpc(self, operation, params=None):
        return self._command('rpc', method=operation, params={} if params is None else params)

    def call(self, method, args=(), receiver=None):
        params = {'method': method, 'args': list(args)}
        if receiver is not None:
            params['receiver'] = receiver
        return self._command('call', **params)

    def free(self, handle):
        return self._command('free', handle=handle)

    def free_result(self, handle):
        return self._command('free_result', handle=handle)

    def read_result(self, cursor, path=(), offset=None, limit=None):
        params = {'handle': cursor, 'path': list(path)}
        if offset is not None:
            params['offset'] = offset
        if limit is not None:
            params['limit'] = limit
        return self._command('read_result', **params)

    def create_callback(self):
        return self._command('create_callback')

    def poll_callback(self, handle, limit=8):
        return self._command('poll_callback', handle=handle, limit=limit)

    @contextmanager
    def session(self):
        with self._lock:
            if self._scope:
                raise BridgeError('The TypeScript client rejects nested/concurrent session scopes')
            self._command('session_enter')
            self._scope = True
            failure = None
            try:
                yield self
            except BaseException as error:
                failure = error
                raise
            finally:
                try:
                    if not self.pending:
                        self._command('session_exit')
                except BaseException as cleanup:
                    if failure is None:
                        raise
                    failure.add_note('TypeScript session cleanup failed: ' + repr(cleanup))
                finally:
                    self._scope = False

    def close(self):
        if self.closed:
            return
        self._command('close')
        self.abort_worker()
