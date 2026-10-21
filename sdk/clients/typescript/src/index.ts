import { decodeJson, encodeJson, type JsonObject, type JsonValue } from './json.js';
export { decodeJson, encodeJson, type JsonObject, type JsonValue } from './json.js';
import type { NativeMethods } from './native-methods.js';
export type { NativeMethods } from './native-methods.js';

export type NativeHandle = { __handle__: number; __type__?: string };
export type CallbackHandle = NativeHandle & { __type__: 'ScriptCallback' };
export type ResultPath = readonly (string | number)[];
export type ResultPage = { value: JsonValue; count?: number; offset?: number };
type CallParameters<K extends keyof NativeMethods> = [] extends NativeMethods[K]['args']
  ? [args?: NativeMethods[K]['args'], receiver?: NativeHandle | number]
  : [args: NativeMethods[K]['args'], receiver?: NativeHandle | number];

export class RpcError extends Error {
  constructor(public readonly code: number, message: string, public readonly details: JsonObject) {
    super(message); this.name = 'RpcError';
  }
}
export class ProtocolError extends Error { override name = 'ProtocolError'; }
export class RemoteCompletionUnknown extends Error {
  override name = 'RemoteCompletionUnknown';
  constructor(message: string, options?: ErrorOptions) { super(message, options); }
}
export class ResultTooLargeError extends RpcError {
  override name = 'ResultTooLargeError';
  constructor(public readonly cursor: number, public readonly path: ResultPath, public readonly offset?: number) {
    super(-32006, 'Cached result needs a more specific path; cursor remains owned', { cursor, path: [...path] });
  }
}

function object(value: unknown): value is JsonObject {
  return value !== null && typeof value === 'object' && !Array.isArray(value);
}
function token(value: NativeHandle | number): number {
  const id = typeof value === 'number' ? value : value.__handle__;
  if (!Number.isInteger(id) || id < 1 || id > 2147483647) throw new RangeError('Invalid opaque handle');
  return id;
}
function integer(value: number, low: number, high: number): void {
  if (!Number.isSafeInteger(value) || value < low || value > high) throw new RangeError('Invalid integer parameter');
}

/** One client owns its published handles. Await operations; entire call/page/free
 * sequences are serialized. No failed native method is retried automatically. */
export class BridgeClient {
  private readonly url: string;
  private readonly timeoutMs: number;
  private sequence = 0;
  private tail: Promise<unknown> = Promise.resolve();
  private uncertain = false;
  private closed = false;
  private scopeOpen = false;
  private readonly models = new Set<number>();
  private readonly results = new Set<number>();

  constructor(options: { url?: string; timeoutMs?: number } = {}) {
    const url = new URL(options.url ?? 'http://127.0.0.1:28765/');
    if (url.protocol !== 'http:' || !['127.0.0.1', 'localhost', '[::1]'].includes(url.hostname) ||
        url.username || url.password || url.search || url.hash) throw new TypeError('Expected a local HTTP bridge URL');
    this.url = url.href; this.timeoutMs = options.timeoutMs ?? 30000;
    integer(this.timeoutMs, 1, 2147483647);
  }

  get pendingRemoteCompletion(): boolean { return this.uncertain; }
  get ownedHandles(): readonly number[] { return [...this.models]; }
  get ownedResults(): readonly number[] { return [...this.results]; }

  private enqueue<T>(operation: () => Promise<T>): Promise<T> {
    const result = this.tail.then(async () => {
      if (this.uncertain) throw new RemoteCompletionUnknown('Prior remote completion is unknown; no follow-up is allowed');
      if (this.closed) throw new Error('Bridge client is closed');
      return operation();
    });
    this.tail = result.catch(() => undefined);
    return result;
  }

  private remember(value: JsonValue): void {
    if (Array.isArray(value)) for (const child of value) this.remember(child);
    else if (object(value)) {
      if (typeof value.__handle__ === 'number') this.models.add(token(value.__handle__));
      for (const child of Object.values(value)) this.remember(child);
    }
  }

  private invalid(message: string): never {
    this.uncertain = true;
    throw new RemoteCompletionUnknown(message, { cause: new ProtocolError(message) });
  }

  private async request(operation: string, params: JsonObject): Promise<JsonValue> {
    if (this.uncertain) throw new RemoteCompletionUnknown('Prior remote completion is unknown');
    if (!operation || operation.includes('\0') || !object(params)) throw new TypeError('RPC needs a method and object params');
    integer(this.sequence + 1, 1, Number.MAX_SAFE_INTEGER);
    // Local validation is deliberately before transmission/unknown-state logic.
    const id = this.sequence + 1;
    const body = encodeJson({ jsonrpc: '2.0', id, method: operation, params });
    this.sequence = id;
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), this.timeoutMs);
    try {
      const response = await fetch(this.url, { method: 'POST', headers: { 'Content-Type': 'application/json' },
        body, signal: controller.signal, redirect: 'error' });
      if (response.status !== 200 || !response.body) throw new ProtocolError('Unusable HTTP response');
      const reader = response.body.getReader(), chunks: Uint8Array[] = [];
      let bytes = 0;
      for (;;) {
        const next = await reader.read();
        if (next.done) break;
        bytes += next.value.byteLength;
        if (bytes > 1048576) { await reader.cancel(); throw new ProtocolError('Response exceeds1MiB'); }
        chunks.push(next.value);
      }
      const joined = new Uint8Array(bytes); let at = 0;
      for (const chunk of chunks) { joined.set(chunk, at); at += chunk.byteLength; }
      const frame = decodeJson(new TextDecoder('utf-8', { fatal: true }).decode(joined));
      if (!object(frame) || frame.jsonrpc !== '2.0' || frame.id !== id ||
          Object.hasOwn(frame, 'result') === Object.hasOwn(frame, 'error')) throw new ProtocolError('Invalid JSON-RPC frame or id');
      if (Object.hasOwn(frame, 'error')) {
        const error = frame.error;
        if (!object(error) || typeof error.code !== 'number' || !Number.isInteger(error.code) ||
            typeof error.message !== 'string') throw new ProtocolError('Invalid JSON-RPC error');
        if (error.code === -32001 || error.pendingRemoteCompletion === true ||
            (object(error.data) && error.data.pendingRemoteCompletion === true)) {
          this.uncertain = true; throw new RemoteCompletionUnknown(error.message);
        }
        throw new RpcError(error.code, error.message, error);
      }
      const value = frame.result!;
      this.remember(value);
      if (operation === 'bridge.call' && params.retainResult === true) {
        if (!object(value) || Object.keys(value).length !== 1 || typeof value.__result__ !== 'number')
          throw new ProtocolError('Retained call did not return one result cursor');
        this.results.add(token(value.__result__));
      }
      if (operation === 'bridge.callback.create') {
        if (!object(value) || value.__type__ !== 'ScriptCallback' || typeof value.__handle__ !== 'number')
          throw new ProtocolError('Callback result is not a ScriptCallback handle');
        token(value.__handle__);
      }
      if (operation === 'bridge.free' && object(value) && value.freed === true && typeof params.handle === 'number')
        this.models.delete(params.handle);
      if (operation === 'bridge.result.free' && object(value) && typeof value.freed === 'boolean' && typeof params.handle === 'number')
        this.results.delete(params.handle);
      return value;
    } catch (error) {
      if (error instanceof RpcError || error instanceof RemoteCompletionUnknown) throw error;
      this.uncertain = true;
      throw new RemoteCompletionUnknown('Remote completion is unknown; request will not be retried', { cause: error });
    } finally { clearTimeout(timer); }
  }

  rpc(operation: string, params: JsonObject = {}): Promise<JsonValue> {
    return this.enqueue(() => this.request(operation, params));
  }

  private async page(cursor: number, path: ResultPath, offset?: number, limit?: number): Promise<ResultPage> {
    token(cursor);
    if (path.length > 8) throw new RangeError('Result path exceeds8 segments');
    for (const part of path) {
      if (typeof part === 'number') integer(part, 0, 2147483647);
      else if (!part || part.includes('\0') || new TextEncoder().encode(part).length >= 96)
        throw new RangeError('Invalid result path key');
    }
    const params: JsonObject = { handle: cursor, path: [...path] };
    if (offset !== undefined) { integer(offset, 0, 2147483647); params.offset = offset; }
    if (limit !== undefined) { integer(limit, 1, 64); params.limit = limit; }
    const page = await this.request('bridge.result.read', params);
    if (!object(page) || !Object.hasOwn(page, 'value')) this.invalid('Invalid result page');
    if (Object.hasOwn(page, 'count') || Object.hasOwn(page, 'offset')) {
      if (typeof page.count !== 'number' || !Number.isInteger(page.count) || page.count < 0 ||
          typeof page.offset !== 'number' || page.offset !== (offset ?? 0) || !Array.isArray(page.value) ||
          page.value.length > (limit ?? 32) || page.offset + page.value.length > page.count)
        this.invalid('Invalid array result page');
    } else if (offset !== undefined || limit !== undefined) this.invalid('Array paging returned a scalar');
    return page as ResultPage;
  }

  /** Raw cached page, without releasing the cursor or re-running its method. */
  readResult(cursor: number, path: ResultPath = [], offset?: number, limit?: number): Promise<ResultPage> {
    return this.enqueue(() => this.page(cursor, path, offset, limit));
  }

  private async all(cursor: number): Promise<JsonValue> {
    let first: ResultPage;
    try { first = await this.page(cursor, []); }
    catch (error) {
      if (!(error instanceof RpcError) || error.code !== -32006) throw error;
      try { first = await this.page(cursor, [], undefined, 1); }
      catch (smaller) {
        if (smaller instanceof RpcError && [-32006, -32602].includes(smaller.code))
          throw new ResultTooLargeError(cursor, []);
        throw smaller;
      }
    }
    if (first.count === undefined) return first.value;
    const values = [...first.value as JsonValue[]], total = first.count;
    let limit = Math.max(1, values.length);
    while (values.length < total) {
      if (!values.length && first.count > 0) this.invalid('Array page made no progress');
      let next: ResultPage;
      try { next = await this.page(cursor, [], values.length, limit); }
      catch (error) {
        if (!(error instanceof RpcError) || error.code !== -32006) throw error;
        if (limit === 1) throw new ResultTooLargeError(cursor, [], values.length);
        limit = Math.max(1, Math.floor(limit / 2)); continue;
      }
      if (next.count !== total || !Array.isArray(next.value) || !next.value.length)
        this.invalid('Cached array changed size or made no progress');
      values.push(...next.value);
    }
    return values;
  }

  call<K extends string>(method: K, ...parameters: K extends keyof NativeMethods ? CallParameters<K>
    : [args?: JsonValue[], receiver?: NativeHandle | number]): Promise<K extends keyof NativeMethods ? NativeMethods[K]['returns'] : JsonValue>;
  call(method: string, args: JsonValue[] = [], receiver?: NativeHandle | number): Promise<JsonValue> {
    return this.enqueue(async () => {
      if (!/^[A-Za-z]\w*\.[A-Za-z]\w*$/.test(method)) throw new TypeError('Use a qualified Class.method');
      const params: JsonObject = { method, args, retainResult: true };
      if (receiver !== undefined) params.handle = token(receiver);
      const result = await this.request('bridge.call', params) as JsonObject;
      const cursor = result.__result__ as number;
      let value: JsonValue;
      try {
        value = await this.all(cursor);
      } catch (error) {
        if (!this.uncertain && !(error instanceof ResultTooLargeError)) {
          try { await this.releaseResult(cursor); }
          catch (cleanup) { throw new AggregateError([error, cleanup], 'Call and result cleanup failed'); }
        }
        throw error;
      }
      await this.releaseResult(cursor);
      return value;
    });
  }

  private async releaseResult(cursor: number): Promise<void> {
    const value = await this.request('bridge.result.free', { handle: token(cursor) });
    if (!object(value) || typeof value.freed !== 'boolean') this.invalid('Invalid result release response');
    this.results.delete(cursor);
  }
  freeResult(cursor: number): Promise<void> { return this.enqueue(() => this.releaseResult(cursor)); }

  private async release(handle: NativeHandle | number): Promise<void> {
    const id = token(handle), value = await this.request('bridge.free', { handle: id });
    if (!object(value) || value.freed !== true) this.invalid('Invalid model release response');
    this.models.delete(id);
  }
  free(handle: NativeHandle | number): Promise<void> { return this.enqueue(() => this.release(handle)); }
  createCallback(): Promise<CallbackHandle> {
    return this.enqueue(async () => await this.request('bridge.callback.create', {}) as CallbackHandle);
  }
  pollCallback(handle: CallbackHandle | number, limit = 8): Promise<JsonValue> {
    integer(limit, 1, 8);
    return this.enqueue(() => this.request('bridge.callback.poll', { handle: token(handle), limit }));
  }

  private async cleanup(models: ReadonlySet<number>, results: ReadonlySet<number>): Promise<void> {
    const errors: unknown[] = [];
    for (const cursor of [...this.results].reverse()) if (!results.has(cursor)) {
      try { await this.releaseResult(cursor); } catch (error) { errors.push(error); if (this.uncertain) throw error; }
    }
    for (const handle of [...this.models].reverse()) if (!models.has(handle)) {
      try { await this.release(handle); } catch (error) { errors.push(error); if (this.uncertain) throw error; }
    }
    if (errors.length) throw new AggregateError(errors, 'Owner cleanup failed');
  }

  async session<T>(scope: (client: BridgeClient) => Promise<T>): Promise<T> {
    if (this.scopeOpen) throw new Error('Nested/concurrent session scopes are not supported');
    this.scopeOpen = true;
    let baseline: { models: Set<number>; results: Set<number>; finish: boolean } | undefined;
    let value: T | undefined, failure: unknown, failed = false;
    try {
      baseline = await this.enqueue(async () => {
        const state = await this.request('session.status', {});
        if (!object(state) || typeof state.active !== 'boolean') this.invalid('Invalid session status');
        const saved = { models: new Set(this.models), results: new Set(this.results), finish: !state.active };
        if (saved.finish) {
          const begun = await this.request('session.begin', {});
          if (!object(begun) || typeof begun.ok !== 'boolean') this.invalid('Invalid session begin response');
          if (!begun.ok) throw new Error('Host refused session.begin');
        }
        return saved;
      });
      value = await scope(this);
    } catch (error) { failed = true; failure = error; }
    finally {
      try {
        if (baseline && !this.uncertain) await this.enqueue(async () => {
          let cleanupError: unknown;
          try { await this.cleanup(baseline!.models, baseline!.results); } catch (error) { cleanupError = error; }
          if (baseline!.finish && !this.uncertain) {
            const before = await this.request('session.status', {});
            if (!object(before) || typeof before.active !== 'boolean') this.invalid('Invalid session status');
            // SV.finish/native C helpers can finish the scope's session first.
            if (before.active) {
              const finished = await this.request('session.finish', {});
              if (!object(finished) || typeof finished.ok !== 'boolean') this.invalid('Invalid session finish response');
              if (!finished.ok) throw new Error('Host refused session.finish');
              const state = await this.request('session.status', {});
              if (!object(state) || typeof state.active !== 'boolean') this.invalid('Invalid session status');
              if (state.active) throw new Error('Owned session remains active after finish');
            }
          }
          if (cleanupError) throw cleanupError;
        });
      } catch (cleanup) {
        failure = failed ? new AggregateError([failure, cleanup], 'Scope and cleanup failed') : cleanup; failed = true;
      }
      this.scopeOpen = false;
    }
    if (this.uncertain && !failed) throw new RemoteCompletionUnknown('Scope ended with unknown remote completion; owners were not released');
    if (failed) throw failure;
    return value as T;
  }

  close(): Promise<void> {
    if (this.closed) return Promise.resolve();
    if (this.scopeOpen) return Promise.reject(new Error('Close after the session scope has exited'));
    return this.enqueue(async () => { await this.cleanup(new Set(), new Set()); this.closed = true; });
  }
}
