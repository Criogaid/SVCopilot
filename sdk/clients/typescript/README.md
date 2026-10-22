# TypeScript native bridge client

Node.js 20 or newer. This package connects to an already running local adapter;
it does not launch or restart Synthesizer V. It exposes qualified native methods,
retained results and the fixed event collector. It does not execute caller Lua.

The production offline Mock does not implement retained results, so this
client's high-level `call` API is currently incompatible with that backend.
See [actual host acceptance and Mock gaps](../../../docs/CLIENT_HOST_ACCEPTANCE.md).

```sh
cd sdk/clients/typescript
npm ci
npm test
```

`npm run build` creates ESM JavaScript and TypeScript declarations in `dist/`.
Install this directory as a local dependency, then use:

```ts
import { BridgeClient, type NativeHandle } from '@sv2/bridge-client';

const client = new BridgeClient({
  url: 'http://127.0.0.1:28765/',
  timeoutMs: 30_000,
});
try {
  await client.session(async bridge => {
    const project = await bridge.call('SV.getProject') as NativeHandle;
    const count = await bridge.call('Project.getNumTracks', [], project);
    console.log(count);
  });
} finally {
  if (!client.pendingRemoteCompletion) await client.close();
}
```

`call(method, args = [], receiver?)` returns natural wire values: null, booleans,
numbers, strings, arrays, dictionaries and model objects containing `__handle__`.
The receiver accepts that object or its numeric token. Arguments can contain
model objects, including inside arrays and dictionaries. Some returned model
objects have no `__type__`; use the qualified native method appropriate to them.
The generated `NativeMethods` map covers all275 canonical native signatures.
Literal method names infer argument tuples and return types; a dynamic `string`
keeps the generic JSON interface. Model return types accept handles without a
`__type__` field. These types describe signatures, not completed business proofs.
`npm run generate` refreshes the map from `sdk/contracts/native_methods.json`;
`npm run check-generated` checks only the signature projection, so descriptive
manifest changes do not require regeneration. There are no per-method wrappers.

Use `9007199254740993n` for a wide integer. The pinned `lossless-json` codec emits
bigints as raw JSON integer tokens. Signed 64-bit integer results outside the
JavaScript safe range become `bigint`; safe ones become `number`. Unsafe integer
`number` inputs fail before transmission. Decimal and exponent tokens follow
native floating-point semantics. Nonfinite numbers, values outside signed 64-bit
integer range, duplicate response keys, unsupported objects and cycles fail.
Use the exported `encodeJson`/`decodeJson` for logs containing bigint instead of
`JSON.stringify`.

## Ownership and sessions

`session(async bridge => { ... })` reads the current session state. It begins and
finishes a session only when the original state was inactive. Before finishing,
it frees model and result owners acquired during the scope. Owners that existed
before the scope remain owned. A new handle returned from the scope is therefore
already released; consume it inside the scope. Nested or concurrent session
scopes are rejected.

If native `SV.finish` or a C operation has already finished the scope's session,
cleanup observes that it is inactive and skips a second finish. A well-formed
`ok:false` begin/finish is a known refusal and does not latch unknown completion.

`call` itself does not begin or finish a session. Use a session scope or an
explicitly active caller-owned session for retained result reads. `close()` frees
all remaining owners; it does not finish a caller-owned session. Call it after
the scope exits. `free(model)` and `freeResult(cursor)` allow earlier release.
`ownedHandles` and `ownedResults` return copies of the current owner lists.

Each operation is serialized. An entire `call`/read-pages/free sequence completes
before the next queued operation starts. Await scope operations before returning
from the scope; do not queue work that outlives it.

## Large results

`call` invokes the native method exactly once with `retainResult: true`. It reads
and validates every cached array page and then frees the cursor. Encoding-budget
refusals shrink cached reads; they never repeat the native method or mutation.
Published model handles have their own ownership and survive cursor release.

An oversized dictionary cannot be enumerated through the current result protocol.
An individual array element may also exceed the encoding budget. These cases
throw `ResultTooLargeError` with an **owned cursor**, rather than return a partial
object. Read a known path explicitly and release it when done:

```ts
import { ResultTooLargeError } from '@sv2/bridge-client';

try {
  const complete = await client.call('Note.getAttributes', [], note);
  console.log(complete);
} catch (error) {
  if (!(error instanceof ResultTooLargeError)) throw error;
  try {
    // A raw page, not a promise that the whole dictionary was read.
    const page = await client.readResult(error.cursor, ['knownArray'], 0, 16);
    console.log(page.value, page.count, page.offset);
  } finally {
    if (!client.pendingRemoteCompletion) await client.freeResult(error.cursor);
  }
}
```

`readResult(cursor, path = [], offset?, limit?)` returns `{value, count?, offset?}`.
Array indices in paths and offsets are zero based. Paths have at most eight
segments. Array page limits are 1–64. The cursor is valid only in its original
active session and callback epoch; finish/end/project reset can invalidate it.
Manual path reads do not reconstruct the rest of the object.

## Callbacks, low-level RPC and failures

`createCallback()` creates the fixed `ScriptCallback` collector. Pass the returned
object to a native registration method, then `pollCallback(callback, limit = 8)`
to retrieve events. Registration and unregistration rules belong to that native
method; freeing a client handle alone does not promise to unregister a host
listener. There is no callback-body or coroutine API here.

`rpc(operation, params = {})` makes one strict JSON-RPC request. It validates the
frame and request id and tracks published owners. It leaves raw result pages and
native validation errors visible to the caller. Normal `RpcError` refusals do
not trigger retries and do not imply that an earlier mutation was rolled back.

Transport failures, timeout, malformed frames and reported unknown completion
permanently latch `pendingRemoteCompletion`. All follow-up requests, including
cleanup, are then blocked. Resolve host completion independently before using a
new client; do not blindly retry a mutation. Known body and cleanup failures are
both retained in `AggregateError` when necessary.

The tests use local fake HTTP servers and replay frozen native JSON frames for
the exact wide integer and complete 208-point curve. They require no host, voice
installation, UI interaction or product rebuild. Host integration is validated
separately against the adapter build and its owned process.

An admitted integration controller can run the selected native business script:

```sh
npm run live -- --url http://127.0.0.1:LOCAL_RECORDING_PROXY_PORT/ --fixture /path/to/sample.svp --out /path/to/fresh-output-directory
```

This requires the unchanged fixture to be loaded already and the outer controller
to verify process ownership and capture native model/history before and after.
It checks fixture-derived Note/Curve copies, detached writes, nested metadata,
TimeAxis math, signed64 transport and a fixed timer collector. It never opens a
project or changes playback, tracks, voices or UI. It writes its report and actual
JavaScript source hashes under `--out`; the recording proxy retains raw RPC.
It exercises selected integration paths, not all275 business specifications.
