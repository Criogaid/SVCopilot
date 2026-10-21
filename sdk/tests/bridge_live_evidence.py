"""Record real language-client HTTP exchanges without replacing their codec.

An ephemeral local proxy forwards each request once to the already-admitted host.
It saves exact UTF-8 request/response texts and the pending marker before I/O.
It neither retries requests nor performs host lifecycle or model operations.
"""
from datetime import datetime, timezone
import http.client
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import threading


def reported_pending(value):
    if isinstance(value, dict):
        return (value.get('pendingRemoteCompletion') is True
                or value.get('pending_remote_completion') is True
                or any(reported_pending(child) for child in value.values()))
    return isinstance(value, list) and any(reported_pending(child) for child in value)


class EvidenceProxy:
    def __init__(self, report, save, *, port=28765):
        self.report, self.save, self.port = report, save, port
        self.pending = False
        self.failed = False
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
                           'utc': datetime.now(timezone.utc).isoformat()}
                    proxy.report['calls'].append(row)
                    proxy.pending = True
                    proxy.save()
                    connection = http.client.HTTPConnection('127.0.0.1', proxy.port, timeout=30)
                    try:
                        connection.request('POST', '/', raw, {'Content-Type': 'application/json'})
                        response = connection.getresponse()
                        body = response.read()
                        row.update(http_status=response.status, response=body.decode('utf-8'))
                        frame = json.loads(row['response'])
                        valid = (response.status == 200 and type(frame) is dict
                                 and frame.get('jsonrpc') == '2.0' and frame.get('id') == request.get('id')
                                 and ('result' in frame) != ('error' in frame))
                        if (not valid or frame.get('error', {}).get('code') == -32001
                                or reported_pending(frame.get('error', {}))):
                            proxy.failed = True
                        else:
                            proxy.pending = False
                        proxy.save()
                        self.send_response(response.status)
                        self.send_header('Content-Type', 'application/json; charset=utf-8')
                        self.send_header('Content-Length', str(len(body)))
                        self.end_headers()
                        self.wfile.write(body)
                    except BaseException as error:
                        row['failure'] = repr(error)
                        proxy.failed = True
                        proxy.save()
                        self.close_connection = True
                    finally:
                        connection.close()

        self.server = HTTPServer(('127.0.0.1', 0), Handler)
        self.url = 'http://127.0.0.1:' + str(self.server.server_port) + '/'
        self.thread = threading.Thread(target=self.server.serve_forever,
                                       kwargs={'poll_interval': .05}, daemon=True)

    def __enter__(self):
        self.thread.start()
        return self

    def __exit__(self, *args):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
