// Native HTTP transport: talks to the in-process RPC surface of the
// dwmapi adapter (http://127.0.0.1:28765, method "bridge.<op>") instead of
// the legacy named-pipe Lua relay. Implements the same HostBridge surface
// the service container expects (call/getStatus/supportsOp/init/close).
import { EventEmitter } from "node:events";

type PipeCommand = Record<string, unknown>;
type PipeFrame = Record<string, unknown>;

export interface NativeTransportOptions {
  endpoint?: string;
  timeoutMs?: number;
}

const DEFAULT_ENDPOINT = "http://127.0.0.1:28765";
const INTERNAL_OPS = new Set(["ping", "root", "call", "free", "index"]);

interface RelayOptions {
  timeoutMs?: number;
}

export class NativeHttpBridge extends EventEmitter {
  readonly timeoutMs: number;
  readonly endpoint: string;
  private initialized = false;
  private closed = false;
  private counter = 0;

  constructor({ endpoint, timeoutMs = 15000 }: NativeTransportOptions = {}) {
    super();
    this.endpoint = endpoint ?? process.env.SV_COPILOT_NATIVE_ENDPOINT ?? DEFAULT_ENDPOINT;
    this.timeoutMs = timeoutMs;
  }

  async init(): Promise<void> {
    if (this.initialized) return;
    if (this.closed) throw new Error("NativeHttpBridge is closed");
    // liveness probe; the adapter is expected to be running with the host
    await this._post("bridge.ping", {});
    this.initialized = true;
  }

  supportsOp(op: string): boolean {
    return this.initialized && INTERNAL_OPS.has(op);
  }

  getStatus() {
    return {
      state: this.initialized ? "attached" : this.closed ? "stopped" : "stopped",
      epoch: this.initialized ? 1 : 0,
      transport: "native-http",
      endpoint: this.endpoint,
    };
  }

  call(cmd: PipeCommand): Promise<unknown> {
    if (!this.initialized || this.closed) {
      return Promise.reject(new Error("NativeHttpBridge is not running"));
    }
    const op = typeof cmd.op === "string" ? cmd.op : "";
    if (!INTERNAL_OPS.has(op)) {
      return Promise.reject(new Error(`native bridge does not implement op "${op}"`));
    }
    // forward only the fields the native side understands
    const params: Record<string, unknown> = { op };
    if (cmd.handle !== undefined) params.handle = cmd.handle;
    if (cmd.method !== undefined) params.method = cmd.method;
    if (cmd.args !== undefined) params.args = cmd.args;
    if (cmd.field !== undefined) params.field = cmd.field;
    return this._post(`bridge.${op}`, params).then((frame) => {
      const err = frame.error as { code?: unknown; message?: unknown } | undefined;
      if (err) {
        throw new Error(`native bridge error ${String(err.code)}: ${String(err.message)}`);
      }
      return (frame as PipeFrame).result ?? null;
    });
  }

  async close(): Promise<void> {
    this.closed = true;
    this.initialized = false;
    this.emit("detach", { epoch: 1, reason: "closed" });
  }

  private _post(method: string, params: Record<string, unknown>): Promise<PipeFrame> {
    const id = ++this.counter;
    const body = JSON.stringify({ jsonrpc: "2.0", id, method, params });
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), this.timeoutMs);
    return fetch(this.endpoint, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body,
      signal: controller.signal,
    })
      .then((res) => {
        if (!res.ok) throw new Error(`native bridge HTTP ${res.status}`);
        return res.json() as Promise<PipeFrame>;
      })
      .finally(() => clearTimeout(timer));
  }
}

export function createBridge(_options: RelayOptions = {}): NativeHttpBridge {
  // options kept for signature compatibility with PipeRelay construction sites
  return new NativeHttpBridge();
}
