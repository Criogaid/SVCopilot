import { elapsed } from "../foundation/service-timing.js";

type TimingName =
  | "dispatcherQueueMs"
  | "validationMs"
  | "coordinatorQueueMs"
  | "contextRestoreMs"
  | "targetResolutionMs"
  | "fingerprintVerificationMs"
  | "preflightReadMs"
  | "planningMs"
  | "writeMs"
  | "verificationMs"
  | "rollbackMs"
  | "processingMs"
  | "operationMs"
  | "serviceTotalMs";

type HostCallStats = { count: number; failed: number; totalMs: number };
type BulkStats = {
  bulkHostCalls: number;
  bulkNotes: number;
  bulkFields: number;
  fallbackUsed: boolean;
  fallbackReason: unknown;
};

type DiagnosticHost = {
  roots: () => unknown;
  call: (request: unknown) => unknown;
  index: (request: unknown) => unknown;
  free: (handle: unknown) => unknown;
  ping: () => unknown;
  supportsOp?: (op: unknown) => boolean;
  bulk: (command: unknown) => unknown;
  status: () => unknown;
  epoch: () => unknown;
  handleType: (handle: unknown) => unknown;
};

export type OperationDiagnostics = NonNullable<ReturnType<typeof createOperationDiagnostics>>;

export function createOperationDiagnostics({
  enabled,
  now = () => Date.now(),
}: { enabled?: boolean; now?: () => number } = {}) {
  if (!enabled) return null;

  const serviceStartedAt = now();
  let coordinatorRequestedAt: number | null = null;
  let coordinatorAcquiredAt: number | null = null;
  const timings: Record<TimingName, number | null> = {
    dispatcherQueueMs: null,
    validationMs: 0,
    coordinatorQueueMs: 0,
    contextRestoreMs: 0,
    targetResolutionMs: 0,
    fingerprintVerificationMs: 0,
    preflightReadMs: 0,
    planningMs: 0,
    writeMs: 0,
    verificationMs: 0,
    rollbackMs: 0,
    processingMs: 0,
    operationMs: 0,
    serviceTotalMs: 0,
  };
  const hostCalls = new Map<string, HostCallStats>();
  // 批量读取只记录数量与回退原因，不记录歌词或音素。
  let bulk: BulkStats | null = null;

  function measureSync<T>(name: TimingName, action: () => T): T {
    const startedAt = now();
    try {
      return action();
    } finally {
      timings[name] = (timings[name] ?? 0) + elapsed(startedAt, now());
    }
  }

  async function measure<T>(name: TimingName, action: () => T | Promise<T>): Promise<T> {
    const startedAt = now();
    try {
      return await action();
    } finally {
      timings[name] = (timings[name] ?? 0) + elapsed(startedAt, now());
    }
  }

  async function recordHostCall<T>(key: string, action: () => T | Promise<T>): Promise<T> {
    const startedAt = now();
    let failed = false;
    try {
      return await action();
    } catch (error) {
      failed = true;
      throw error;
    } finally {
      const durationMs = elapsed(startedAt, now());
      const entry = hostCalls.get(key) ?? { count: 0, failed: 0, totalMs: 0 };
      entry.count += 1;
      entry.totalMs += durationMs;
      if (failed) entry.failed += 1;
      hostCalls.set(key, entry);
    }
  }

  return {
    measure,
    measureSync,
    recordProgramCall<T>(id: string, action: () => Promise<T>) {
      return recordHostCall(`$program:${id}`, action);
    },
    recordBulkStats(stats: BulkStats | null | undefined) {
      if (!stats) return;
      bulk = {
        bulkHostCalls: stats.bulkHostCalls,
        bulkNotes: stats.bulkNotes,
        bulkFields: stats.bulkFields,
        fallbackUsed: stats.fallbackUsed,
        fallbackReason: stats.fallbackReason,
      };
    },
    markValidationComplete() {
      timings.validationMs = elapsed(serviceStartedAt, now());
    },
    markCoordinatorRequested() {
      if (coordinatorRequestedAt === null) coordinatorRequestedAt = now();
    },
    markCoordinatorAcquired() {
      if (coordinatorRequestedAt === null) this.markCoordinatorRequested();
      coordinatorAcquiredAt = now();
      timings.coordinatorQueueMs = elapsed(
        coordinatorRequestedAt ?? coordinatorAcquiredAt,
        coordinatorAcquiredAt
      );
    },
    instrumentHost(host: DiagnosticHost) {
      return Object.freeze({
        roots: () => recordHostCall("$roots", () => host.roots()),
        call: (request: unknown) =>
          recordHostCall(
            stringProperty(request, "method") ?? "$call",
            () => host.call(request)
          ),
        index: (request: unknown) =>
          recordHostCall(
            stringProperty(request, "field") !== null
              ? `$index:${stringProperty(request, "field")}`
              : "$index",
            () => host.index(request)
          ),
        free: (handle: unknown) => recordHostCall("$free", () => host.free(handle)),
        ping: () => recordHostCall("$ping", () => host.ping()),
        // internal op 按 opcode 单独计数，便于比较 host-call 数。
        supportsOp: (op: unknown) => host.supportsOp?.(op) === true,
        bulk: (command: unknown) =>
          recordHostCall(
            stringProperty(command, "op") !== null
              ? `$bulk:${stringProperty(command, "op")}`
              : "$bulk",
            () => host.bulk(command)
          ),
        status: () => host.status(),
        epoch: () => host.epoch(),
        handleType: (handle: unknown) => host.handleType(handle),
      });
    },
    finish() {
      const finishedAt = now();
      timings.operationMs =
        coordinatorAcquiredAt === null ? 0 : elapsed(coordinatorAcquiredAt, finishedAt);
      timings.serviceTotalMs = elapsed(serviceStartedAt, finishedAt);
      const byMethod = Object.fromEntries(
        [...hostCalls.entries()]
          .sort(([left], [right]) => left.localeCompare(right))
          .map(([method, entry]) => [method, { ...entry }])
      );
      return {
        timings: { ...timings },
        hostCalls: {
          total: [...hostCalls.values()].reduce((sum, entry) => sum + entry.count, 0),
          totalMs: [...hostCalls.values()].reduce((sum, entry) => sum + entry.totalMs, 0),
          byMethod,
        },
        ...(bulk ? { bulkReads: { ...bulk } } : {}),
      };
    },
  };
}

export async function measureDiagnosticPhase<T>(
  diagnostics: OperationDiagnostics | null | undefined,
  name: TimingName,
  action: () => T | Promise<T>
): Promise<T> {
  return diagnostics ? diagnostics.measure(name, action) : action();
}

function stringProperty(value: unknown, key: string): string | null {
  if (value === null || typeof value !== "object") return null;
  const property = (value as Record<string, unknown>)[key];
  return typeof property === "string" ? property : null;
}
