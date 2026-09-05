import {
  getApiClass,
  inferReturnedHandleType,
  validateApiCall,
} from "./api-catalog.js";
import { ExecutionCoordinator } from "../../execution/execution-coordinator.js";
import { decodeWireValue, stampHandleEpoch } from "./wire-codec.js";
import { codedError } from "../../foundation/coded-error.js";
import { isRecord } from "../../contracts/value-shape.js";

type HostCommand = Record<string, unknown>;
type HostRecord = Record<string, unknown>;

interface BridgeStatus extends HostRecord {
  state?: unknown;
  epoch?: unknown;
}

interface HostBridge {
  call(command: HostCommand): Promise<unknown>;
  getStatus?: () => BridgeStatus;
  supportsOp?: (op: string) => boolean;
  on?: (event: string, listener: (...args: unknown[]) => void) => unknown;
}

interface Logger {
  error(message?: unknown, ...optionalParams: unknown[]): void;
}

interface Coordinator {
  runExclusive<T>(task: () => T | Promise<T>): Promise<T>;
  readonly pending: number;
}

interface SessionOptions {
  logger?: Logger;
  coordinator?: Coordinator;
}

interface CallRequest {
  handle?: unknown;
  method?: unknown;
  args?: unknown;
  resultFormat?: unknown;
  resultShape?: unknown;
  resultLength?: unknown;
  inferredType?: unknown;
  runtimeConfirmed?: unknown;
}

interface IndexRequest {
  handle?: unknown;
  field?: unknown;
}

interface HostLease {
  roots(): Promise<HostRecord>;
  call(request: CallRequest): Promise<unknown>;
  index(request: IndexRequest): Promise<unknown>;
  free(handle: unknown): Promise<unknown>;
  ping(): Promise<unknown>;
  status(): HostRecord;
  epoch(): number;
  handleType(handle: number): string | null;
  supportsOp(op: string): boolean;
  bulk(command: unknown): Promise<unknown>;
}

function isHostRecord(value: unknown): value is HostRecord {
  return isRecord(value);
}

const FATAL_VALIDATION_CODES = new Set(["INVALID_ARGUMENTS", "ARGUMENT_MISMATCH"]);
const ROOT_HANDLE_TYPES = Object.freeze({
  sv: "SV",
  project: "Project",
  timeAxis: "TimeAxis",
  mainEditor: "MainEditorView",
  arrangement: "ArrangementView",
  playback: "PlaybackControl",
});

export class HostSession {
  private readonly bridge: HostBridge;
  private readonly logger: Logger;
  private readonly coordinator: Coordinator;
  private readonly handleTypes: Map<number, string>;
  private hostVersion: string | null;
  private hostProduct: string | null;
  private epoch: number;
  private hasReattached: boolean;

  constructor(
    bridge: HostBridge,
    { logger = console, coordinator = new ExecutionCoordinator() }: SessionOptions = {}
  ) {
    if (!bridge || typeof bridge.call !== "function") {
      throw new TypeError("bridge must provide call(cmd)");
    }
    this.bridge = bridge;
    this.logger = logger;
    this.coordinator = coordinator;
    this.handleTypes = new Map();
    this.hostVersion = null;
    this.hostProduct = null;
    const initialEpoch = bridge.getStatus?.().epoch;
    this.epoch = typeof initialEpoch === "number" && Number.isSafeInteger(initialEpoch) ? initialEpoch : 0;
    // 桥一旦重连过，同一整数 id 可能已被新桥重新分配给另一个对象；
    // 之后不带 __epoch__ 的 handle 无法证明自己来自当前 epoch，必须整体拒绝。
    this.hasReattached = false;

    bridge.on?.("attach", (payload: unknown) => {
      if (isHostRecord(payload) && typeof payload.epoch === "number") {
        this._resetForEpoch(payload.epoch);
      }
    });
    bridge.on?.("detach", () => this._clearHostState());
  }

  // 能力协商的唯一入口：桥没宣告过的 opcode 一律视为不支持，调用方走逐调用回退。
  supportsOp(op: string): boolean {
    return this.bridge.supportsOp?.(op) === true;
  }

  withExclusive<T>(task: (host: HostLease) => T | Promise<T>): Promise<T> {
    return this.coordinator.runExclusive(() => task(this._lease()));
  }

  roots(): Promise<HostRecord> {
    return this.withExclusive((host) => host.roots());
  }

  call(request: CallRequest): Promise<unknown> {
    return this.withExclusive((host) => host.call(request));
  }

  index(request: IndexRequest): Promise<unknown> {
    return this.withExclusive((host) => host.index(request));
  }

  free(handle: unknown): Promise<unknown> {
    return this.withExclusive((host) => host.free(handle));
  }

  ping(): Promise<unknown> {
    return this.withExclusive((host) => host.ping());
  }

  getStatus(): HostRecord {
    const bridgeStatus = this.bridge.getStatus?.() ?? {
      state: "unknown",
      epoch: this.epoch,
    };
    return {
      ...bridgeStatus,
      epoch: this.epoch,
      hostVersion: this.hostVersion,
      hostProduct: this.hostProduct,
      knownHandleCount: this.handleTypes.size,
      pendingExecutions: this.coordinator.pending,
    };
  }

  _lease(): HostLease {
    return Object.freeze({
      roots: () => this._roots(),
      call: (request: CallRequest) => this._call(request),
      index: (request: IndexRequest) => this._index(request),
      free: (handle: unknown) => this._free(handle),
      ping: () => this._bridgeCall({ op: "ping" }),
      status: () => this.getStatus(),
      epoch: () => this.epoch,
      handleType: (handle: number) => this.handleTypes.get(handle) ?? null,
      supportsOp: (op: string) => this.supportsOp(op),
      bulk: (command: unknown) => this._bulk(command),
    });
  }

  // internal op 只经此路径下发，永远不暴露给 sv_call：批量读取不返回 handle，
  // 因此也不进入 handleTypes。
  async _bulk(command: unknown): Promise<unknown> {
    if (!isHostRecord(command) || typeof command.op !== "string" || !command.op) {
      throw codedError("INVALID_ARGUMENTS", "bulk command requires an op");
    }
    if (!this.supportsOp(command.op)) {
      throw codedError(
        "UNSUPPORTED_HOST_CAPABILITY",
        `the connected SynthV bridge does not advertise ${command.op}`
      );
    }
    return decodeWireValue(await this._bridgeCall(command), { epoch: this.epoch });
  }

  async _roots(): Promise<HostRecord> {
    const result = decodeWireValue(await this._bridgeCall({ op: "root" }), {
      epoch: this.epoch,
    });
    for (const [name, type] of Object.entries(ROOT_HANDLE_TYPES)) {
      this._rememberHandles(isHostRecord(result) ? result[name] : undefined, type);
    }
    await this._refreshHostVersion();
    return result as HostRecord;
  }

  async _call({
    handle,
    method,
    args = [],
    resultFormat = "legacy",
    resultShape,
    resultLength,
    inferredType,
    runtimeConfirmed = false,
  }: CallRequest): Promise<unknown> {
    if (typeof method !== "string" || !method) {
      throw codedError("INVALID_METHOD", "method must be a non-empty string");
    }
    if (!Array.isArray(args)) throw codedError("INVALID_ARGUMENTS", "args must be an array");

    const handleId = this._normalizeHandle(handle);
    this._validateArgumentHandles(args);
    const targetType = handleId === undefined ? "SV" : this.handleTypes.get(handleId) ?? null;
    const validation = validateApiCall({
      className: targetType,
      method,
      args,
      hostVersion: this.hostVersion,
      resolveHandleType: (id) => this.handleTypes.get(id) ?? null,
    });
    if (!validation.ok) {
      if (FATAL_VALIDATION_CODES.has(validation.code)) {
        throw codedError(validation.code, validation.message);
      }
      // 实机探针确认但官方 manifest 缺失的方法仍由宿主最终裁决；标记只消除重复
      // UNKNOWN_METHOD advisory，不允许参数或版本预检静默失效。
      if (!(runtimeConfirmed === true && validation.code === "UNKNOWN_METHOD")) {
        this.logger.error(
          `[sv-copilot] pre-check advisory (${validation.code}) for ${targetType ?? "SV"}.${method}; deferring to host.`
        );
      }
    }

    const cmd: HostCommand = { op: "call", method, args };
    if (handleId !== undefined) cmd.handle = handleId;
    if (resultFormat === "typed-v2") {
      cmd.resultFormat = "typed-v2";
      if (resultShape) cmd.resultShape = resultShape;
      if (resultLength !== undefined) cmd.resultLength = resultLength;
    }

    const raw = await this._bridgeCall(cmd);
    const result = decodeWireValue(raw, { epoch: this.epoch });
    const returnedType =
      typeof inferredType === "string"
        ? inferredType
        : inferReturnedHandleType(
            targetType,
            method,
            args,
            validation.ok ? validation.overloads ?? null : null
          );
    this._rememberHandles(result, returnedType);
    return result;
  }

  async _index({ handle, field }: IndexRequest): Promise<unknown> {
    if (typeof field !== "string" || !field) {
      throw codedError("INVALID_FIELD", "field must be a non-empty string");
    }
    const handleId = this._normalizeHandle(handle);
    const cmd: HostCommand = { op: "index", field };
    if (handleId !== undefined) cmd.handle = handleId;
    const result = decodeWireValue(await this._bridgeCall(cmd), { epoch: this.epoch });
    this._rememberHandles(result);
    return result;
  }

  async _free(handle: unknown): Promise<unknown> {
    const handleId = this._normalizeHandle(handle, { required: true });
    const result = await this._bridgeCall({ op: "free", handle: handleId });
    this.handleTypes.delete(handleId);
    return result;
  }

  _normalizeHandle(handle: unknown, options: { required: true }): number;
  _normalizeHandle(handle: unknown, options?: { required?: false }): number | undefined;
  _normalizeHandle(
    handle: unknown,
    { required = false }: { required?: boolean } = {}
  ): number | undefined {
    if (handle === undefined || handle === null) {
      if (required) throw codedError("INVALID_HANDLE", "handle is required");
      return undefined;
    }
    const handleId = typeof handle === "number"
      ? handle
      : isHostRecord(handle)
        ? handle.__handle__
        : undefined;
    if (typeof handleId !== "number" || !Number.isSafeInteger(handleId) || handleId < 1) {
      throw codedError("INVALID_HANDLE", "handle must be a positive safe integer");
    }
    const handleEpoch = isHostRecord(handle) ? handle.__epoch__ : undefined;
    const carriesEpoch = typeof handleEpoch === "number" && Number.isSafeInteger(handleEpoch);
    if (carriesEpoch && handleEpoch !== this.epoch) {
      throw codedError(
        "STALE_HANDLE",
        `handle ${handleId} belongs to bridge epoch ${handleEpoch}; current epoch is ${this.epoch}`
      );
    }
    // 裸整数 / 无 __epoch__ 的 handle 在重连后无法与旧 epoch 区分：
    // 新桥会把低位 id 重新分配给别的对象，放行等于允许静默操作错对象。
    if (!carriesEpoch && this.hasReattached) {
      throw codedError(
        "STALE_HANDLE",
        `handle ${handleId} carries no __epoch__ and the bridge has reconnected (current epoch ${this.epoch}); re-resolve handles via sv_root/sv_call and pass the full handle objects returned by the server`
      );
    }
    return handleId;
  }

  private _validateArgumentHandles(value: unknown): void {
    if (Array.isArray(value)) {
      for (const item of value) this._validateArgumentHandles(item);
    } else if (isHostRecord(value)) {
      if (Object.hasOwn(value, "__handle__")) this._normalizeHandle(value, { required: true });
      else for (const item of Object.values(value)) this._validateArgumentHandles(item);
    }
  }

  _rememberHandles(value: unknown, inferredType: string | null = null): void {
    if (Array.isArray(value)) {
      for (const item of value) this._rememberHandles(item, inferredType);
      return;
    }
    if (!isHostRecord(value)) return;
    if (typeof value.__handle__ === "number" && Number.isSafeInteger(value.__handle__)) {
      stampHandleEpoch(value, this.epoch);
      const explicitType = typeof value.__type__ === "string" ? value.__type__ : null;
      const type = getApiClass(explicitType) ? explicitType : inferredType;
      if (type !== null && getApiClass(type)) {
        this.handleTypes.set(value.__handle__, type);
        value.__type__ = type;
      }
      return;
    }
    for (const nested of Object.values(value)) this._rememberHandles(nested);
  }

  async _bridgeCall(command: HostCommand): Promise<unknown> {
    try {
      return await this.bridge.call(command);
    } catch (error) {
      throw classifyHostError(error);
    }
  }

  async _refreshHostVersion(): Promise<void> {
    this.hostVersion = null;
    this.hostProduct = null;
    try {
      const hostInfo = await this._call({ method: "getHostInfo", args: [] });
      if (!isHostRecord(hostInfo)) return;
      if (typeof hostInfo.hostName === "string" && hostInfo.hostName.length > 0) {
        this.hostProduct = hostInfo.hostName;
      }
      if (typeof hostInfo.hostVersion === "string") {
        this.hostVersion = hostInfo.hostVersion;
      } else if (
        typeof hostInfo.hostVersionNumber === "number" &&
        Number.isSafeInteger(hostInfo.hostVersionNumber)
      ) {
        const version = hostInfo.hostVersionNumber;
        this.hostVersion = `${(version >>> 16) & 0xff}.${(version >>> 8) & 0xff}.${version & 0xff}`;
      }
    } catch {
      this.hostVersion = null;
      this.hostProduct = null;
    }
  }

  _resetForEpoch(epoch: number): void {
    if (this.epoch > 0 && epoch !== this.epoch) this.hasReattached = true;
    this._clearHostState();
    this.epoch = epoch;
  }

  _clearHostState(): void {
    this.handleTypes.clear();
    this.hostVersion = null;
    this.hostProduct = null;
  }
}

export function isReadOnlyMethod(method: string): boolean {
  return (
    /^(get|is|has)/.test(method) ||
    /^(blick|quarter|seconds|pitch|freq)/.test(method) ||
    ["T", "blackKey", "snap", "t2x", "v2y", "x2t", "y2v"].includes(method)
  );
}

function classifyHostError(error: unknown): unknown {
  if (
    error !== null &&
    typeof error === "object" &&
    "code" in error &&
    typeof error.code === "string"
  ) {
    return error;
  }
  const message = error instanceof Error ? error.message : String(error);
  const mappings: Array<readonly [string, RegExp]> = [
    // 批量读取的结构化拒绝先匹配：Lua 会在消息前加 "<script>:<line>: "，
    // 且 "note index out of range" 同时命中下面的通用索引规则。
    ["FRAME_TOO_LARGE", /FRAME_TOO_LARGE/],
    ["STALE_GROUP_UUID", /STALE_GROUP_UUID/],
    ["UNSUPPORTED_HOST_CAPABILITY", /does not advertise|unknown op:/i],
    ["UNKNOWN_METHOD", /no such method/i],
    ["UNKNOWN_FIELD", /no such field/i],
    ["UNKNOWN_HANDLE", /unknown handle/i],
    [
      "INDEX_OUT_OF_RANGE",
      /(?:index|subscript).*(?:out of range|out of bounds)|(?:out of range|out of bounds).*(?:index|subscript)|invalid .*index/i,
    ],
    ["HOST_TIMEOUT", /timeout waiting/i],
    ["HOST_DETACHED", /detached|disconnected|\bEOF\b/i],
  ];
  const match = mappings.find(([, pattern]) => pattern.test(message));
  return codedError(match?.[0] ?? "HOST_CALL_FAILED", message);
}
