import { isRecord } from "../../contracts/value-shape.js";
import { ExecutionCoordinator } from "../../execution/execution-coordinator.js";
import { classifyDirectFailure, DirectHostError, type DirectFailure } from "../protocol/host-outcome.js";
import { assertReadInput, runCommit, runProgram, type WriteInput, type WriteOutput, type WriteProgramId, type ProjectWitness, type ReadInput, type ReadOutput, type ReadProgramId } from "./programs.js";
import { DirectHttpTransport, type DirectResponseMetrics } from "./transport-http.js";

const PROTOCOL_VERSION = "2025-06-18";
const REQUEST_TIMEOUT_MS = 10_000;

type ProcessIdentity = Readonly<{ pid: number; imageBase: string; productVersion: string }>;
type HostIdentity = ProcessIdentity & ReadOutput["hostIdentityV1"];
type Observed<T> = Readonly<{ epoch: number; project: ProjectWitness; data: T }>;

export type DirectHostStatus = Readonly<
  { state: "detached" | "closed"; epoch: number } |
  { state: "attached"; epoch: number; identity: HostIdentity }
>;

export interface DirectLease {
  epoch(): number;
  commit<K extends WriteProgramId>(id: K, input: WriteInput[K]): Promise<WriteOutput[K]>;
  read<K extends ReadProgramId>(id: K, input: ReadInput[K]): Promise<Observed<ReadOutput[K]>>;
}

function readFailure(failure: DirectFailure): DirectHostError {
  return classifyDirectFailure(failure, "read");
}

function processIdentity(raw: unknown): ProcessIdentity {
  if (isRecord(raw) && typeof raw.pid === "number" && Number.isSafeInteger(raw.pid) && raw.pid > 0
    && typeof raw.imageBase === "string" && /^0x[0-9a-f]+$/i.test(raw.imageBase)
    && typeof raw.productVersion === "string" && /^\d+\.\d+\.\d+\.\d+$/.test(raw.productVersion)) {
    return { pid: raw.pid, imageBase: raw.imageBase, productVersion: raw.productVersion };
  }
  throw readFailure({ kind: "response", detail: "无效的直连宿主进程身份" });
}

function sameProject(left: ProjectWitness, right: ProjectWitness): boolean {
  return left.fileName === right.fileName && left.mainGroups.length === right.mainGroups.length
    && left.mainGroups.every((group, index) => group.trackIndex === right.mainGroups[index].trackIndex
      && group.uuid === right.mainGroups[index].uuid);
}

export class DirectHostSession {
  private readonly coordinator = new ExecutionCoordinator();
  private readonly transport: DirectHttpTransport;
  private readonly expectedPid: number | undefined;
  private readonly timeoutMs: number;
  private identity: HostIdentity | null = null;
  private project: ProjectWitness | null = null;
  private epoch = 1;
  private closed = false;

  constructor(options: { testEndpoint?: string; expectedPid?: number; timeoutMs?: number;
    onResponse?: (metrics: DirectResponseMetrics) => void } = {}) {
    this.transport = new DirectHttpTransport({ testEndpoint: options.testEndpoint, onResponse: options.onResponse });
    this.expectedPid = options.expectedPid;
    this.timeoutMs = options.timeoutMs ?? REQUEST_TIMEOUT_MS;
    if (!Number.isFinite(this.timeoutMs) || this.timeoutMs <= 0) throw new TypeError("无效的直连请求超时");
  }

  getStatus(): DirectHostStatus {
    if (this.closed) return { state: "closed", epoch: this.epoch };
    if (this.identity) return { state: "attached", epoch: this.epoch, identity: this.identity };
    return { state: "detached", epoch: this.epoch };
  }

  async withExclusive<T>(work: (lease: DirectLease) => Promise<T>): Promise<T> {
    return this.coordinator.runExclusive(async () => {
      this.ensureOpen();
      let bootstrap = await this.trackConnection(() => this.checkHost());
      let active = true;
      let pending: Promise<unknown> | undefined;
      const lease: DirectLease = {
        commit: async (id, input) => {
          this.assertLease(active);
          if (pending || !this.project || !sameProject(this.project, input.project)) {
            throw classifyDirectFailure({ kind: "local", code: "STALE_CONTEXT", detail: "直连提交的项目见证与会话不符" }, "write");
          }
          const commit = this.trackConnection(() => runCommit(this.transport, id, input, this.deadline()));
          pending = commit;
          try {
            const report = await commit;
            if (report.status === "rejected" && report.reason === "project_changed") {
              // 保留进程身份，让旧工程的授权在切回同名工程后仍然失效。
              this.epoch++;
              this.project = null;
              bootstrap = null;
            }
            return report;
          } finally {
            pending = undefined;
          }
        },
        epoch: () => {
          this.assertLease(active);
          return this.epoch;
        },
        read: async (id, input) => {
          this.assertLease(active);
          if (pending) {
            throw readFailure({ kind: "local", code: "INVALID_ARGUMENTS", detail: "同一 lease 不允许并行读取" });
          }
          if (bootstrap && id === "hostIdentityV1") {
            assertReadInput(id, input);
            const observation = bootstrap;
            bootstrap = null;
            // id 已核对为身份程序，bootstrap 正是该程序的同次结果。
            return observation as Observed<ReadOutput[typeof id]>;
          }
          const read = this.trackConnection(async () => {
            const result = await runProgram(this.transport, id, input, this.deadline());
            if (this.project && !sameProject(this.project, result.project)) this.epoch++;
            this.project = result.project;
            return { epoch: this.epoch, ...result };
          });
          pending = read;
          try {
            return await read;
          } finally {
            pending = undefined;
          }
        },
      };
      try {
        return await work(lease);
      } finally {
        active = false;
        // 回调若提前返回，先等该 lease 已发出的调用结束，再释放队列。
        await pending?.catch(() => {});
      }
    });
  }

  async ping(): Promise<"pong"> {
    return this.coordinator.runExclusive(() => this.trackConnection(async (): Promise<"pong"> => {
      this.ensureOpen();
      const result = await this.transport.post("ping", {}, this.deadline());
      if (!isRecord(result)) throw readFailure({ kind: "response", detail: "无效的直连 ping 回包" });
      return "pong";
    }));
  }

  async close(): Promise<void> {
    this.closed = true;
    this.invalidate();
    this.transport.close();
  }

  private deadline(): number {
    return performance.now() + this.timeoutMs;
  }

  private ensureOpen(): void {
    if (this.closed) throw readFailure({ kind: "local", code: "HOST_UNAVAILABLE", detail: "直连宿主会话已关闭" });
  }

  private assertLease(active: boolean): void {
    this.ensureOpen();
    if (!active || !this.identity) {
      throw readFailure({ kind: "local", code: "STALE_CONTEXT", detail: "直连宿主 lease 已失效" });
    }
  }

  private invalidate(): void {
    if (this.identity) this.epoch++;
    this.identity = null;
    this.project = null;
  }

  private async trackConnection<T>(work: () => Promise<T>): Promise<T> {
    try {
      return await work();
    } catch (error) {
      if (error instanceof DirectHostError && (
        ["before-connect", "detached", "timeout", "response"].includes(error.failure.kind)
        || error.code === "HOST_RESPONSE_UNCERTAIN"
      )) this.invalidate();
      throw error;
    }
  }

  private async checkHost(): Promise<Observed<ReadOutput["hostIdentityV1"]> | null> {
    const process = processIdentity(await this.transport.callTool("sv_host_info", {}, this.deadline(), "read"));
    if (this.expectedPid !== undefined && process.pid !== this.expectedPid) {
      this.invalidate();
      throw readFailure({ kind: "local", code: "STALE_CONTEXT", detail: "直连宿主进程不匹配" });
    }
    if (this.identity && this.identity.pid === process.pid && this.identity.imageBase === process.imageBase
      && this.identity.productVersion === process.productVersion) return null;

    this.invalidate();
    const init = await this.transport.post("initialize", {
      protocolVersion: PROTOCOL_VERSION,
      capabilities: {},
      clientInfo: { name: "sv-copilot", version: "1" },
    }, this.deadline());
    if (!isRecord(init) || init.protocolVersion !== PROTOCOL_VERSION
      || !isRecord(init.capabilities) || !isRecord(init.capabilities.tools)
      || !isRecord(init.serverInfo) || init.serverInfo.name !== "sv-mcp") {
      throw readFailure({ kind: "local", code: "UNSUPPORTED_HOST_CAPABILITY", detail: "不支持的直连宿主协议" });
    }
    const tools = await this.transport.post("tools/list", {}, this.deadline());
    if (!isRecord(tools) || !Array.isArray(tools.tools)) {
      throw readFailure({ kind: "response", detail: "无效的直连宿主工具列表" });
    }
    const names = new Set(tools.tools.map((tool: unknown) => isRecord(tool) ? tool.name : undefined));
    if (!names.has("sv_host_info") || !names.has("sv_eval")) {
      throw readFailure({ kind: "local", code: "UNSUPPORTED_HOST_CAPABILITY", detail: "直连宿主缺少所需工具" });
    }

    const result = await runProgram(this.transport, "hostIdentityV1", {}, this.deadline());
    this.ensureOpen();
    this.identity = Object.freeze({ ...process, ...result.data });
    this.project = result.project;
    return { epoch: this.epoch, ...result };
  }
}
