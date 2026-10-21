"""Native bridge transport, retained result paging and explicit owner scopes."""
from contextlib import contextmanager
import http.client
import json
import math
import re
import threading
from urllib.parse import urlsplit


class BridgeError(Exception):
    """Base client error."""


class RPCError(BridgeError):
    def __init__(self, code, message, data=None):
        self.code, self.message, self.data = code, message, data
        super().__init__(f"RPC {code}: {message}")


class ProtocolError(BridgeError):
    """Malformed response; completion/ownership cannot be trusted."""


class PendingOperationError(BridgeError):
    """Completion is unknown; this client must issue no further requests."""


class ResultTooLargeError(BridgeError):
    def __init__(self, cursor, path=()):
        self.cursor, self.path = cursor, list(path)
        super().__init__(f"Result requires explicit path reads; cursor {cursor} retained")


def _integer(value, low, high):
    return type(value) is int and low <= value <= high


def _validate(value, seen=None):
    """Reject values that JSON would silently coerce or cannot encode exactly."""
    if value is None or type(value) in (bool, str):
        if isinstance(value, str):
            value.encode("utf-8", errors="strict")
        return
    if type(value) is int:
        if not -(1 << 63) <= value < (1 << 63):
            raise ValueError("Integer outside signed int64")
        return
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError("Nonfinite JSON number")
        return
    if type(value) not in (list, dict):
        raise TypeError("JSON values must be null/bool/int/float/str/list/dict")
    seen = set() if seen is None else seen
    if id(value) in seen:
        raise ValueError("Cyclic JSON value")
    seen.add(id(value))
    try:
        if isinstance(value, dict):
            for key, child in value.items():
                if type(key) is not str:
                    raise TypeError("JSON object keys must be strings")
                key.encode("utf-8", errors="strict")
                _validate(child, seen)
        else:
            for child in value:
                _validate(child, seen)
    finally:
        seen.remove(id(value))


def _pairs(items):
    result = {}
    for key, value in items:
        if key in result:
            raise ValueError("Duplicate JSON key: " + key)
        result[key] = value
    return result


def _constant(value):
    raise ValueError("Nonfinite JSON constant: " + value)


def _pending(value):
    if isinstance(value, dict):
        return (any(value.get(k) is True for k in
                    ("pendingRemoteCompletion", "pending_remote_completion"))
                or any(_pending(v) for v in value.values()))
    return isinstance(value, list) and any(_pending(v) for v in value)


class BridgeClient:
    """One serial client. Use ``with client.session():`` for owned lifecycle.

    A timeout, malformed response, HTTP failure or reported pending completion
    permanently blocks this instance, including cleanup. Never retry a mutation
    through a new client until its completion has been resolved independently.
    """

    def __init__(self, url="http://127.0.0.1:28765/", timeout=30.0):
        parsed = urlsplit(url)
        if (parsed.scheme not in ("http", "https") or not parsed.hostname
                or parsed.username or parsed.password or parsed.fragment):
            raise ValueError("Expected http(s) URL without credentials/fragment")
        if type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0:
            raise ValueError("timeout must be positive finite seconds")
        self.url, self.timeout = url, timeout
        self._url = parsed
        self._next_id = 1
        self._lock = threading.RLock()
        self._models, self._results = {}, {}
        self.pending = False
        self.closed = False

    @property
    def owners(self):
        return tuple(self._models)

    @property
    def result_owners(self):
        return tuple(self._results)

    def _ready(self):
        if self.pending:
            raise PendingOperationError("Prior request completion is unknown; no further requests allowed")
        if self.closed:
            raise BridgeError("Client is closed")

    def _protocol(self, message):
        self.pending = True
        raise ProtocolError(message)

    def _remember(self, value):
        if isinstance(value, dict):
            # Register valid owners before checking any later malformed sibling.
            for key, owners in (("__handle__", self._models),):
                if key in value:
                    token = value[key]
                    if not _integer(token, 1, (1 << 31) - 1):
                        self._protocol("Invalid published owner token")
                    owners[token] = None
            for child in value.values():
                self._remember(child)
        elif isinstance(value, list):
            for child in value:
                self._remember(child)

    def rpc(self, operation, params=None):
        """Issue exactly one HTTP request; return result or raise RPCError."""
        with self._lock:
            self._ready()
            if type(operation) is not str or not operation or type(params) not in (dict, type(None)):
                raise TypeError("operation must be a nonempty string; params must be a dict")
            params = {} if params is None else params
            _validate(params)
            request_id = self._next_id
            body = json.dumps({"jsonrpc": "2.0", "id": request_id,
                               "method": operation, "params": params},
                              allow_nan=False, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            self._next_id += 1
            cls = http.client.HTTPSConnection if self._url.scheme == "https" else http.client.HTTPConnection
            connection = cls(self._url.hostname, self._url.port, timeout=self.timeout)
            target = self._url.path or "/"
            if self._url.query:
                target += "?" + self._url.query
            try:
                connection.request("POST", target, body, {"Content-Type": "application/json"})
                response = connection.getresponse()
                raw = response.read()
                if response.status != 200:
                    self._protocol(f"HTTP status {response.status}; completion unknown")
                try:
                    envelope = json.loads(raw.decode("utf-8", errors="strict"),
                                          object_pairs_hook=_pairs, parse_constant=_constant)
                    _validate(envelope)
                except (ValueError, TypeError, UnicodeError, RecursionError) as error:
                    self._protocol("Invalid JSON response: " + str(error))
                if (type(envelope) is not dict or envelope.get("jsonrpc") != "2.0"
                        or type(envelope.get("id")) is not int or envelope["id"] != request_id
                        or ("result" in envelope) == ("error" in envelope)):
                    self._protocol("Invalid JSON-RPC envelope/id/result")
                if "error" in envelope:
                    error = envelope["error"]
                    if (type(error) is not dict or type(error.get("code")) is not int
                            or type(error.get("message")) is not str):
                        self._protocol("Invalid JSON-RPC error")
                    if error["code"] == -32001 or _pending(error):
                        self.pending = True
                        raise PendingOperationError("Server reported unknown remote completion")
                    raise RPCError(error["code"], error["message"], error.get("data"))
                value = envelope["result"]
                self._remember(value)
                # __result__ is not a reserved business dictionary key. Only
                # this exact transport publication creates a cursor owner.
                if operation == "bridge.call" and params.get("retainResult") is True:
                    if (type(value) is not dict or set(value) != {"__result__"}
                            or not _integer(value["__result__"], 1, (1 << 31) - 1)):
                        self._protocol("Invalid retained-result publication")
                    self._results[value["__result__"]] = None
                return value
            except (OSError, http.client.HTTPException) as error:
                self.pending = True
                raise PendingOperationError("Transport failed; completion unknown") from error
            finally:
                connection.close()

    @staticmethod
    def _token(value):
        token = value.get("__handle__") if isinstance(value, dict) else value
        if not _integer(token, 1, (1 << 31) - 1):
            raise ValueError("Expected positive int32 model token or handle dictionary")
        return token

    def read_result(self, handle, path=(), offset=None, limit=None):
        """Read one raw cached page. Paths use zero-based array indices."""
        if not _integer(handle, 1, (1 << 31) - 1):
            raise ValueError("Expected positive int32 result token")
        if type(path) not in (list, tuple) or len(path) > 8:
            raise ValueError("Result path must contain at most 8 segments")
        for segment in path:
            if type(segment) is str:
                if not segment or "\0" in segment or len(segment.encode("utf-8")) >= 96:
                    raise ValueError("Invalid dictionary path key")
            elif not _integer(segment, 0, (1 << 31) - 1):
                raise ValueError("Invalid array path index")
        params = {"handle": handle, "path": list(path)}
        for key, value, low, high in (("offset", offset, 0, (1 << 31) - 1), ("limit", limit, 1, 64)):
            if value is not None:
                if not _integer(value, low, high):
                    raise ValueError("Invalid " + key)
                params[key] = value
        return self.rpc("bridge.result.read", params)

    def free_result(self, handle):
        if not _integer(handle, 1, (1 << 31) - 1):
            raise ValueError("Expected positive int32 result token")
        result = self.rpc("bridge.result.free", {"handle": handle})
        if type(result) is not dict or set(result) != {"freed"} or type(result["freed"]) is not bool:
            self._protocol("Invalid result.free response")
        self._results.pop(handle, None)
        return result

    def _page(self, cursor, path, offset=None, limit=None):
        try:
            return self.read_result(cursor, path, offset, limit), limit
        except RPCError as error:
            if error.code != -32006:
                raise
        # Retry only cached reads, never the original native method.
        limit = 16 if limit is None else limit // 2
        while limit >= 1:
            try:
                return self.read_result(cursor, path, offset, limit), limit
            except RPCError as error:
                if error.code == -32602:
                    raise ResultTooLargeError(cursor, path) from error
                if error.code != -32006:
                    raise
                limit //= 2
        raise ResultTooLargeError(cursor, list(path) + ([offset] if offset is not None else []))

    def _complete(self, cursor):
        page, limit = self._page(cursor, [])
        if type(page) is not dict or "value" not in page:
            self._protocol("Invalid cached result envelope")
        if set(page) == {"value"}:
            return page["value"]
        count, offset, values = page.get("count"), page.get("offset"), page["value"]
        if (set(page) != {"value", "count", "offset"} or not _integer(count, 0, (1 << 31) - 1)
                or type(offset) is not int or offset != 0 or type(values) is not list
                or len(values) > count or (not values and count)):
            self._protocol("Invalid first cached array page")
        values = list(values)
        while len(values) < count:
            page, limit = self._page(cursor, [], len(values), limit or 32)
            if (type(page) is not dict or set(page) != {"value", "count", "offset"}
                    or type(page["count"]) is not int or page["count"] != count
                    or type(page["offset"]) is not int or page["offset"] != len(values)
                    or type(page["value"]) is not list or not page["value"]
                    or len(values) + len(page["value"]) > count):
                self._protocol("Inconsistent cached array page")
            values.extend(page["value"])
        return values

    def call(self, qualified, args=(), receiver=None):
        """Invoke native once, reconstruct its cached result, then free cursor.

        Run inside ``session()`` or a caller-owned active session. Oversized
        unknown dictionaries/elements retain their cursor in ResultTooLargeError.
        """
        with self._lock:
            self._ready()
            if type(qualified) is not str or not re.fullmatch(r"[A-Za-z_]\w*\.[A-Za-z_]\w*", qualified):
                raise ValueError("Use a qualified Class.method name")
            if type(args) not in (list, tuple):
                raise TypeError("args must be a list or tuple")
            params = {"method": qualified, "args": list(args), "retainResult": True}
            if receiver is not None:
                params["handle"] = self._token(receiver)
            retained = self.rpc("bridge.call", params)
            if type(retained) is not dict or set(retained) != {"__result__"}:
                self._protocol("Expected retained result cursor")
            cursor = retained["__result__"]
            try:
                value = self._complete(cursor)
            except ResultTooLargeError:
                raise
            except BaseException as error:
                if not self.pending:
                    try:
                        self.free_result(cursor)
                    except BaseException as cleanup:
                        error.add_note("Result cleanup failed: " + repr(cleanup))
                raise
            self.free_result(cursor)
            return value

    def free(self, handle):
        token = self._token(handle)
        result = self.rpc("bridge.free", {"handle": token})
        if type(result) is not dict or result.get("freed") is not True:
            self._protocol("Invalid bridge.free response")
        self._models.pop(token, None)
        return result

    def create_callback(self):
        """Create the fixed event collector, not a caller-supplied Lua body."""
        return self.rpc("bridge.callback.create", {})

    def poll_callback(self, handle, limit=8):
        if not _integer(limit, 1, 8):
            raise ValueError("Callback limit must be an integer in 1..8")
        return self.rpc("bridge.callback.poll", {"handle": self._token(handle), "limit": limit})

    def _cleanup(self, models, results):
        failures = []
        for owners, release in ((results, self.free_result), (models, self.free)):
            for token in reversed(tuple(owners)):
                if self.pending:
                    raise PendingOperationError("Cleanup stopped: completion unknown")
                try:
                    release(token)
                except BridgeError as error:
                    failures.append(error)
        if failures:
            raise ExceptionGroup("Owner cleanup failed", failures)

    @contextmanager
    def session(self):
        """Free only newly acquired owners; finish only a session we began."""
        with self._lock:
            self._ready()
            models, results = set(self._models), set(self._results)
            status = self.rpc("session.status", {})
            if type(status) is not dict or type(status.get("active")) is not bool:
                self._protocol("Invalid session.status response")
            started = not status["active"]
            if started:
                begun = self.rpc("session.begin", {})
                if type(begun) is not dict or type(begun.get("ok")) is not bool:
                    self._protocol("Invalid session.begin response")
                if not begun["ok"]:
                    raise BridgeError("Host refused session.begin")
            failure = None
            try:
                yield self
            except BaseException as error:
                failure = error
                raise
            finally:
                if not self.pending:
                    cleanup = []
                    try:
                        self._cleanup([t for t in self._models if t not in models],
                                      [t for t in self._results if t not in results])
                    except Exception as error:
                        cleanup.append(error)
                    if started and not self.pending:
                        try:
                            # Native SV.finish and C operations may already end
                            # the session we began. An inactive session needs no
                            # second finish, which the native API refuses.
                            status = self.rpc("session.status", {})
                            if type(status) is not dict or type(status.get("active")) is not bool:
                                self._protocol("Invalid session.status response")
                            if status["active"]:
                                finished = self.rpc("session.finish", {})
                                if type(finished) is not dict or type(finished.get("ok")) is not bool:
                                    self._protocol("Invalid session.finish response")
                                if not finished["ok"]:
                                    raise BridgeError("Host refused session.finish")
                        except Exception as error:
                            cleanup.append(error)
                    if cleanup:
                        if failure is not None:
                            failure.add_note("Session cleanup failed: " + repr(cleanup))
                        else:
                            raise ExceptionGroup("Session cleanup failed", cleanup)

    def close(self):
        """Release tracked owners; never finish a caller-owned session."""
        with self._lock:
            if self.closed:
                return
            self._ready()
            self._cleanup(self._models, self._results)
            self.closed = True
