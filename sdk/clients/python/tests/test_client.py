"""Local fake-HTTP contract tests. Never connects to a Synthesizer V host."""
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import threading
import time
import unittest

from svbridge import (BridgeClient, BridgeError, RPCError, ProtocolError,
                      PendingOperationError, ResultTooLargeError)


@contextmanager
def server(responder):
    calls = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            raw = self.rfile.read(int(self.headers['Content-Length']))
            request = json.loads(raw)
            calls.append((request, raw))
            result = responder(request)
            if isinstance(result, bytes):
                body = result
            else:
                envelope = {'jsonrpc': '2.0', 'id': request['id']}
                if isinstance(result, RPCError):
                    envelope['error'] = {'code': result.code, 'message': result.message,
                                         'data': result.data}
                else:
                    envelope['result'] = result
                body = json.dumps(envelope, separators=(',', ':')).encode()
            try:
                self.send_response(200)
                self.send_header('Content-Length', str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except (OSError, ConnectionError):
                pass

    http = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
    thread = threading.Thread(target=http.serve_forever, daemon=True)
    thread.start()
    try:
        yield BridgeClient(f'http://127.0.0.1:{http.server_port}/', 1), calls
    finally:
        http.shutdown()
        http.server_close()
        thread.join()


class ClientTests(unittest.TestCase):
    def test_wide_integer_and_preflight_rejections(self):
        with server(lambda q: q['params']) as (c, calls):
            values = [-(1 << 63), (1 << 63) - 1, 9007199254740993, True, False, None]
            self.assertEqual(c.rpc('echo', {'values': values}), {'values': values})
            self.assertIn(b'9007199254740993', calls[0][1])
            for value in [1 << 63, -(1 << 63) - 1, float('inf'), float('nan')]:
                with self.assertRaises(ValueError):
                    c.rpc('echo', {'x': value})
            with self.assertRaises(TypeError):
                c.rpc('echo', {1: 'coercion forbidden'})
            cycle = []
            cycle.append(cycle)
            with self.assertRaises(ValueError):
                c.rpc('echo', {'x': cycle})
            self.assertEqual(len(calls), 1)
            self.assertFalse(c.pending)

    def test_business_result_key_is_not_a_cursor_publication(self):
        metadata = {'__result__': 77, 'pendingRemoteCompletion': True,
                    'nested': {'__handle__': 12, 'pending_remote_completion': True}}
        def reply(q):
            return {'freed': True} if q['method'] == 'bridge.free' else metadata
        with server(reply) as (c, calls):
            self.assertEqual(c.rpc('metadata'), metadata)
            self.assertEqual(c.result_owners, ())
            self.assertEqual(c.owners, (12,))
            self.assertFalse(c.pending)
            c.close()
            self.assertEqual([q['method'] for q, _ in calls], ['metadata', 'bridge.free'])

    def test_one_native_call_complete_pages_and_nested_owner(self):
        values = [2 ** 53 + 1] + list(range(69)) + [{'a': {'__handle__': 17}}]
        def reply(q):
            p = q['params']
            if q['method'] == 'bridge.call':
                self.assertTrue(p['retainResult'])
                return {'__result__': 101}
            if q['method'] == 'bridge.result.read':
                start, limit = p.get('offset', 0), p.get('limit', 32)
                return {'value': values[start:start + limit], 'count': len(values), 'offset': start}
            return {'freed': True}
        with server(reply) as (c, calls):
            self.assertEqual(c.call('Curve.getPoints', receiver={'__handle__': 5}), values)
            self.assertEqual(c.result_owners, ())
            self.assertEqual(c.owners, (17,))
            c.close()
            self.assertEqual(sum(q['method'] == 'bridge.call' for q, _ in calls), 1)
            self.assertEqual(calls[-1][0]['params'], {'handle': 17})

    def test_cached_page_shrinking_does_not_reinvoke(self):
        def reply(q):
            p = q['params']
            if q['method'] == 'bridge.call':
                return {'__result__': 6}
            if q['method'] == 'bridge.result.read':
                if p.get('limit', 32) > 2:
                    return RPCError(-32006, 'page too large')
                start = p.get('offset', 0)
                return {'value': list(range(5))[start:start + p['limit']], 'count': 5, 'offset': start}
            return {'freed': True}
        with server(reply) as (c, calls):
            self.assertEqual(c.call('Curve.getPoints'), list(range(5)))
            self.assertEqual(sum(q['method'] == 'bridge.call' for q, _ in calls), 1)

    def test_oversized_dictionary_cursor_remains_publicly_readable(self):
        def reply(q):
            p = q['params']
            if q['method'] == 'bridge.call':
                return {'__result__': 8}
            if q['method'] == 'bridge.result.read':
                if p.get('path') == ['known']:
                    return {'value': 9007199254740993}
                return RPCError(-32602 if 'limit' in p else -32006, 'cannot page dict')
            return {'freed': True}
        with server(reply) as (c, calls):
            with self.assertRaises(ResultTooLargeError) as caught:
                c.call('SV.getHostInfo')
            self.assertEqual(caught.exception.cursor, 8)
            self.assertEqual(c.result_owners, (8,))
            self.assertEqual(c.read_result(8, ['known']), {'value': 9007199254740993})
            for params in [dict(handle=True), dict(handle=8, offset=True),
                           dict(handle=8, limit=0), dict(handle=8, path=[True])]:
                with self.assertRaises(ValueError):
                    c.read_result(**params)
            c.free_result(8)
            self.assertEqual(c.result_owners, ())

    def test_scope_preserves_existing_owner_and_caller_session(self):
        active = True
        def reply(q):
            if q['method'] == 'session.status':
                return {'active': active}
            if q['method'] == 'models':
                return [{'__handle__': q['params']['token']}, {'same': {'__handle__': 1}}]
            return {'freed': True}
        with server(reply) as (c, calls):
            c.rpc('models', {'token': 1})
            with c.session():
                c.rpc('models', {'token': 2})
                with c.session():
                    c.rpc('models', {'token': 3})
                self.assertEqual(set(c.owners), {1, 2})
            self.assertEqual(c.owners, (1,))
            c.close()
            ops = [q['method'] for q, _ in calls]
            self.assertNotIn('session.begin', ops)
            self.assertNotIn('session.finish', ops)
            frees = [q['params']['handle'] for q, _ in calls if q['method'] == 'bridge.free']
            self.assertEqual(frees, [3, 2, 1])

    def test_owned_session_callbacks_cleanup_and_original_exception(self):
        active = False
        def reply(q):
            nonlocal active
            if q['method'] == 'session.status':
                return {'active': active}
            if q['method'] == 'session.begin':
                active = True
                return {'ok': True}
            if q['method'] == 'session.finish':
                active = False
                return {'ok': True}
            if q['method'] == 'bridge.callback.create':
                return {'__handle__': 4, '__type__': 'ScriptCallback'}
            if q['method'] == 'bridge.callback.poll':
                return {'events': [{'argc': 1, 'arg1': {'__handle__': 5}}], 'dropped': 0}
            if q['method'] == 'bridge.free':
                return RPCError(-32005, 'release failed') if q['params']['handle'] == 5 else {'freed': True}
            return {'ok': True}
        with server(reply) as (c, calls):
            with self.assertRaisesRegex(RuntimeError, 'original') as caught:
                with c.session():
                    cb = c.create_callback()
                    c.poll_callback(cb)
                    raise RuntimeError('original')
            self.assertTrue(caught.exception.__notes__)
            self.assertEqual([q['method'] for q, _ in calls].count('session.begin'), 1)
            self.assertEqual(calls[-1][0]['method'], 'session.finish')
            self.assertEqual(c.owners, (5,))

    def test_rpc_refusals_and_stale_cursor_are_not_pending(self):
        def reply(q):
            return RPCError(-32004, 'stale', {'detail': 'old generation'})
        with server(reply) as (c, calls):
            for _ in range(2):
                with self.assertRaises(RPCError) as caught:
                    c.read_result(4)
                self.assertEqual(caught.exception.code, -32004)
                self.assertEqual(caught.exception.data, {'detail': 'old generation'})
            self.assertFalse(c.pending)
            self.assertEqual(len(calls), 2)

    def test_native_finish_inside_scope_is_not_submitted_twice(self):
        active = False
        def reply(q):
            nonlocal active
            operation = q['method']
            if operation == 'session.status':
                return {'active': active}
            if operation == 'session.begin':
                active = True
                return {'ok': True}
            if operation == 'bridge.call':
                self.assertEqual(q['params']['method'], 'SV.finish')
                active = False
                return {'__result__': 3}
            if operation == 'bridge.result.read':
                return {'value': None}
            if operation == 'bridge.result.free':
                return {'freed': True}
            self.fail('Unexpected follow-up: ' + operation)
        with server(reply) as (c, calls):
            with c.session():
                self.assertIsNone(c.call('SV.finish'))
            self.assertFalse(c.pending)
            self.assertEqual(c.result_owners, ())
            self.assertEqual([q['method'] for q, _ in calls],
                             ['session.status', 'session.begin', 'bridge.call',
                              'bridge.result.read', 'bridge.result.free', 'session.status'])
            c.close()

    def test_known_session_refusal_does_not_latch_unknown_completion(self):
        for refused in ('session.begin', 'session.finish'):
            with self.subTest(refused=refused):
                active = False
                def reply(q):
                    nonlocal active
                    if q['method'] == 'session.status':
                        return {'active': active}
                    if q['method'] == refused:
                        return {'ok': False, 'commits': 25}
                    active = q['method'] == 'session.begin'
                    return {'ok': True}
                with server(reply) as (c, calls):
                    with self.assertRaises((BridgeError, ExceptionGroup)):
                        with c.session():
                            self.assertEqual(refused, 'session.finish')
                    self.assertFalse(c.pending)
                    self.assertIsInstance(c.rpc('session.status')['active'], bool)

    def test_malformed_json_envelopes_latch_all_operations(self):
        invalid = [b'{"jsonrpc":"2.0","id":1,"result":NaN}',
                   b'{"jsonrpc":"2.0","id":1,"result":Infinity}',
                   b'{"jsonrpc":"2.0","id":1,"result":1e400}',
                   b'{"jsonrpc":"2.0","id":1,"result":0,"result":1}',
                   b'{"jsonrpc":"2.0","id":true,"result":1}',
                   b'{"jsonrpc":"2.0","id":2,"result":1}',
                   b'{"jsonrpc":"2.0","id":1,"result":1,"error":{}}',
                   b'{"jsonrpc":"2.0","id":1,"error":{"code":true,"message":"x"}}']
        for raw in invalid:
            with self.subTest(raw=raw), server(lambda q: raw) as (c, calls):
                with self.assertRaises(ProtocolError):
                    c.rpc('x')
                self.assertTrue(c.pending)
                for action in [lambda: c.rpc('again'), lambda: c.free(1),
                               lambda: c.free_result(1), c.close]:
                    with self.assertRaises(PendingOperationError):
                        action()
                self.assertEqual(len(calls), 1)

    def test_timeout_blocks_scope_cleanup_and_no_retry(self):
        def reply(q):
            if q['method'] == 'session.status':
                return {'active': False}
            if q['method'] == 'session.begin':
                return {'ok': True}
            if q['method'] == 'model':
                return {'__handle__': 7}
            time.sleep(.15)
            return {'ok': True}
        with server(reply) as (c, calls):
            c.timeout = .03
            with self.assertRaises(PendingOperationError):
                with c.session():
                    c.rpc('model')
                    c.rpc('slow')
            self.assertEqual(c.owners, (7,))
            with self.assertRaises(PendingOperationError):
                c.close()
            self.assertEqual([q['method'] for q, _ in calls],
                             ['session.status', 'session.begin', 'model', 'slow'])

    def test_reported_pending_and_dispatch_timeout(self):
        for error in [RPCError(-32001, 'dispatch timeout'),
                      RPCError(-32005, 'late', {'pendingRemoteCompletion': True})]:
            with server(lambda q: error) as (c, calls):
                with self.assertRaises(PendingOperationError):
                    c.rpc('mutate')
                with self.assertRaises(PendingOperationError):
                    c.rpc('session.finish')
                self.assertEqual(len(calls), 1)

    def test_partial_model_registration_before_bad_page_validation(self):
        def reply(q):
            if q['method'] == 'bridge.call':
                return {'__result__': 6}
            return {'value': [{'__handle__': 9}], 'count': 1, 'offset': 99}
        with server(reply) as (c, calls):
            with self.assertRaises(ProtocolError):
                c.call('Group.getNotes')
            self.assertEqual(c.owners, (9,))
            self.assertEqual(c.result_owners, (6,))
            self.assertTrue(c.pending)
            self.assertEqual(len(calls), 2)


if __name__ == '__main__':
    unittest.main()
