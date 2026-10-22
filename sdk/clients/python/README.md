# Python native bridge client

Python 3.11+, standard library runtime only. Install with
`python -m pip install ./sdk/clients/python`, or put its `src` directory on
`PYTHONPATH`. The adapter must already be deployed and serving RPC; this package
does not start/restart the host, deploy binaries, discover singers or run Lua.

The production offline Mock does not implement retained results, so this
client's high-level `call` API is currently incompatible with that backend.
See [actual host acceptance and Mock gaps](../../../docs/CLIENT_HOST_ACCEPTANCE.md).

```python
from svbridge import BridgeClient

client = BridgeClient("http://127.0.0.1:28765/", timeout=30)
try:
    with client.session():
        project = client.call("SV.getProject")
        track = client.call("Project.getTrack", [1], receiver=project)
        print(client.call("Track.getName", receiver=track))
finally:
    # Do not attempt cleanup after unknown completion: see below.
    if not client.pending:
        client.close()
```

Models remain natural wire dictionaries (`{"__handle__": id, ...}`), not proxy
objects. Nested models are tracked recursively, including handle-only dictionaries
without `__type__`. Indices follow the native official methods (usually base one);
result paths and page offsets are base zero. Method-specific parameter validation,
undo brackets and re-acquisition after undo/deletion remain the caller's concern.

## API and ownership

* `BridgeClient(url, timeout)` creates a serial client; timeout is seconds.
* `rpc(operation, params={})` makes one request and returns its result. `RPCError`
  exposes `code`, `message`, `data`. There are no business-request retries.
* `call("Class.method", args=[], receiver=None)` invokes native exactly once with
  `retainResult:true`, reconstructs cached array pages, and releases the cursor.
  `receiver` can be a returned handle dictionary or its positive integer token.
  Use an active `session()` or a caller-owned active session for result paging.
* `read_result(cursor, path=[], offset=None, limit=None)` returns one **raw** page:
  `{value, count, offset}` for arrays, `{value}` otherwise. `free_result(cursor)`
  releases that cursor. These are distinct from model handles.
* A result that cannot be reconstructed generically (unknown oversized dictionary
  or one oversized array element) raises `ResultTooLargeError`. Its `cursor` stays
  owned and its `path` suggests the unresolved location. Read known subpaths with
  `read_result`, then `free_result`; no key enumeration or truncation is invented.
* `free(handle)` releases a model owner. Freeing a result cursor does **not** free
  models published in pages. Repeated publications of one token are tracked once.
* `create_callback()` creates the existing fixed event collector;
  `poll_callback(handle, limit=8)` acknowledges and returns events. Nested model
  parameters are tracked. No callback body, synchronous result function, coroutine
  execution or listener-unregistration abstraction is provided. Freeing a collector
  does not necessarily unregister an existing native listener.
* `with client.session():` checks public session status, begins only if inactive,
  releases only owners first acquired in this scope, and finishes only when it
  began the session. Nested scopes preserve outer/pre-existing owners. New models
  returned from a scope are already freed when that scope exits. Caller-owned
  active sessions are not finished. Scope cleanup preserves an original exception.
  If native `SV.finish` or a C operation has already finished this scope's session,
  cleanup observes the inactive state and skips a redundant finish. A well-formed
  `ok:false` begin/finish is a known host refusal, not unknown completion.
* `close()` frees remaining tracked result/model owners and closes the client;
  it never finishes an external or implicitly started host session.

Input Python integers must fit signed int64; booleans are distinct from integers.
Both int64 endpoints and values above 2^53 remain exact JSON integer tokens.
Nonfinite floats, cyclic input, non-string dictionary keys and unsupported Python
objects are rejected before HTTP. Output JSON rejects duplicate keys, NaN/Infinity,
nonfinite exponents, invalid UTF-8 and out-of-int64 integer values. This does not
extend the native contract to arbitrary lexical integers, binary strings or every
host parameter range. Shared bridge byte/depth/element limits still apply.

Timeout/connection failure, non-200 HTTP, malformed JSON-RPC/id, dispatch timeout
`-32001`, or explicit pending-remote-completion permanently latch `client.pending`.
**All** later requests, including free/finish/close cleanup, are blocked. Do not
blindly reconnect or retry a setter: resolve completion and host identity outside
this client first. This client neither hides that uncertainty nor supplies process
identity/deployment admission. Valid ordinary RPC refusals do not latch it.

Run only local fake-HTTP tests (no host):

```powershell
$env:PYTHONPATH = 'sdk/clients/python/src'
python -X utf8 -m unittest discover -s sdk/clients/python/tests -v
```
