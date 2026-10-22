// Stdio adapter for the delivered TypeScript client, not a second RPC client.
import { createInterface } from 'node:readline';
import { once } from 'node:events';
import { BridgeClient, RpcError, RemoteCompletionUnknown, ResultTooLargeError,
         encodeJson, decodeJson } from '../dist/index.js';

const options = new Map();
for (let i = 2; i < process.argv.length; i += 2) options.set(process.argv[i], process.argv[i + 1]);
const client = new BridgeClient({ url: options.get('--url'), timeoutMs: Number(options.get('--timeout-ms') ?? 30000) });
let closed = false;
let scope;
let releaseScope;

function state() {
  return { owners: [...client.ownedHandles], result_owners: [...client.ownedResults],
           pending: client.pendingRemoteCompletion, closed };
}
async function emit(value) {
  if (!process.stdout.write(encodeJson(value) + '\n')) await once(process.stdout, 'drain');
}
function errorValue(error) {
  if (error instanceof RemoteCompletionUnknown) return { kind: 'PendingOperationError', message: error.message };
  if (error instanceof ResultTooLargeError) return { kind: 'ResultTooLargeError', message: error.message,
                                                   cursor: error.cursor, path: [...error.path] };
  if (error instanceof RpcError) return { kind: 'RPCError', code: error.code, message: error.message, data: error.details.data ?? null };
  return { kind: 'BridgeError', message: error instanceof Error ? error.message : String(error),
           errors: error instanceof AggregateError ? [...error.errors].map(errorValue) : [] };
}
async function dispatch(q) {
  switch (q.op) {
    case 'state': return state();
    case 'rpc': return client.rpc(q.method, q.params ?? {});
    case 'call': return client.call(q.method, q.args ?? [], q.receiver);
    case 'free': await client.free(q.handle); return null;
    case 'free_result': await client.freeResult(q.handle); return null;
    case 'read_result': return client.readResult(q.handle, q.path ?? [], q.offset, q.limit);
    case 'create_callback': return client.createCallback();
    case 'poll_callback': return client.pollCallback(q.handle, q.limit ?? 8);
    case 'session_enter': {
      if (scope) throw new Error('Nested/concurrent TypeScript session scopes are not supported');
      let entered;
      const ready = new Promise(resolve => { entered = resolve; });
      const hold = new Promise(resolve => { releaseScope = resolve; });
      // Retain a settled outcome to avoid an unhandled rejected promise while
      // Python issues commands inside the actual TypeScript session callback.
      scope = client.session(async () => { entered({ ok: true }); await hold; })
        .then(() => ({ ok: true }), error => { entered({ ok: false, error }); return { ok: false, error }; });
      const outcome = await ready;
      if (!outcome.ok) { scope = undefined; releaseScope = undefined; throw outcome.error; }
      return null;
    }
    case 'session_exit': {
      if (!scope) throw new Error('No TypeScript session scope is open');
      const pendingScope = scope;
      releaseScope();
      const outcome = await pendingScope;
      scope = undefined; releaseScope = undefined;
      if (!outcome.ok) throw outcome.error;
      return null;
    }
    case 'close': await client.close(); closed = true; return null;
    default: throw new Error('Unknown worker operation');
  }
}

await emit({ id: 0, ok: true, value: { ready: true }, state: state() });
const input = createInterface({ input: process.stdin, crlfDelay: Infinity, terminal: false });
for await (const line of input) {
  let id = null;
  try {
    const q = decodeJson(line);
    if (q === null || Array.isArray(q) || typeof q !== 'object' ||
        !Number.isSafeInteger(q.id) || q.id < 1 || typeof q.op !== 'string') throw new Error('Invalid stdio request');
    id = q.id;
    const value = await dispatch(q);
    await emit({ id, ok: true, value, state: state() });
  } catch (error) {
    await emit({ id, ok: false, error: errorValue(error), state: state() });
  }
}
// EOF does not authorize extra host requests. The controller explicitly closes
// successful scopes and clients; uncertain completion leaves host state alone.
