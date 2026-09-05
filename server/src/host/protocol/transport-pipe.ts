import net from "node:net";
import { EventEmitter } from "node:events";
import { MAX_PIPE_FRAME_BYTES } from "./pipe-frame.js";

export interface PipePaths {
  toSv: string;
  fromSv: string;
}

type PipeCommand = Record<string, unknown>;
type PipeFrame = Record<string, unknown>;

interface RelayOptions {
  proto?: number;
  timeoutMs?: number;
  maxQueue?: number;
  maxFrameBytes?: number;
}

interface QueueEntry {
  id: number;
  cmd: PipeCommand;
  resolve: (value: unknown) => void;
  reject: (reason?: unknown) => void;
  timer: NodeJS.Timeout;
}

function isPipeFrame(value: unknown): value is PipeFrame {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}

const PIPE_PREFIX = "\\\\.\\pipe\\";

// 真实安装只使用固定的一对管道名。SV_COPILOT_PIPE_NAMESPACE 仅供自动测试隔离：
// 测试会与开发机上真实运行的 Relay 抢同一个管道名（EADDRINUSE），因此需要一个
// 前缀让每个测试进程独占一对管道。桥脚本读同一个变量。
export function resolvePipePaths(
  namespace = process.env.SV_COPILOT_PIPE_NAMESPACE || ""
): PipePaths {
  if (namespace !== "" && !/^[A-Za-z0-9._-]{1,64}$/.test(namespace)) {
    throw new Error(
      "SV_COPILOT_PIPE_NAMESPACE must contain 1-64 ASCII letters, digits, dots, underscores, or hyphens"
    );
  }
  const infix = namespace ? `${namespace}-` : "";
  return {
    toSv: `${PIPE_PREFIX}SVCopilot-${infix}to-sv`,
    fromSv: `${PIPE_PREFIX}SVCopilot-${infix}from-sv`,
  };
}

export class PipeRelay extends EventEmitter {
  readonly proto: number;
  readonly timeoutMs: number;
  readonly maxQueue: number;
  readonly maxFrameBytes: number;
  readonly paths: PipePaths;
  private counter: number;
  private queue: QueueEntry[];
  private inflight: Map<number, QueueEntry>;
  private servers: net.Server[];
  private toSvSocket: net.Socket | null;
  private fromSvSocket: net.Socket | null;
  private fromSvBuffer: string;
  private discardingOversized: boolean;
  private pendingReply: string | null;
  private handshakeComplete: boolean;
  private initialized: boolean;
  private closed: boolean;
  private detaching: boolean;
  private connectionEpoch: number;
  private hostOps: Set<string>;

  constructor({
    proto = 2,
    timeoutMs = 10000,
    maxQueue = 64,
    maxFrameBytes = MAX_PIPE_FRAME_BYTES,
  }: RelayOptions = {}) {
    super();
    this.proto = proto;
    this.timeoutMs = timeoutMs;
    this.maxQueue = maxQueue;
    this.maxFrameBytes = maxFrameBytes;
    this.paths = resolvePipePaths();

    this.counter = 0;
    this.queue = [];
    this.inflight = new Map();
    this.servers = [];
    this.toSvSocket = null;
    this.fromSvSocket = null;
    this.fromSvBuffer = "";
    this.discardingOversized = false;
    this.pendingReply = null;
    this.handshakeComplete = false;
    this.initialized = false;
    this.closed = false;
    this.detaching = false;
    this.connectionEpoch = 0;
    // 桥在 hello 里声明 internal opcode；未声明时只走逐调用路径。
    this.hostOps = new Set();
  }

  async init(): Promise<void> {
    if (this.initialized) return;
    if (this.closed) throw new Error("PipeRelay is closed");

    const toSvServer = net.createServer((socket) => this._acceptToSv(socket));
    const fromSvServer = net.createServer((socket) => this._acceptFromSv(socket));
    this.servers = [toSvServer, fromSvServer];

    try {
      await Promise.all([
        this._listen(toSvServer, this.paths.toSv),
        this._listen(fromSvServer, this.paths.fromSv),
      ]);
      this.initialized = true;
    } catch (error) {
      await this._closeServers();
      throw error;
    }
  }

  call(cmd: PipeCommand): Promise<unknown> {
    if (!this.initialized || this.closed) {
      return Promise.reject(new Error("PipeRelay is not running"));
    }
    // 断线后的命令不能带着旧对象 ID 等待下一代桥执行。首次连接前仍允许排队。
    if (this.connectionEpoch > 0 && !this.handshakeComplete) {
      return Promise.reject(new Error("SynthV bridge detached; wait for reconnection before issuing commands"));
    }
    if (this.queue.length + this.inflight.size >= this.maxQueue) {
      return Promise.reject(new Error(`SynthV bridge queue is full (${this.maxQueue})`));
    }

    let encoded;
    try {
      encoded = JSON.stringify({ type: "command", id: this.counter + 1, ...cmd });
    } catch (error) {
      return Promise.reject(error);
    }
    if (Buffer.byteLength(encoded, "utf8") > this.maxFrameBytes) {
      return Promise.reject(new Error(`SynthV bridge command exceeds ${this.maxFrameBytes} bytes`));
    }

    return new Promise<unknown>((resolve, reject) => {
      const id = ++this.counter;
      const timer = setTimeout(() => {
        this.inflight.delete(id);
        this.queue = this.queue.filter((entry) => entry.id !== id);
        reject(
          new Error(
            `Timeout waiting for SynthV bridge (id=${id}). Is "Start SV Copilot" running?`
          )
        );
      }, this.timeoutMs);
      this.queue.push({ id, cmd, resolve, reject, timer });
    });
  }

  _listen(server: net.Server, pipePath: string): Promise<void> {
    return new Promise<void>((resolve, reject) => {
      const onError = (error: Error) => {
        server.off("listening", onListening);
        reject(error);
      };
      const onListening = () => {
        server.off("error", onError);
        server.on("error", (error) => this._detach(`pipe server error: ${error.message}`));
        resolve();
      };
      server.once("error", onError);
      server.once("listening", onListening);
      server.listen(pipePath);
    });
  }

  _acceptToSv(socket: net.Socket): void {
    if (this.toSvSocket) this._detach("to-sv pipe replaced");
    this.toSvSocket = socket;
    socket.on("error", () => {});
    socket.on("close", () => {
      if (this.toSvSocket === socket) this._detach("to-sv pipe closed");
    });

    // 两根数据管道的连接回调顺序不受保证；先缓存的一帧必须在写端就绪后立即发出。
    if (this.pendingReply !== null) {
      const reply = this.pendingReply;
      this.pendingReply = null;
      this._writeRaw(reply);
    }
  }

  _acceptFromSv(socket: net.Socket): void {
    if (this.fromSvSocket) this._detach("from-sv pipe replaced");
    this.fromSvSocket = socket;
    this.fromSvBuffer = "";
    this.discardingOversized = false;
    socket.setEncoding("utf8");
    socket.on("data", (chunk) => this._onFromSvData(chunk.toString()));
    socket.on("error", () => {});
    socket.on("close", () => {
      if (this.fromSvSocket === socket) this._detach("from-sv pipe closed");
    });
  }

  _onFromSvData(chunk: string): void {
    this.fromSvBuffer += chunk;
    while (true) {
      const newline = this.fromSvBuffer.indexOf("\n");
      // 超限行进入丢弃模式：只找行尾，不再缓冲内容，内存有界。
      if (this.discardingOversized) {
        if (newline < 0) {
          this.fromSvBuffer = "";
          return;
        }
        this.fromSvBuffer = this.fromSvBuffer.slice(newline + 1);
        this.discardingOversized = false;
        // 被丢弃的行是桥在本轮写出的帧（锁步下只能是 in-flight 的 result）；
        // 命令已被拒绝，这里必须回包让 Lua 的阻塞读取继续，连接保持存活。
        if (this.handshakeComplete) this._reply();
        else this._sendReply({ type: "error", code: "FRAME_TOO_LARGE" });
        continue;
      }
      if (newline < 0) {
        if (Buffer.byteLength(this.fromSvBuffer, "utf8") > this.maxFrameBytes) {
          this.discardingOversized = true;
          this.fromSvBuffer = "";
          this._rejectInflightOversized();
        }
        return;
      }
      const line = this.fromSvBuffer.slice(0, newline);
      this.fromSvBuffer = this.fromSvBuffer.slice(newline + 1);
      if (Buffer.byteLength(line, "utf8") > this.maxFrameBytes) {
        // 行已完整但超限：拒绝命令并回包，不解析超大 JSON，也不断连。
        this._rejectInflightOversized();
        if (this.handshakeComplete) this._reply();
        else this._sendReply({ type: "error", code: "FRAME_TOO_LARGE" });
        continue;
      }
      if (line.trim()) this._onFrame(line);
    }
  }

  _rejectInflightOversized(): void {
    for (const [id, entry] of this.inflight) {
      clearTimeout(entry.timer);
      const error = Object.assign(
        new Error(`SynthV bridge result exceeds ${this.maxFrameBytes} bytes; narrow the request window`),
        { code: "FRAME_TOO_LARGE" }
      );
      entry.reject(error);
      this.inflight.delete(id);
    }
  }

  _onFrame(line: string): void {
    let parsed: unknown;
    try {
      parsed = JSON.parse(line) as unknown;
    } catch {
      // Lua 正阻塞等待本帧的对应回复，解析失败时也必须回包。
      this._sendReply({ type: "error", code: "INVALID_JSON" });
      return;
    }
    if (!isPipeFrame(parsed)) {
      this._sendReply({ type: "error", code: "INVALID_JSON" });
      return;
    }
    const frame = parsed;

    if (frame.type === "hello") {
      if (frame.role !== "sv" || frame.proto !== this.proto) {
        this._sendReply({
          type: "error",
          code: "PROTO_MISMATCH",
          expected: this.proto,
        });
        return;
      }
      if (!this.handshakeComplete) {
        this.handshakeComplete = true;
        this.connectionEpoch += 1;
        // 能力只在握手时确定；每次重连都重新协商，不继承上一个桥的 opcode 集合。
        this.hostOps = new Set(
          Array.isArray(frame.ops)
            ? frame.ops.filter((op): op is string => typeof op === "string")
            : []
        );
        this.emit("attach", {
          epoch: this.connectionEpoch,
          ops: [...this.hostOps],
        });
      }
      this._sendReply({ type: "hello", proto: this.proto });
      return;
    }

    if (!this.handshakeComplete) {
      this._sendReply({ type: "error", code: "HANDSHAKE_REQUIRED" });
      return;
    }

    if (frame.type === "result" && typeof frame.id === "number") {
      const entry = this.inflight.get(frame.id);
      if (entry) {
        this.inflight.delete(frame.id);
        clearTimeout(entry.timer);
        if (frame.ok === false) {
          entry.reject(new Error(typeof frame.error === "string" && frame.error ? frame.error : "SV bridge error"));
        } else {
          entry.resolve(frame.result);
        }
      }
      // resolve 只是调度了等待方的微任务；此刻同步回包必然是 noop，顺序调用的下一条
      // 命令就要再等桥的 IDLE_MS 轮询。推迟一个 macrotask 让微任务链先跑完：等待方
      // 若紧接着发起下一次调用，本帧的回包就直接携带该 command，桥的 nextDelay=0
      // 快速通道会连续排空整串顺序调用。锁步保证推迟期间不会有新帧到来，每帧仍恰好
      // 一个回复，不变量不变。
      const generation = this.connectionEpoch;
      setImmediate(() => {
        if (generation !== this.connectionEpoch) return;
        if (!this.handshakeComplete || !this.toSvSocket) return;
        this._reply();
      });
      return;
    }

    this._reply();
  }

  _reply(): void {
    if (this.inflight.size === 0 && this.queue.length > 0) {
      const next = this.queue.shift();
      if (!next) return;
      this.inflight.set(next.id, next);
      this._sendReply({ type: "command", id: next.id, ...next.cmd });
      return;
    }
    this._sendReply({ type: "noop" });
  }

  _sendReply(frame: PipeFrame): void {
    const encoded = `${JSON.stringify(frame)}\n`;
    if (!this.toSvSocket) {
      this.pendingReply = encoded;
      return;
    }
    this._writeRaw(encoded);
  }

  _writeRaw(encoded: string): void {
    if (!this.toSvSocket || this.toSvSocket.destroyed) return;
    this.toSvSocket.write(encoded);
  }

  _rejectCommands(error: Error): void {
    for (const entry of this.inflight.values()) {
      clearTimeout(entry.timer);
      entry.reject(error);
    }
    this.inflight.clear();
    for (const entry of this.queue) {
      clearTimeout(entry.timer);
      entry.reject(error);
    }
    this.queue = [];
  }

  _detach(reason: string): void {
    if (this.detaching) return;
    this.detaching = true;
    const wasAttached = this.handshakeComplete;
    const sockets = [this.toSvSocket, this.fromSvSocket];
    this.toSvSocket = null;
    this.fromSvSocket = null;
    this.fromSvBuffer = "";
    this.discardingOversized = false;
    this.pendingReply = null;
    this.handshakeComplete = false;
    // 能力属于单次连接：断开后必须清空，否则重连前的调用会以为旧 opcode 仍可用。
    this.hostOps = new Set();
    this._rejectCommands(new Error(`SynthV bridge detached: ${reason}`));
    for (const socket of sockets) {
      if (socket && !socket.destroyed) socket.destroy();
    }
    if (wasAttached) this.emit("detach", { epoch: this.connectionEpoch, reason });
    this.detaching = false;
  }

  supportsOp(op: string): boolean {
    return this.handshakeComplete && this.hostOps.has(op);
  }

  getStatus() {
    return {
      state: this.handshakeComplete ? "attached" : this.initialized ? "listening" : "stopped",
      epoch: this.connectionEpoch,
      hostOps: [...this.hostOps],
    };
  }

  async _closeServers(): Promise<void> {
    const servers = this.servers;
    this.servers = [];
    // 关闭必须无条件执行：init 局部失败时其余 server 可能仍在异步绑定。
    // 若按 listening 跳过，它们随后完成绑定就成了无引用泄漏 server，
    // 长期占用命名管道并让重试 init 永久 EADDRINUSE。
    await Promise.all(servers.map((server) => closeServerCompletely(server)));
  }

  async close(): Promise<void> {
    if (this.closed) return;
    this.closed = true;
    this._detach("relay closing");
    await this._closeServers();
    this.initialized = false;
  }
}

// 拆除单个 pipe server，容忍它尚未完成绑定：
// - 已 listening：正常 close 并等待完成。
// - 绑定仍在进行：close() 会以 ERR_SERVER_NOT_RUNNING 回调；注册一次性 listening
//   兜底，绑定一旦完成立即补一次 close，保证不留下无引用的已绑定 server。
//   绑定最终失败则无 handle 可泄漏，直接完成。
function closeServerCompletely(server: net.Server): Promise<void> {
  return new Promise<void>((resolve) => {
    let settled = false;
    const finish = () => {
      if (!settled) {
        settled = true;
        resolve();
      }
    };
    server.once("listening", () => {
      server.close(() => finish());
    });
    server.close((error) => {
      if (!error) {
        finish();
        return;
      }
      if (server.listening) {
        server.close(() => finish());
        return;
      }
      // 绑定尚未完成：上面的 listening 兜底会在绑定完成时关闭它；
      // 这里不能无限等待（绑定可能已经失败、永远不会 listening）。
      finish();
    });
  });
}
