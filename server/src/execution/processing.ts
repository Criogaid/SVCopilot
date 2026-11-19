import { analyzePhonemeResult, observedArrayIndices } from "../domains/notes/phoneme-state.js";
import {
  COMPUTED_PITCH_SAMPLING_FIELDS,
  COMPUTED_PITCH_SAMPLING_POLICY,
  getStoredComputedPitch,
  RANGE_REQUEST_LIMITS,
} from "../context/musical-range.js";
import { selectOccurrenceByOrdinal } from "../context/scope-source.js";
import {
  createHostScope,
  isEditableGroupSnapshotContext,
  type HostSession,
  type SnapshotEntry,
} from "../context/snapshot.js";
import { ServiceTiming } from "../foundation/service-timing.js";
import { contentHash } from "../foundation/canonical-json.js";
import { codedError } from "../foundation/coded-error.js";
import {
  COMPUTED_PITCH_WAIT_KINDS,
  MUTATION_PROCESSING_WAIT_KINDS,
  PROCESSING_KINDS,
  PROCESSING_WAIT_KINDS,
  PROCESSING_WAIT_TIMING_POLICY,
} from "../contracts/processing-policy.js";
import { isRecord } from "../contracts/value-shape.js";

import { DirectHostSession, type DirectLease } from "../host/direct/direct-session.js";
import { isCaptureError } from "../host/direct/read-captures.js";

type MutableRecord = Record<string, unknown>;
type ProcessingKind = "phonemes" | "computedAttributes" | "computedPitch";
type SleepFunction = (ms: number) => void | Promise<void>;
type HostRoots = { sv: unknown; project: unknown; [key: string]: unknown };
type ProcessingHost = HostSession;
type ProcessingSession = {
  withExclusive: <T>(task: (host: ProcessingHost) => T | Promise<T>) => Promise<T>;
};
type SnapshotService = { getContext: (contextId: string, epoch: number) => SnapshotEntry };
type ProcessingScope = {
  roots: () => Promise<HostRoots>;
  call: <T = unknown>(
    handle: unknown,
    method: string,
    args?: unknown[],
    options?: MutableRecord
  ) => Promise<T>;
  releaseAll: () => Promise<void>;
};
type NormalizedProcessingRequest = {
  contextId?: string;
  occurrence?: number;
  group: unknown;
  kind: ProcessingKind;
  expectedNotes?: number;
  requireNonEmpty: boolean;
  includeValues: boolean;
  startBlick?: number;
  intervalBlick?: number;
  frames?: number;
  minimumObservedFrames: number;
  timeoutMs: number;
  pollIntervalMs: number;
  stablePolls: number;
  [key: string]: unknown;
};
type ComputedPitchSampling = {
  startBlick: number;
  intervalBlick: number;
  frames: number;
  [key: string]: number;
};
type ResolvedProcessingContext = {
  scope?: ProcessingScope;
  roots: HostRoots;
  group: unknown;
  expectedNotes?: number;
  computedPitchSampling?: ComputedPitchSampling | null;
  target?: MutableRecord;
};
type SelectedOccurrence = {
  occurrence?: number;
  trackIndex: number;
  groupIndex: number;
  expectedGroupUuid: string | null;
};

export {
  COMPUTED_PITCH_WAIT_KINDS,
  MUTATION_PROCESSING_WAIT_KINDS,
  PROCESSING_KINDS,
  PROCESSING_WAIT_KINDS,
  PROCESSING_WAIT_TIMING_POLICY,
};

const sleep: SleepFunction = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
export const MAX_PROCESSING_EXPECTED_NOTES = 100_000;

export function normalizeProcessingWaitTiming(request: MutableRecord) {
  return {
    timeoutMs: clampInteger(
      request.timeoutMs,
      PROCESSING_WAIT_TIMING_POLICY.timeoutMs.minimum,
      PROCESSING_WAIT_TIMING_POLICY.timeoutMs.maximum,
      PROCESSING_WAIT_TIMING_POLICY.timeoutMs.defaultValue,
    ),
    pollIntervalMs: clampInteger(
      request.pollIntervalMs,
      PROCESSING_WAIT_TIMING_POLICY.pollIntervalMs.minimum,
      PROCESSING_WAIT_TIMING_POLICY.pollIntervalMs.maximum,
      PROCESSING_WAIT_TIMING_POLICY.pollIntervalMs.defaultValue,
    ),
  };
}

export class ProcessingService {
  private readonly session: ProcessingSession | DirectHostSession;
  private readonly snapshotService: SnapshotService;
  private readonly sleep: SleepFunction;
  private readonly now: () => number;

  constructor(
    session: ProcessingSession | DirectHostSession,
    snapshotService: SnapshotService,
    { sleepFn = sleep, now = () => Date.now() }: { sleepFn?: SleepFunction; now?: () => number } = {}
  ) {
    this.session = session;
    this.snapshotService = snapshotService;
    this.sleep = sleepFn;
    this.now = now;
  }

  async wait(request: unknown) {
    const timer = new ServiceTiming({
      now: this.now,
      phaseNames: ["preflightReadMs", "processingWaitMs"],
    });
    const options = normalizeRequest(request);
    timer.requestCoordinator();
    if (this.session instanceof DirectHostSession) {
      return this.session.withExclusive((lease) => this.waitDirect(lease, options, timer));
    }
    return this.session.withExclusive(async (host) => {
      timer.acquiredCoordinator();
      let resolved!: ResolvedProcessingContext;
      let scope: ProcessingScope | undefined;
      try {
        await timer.measure("preflightReadMs", async () => {
          if (typeof options.contextId === "string") {
            const stored = this.snapshotService.getContext(options.contextId, host.epoch());
            resolved = await resolveProcessingContext(
              host,
              stored,
              options.contextId,
              options.occurrence
            );
            scope = resolved.scope;
            options.expectedNotes ??= resolved.expectedNotes;
          } else {
            scope = hostScope(host);
            const roots = await scope.roots();
            resolved = { roots, group: options.group };
          }
          if (options.kind === "computedPitch") {
            completeComputedPitchSampling(options, resolved.computedPitchSampling);
          }
        });
        const result = await timer.measure("processingWaitMs", () =>
          waitForProcessing(host, {
            ...options,
            roots: resolved.roots,
            group: resolved.group,
            sleepFn: this.sleep,
            now: this.now,
          })
        );
        return {
          ...result,
          ...(resolved.target ? { target: resolved.target } : {}),
          timings: timer.finish(),
        };
      } finally {
        await scope?.releaseAll();
      }
    });
  }

  private async waitDirect(lease: DirectLease, options: NormalizedProcessingRequest, timer: ServiceTiming) {
    timer.acquiredCoordinator();
    const { contextId } = options;
    if (!contextId) throw codedError("UNSUPPORTED_HOST_CAPABILITY", "raw processing handles require direct maintenance support");
    const { selected, stored } = await timer.measure("preflightReadMs", async () => {
      const stored = this.snapshotService.getContext(contextId, lease.epoch());
      const selected = selectContextOccurrence(stored, contextId, options.occurrence);
      if (options.kind === "computedPitch") {
        completeComputedPitchSampling(options, getStoredComputedPitch(stored, selected.occurrence));
      }
      return { stored, selected };
    });
    const { trackIndex, groupIndex, expectedGroupUuid, occurrence } = selected;
    let groupUuid = expectedGroupUuid;
    const result = await timer.measure("processingWaitMs", () => waitForDirectProcessing(lease, stored.epoch, {
      trackIndex, groupIndex, expectedGroupUuid: groupUuid,
    }, { ...options, sleepFn: this.sleep, now: this.now }, (uuid) => { groupUuid = uuid; }));
    return {
      ...result,
      target: { contextId, ...(occurrence === undefined ? {} : { occurrence }), trackIndex, groupIndex, groupUuid },
      timings: timer.finish(),
    };
  }
}

/**
 * 嵌套 `processing.status` 的全部取值。
 *
 * 它刻意与根级的 10 个 status 无交集：两者回答的是不同问题（「写入成不成功」与
 * 「附加观察拿到了什么」）。共用词汇会让「这个 succeeded 说的是哪一层」重新变得
 * 需要靠上下文猜——而那正是把子结论抬到根级时犯的错。
 */
export const NESTED_PROCESSING_STATUSES = Object.freeze([
  "observed",
  "observation_failed",
  "not_ready",
]);

/**
 * 把一次 processing 观察的内部结论投影成**嵌套** `processing.status`（计划 §4.5、§10.6
 * 规则 4、§11 删除项 20）。
 *
 * 为什么必须有这一层：观察发生在提交、逐字段读回和 Undo 边界关闭**之后**，因此它的
 * 结论说的是「附加信息拿没拿到」，而不是「这次写入成不成功」。五个 mutation 服务此前
 * 都写成 `status: processing?.status ?? "succeeded"`，把子结论直接抬到根级——那让
 * 一次**已验证成功**的写入按观察结果改写自己的成败：
 *
 *   - `processing_observation_failed` 靠 STATUS_PROJECTION 才勉强回落到 succeeded，
 *     也就是说正确性依赖投影表里恰好有那一行；
 *   - 更糟的是超时那三个（`processing_pending` / `stability_pending` /
 *     `phoneme_coverage_unsatisfied`）投影成 `failed` + `retryable:true`，与服务自己
 *     给出的 `effects:"verified"` 直接冲突。assertStatusEnvelope 会抛错，于是一次
 *     真实成功的写入在编码边界变成 INTERNAL_ERROR；假如它没抛，模型就会收到
 *     「失败且可原样重放」——去重放一个已经写进工程的 mutation。
 *
 * 因此根级 status 与观察结论必须彻底解耦：根级恒为 `succeeded`（写入已验证），
 * 观察结论降级为 `processing.status` 加一条 warning。
 *
 * `sv_wait_for_processing` 不走这里：它的整个目的就是观察，pending 就是它的答案，
 * 那些 status 在它的根级是诚实的。
 *
 * @param {object|null} processing - waitForProcessing 的返回值，或 null（未请求观察）
 * @returns {"observed"|"observation_failed"|"not_ready"|null} 嵌套用的 status
 */
export function nestedProcessingStatus(
  processing: { status?: unknown } | null | undefined
): "observed" | "observation_failed" | "not_ready" | null {
  if (!processing) return null;
  if (processing.status === "succeeded") return "observed";
  // 宿主调用本身抛了错：连结论都没拿到。
  if (processing.status === "processing_observation_failed") return "observation_failed";
  // 观察成功执行但条件未在超时前达成。这不是失败，是「还没就绪」——重放 mutation
  // 无意义，正确动作是再等一轮或重新观察，因此它绝不能带上 retryable。
  return "not_ready";
}

type PollOptions = Pick<NormalizedProcessingRequest,
  "kind" | "expectedNotes" | "requireNonEmpty" | "frames" | "minimumObservedFrames" |
  "includeValues" | "timeoutMs" | "pollIntervalMs" | "stablePolls"> & { sleepFn?: SleepFunction; now?: () => number };
type ObserveProcessing = (expectedNotes: number | undefined) =>
  Promise<{ values: unknown; expectedNotes?: number }>;

export async function waitForProcessing(host: ProcessingHost, options: PollOptions & Pick<NormalizedProcessingRequest, "group" | "startBlick" | "intervalBlick"> & { roots: HostRoots }) {
  const { roots, group, kind, startBlick, intervalBlick, frames } = options;
  return pollProcessing(async (expectedNotes) => ({
    values: await host.call({
      handle: roots.sv,
      method: kind === "phonemes" ? "getPhonemesForGroup"
        : kind === "computedAttributes" ? "getComputedAttributesForGroup" : "getComputedPitchForGroup",
      args: kind === "computedPitch" ? [group, startBlick, intervalBlick, frames] : [group],
      resultFormat: "typed-v2",
      resultShape: "array",
      ...(kind === "computedPitch" ? { resultLength: frames }
        : Number.isSafeInteger(expectedNotes) ? { resultLength: expectedNotes } : {}),
    }),
  }), options);
}

export function waitForDirectProcessing(
  lease: DirectLease, epoch: number, target: SelectedOccurrence, options: PollOptions & Pick<NormalizedProcessingRequest, "startBlick" | "intervalBlick">,
  onGroup?: (uuid: string) => void,
) {
  const { trackIndex, groupIndex } = target;
  const { kind, startBlick, intervalBlick, frames } = options;
  let groupUuid = target.expectedGroupUuid;
  return pollProcessing(async (expectedNotes) => {
    const observed = await lease.read("observeProcessingV1", {
      trackIndex, groupIndex, kind,
      ...(groupUuid ? { expectedGroupUuid: groupUuid } : {}),
      ...(expectedNotes === undefined ? {} : { expectedNotes }),
      ...(startBlick === undefined ? {} : { startBlick }),
      ...(intervalBlick === undefined ? {} : { intervalBlick }),
      ...(frames === undefined ? {} : { frames }),
    });
    if (observed.epoch !== epoch) throw codedError("STALE_CONTEXT", "the project changed after snapshot capture");
    if (isCaptureError(observed.data)) throw codedError(observed.data.error.code, observed.data.error.message);
    groupUuid = observed.data.groupUuid;
    onGroup?.(groupUuid);
    return { values: observed.data.values, expectedNotes: observed.data.noteCount };
  }, options);
}

async function pollProcessing(
  observe: ObserveProcessing,
  {
    kind,
    expectedNotes,
    requireNonEmpty = false,
    frames,
    minimumObservedFrames = 1,
    includeValues,
    timeoutMs = PROCESSING_WAIT_TIMING_POLICY.timeoutMs.defaultValue,
    pollIntervalMs = PROCESSING_WAIT_TIMING_POLICY.pollIntervalMs.defaultValue,
    stablePolls = 1,
    sleepFn = sleep,
    now = () => Date.now(),
  }: PollOptions
) {
  const startedAt = now();
  const deadline = startedAt + timeoutMs;
  let attempts = 0;
  let stable = 0;
  let lastObservation: unknown = null;
  let evidence: MutableRecord | null = null;
  let readyState = "ready";
  let lastReadyFingerprint: string | null = null;
  const shouldIncludeValues = includeValues ?? kind !== "computedPitch";

  while (true) {
    attempts += 1;
    const observation = await observe(expectedNotes);
    lastObservation = observation.values;
    expectedNotes ??= observation.expectedNotes;
    let conditionReady = false;
    let observationFingerprint: string | null = null;
    if (kind === "phonemes") {
      const analysis = analyzePhonemeResult(lastObservation, expectedNotes, {
        includePhonemes: false,
      });
      const contentReady = !requireNonEmpty || analysis.emptyPhonemes === 0;
      evidence = {
        ...analysis,
        readinessPolicy: requireNonEmpty ? "all_non_empty" : "allow_empty",
      };
      readyState = analysis.state;
      conditionReady = readyState !== "pending" && contentReady;
      observationFingerprint = JSON.stringify([analysis.computedItems, lastObservation]);
    } else if (kind === "computedAttributes") {
      const values = Array.isArray(lastObservation) ? lastObservation : [];
      const observedItems = observedArrayIndices(values).length;
      const ready = typeof expectedNotes === "number" && Number.isSafeInteger(expectedNotes)
        ? observedItems >= expectedNotes
        : observedItems > 0;
      readyState = expectedNotes === 0 ? "not_applicable" : ready ? "ready" : "pending";
      evidence = {
        expectedNotes: expectedNotes ?? null,
        computedItems: observedItems,
        shapeComplete: ready,
      };
      conditionReady = readyState !== "pending";
      observationFingerprint = JSON.stringify([observedItems, lastObservation]);
    } else {
      const values = Array.isArray(lastObservation) ? lastObservation : [];
      const returnedFrames = observedArrayIndices(values).length;
      const normalizedValues = Array.from({ length: values.length }, (_, index) =>
        typeof values[index] === "number" && Number.isFinite(values[index]) ? values[index] : null
      );
      const observedFrames = normalizedValues.filter((item) => item !== null).length;
      evidence = {
        requestedFrames: frames,
        returnedFrames,
        observedFrames,
        nullFrames: returnedFrames - observedFrames,
        coverage: (frames as number) > 0 ? observedFrames / (frames as number) : 0,
        contentHash: contentHash(normalizedValues),
      };
      conditionReady = observedFrames >= minimumObservedFrames;
      readyState = conditionReady ? "ready" : "pending";
      observationFingerprint = JSON.stringify([observedFrames, lastObservation]);
    }

    if (conditionReady) {
      stable = observationFingerprint === lastReadyFingerprint ? stable + 1 : 1;
      lastReadyFingerprint = observationFingerprint;
    } else {
      stable = 0;
      lastReadyFingerprint = null;
    }

    if (stable >= stablePolls) {
      return {
        ok: true,
        status: "succeeded",
        data: {
          kind,
          state: readyState,
          attempts,
          elapsedMs: now() - startedAt,
          evidence,
          ...(shouldIncludeValues ? { values: lastObservation } : {}),
        },
        warnings: [],
      };
    }
    if (now() >= deadline) {
      const coverageUnsatisfied =
        kind === "phonemes" &&
        requireNonEmpty &&
        readyState === "ready" &&
        typeof evidence?.emptyPhonemes === "number" &&
        evidence.emptyPhonemes > 0;
      const stabilityPending = readyState !== "pending" && !coverageUnsatisfied;
      return {
        ok: true,
        status: coverageUnsatisfied
          ? "phoneme_coverage_unsatisfied"
          : stabilityPending
            ? "stability_pending"
            : "processing_pending",
        data: {
          kind,
          state: readyState,
          attempts,
          elapsedMs: now() - startedAt,
          evidence,
          ...(shouldIncludeValues ? { values: lastObservation } : {}),
        },
        warnings: [
          {
            code: coverageUnsatisfied
              ? "PHONEME_COVERAGE_UNSATISFIED"
              : stabilityPending
                ? "STABILITY_TIMEOUT"
                : "PROCESSING_TIMEOUT",
            message: coverageUnsatisfied
              ? "Processing is complete, but the requested all-non-empty phoneme coverage condition was not met."
              : stabilityPending
                ? `Processing completed, but the ${kind} result did not remain stable for ${stablePolls} polls before timeout.`
                : `Processing did not complete for ${kind} before timeout.`,
          },
        ],
      };
    }
    await sleepFn(Math.min(pollIntervalMs, Math.max(0, deadline - now())));
  }
}

function normalizeRequest(request: unknown): NormalizedProcessingRequest {
  if (!isRecord(request)) {
    throw codedError("INVALID_ARGUMENTS", "request must be an object");
  }
  const rawKind = request.kind ?? "phonemes";
  if (!PROCESSING_KINDS.some((candidate) => candidate === rawKind)) {
    throw codedError("INVALID_ARGUMENTS", "kind must be phonemes, computedAttributes, or computedPitch");
  }
  const kind = rawKind as ProcessingKind;
  if (
    request.contextId !== undefined
    && (typeof request.contextId !== "string" || request.contextId.length === 0)
  ) {
    throw codedError("INVALID_ARGUMENTS", "contextId must be a non-empty string when provided");
  }
  if (request.contextId === undefined && !isHandle(request.group)) {
    throw codedError("INVALID_TARGET", "contextId or group handle is required");
  }
  if (
    request.occurrence !== undefined &&
    (typeof request.occurrence !== "number" ||
      !Number.isSafeInteger(request.occurrence) ||
      request.occurrence < 0)
  ) {
    throw codedError("INVALID_ARGUMENTS", "occurrence must be a non-negative occurrence ordinal");
  }
  if (request.occurrence !== undefined && request.contextId === undefined) {
    throw codedError("INVALID_ARGUMENTS", "occurrence requires contextId");
  }
  if (kind === "computedPitch") {
    validateComputedPitchSampling(request, { allowMissing: true });
  }
  if (request.requireNonEmpty !== undefined && typeof request.requireNonEmpty !== "boolean") {
    throw codedError("INVALID_ARGUMENTS", "requireNonEmpty must be a boolean");
  }
  if (request.includeValues !== undefined && typeof request.includeValues !== "boolean") {
    throw codedError("INVALID_ARGUMENTS", "includeValues must be a boolean");
  }
  // expectedNotes 直接决定 resultLength 数组分配；不做上限会允许 [1,1e6) 级别的无谓大分配。
  if (
    request.expectedNotes !== undefined &&
    (typeof request.expectedNotes !== "number" ||
      !Number.isSafeInteger(request.expectedNotes) ||
      request.expectedNotes < 0 ||
      request.expectedNotes > MAX_PROCESSING_EXPECTED_NOTES)
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `expectedNotes must be an integer between 0 and ${MAX_PROCESSING_EXPECTED_NOTES}`
    );
  }
  const minimumObservedFrames = clampInteger(
    request.minimumObservedFrames,
    1,
    RANGE_REQUEST_LIMITS.computedPitchFramesPerGroup,
    1
  );
  if (
    kind === "computedPitch" &&
    typeof request.frames === "number" &&
    minimumObservedFrames > request.frames
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      "minimumObservedFrames cannot exceed the requested frame count"
    );
  }
  return {
    contextId: typeof request.contextId === "string" ? request.contextId : undefined,
    occurrence: typeof request.occurrence === "number" ? request.occurrence : undefined,
    group: request.group,
    kind,
    expectedNotes: typeof request.expectedNotes === "number" ? request.expectedNotes : undefined,
    requireNonEmpty: request.requireNonEmpty === true,
    includeValues:
      typeof request.includeValues === "boolean" ? request.includeValues : kind !== "computedPitch",
    startBlick: typeof request.startBlick === "number" ? request.startBlick : undefined,
    intervalBlick: typeof request.intervalBlick === "number" ? request.intervalBlick : undefined,
    frames: typeof request.frames === "number" ? request.frames : undefined,
    minimumObservedFrames,
    ...normalizeProcessingWaitTiming(request),
    stablePolls: clampInteger(request.stablePolls, 1, 10, 1),
  };
}

async function resolveProcessingContext(
  host: ProcessingHost,
  stored: SnapshotEntry,
  contextId: string,
  requestedOccurrence?: number
): Promise<ResolvedProcessingContext> {
  const selected = selectContextOccurrence(stored, contextId, requestedOccurrence);
  const capturedPitch = getStoredComputedPitch(stored, selected.occurrence);
  const scope = hostScope(host);
  try {
    const roots = await scope.roots();
    const track = await scope.call(roots.project, "getTrack", [selected.trackIndex + 1], {
      inferredType: "Track",
    });
    const group = await scope.call(track, "getGroupReference", [selected.groupIndex + 1], {
      inferredType: "NoteGroupReference",
    });
    if (await scope.call<boolean>(group, "isInstrumental")) {
      throw codedError("INVALID_TARGET", "instrumental groups have no computed vocal processing");
    }
    const target = await scope.call(group, "getTarget", [], { inferredType: "NoteGroup" });
    const observedGroupUuid = await scope.call<string>(target, "getUUID");
    if (selected.expectedGroupUuid && observedGroupUuid !== selected.expectedGroupUuid) {
      throw codedError("STALE_CONTEXT", "the target note group changed after snapshot capture");
    }
    const expectedNotes = await scope.call<number>(target, "getNumNotes");
    return {
      scope,
      roots,
      group,
      expectedNotes,
      computedPitchSampling: capturedPitch
        ? {
            startBlick: capturedPitch.startBlick,
            intervalBlick: capturedPitch.intervalBlick,
            frames: capturedPitch.frames,
          }
        : null,
      target: {
        contextId,
        ...(Number.isSafeInteger(selected.occurrence) ? { occurrence: selected.occurrence } : {}),
        trackIndex: selected.trackIndex,
        groupIndex: selected.groupIndex,
        groupUuid: observedGroupUuid,
      },
    };
  } catch (error) {
    await scope.releaseAll();
    if (["INVALID_CONTEXT", "INVALID_TARGET", "STALE_CONTEXT"].includes(errorCode(error) ?? "")) {
      throw error;
    }
    throw codedError(
      "STALE_CONTEXT",
      `could not resolve processing target: ${error instanceof Error ? error.message : String(error)}`
    );
  }
}

function completeComputedPitchSampling(
  options: NormalizedProcessingRequest,
  capturedSampling: ComputedPitchSampling | null | undefined
): void {
  for (const name of COMPUTED_PITCH_SAMPLING_FIELDS) {
    options[name] ??= capturedSampling?.[name];
  }
  validateComputedPitchSampling(options, { allowMissing: false });
  if (options.minimumObservedFrames > (options.frames as number)) {
    throw codedError(
      "INVALID_ARGUMENTS",
      "minimumObservedFrames cannot exceed the requested frame count"
    );
  }
}

function validateComputedPitchSampling(
  values: MutableRecord,
  { allowMissing }: { allowMissing: boolean }
): void {
  for (const [name, { minimum }] of Object.entries(COMPUTED_PITCH_SAMPLING_POLICY)) {
    const value = values[name];
    if (value === undefined && allowMissing) continue;
    if (value === undefined) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `${name} is required for computedPitch unless it can be inferred from a range context captured with include:["computedPitch"]`
      );
    }
    if (typeof value !== "number" || !Number.isSafeInteger(value) || value < minimum) {
      const requirement = minimum === 0 ? "a non-negative safe integer" : "a positive safe integer";
      throw codedError("INVALID_ARGUMENTS", `${name} must be ${requirement}`);
    }
  }
  // frames 会直接进入宿主计算并决定结果规模，必须在调用 SynthV 前应用单组硬上限。
  if (
    typeof values.frames === "number" &&
    values.frames > RANGE_REQUEST_LIMITS.computedPitchFramesPerGroup
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `frames must be between 1 and ${RANGE_REQUEST_LIMITS.computedPitchFramesPerGroup}`
    );
  }
}

function selectContextOccurrence(
  stored: unknown,
  _contextId: string,
  requestedOrdinal?: number
): SelectedOccurrence {
  if (isRecord(stored) && isRecord(stored.context) && stored.context.kind === "range") {
    const occurrences = Array.isArray(stored.context.occurrences)
      ? stored.context.occurrences.filter(isRecord)
      : [];
    const { occurrence, ordinal } = selectOccurrenceByOrdinal(
      occurrences,
      requestedOrdinal,
      {
        eligible: (item: object) => isRecord(item) && typeof item.targetGroupUuid === "string",
        noneCode: "INVALID_CONTEXT",
        noneMessage: "range context has no editable vocal occurrence",
        ambiguousMessage:
          "range context identifies multiple vocal occurrences; pass one occurrence ordinal",
        ineligibleCode: "INVALID_TARGET",
        ineligibleMessage: "selected occurrence is not an editable vocal group",
      }
    );
    return rangeOccurrenceTarget(occurrence, ordinal);
  }
  if (requestedOrdinal !== undefined) {
    throw codedError(
      "INVALID_CONTEXT",
      "occurrence is only valid with a range snapshot context"
    );
  }
  if (!isRecord(stored) || !isRecord(stored.context) || !isEditableGroupSnapshotContext(stored.context)) {
    throw codedError("INVALID_CONTEXT", "context does not identify an editable note group");
  }
  const baseData = isRecord(stored.baseData) ? stored.baseData : null;
  const groupData = baseData && isRecord(baseData.group) ? baseData.group : null;
  const tracks = baseData && Array.isArray(baseData.tracks) ? baseData.tracks : [];
  const firstTrack = isRecord(tracks[0]) ? tracks[0] : null;
  const groups = firstTrack && Array.isArray(firstTrack.groups) ? firstTrack.groups : [];
  const firstGroup = isRecord(groups[0]) ? groups[0] : null;
  return {
    trackIndex: numberProperty(stored.context, "trackIndex"),
    groupIndex: numberProperty(stored.context, "groupIndex"),
    expectedGroupUuid:
      stringProperty(groupData, "uuid") ?? stringProperty(firstGroup, "uuid") ?? null,
  };
}

function rangeOccurrenceTarget(occurrence: unknown, ordinal: number): SelectedOccurrence {
  if (!isRecord(occurrence) || typeof occurrence.targetGroupUuid !== "string") {
    throw codedError("INVALID_TARGET", "selected occurrence is not an editable vocal group");
  }
  return {
    occurrence: ordinal,
    trackIndex: numberProperty(occurrence, "trackIndex"),
    groupIndex: numberProperty(occurrence, "groupIndex"),
    expectedGroupUuid: occurrence.targetGroupUuid,
  };
}


function clampInteger(
  value: unknown,
  minimum: number,
  maximum: number,
  fallback: number
): number {
  if (value === undefined) return fallback;
  if (typeof value !== "number" || !Number.isSafeInteger(value) || value < minimum || value > maximum) {
    throw codedError("INVALID_ARGUMENTS", `integer must be between ${minimum} and ${maximum}`);
  }
  return value;
}

function isHandle(value: unknown): boolean {
  return isRecord(value) && Number.isSafeInteger(value.__handle__);
}

function hostScope(host: ProcessingHost): ProcessingScope {
  return createHostScope(host) as ProcessingScope;
}

function errorCode(error: unknown): string | null {
  return isRecord(error) && typeof error.code === "string" ? error.code : null;
}

function numberProperty(value: MutableRecord, key: string): number {
  const property = value[key];
  if (typeof property !== "number") {
    throw codedError("INVALID_CONTEXT", `${key} must be a number`);
  }
  return property;
}

function stringProperty(value: MutableRecord | null, key: string): string | null {
  const property = value?.[key];
  return typeof property === "string" ? property : null;
}
