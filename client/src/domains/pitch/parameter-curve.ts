import { isDeepStrictEqual } from "node:util";
import { DirectHostSession, type DirectLease } from "../../host/direct/direct-session.js";
import {
  compareExactPoints, compareSampledPoints, isAutomationObservation, maxSampleDeviation,
  type AutomationCommitInput, type AutomationObservation, type CurvePoint,
  type AutomationReadInput, type AutomationWritePlan, type CurveDefinition,
} from "../../host/direct/automation-programs.js";
import { isCaptureError } from "../../host/direct/read-captures.js";
import {
  createHostScope,
  type ExclusiveSession,
  type HostScope,
  type HostValue,
  type SnapshotService,
} from "../../context/snapshot.js";
import { artifactReference, type ArtifactStore } from "../../artifacts/artifact-store.js";
import { preparePlanExecution } from "../../execution/plan-reference.js";
import { getVocalModeNames, normalizeVoiceParameters } from "../voice/voice-parameters.js";
import {
  musicalToBlick,
  normalizeMeterMarks,
  normalizeTempoMarks,
  normalizeMusicalPoint,
  numberToFraction,
} from "../../foundation/musical-time.js";
import { runChunkedMutation } from "../../execution/chunked-mutation.js";
import { isUnknownHostOutcomeError } from "../../host/protocol/host-outcome.js";
import { toExternalHostIndex } from "../../host/protocol/host-index.js";
import { decodeDense } from "../../foundation/dense-codec.js";
import { elapsed } from "../../foundation/service-timing.js";
import {
  assertHostInterpolationPostconditionFitsCurve,
  assertHostInterpolationPostconditionMatchesPlanned,
  normalizeHostInterpolationPostcondition,
  preflightHostInterpolationPostcondition,
  verifyHostInterpolationPostcondition,
} from "./techniques/host-interpolation.js";
import {
  resolveMutationScope,
  type RangeContext,
  type RangeOccurrence,
  type ResolvedMutationScope,
  type ScopeSource,
  type ScopeStoreEntry,
} from "../../context/scope-source.js";
import { dryRunFromAction } from "../../execution/mutation-action.js";
import { rollbackError, undoEvidence } from "../../contracts/transaction-evidence.js";
import { normalizeExpectedNotes } from "../notes/expected-note-fingerprint.js";
import type { NoteFingerprintRecord } from "../notes/note-fingerprint-reader.js";
import { codedError } from "../../foundation/coded-error.js";
import type { MeterMark } from "../../foundation/musical-time.js";
import type { HostInterpolationPostcondition } from "./techniques/host-interpolation.js";
import {
  scanTargetOccurrences,
  SHARED_TARGET_CONFIRMATION_POLICY,
} from "../../context/shared-target.js";
import { isRecord } from "../../contracts/value-shape.js";
import { assertKnownKeys } from "../../contracts/assert-known-keys.js";

type MusicalPoint = ReturnType<typeof normalizeMusicalPoint>;
type Warning = { code: string; message: string; [key: string]: unknown };
type CurveCoordinate = (typeof CURVE_COORDINATES)[number];
type CurveMode = (typeof CURVE_EDIT_MODES)[number];
type CurveOffsetUnit = (typeof CURVE_OFFSET_UNITS)[number];
type CurveRangeBoundary = (typeof CURVE_RANGE_BOUNDARIES)[number];
type FixedPosition = "onset" | "start" | "center" | "end";
type RelativePosition = FixedPosition | { ratio: number };

interface BlickRange {
  kind?: "blick";
  fromBlick: number;
  toBlick: number;
  coordinate: CurveCoordinate;
}
interface SemanticPositionBase { value?: number }
type SemanticPosition =
  | (SemanticPositionBase & { kind: "blick"; blick: number })
  | (SemanticPositionBase & { kind: "musical"; musicalPosition: MusicalPoint })
  | (SemanticPositionBase & { kind: "rangeBoundary"; rangeBoundary: CurveRangeBoundary })
  | (SemanticPositionBase & { kind: "gap"; gap: NoteGap })
  | (SemanticPositionBase & { kind: "anchor"; anchor: NoteAnchor });
interface SemanticRange { kind: "semantic"; from: SemanticPosition; to: SemanticPosition }
type CurveRange = BlickRange | SemanticRange;
interface LocalRange {
  fromLocal: number;
  toLocal: number;
  resolvedFrom?: ResolvedInputPoint;
  resolvedTo?: ResolvedInputPoint;
}
interface RemovalRange { fromLocal: number; toExclusive: number }
interface AnchorOffset { unit: CurveOffsetUnit; value: number }
interface NoteAnchor { note: number; position: RelativePosition; offset: AnchorOffset }
interface NoteGap {
  afterNote: number;
  beforeNote: number;
  position: RelativePosition;
  offset: AnchorOffset;
}
type CurveInputPoint =
  | { kind: "blick"; blick: number; value: number }
  | { kind: "musical"; musicalPosition: MusicalPoint; value: number }
  | { kind: "rangeBoundary"; rangeBoundary: CurveRangeBoundary; value: number }
  | { kind: "gap"; gap: NoteGap; value: number }
  | { kind: "anchor"; anchor: NoteAnchor; value: number };
interface ResolvedInputPoint {
  source: string;
  input: unknown;
  localBlick: number;
  absoluteBlick: number;
  value: number;
}
interface CurveTarget {
  contextId?: string;
  occurrence?: number;
  trackIndex?: number;
  groupIndex?: number;
  expectedGroupUuid?: string;
  expectedTimeOffsetBlick?: number;
  expectedNotes?: NoteFingerprintRecord[];
  allowSharedTargetMutation: boolean;
}
interface CurveOccurrence extends RangeOccurrence {
  trackIndex: number;
  groupIndex: number;
  targetGroupUuid: string;
  noteFingerprints?: NoteFingerprintRecord[];
  sharedTargetOccurrences?: number[];
}
interface CurveContext extends RangeContext {
  meterMarks?: MeterMark[];
  tempoMarks?: ReturnType<typeof normalizeTempoMarks>;
  quarterBlick?: number;
  range?: { from?: { blick?: number }; to?: { blick?: number } };
}
interface AutomationTarget {
  roots: HostValue;
  reference: HostValue;
  group: HostValue;
  groupTimeOffsetBlick: number;
  vocalModeParameterByLowercase?: Map<string, string>;
}
interface CurvePositionTarget {
  groupTimeOffsetBlick: number;
  contextOccurrence: CurveOccurrence | null;
  contextData: CurveContext | null;
}
interface CurvePositionChecks {
  time(): Promise<void>;
  note(expected: NoteFingerprintRecord): Promise<unknown>;
}
interface CurvePlanningTarget extends AutomationTarget, CurvePositionTarget {
  groupOnsetBlick: number;
  groupUuid: string;
  liveMusicalContextVerified?: boolean;
  anchorObservedByIndex?: Map<number, NoteFingerprintRecord>;
}
interface CurveTransactionTarget {
  trackIndex: number;
  groupIndex: number;
  groupUuid: string;
  sharedTargetOccurrences: number[];
  projectTargetOccurrences: unknown[];
}
interface ResolvedCurveTarget extends CurvePlanningTarget, CurveTransactionTarget {
  mutationScope: ResolvedMutationScope | null;
}
interface ResolveTargetContext {
  scopeSource?: ScopeSource | null;
  snapshotService?: Pick<SnapshotService, "getContext" | "store"> | null;
  epoch?: number;
  readOnly?: boolean;
  scanSharedTargets?: boolean;
}
interface AutomationResolution {
  automation: HostValue;
  definition: CurveDefinition;
  typeName: string;
  interpolationMethod: HostValue;
}
type ReplaceCurveInput = {
  parameter: string;
  requestedParameter?: string;
  mode: "replace";
  range: CurveRange;
  points: CurveInputPoint[];
  amount: null;
  simplifyThreshold?: number;
  hostInterpolation?: HostInterpolationPostcondition;
};
type TransformCurveInput = {
  parameter: string;
  requestedParameter?: string;
  mode: "add" | "scale";
  range: CurveRange;
  points: null;
  amount: number;
  simplifyThreshold?: number;
};
type CurveInput = ReplaceCurveInput | TransformCurveInput;
interface BatchPatchInput {
  target: CurveTarget;
  curves: CurveInput[];
  dryRun: boolean;
  atomic: boolean;
  undoLabel: string | null;
}
interface GetCurveInput {
  target: CurveTarget;
  parameter: string;
  range: CurveRange;
  maxPoints: number;
}
interface ServiceOptions {
  now?: () => number;
  snapshotService?: Pick<SnapshotService, "getContext" | "store"> | null;
  artifactStore?: ArtifactStore | null;
  sessionId?: string | null;
}
interface TimingOrigin {
  serviceStartedAt?: number;
  coordinatorRequestedAt?: number;
  planScopeSource?: ScopeSource | null;
}
interface TransactionClock {
  now: () => number;
  serviceStartedAt: number;
  coordinatorRequestedAt: number;
  acquiredAt: number;
  snapshotService: Pick<SnapshotService, "getContext" | "store"> | null;
  epoch: number;
  scopeSource: ScopeSource | null;
}
interface TransactionTimings {
  dispatcherQueueMs: null;
  validationMs: number;
  coordinatorQueueMs: number;
  preflightReadMs: number;
  hostWriteMs: number;
  verificationMs: number;
  rollbackMs: number;
  operationMs: number;
  serviceTotalMs: number;
}
interface CurveVerification {
  attempted: boolean;
  passed: boolean | null;
  mode?: string;
  evidence?: Record<string, unknown>;
}
interface CompletedCurveVerification extends CurveVerification {
  passed: boolean;
}
interface CurveRollback {
  verified: boolean;
  outcomeUnknown: boolean;
  error?: { code: string; message: string };
  errors?: Array<{ code: string; message: string }>;
}
interface CurvePlan {
  index: number;
  status: string;
  requestedParameter: string;
  resolvedParameter: string;
  automation: HostValue;
  definition: CurveDefinition;
  typeName: string;
  interpolationMethod: HostValue;
  mode: CurveMode;
  inputRange: CurveRange;
  range: LocalRange;
  removalRange: RemovalRange;
  journal: CurvePoint[];
  planned: CurvePoint[];
  resolvedInputPoints: ResolvedInputPoint[];
  observed: CurvePoint[] | null;
  simplifyThreshold?: number;
  clampedCount: number;
  hostInterpolation: HostInterpolationPostcondition | null;
  hostInterpolationPreflight: Record<string, unknown> | null;
  verification: CurveVerification | null;
  rollback: CurveRollback | null;
  warnings: Warning[];
  timings: { preflightReadMs: number; hostWriteMs: number; verificationMs: number; rollbackMs: number };
}
interface CurveMutationPlan {
  automation: HostValue;
  removalRange: RemovalRange;
  planned: CurvePoint[];
  simplifyThreshold?: number;
  range: LocalRange;
}
interface FailureEvidence extends Record<string, unknown> {
  code: string;
  message: string;
  phase: string;
  curveIndex: number | null;
  outcome: string;
}
interface RollbackSummary {
  attempted: boolean;
  verified: boolean | null;
  curves: Array<{ parameter: string; verified: boolean; error?: { code: string; message: string } }>;
  failures?: unknown[];
}
interface CurveTransaction {
  ok: boolean;
  status: string;
  effects: string;
  atomicity: string;
  target: CurveTransactionTarget | null;
  resolvedParameters: string[];
  plans: CurvePlan[];
  failure: FailureEvidence | null;
  rollback: RollbackSummary;
  boundaryCalls: number;
  warnings: Warning[];
  timings: TransactionTimings;
}
type CurveError = Error & {
  code?: string;
  phase?: string;
  curveIndex?: number;
  parameter?: string;
  requestedParameter?: string;
  availableParameters?: string[];
  observedTypeName?: string;
  observedDefinitionTypeName?: string;
  resolvedParameter?: string;
  details?: Record<string, unknown>;
  expectedFingerprint?: NoteFingerprintRecord;
  observedFingerprint?: NoteFingerprintRecord;
  sharedTargetOccurrences?: number[];
  projectTargetOccurrences?: unknown[];
  resolvedPosition?: { localBlick: number; absoluteBlick: number };
};

// Automation 位于 NoteGroup 本地坐标；对外同时报告 local 与 absolute blick。
// local → absolute 的偏移是 getTimeOffset()；getOnset() 已含首音符 onset，不能用作偏移。
const MAX_INLINE_POINTS = 200;
const MIN_VALUE_TOLERANCE = 1e-6;
const RANGE_RELATIVE_TOLERANCE = 1e-6;
const MIN_READ_WINDOW_BLICK = 1024;
const MAX_JOURNAL_POINTS = 4000;
const MAX_SNAPSHOT_POINTS = 20_000;
const MAX_INLINE_BATCH_DETAIL_BYTES = 8 * 1024;
export const MAX_CURVE_OPERATIONS_PER_TRANSACTION = 256;
export const PARAMETER_CURVE_READ_POLICY = Object.freeze({
  maxPoints: Object.freeze({ minimum: 1, maximum: 2000, default: MAX_INLINE_POINTS }),
});
export const PARAMETER_CURVE_WRITE_POLICY = Object.freeze({
  coordinate: Object.freeze({ default: "local" }),
  points: Object.freeze({ maxItems: 2000 }),
});
export const CURVE_COORDINATES = Object.freeze(["local", "absolute"] as const);
export const CURVE_EDIT_MODES = Object.freeze(["replace", "add", "scale"] as const);
export const CURVE_OFFSET_UNITS = Object.freeze(["blick", "quarter", "beat"] as const);
export const CURVE_RANGE_BOUNDARIES = Object.freeze(["start", "end"] as const);
export const NOTE_ANCHOR_POSITIONS = Object.freeze(["onset", "center", "end", "ratio"]);
export const NOTE_GAP_POSITIONS = Object.freeze(["start", "center", "end", "ratio"]);
const NOTE_ANCHOR_FIXED_POSITIONS = NOTE_ANCHOR_POSITIONS.filter((value) => value !== "ratio");
const NOTE_GAP_FIXED_POSITIONS = NOTE_GAP_POSITIONS.filter((value) => value !== "ratio");
export const BUILTIN_AUTOMATION_PARAMETERS = Object.freeze([
  "pitchDelta",
  "vibratoEnv",
  "loudness",
  "tension",
  "breathiness",
  "voicing",
  "gender",
]);
const BUILTIN_PARAMETER_BY_LOWERCASE = new Map(
  BUILTIN_AUTOMATION_PARAMETERS.map((parameter) => [parameter.toLowerCase(), parameter])
);

export async function readAutomationSnapshot(
  capture: HostScope,
  target: AutomationTarget,
  requestedParameter: string,
  range: BlickRange,
  { maxPoints = MAX_SNAPSHOT_POINTS }: { maxPoints?: number } = {}
) {
  const resolvedParameter = await resolveParameterName(capture, target, requestedParameter);
  const resolved = await resolveAutomationForTarget(capture, target, resolvedParameter);
  const localRange = toLocalRange(range, target.groupTimeOffsetBlick);
  const read = await readPointsInRange(capture, resolved.automation, localRange, { maxPoints });
  if (read.truncated) {
    throw codedError(
      "SNAPSHOT_AUTOMATION_LIMIT_REACHED",
      `Automation ${resolved.typeName} exceeds the ${maxPoints}-point capture safety limit`
    );
  }
  const supportPoints = await readAutomationSupportPoints(
    capture,
    resolved.automation,
    localRange,
    resolved.interpolationMethod,
  );
  return {
    requestedParameter,
    resolvedParameter: resolved.typeName,
    definition: resolved.definition,
    interpolationMethod: resolved.interpolationMethod,
    points: read.points.map((point) => ({
      localBlick: point.blick,
      absoluteBlick: point.blick + target.groupTimeOffsetBlick,
      value: point.value,
    })),
    supportPoints: supportPoints.map((point) => ({
      localBlick: point.blick,
      absoluteBlick: point.blick + target.groupTimeOffsetBlick,
      value: point.value,
    })),
  };
}

export class ParameterCurveService {
  readonly session: ExclusiveSession | DirectHostSession;
  readonly now: () => number;
  readonly snapshotService: Pick<SnapshotService, "getContext" | "store"> | null;
  readonly artifactStore: ArtifactStore | null;
  readonly sessionId: string | null;

  constructor(
    session: ExclusiveSession | DirectHostSession,
    {
      now = () => Date.now(),
      snapshotService = null,
      artifactStore = null,
      sessionId = null,
    }: ServiceOptions = {}
  ) {
    this.session = session;
    this.now = now;
    this.snapshotService = snapshotService;
    this.artifactStore = artifactStore;
    this.sessionId = sessionId;
  }

  async getCurve(request: unknown) {
    const input = normalizeGetRequest(request);
    if (this.session instanceof DirectHostSession) {
      return this.session.withExclusive(async (lease) => {
        const capture = await captureDirectCurves(lease, input.target, [input], {
          snapshotService: this.snapshotService, epoch: lease.epoch(),
        }, input.maxPoints, false);
        const range = directCurveRange(capture, input.range, 0);
        const curve = directCurveObservation(capture, input.parameter, 0, range, input.maxPoints);
        return formatCurveRead(input, capture.target, range, curve.metadata, {
          points: curve.window.points,
          truncated: curve.window.nextFromBlick !== undefined,
          nextFromBlick: curve.window.nextFromBlick ?? null,
        }, this.now());
      });
    }
    return this.session.withExclusive(async (host) => {
      const capture = createHostScope(host);
      try {
        const resolved = await resolveAutomation(capture, input.target, input.parameter, {
          snapshotService: this.snapshotService,
          epoch: host.epoch(),
          readOnly: true,
        });
        const range = await resolveCurveRange(pipePositionChecks(capture, resolved), resolved, input.range);
        const read = await readPointsInRange(capture, resolved.automation, range, {
          maxPoints: input.maxPoints,
        });
        return formatCurveRead(input, resolved, range, {
          typeName: resolved.typeName, definition: resolved.definition, method: resolved.interpolationMethod,
        }, read, this.now());
      } finally {
        await capture.releaseAll();
      }
    });
  }

  async patchCurves(request: unknown) {
    const serviceStartedAt = this.now();
    const planExecution = preparePlanExecution({
      request,
      expectedTargetTool: "sv_patch_parameter_curves",
      sessionId: this.sessionId,
      artifactStore: this.artifactStore,
    });
    const resolvedRequest = planExecution.request;
    const planScopeSource = planExecution.scopeSource;
    let input;
    try {
      input = normalizeBatchPatchRequest(resolvedRequest);
    } catch (error) {
      // 规范化失败发生在 commit 窗口之前，因此 ledger 上没有任何痕迹要结清：
      // 条目仍停在 dry_run_seen，修正参数后可以再次提交。
      return formatBatchValidationFailure(resolvedRequest, error, {
        elapsedMs: elapsed(serviceStartedAt, this.now()),
      });
    }
    const coordinatorRequestedAt = this.now();
    const batchInput = input;
    // 窗口覆盖到 externalize 为止：结清 ledger 用的 status 出自这里返回的那个响应，
    // 而 detail 外置也是这次提交的一部分。
    return planExecution.run(async () => {
      const transaction = await this._runTransaction(batchInput, {
        serviceStartedAt,
        coordinatorRequestedAt,
        planScopeSource,
      });
      const formatted = formatBatchTransaction(transaction, batchInput);
      return externalizeBatchCurveDetails(formatted, {
        artifactStore: this.artifactStore,
        sessionId: this.sessionId,
      });
    });
  }

  async _runTransaction(input: BatchPatchInput, timingOrigin: TimingOrigin = {}) {
    const serviceStartedAt = timingOrigin.serviceStartedAt ?? this.now();
    const coordinatorRequestedAt = timingOrigin.coordinatorRequestedAt ?? serviceStartedAt;
    const planScopeSource = timingOrigin.planScopeSource ?? null;
    if (this.session instanceof DirectHostSession) {
      return this.session.withExclusive((lease) => executeDirectCurveTransaction(lease, input, {
        now: this.now, serviceStartedAt, coordinatorRequestedAt,
        acquiredAt: this.now(), snapshotService: this.snapshotService, epoch: lease.epoch(),
        scopeSource: planScopeSource,
      }));
    }
    return this.session.withExclusive(async (host) => {
      const acquiredAt = this.now();
      const capture = createHostScope(host);
      try {
        return await executeCurveTransaction(capture, input, {
          now: this.now,
          serviceStartedAt,
          coordinatorRequestedAt,
          acquiredAt,
          snapshotService: this.snapshotService,
          epoch: host.epoch(),
          scopeSource: planScopeSource,
        });
      } finally {
        await capture.releaseAll();
      }
    });
  }
}

function formatCurveRead(
  input: GetCurveInput, target: { groupUuid: string; groupOnsetBlick: number; groupTimeOffsetBlick: number },
  range: LocalRange, metadata: Pick<AutomationResolution, "typeName" | "definition"> & { method: HostValue },
  read: ReturnType<typeof limitPoints>, now: number,
) {
  const points = read.points.map((point) => ({
    localBlick: point.blick,
    absoluteBlick: point.blick + target.groupTimeOffsetBlick,
    value: point.value,
  }));
  const warnings = [];
  if (read.truncated) {
    warnings.push({
      code: "POINTS_TRUNCATED",
      message: `stopped after ${input.maxPoints} control points; continue from data.nextFromBlick (local) to read the rest.`,
    });
  }
  return {
    ok: true,
    status: "succeeded",
    observedAt: new Date(now).toISOString(),
    data: {
      parameter: metadata.typeName,
      requestedParameter: input.parameter,
      resolvedParameter: metadata.typeName,
      definition: metadata.definition,
      interpolationMethod: metadata.method,
      group: {
        trackIndex: input.target.trackIndex,
        groupIndex: input.target.groupIndex,
        uuid: target.groupUuid,
        onsetBlick: target.groupOnsetBlick,
        timeOffsetBlick: target.groupTimeOffsetBlick,
      },
      range: formatResolvedRange(input.range, range),
      points,
      stats: pointStats(read.points),
      complete: !read.truncated,
      ...(read.truncated ? { nextFromBlick: read.nextFromBlick } : {}),
    },
    warnings,
  };
}

function startCurveTransaction(input: BatchPatchInput, clock: TransactionClock) {
  const timings = {
    dispatcherQueueMs: null,
    validationMs: elapsed(clock.serviceStartedAt, clock.coordinatorRequestedAt),
    coordinatorQueueMs: elapsed(clock.coordinatorRequestedAt, clock.acquiredAt),
    preflightReadMs: 0,
    hostWriteMs: 0,
    verificationMs: 0,
    rollbackMs: 0,
    operationMs: 0,
    serviceTotalMs: 0,
  };
  const transaction: CurveTransaction = {
    ok: false,
    status: "failed",
    effects: "none",
    atomicity: input.atomic ? "verified_compensation" : "none",
    target: null,
    resolvedParameters: [],
    plans: [],
    failure: null,
    rollback: { attempted: false, verified: null, curves: [] },
    boundaryCalls: 0,
    warnings: [],
    timings,
  };
  const finish = () => {
    const finishedAt = clock.now();
    timings.operationMs = elapsed(clock.acquiredAt, finishedAt);
    timings.serviceTotalMs = elapsed(clock.serviceStartedAt, finishedAt);
    return transaction;
  };

  return { transaction, timings, finish };
}

function assertNoCurveOverlap(plans: CurvePlan[]): void {
  const overlap = findOverlappingCurveRanges(plans);
  if (overlap) {
    const overlapError = codedError(
      "OVERLAPPING_CURVE_RANGES",
      `curves[${overlap.previous.index}] and curves[${overlap.current.index}] resolve to ${overlap.current.typeName} with overlapping local ranges [${overlap.previous.range.fromLocal}, ${overlap.previous.range.toLocal}] and [${overlap.current.range.fromLocal}, ${overlap.current.range.toLocal}]`
    );
    (overlapError as CurveError).resolvedParameter = overlap.current.typeName;
    overlapError.details = {
      previousCurveIndex: overlap.previous.index,
      curveIndex: overlap.current.index,
      previousRange: { ...overlap.previous.range },
      range: { ...overlap.current.range },
    };
    throw withCurveFailure(
      overlapError,
      overlap.current.index,
      overlap.current.requestedParameter,
      "preflight"
    );
  }
}

function projectCurveDryRun(transaction: CurveTransaction, transactionTarget: CurveTransactionTarget, input: BatchPatchInput): void {
  transaction.ok = true;
  transaction.status = "dry_run";
  for (const plan of transaction.plans) plan.status = "planned";
  if (input.target.contextId) {
    transaction.warnings.push({
      code: "SHARED_TARGET_CHECK_DEFERRED",
      message:
        "Project-wide shared-target scanning is deferred to commit; dry-run remains side-effect free.",
    });
  }
  if (
    Math.max(
      transactionTarget.sharedTargetOccurrences.length,
      transactionTarget.projectTargetOccurrences.length
    ) > 1 &&
    input.target.allowSharedTargetMutation !== true
  ) {
    transaction.warnings.push({
      code: "SHARED_TARGET_DRY_RUN",
      message:
        "This dry-run is safe, but commit requires allowSharedTargetMutation:true because every occurrence shares one target NoteGroup.",
    });
  }
}

function projectCurveNoChange(transaction: CurveTransaction): void {
  transaction.ok = true;
  transaction.status = "no_change";
  transaction.effects = "none";
  for (const plan of transaction.plans) {
    plan.status = "no_change";
    plan.observed = plan.journal;
    plan.verification = {
      attempted: true,
      passed: true,
      mode: "no_change",
      evidence: {
        observedPointCount: plan.journal.length,
        plannedPointCount: plan.planned.length,
        noChange: true,
      },
    };
  }
}

// 直连曲线流程移植自 svcopilot 归档 7a2563cf887c8b54f887be1b42c6faada8eadb9a。
async function captureDirectCurves(
  lease: DirectLease, target: CurveTarget, curves: readonly {
    parameter: string; range: CurveRange; points?: CurveInputPoint[] | null; hostInterpolation?: HostInterpolationPostcondition;
  }[],
  context: ResolveTargetContext, maxPoints: number, edit: boolean, scan = false,
) {
  const located = locateCurveTarget(target, { ...context, readOnly: true });
  const { trackIndex, groupIndex, contextOccurrence, contextData, mutationScope } = located;
  const path = { trackIndex, groupIndex };
  const expectedNotes = [...target.expectedNotes ?? []];
  let checkTime = context.scopeSource?.kind === "plan_capsule" && Boolean(contextData?.tempoMarks);
  const checks: CurvePositionChecks = {
    time: async () => { checkTime = true; },
    note: async (expected) => { expectedNotes.push(expected); },
  };
  const semanticOffset = contextOccurrence?.timeOffsetBlick;
  const positionTarget = { contextOccurrence, contextData, groupTimeOffsetBlick: semanticOffset ?? 0 };
  let usesSemantic = false;
  const semanticRanges: (LocalRange | undefined)[] = [];
  const windows: AutomationReadInput["windows"] = [];
  for (const [index, curve] of curves.entries()) {
    try {
      const { range, points, hostInterpolation: interpolation } = curve;
      const baseline = interpolation?.baseline.samples.map(({ blick }) => blick) ?? [];
      if (points?.some((point) => point.kind !== "blick")) {
        usesSemantic = true;
        // 先收集坐标所依赖的快照见证，再用同一次读回重核这些见证。
        await resolveCurvePoints(checks, positionTarget, points.filter((point) => point.kind !== "blick"), range);
      }
      if (range.kind === "semantic") {
        usesSemantic = true;
        const local = await resolveCurveRange(checks, positionTarget, range);
        semanticRanges[index] = local;
        windows.push({ parameter: curve.parameter, from: local.fromLocal, to: local.toLocal, absolute: false, baseline });
      } else {
        windows.push({ parameter: curve.parameter, from: range.fromBlick, to: range.toBlick,
          absolute: range.coordinate === "absolute", baseline });
      }
    } catch (error) {
      throw withCurveFailure(error, index, curve.parameter, "preflight");
    }
  }
  if (usesSemantic && !isSafeInteger(semanticOffset)) {
    throw codedError("INVALID_CONTEXT", "semantic curve positions require a captured group time offset");
  }
  if (usesSemantic && target.expectedTimeOffsetBlick !== undefined && target.expectedTimeOffsetBlick !== semanticOffset) {
    throw codedError("STALE_CONTEXT", "the requested group offset does not match the semantic position context");
  }
  const expectedOffset = usesSemantic ? semanticOffset : target.expectedTimeOffsetBlick;
  const voice = curves.some(({ parameter }) => parameter.toLowerCase().startsWith("vocalmode_"));
  const observed = await lease.read("readAutomationV1", {
    path, context: target.contextId !== undefined,
    ...(located.expectedGroupUuid !== undefined ? { expectedUuid: located.expectedGroupUuid } : {}),
    ...(expectedOffset !== undefined ? { expectedOffset } : {}),
    indices: [...new Set(expectedNotes.map(({ indexInGroup }) => indexInGroup))],
    ...(checkTime ? { time: { meters: !!contextData?.meterMarks, tempos: !!contextData?.tempoMarks } } : {}),
    voice, scan, edit, builtinParameters: BUILTIN_AUTOMATION_PARAMETERS, windows, maxPoints,
  });
  if (target.contextId && observed.epoch !== context.epoch) {
    throw codedError("STALE_CONTEXT", "the project changed after snapshot capture");
  }
  const facts = observed.data;
  if (isCaptureError(facts)) throw codedError(facts.error.code, facts.error.message);
  if (facts.curves.length !== windows.length || (scan && !facts.occurrences.some((item) =>
    item.trackIndex === trackIndex && item.groupIndex === groupIndex
      && item.timeOffsetBlick === facts.group.timeOffsetBlick && item.pitchOffsetSemitone === facts.group.pitchOffsetSemitone))) {
    throw codedError("HOST_DATA_INVALID", "the Automation capture does not cover the requested target and curves");
  }
  const notes = new Map(facts.notes.map((note) => [note.indexInGroup, note]));
  const verifyNote = async (expected: NoteFingerprintRecord) => {
    const current = notes.get(expected.indexInGroup);
    if (!current) throw codedError("STALE_CONTEXT", "an anchored note is missing from the Automation capture");
    return compareAnchoredNote(expected, current);
  };
  for (const expected of expectedNotes) await verifyNote(expected);
  const verifyTime = async () => {
    if (!contextData || !facts.time || facts.time.quarter !== contextData.quarterBlick
      || (contextData.meterMarks && !isDeepStrictEqual(normalizeMeterMarks(facts.time.meters), contextData.meterMarks))
      || (contextData.tempoMarks && !isDeepStrictEqual(normalizeTempoMarks(facts.time.tempos), contextData.tempoMarks))) {
      throw codedError("STALE_CONTEXT", "the musical timebase or time map changed after snapshot");
    }
  };
  if (checkTime) await verifyTime();
  return {
    observed, facts, path, voice, semanticRanges, checks: { time: verifyTime, note: verifyNote },
    target: {
      ...path, contextOccurrence, contextData,
      groupUuid: facts.group.targetGroupUuid,
      groupTimeOffsetBlick: facts.group.timeOffsetBlick, groupOnsetBlick: facts.onsetBlick,
      sharedTargetOccurrences: mutationScope?.sharedTargetOccurrences ?? [],
      projectTargetOccurrences: facts.occurrences.map(({ trackIndex, groupIndex, timeOffsetBlick }) =>
        ({ trackIndex, groupIndex, timeOffsetBlick })),
    },
  };
}

type DirectCurveCapture = Awaited<ReturnType<typeof captureDirectCurves>>;

function directCurveRange(capture: DirectCurveCapture, range: CurveRange, index: number): LocalRange {
  if (range.kind !== "semantic") return toLocalRange(range, capture.target.groupTimeOffsetBlick);
  const local = capture.semanticRanges[index];
  if (!local) throw codedError("HOST_DATA_INVALID", "the semantic Automation window is missing");
  return local;
}

function directCurveParameter(capture: DirectCurveCapture, requested: string): string {
  const names = requested.toLowerCase().startsWith("vocalmode_")
    ? vocalModeParameterNames(capture.facts.voice)
    : new Map<string, string>();
  return canonicalAutomationName(requested, names);
}

function directCurveObservation(
  capture: DirectCurveCapture, requested: string, index: number, range: LocalRange, maxPoints: number,
): AutomationObservation {
  const parameter = directCurveParameter(capture, requested);
  const curve = capture.facts.curves[index];
  if (!isAutomationObservation(curve)) {
    throw codedError("UNKNOWN_PARAMETER", `the host returned no Automation for "${parameter}"`);
  }
  if (curve.parameter !== parameter) throw codedError("HOST_DATA_INVALID", "the Automation capture resolved an unexpected parameter");
  assertAutomationType(parameter, curve.metadata.typeName, curve.metadata.definition);
  const { points, nextFromBlick } = curve.window;
  const inRange = (blick: number) => blick >= range.fromLocal && blick <= range.toLocal;
  if (points.length > maxPoints || points.some(({ blick }) => !inRange(blick))
    || (nextFromBlick !== undefined && (points.length !== maxPoints
      || !inRange(nextFromBlick) || nextFromBlick <= points[points.length - 1].blick))) {
    throw codedError("HOST_DATA_INVALID", "the Automation capture does not match the requested window");
  }
  return curve;
}

function directAutomationWrite(plan: CurvePlan, curve: AutomationObservation): AutomationWritePlan {
  const interpolation = plan.hostInterpolation;
  return {
    name: curve.parameter,
    metadata: curve.metadata,
    from: plan.range.fromLocal, to: plan.range.toLocal,
    journal: plan.journal, planned: plan.planned, support: curve.window.support,
    baseline: interpolation?.baseline.samples.map(({ blick }, index) => {
      const value = curve.samples[index];
      if (!isFiniteNumber(value)) throw codedError("HOST_DATA_INVALID", "the Automation baseline sample is not finite");
      return { blick, value };
    }) ?? [],
    final: interpolation ? [...interpolation.final.mandatorySamples, ...interpolation.final.adaptiveMidpoints]
      .map(({ blick, value }) => ({ blick, value })) : [],
    fitTolerance: interpolation?.maxFitErrorCent ?? 0,
    tolerance: curveValueTolerance(plan.definition),
    ...(plan.simplifyThreshold !== undefined ? { simplify: plan.simplifyThreshold } : {}),
  };
}


async function planCapturedCurve(capture: DirectCurveCapture, curve: CurveInput, index: number) {
  const range = directCurveRange(capture, curve.range, index);
  const observed = directCurveObservation(capture, curve.parameter, index, range, MAX_JOURNAL_POINTS);
  if (observed.window.nextFromBlick !== undefined) throw curveTooDense();
  const positions = curve.mode === "replace"
    ? await resolveCurvePoints(capture.checks, capture.target, curve.points, curve.range) : [];
  const plan = buildCurvePlan({ ...curve, requestedParameter: curve.parameter }, index, {
    automation: null, definition: observed.metadata.definition, typeName: observed.metadata.typeName,
    interpolationMethod: observed.metadata.method,
  }, range, observed.window.points, positions);
  return { plan, observed };
}

async function preflightCapturedCurve(plan: CurvePlan, observed: AutomationObservation): Promise<void> {
  const baseline = new Map(plan.hostInterpolation?.baseline.samples.map(({ blick }, index) => [blick, observed.samples[index]]));
  plan.hostInterpolationPreflight = await preflightHostInterpolationPostcondition({
    postcondition: plan.hostInterpolation,
    readInterpolationMethod: () => observed.metadata.method,
    readValue: (blick) => baseline.get(blick),
  });
}

export async function prepareDirectPhraseCurves(
  lease: DirectLease, target: CurveTarget, curves: readonly CurveInput[], context: ResolveTargetContext,
) {
  const capture = await captureDirectCurves(lease, target, curves, context, MAX_JOURNAL_POINTS, true);
  const names = new Set<string>();
  const plans: CurvePlan[] = [];
  const writes: AutomationWritePlan[] = [];
  for (const [index, curve] of curves.entries()) {
    const name = directCurveParameter(capture, curve.parameter);
    if (names.has(name)) throw codedError("DUPLICATE_PARAMETER", `multiple phrase curves resolve to ${name}`);
    names.add(name);
    const { plan, observed } = await planCapturedCurve(capture, curve, index);
    await preflightCapturedCurve(plan, observed);
    plans.push(plan);
    writes.push(directAutomationWrite(plan, observed));
  }
  return { plans, writes, group: capture.facts.group, epoch: capture.observed.epoch,
    time: capture.facts.time, notes: capture.facts.notes, onsetBlick: capture.facts.onsetBlick };
}

async function executeDirectCurveTransaction(
  lease: DirectLease, input: BatchPatchInput, clock: TransactionClock,
): Promise<CurveTransaction> {
  const { transaction, timings, finish } = startCurveTransaction(input, clock);
  let phase = "preflight";
  let curveIndex: number | null = null;
  const invalidate = () => {
    const target = transaction.target;
    if (target) clock.snapshotService?.store.invalidateGroup(clock.epoch, {
      targetGroupUuid: target.groupUuid, trackIndex: target.trackIndex, groupIndex: target.groupIndex,
    }, input.target.contextId);
  };
  try {
    const commit = await timed(timings, "preflightReadMs", clock.now, async () => {
      const capture = await captureDirectCurves(lease, input.target, input.curves, { ...clock }, MAX_JOURNAL_POINTS, true, !input.dryRun);
      transaction.target = capture.target;
      for (const [index, curve] of input.curves.entries()) {
        curveIndex = index;
        transaction.resolvedParameters[index] = directCurveParameter(capture, curve.parameter);
      }
      const observations: AutomationObservation[] = [];
      for (const [index, curve] of input.curves.entries()) {
        curveIndex = index;
        const startedAt = clock.now();
        const { plan, observed } = await planCapturedCurve(capture, curve, index);
        plan.timings.preflightReadMs = elapsed(startedAt, clock.now());
        transaction.plans.push(plan);
        transaction.warnings.push(...plan.warnings);
        observations.push(observed);
      }
      assertNoCurveOverlap(transaction.plans);
      curveIndex = null;
      const noChange = transaction.plans.every(curvePlanIsNoOp);
      if (!input.dryRun && !noChange) assertCurveShareConfirmed(capture.target, input.target);
      for (const plan of transaction.plans) {
        curveIndex = plan.index;
        await preflightCapturedCurve(plan, observations[plan.index]);
      }
      curveIndex = null;
      if (input.dryRun) {
        projectCurveDryRun(transaction, capture.target, input);
        return null;
      }
      if (noChange) {
        projectCurveNoChange(transaction);
        return null;
      }
      if (capture.observed.project.mainGroups.length === 0) {
        throw codedError("STALE_CONTEXT", "the project has no comparable vocal identity for Automation writes");
      }
      const { group, onsetBlick, notes, occurrences, time } = capture.facts;
      return {
        path: capture.path, project: capture.observed.project, group, onsetBlick, notes, occurrences,
        ...(time ? { time } : {}), voice: capture.voice,
        atomic: input.atomic, allowShared: input.target.allowSharedTargetMutation, maxPoints: MAX_JOURNAL_POINTS,
        plans: transaction.plans.map((plan, index) => directAutomationWrite(plan, observations[index])),
      } satisfies AutomationCommitInput;
    });
    if (commit === null) return finish();
    phase = "execute";
    const report = await timed(timings, "hostWriteMs", clock.now, () => lease.commit("commitAutomationV1", commit));
    if (report.status === "rejected") {
      phase = "preflight";
      throw codedError(report.error.code, report.error.message);
    }
    invalidate();
    transaction.boundaryCalls = report.boundaries;
    if (report.closeError !== undefined) transaction.warnings.push({
      code: "UNDO_BOUNDARY_CLOSE_FAILED", message: report.closeError,
    });
    for (const plan of transaction.plans) {
      plan.status = plan.index < report.applied ? "applied_unverified" : plan.index < report.attempted ? "writing" : "not_applied";
    }
    if (report.verification) {
      phase = "verify";
      for (const [index, row] of report.verification.entries()) {
        const plan = transaction.plans[index];
        const write = commit.plans[index];
        const final = new Map(write.final.map(({ blick }, index) => [blick, row.final[index]]));
        plan.observed = row.points;
        plan.verification = await formatCurveVerification(plan.planned, row.points, write.tolerance, write.simplify,
          row.truncated, () => maxSampleDeviation(plan.planned, row.samples), plan.hostInterpolation,
          plan.hostInterpolationPreflight, (blick) => final.get(blick));
        if (row.method !== write.metadata.method) {
          plan.verification.passed = false;
          plan.verification.evidence = { ...plan.verification.evidence, interpolationMethodChanged: true };
        }
        if (plan.verification.passed) plan.status = "succeeded";
        else if (curveIndex === null) curveIndex = index;
      }
    } else if (report.status !== "verified" && report.applied < commit.plans.length) {
      curveIndex = report.attempted - 1;
    }
    if (report.status === "verified") {
      transaction.ok = true;
      transaction.status = "succeeded";
      transaction.effects = "verified";
      return finish();
    }
    transaction.status = report.status === "reverted" ? "rolled_back" : report.status === "restore_failed" ? "rollback_failed" : "partial";
    transaction.effects = report.status === "reverted" ? "reverted" : "may_remain";
    transaction.failure = failureEvidence(codedError(report.error.code, report.error.message), phase, curveIndex);
    transaction.failure.outcome = report.status === "reverted" ? "unchanged" : "partial";
    if (report.status === "reverted" || report.status === "restore_failed") {
      const curves = transaction.plans.slice(0, report.attempted).reverse().map((plan) => {
        const verified = !report.unrestored.includes(plan.index);
        const error = verified ? undefined : report.restoreError;
        plan.rollback = { verified, outcomeUnknown: false, ...(error ? { error } : {}) };
        plan.status = verified ? "rolled_back" : "rollback_failed";
        return { parameter: plan.typeName, verified, ...(error ? { error } : {}) };
      });
      transaction.rollback = { attempted: true, verified: report.status === "reverted", curves };
    }
  } catch (error) {
    const unknown = phase !== "preflight" && isUnknownHostOutcomeError(error);
    if (unknown) invalidate();
    transaction.failure = failureEvidence(error, phase, curveIndex);
    transaction.status = unknown ? "outcome_unknown"
      : transaction.failure.code === "TARGET_CONFLICT" ? "conflict" : "failed";
    transaction.effects = unknown ? "unknown" : "none";
    for (const plan of transaction.plans) {
      plan.status = plan.index === transaction.failure.curveIndex ? "failed" : unknown ? "applied_unverified" : "not_applied";
    }
  }
  return finish();
}

async function executeCurveTransaction(
  capture: HostScope,
  input: BatchPatchInput,
  clock: TransactionClock
): Promise<CurveTransaction> {
  const { transaction, timings, finish } = startCurveTransaction(input, clock);

  let phase = "preflight";
  let failedCurveIndex: number | null = null;
  const touched: CurvePlan[] = [];
  try {
    await timed(timings, "preflightReadMs", clock.now, async () => {
      const resolvedTarget = await resolveCurveTarget(capture, input.target, {
        ...clock,
        readOnly: true,
        scanSharedTargets: false,
      });
      transaction.target = resolvedTarget;
      if (
        input.target.expectedGroupUuid !== undefined &&
        input.target.expectedGroupUuid !== transaction.target.groupUuid
      ) {
        throw codedError(
          "TARGET_CONFLICT",
          `expected group UUID ${input.target.expectedGroupUuid}, observed ${transaction.target.groupUuid}`
        );
      }
      // 音符锚点漂移守卫：group UUID 相同但音符被 UI/raw API 移动时（contextId 不失效），绝对 BLICK
      // 曲线会落到旧位置，读回只能证明"错误位置写成功"。逐条核对快照指纹，漂移即以 STALE_CONTEXT 失败
      // （发生在任何写入之前，effects 保持 none）。
      // 注意指纹全部是组内本地坐标：整个 reference 被 setTimeOffset 移动时指纹不变，所以还需要
      // expectedTimeOffsetBlick 把快照时的偏移一并锁住——绝对→本地换算用的是提交时的 live offset，
      // 偏移变了，同一绝对坐标就会写到相对音符错误的本地位置。
      if (
        input.target.expectedTimeOffsetBlick !== undefined &&
        input.target.expectedTimeOffsetBlick !== resolvedTarget.groupTimeOffsetBlick
      ) {
        throw codedError(
          "STALE_CONTEXT",
          `the group reference moved after snapshot: expected timeOffsetBlick ${input.target.expectedTimeOffsetBlick}, observed ${resolvedTarget.groupTimeOffsetBlick}; re-snapshot and re-plan`
        );
      }
      if (input.target.expectedNotes) {
        for (const expected of input.target.expectedNotes) {
          await verifyAnchoredNote(capture, resolvedTarget, expected);
        }
      }
      if (clock.scopeSource?.kind === "plan_capsule" && clock.scopeSource.capsule.context.tempoMarks) {
        await ensureLiveMusicalContext(capture, resolvedTarget);
      }
      const resolvedCurves: CurveInput[] = [];
      for (let index = 0; index < input.curves.length; index += 1) {
        failedCurveIndex = index;
        try {
          const requestedParameter = input.curves[index].parameter;
          const resolvedParameter = await resolveParameterName(
            capture,
            transaction.target,
            requestedParameter
          );
          transaction.resolvedParameters[index] = resolvedParameter;
          resolvedCurves.push({
            ...input.curves[index],
            requestedParameter,
            parameter: resolvedParameter,
          });
        } catch (error) {
          throw withCurveFailure(error, index, input.curves[index].parameter, "preflight");
        }
      }
      for (let index = 0; index < resolvedCurves.length; index += 1) {
        failedCurveIndex = index;
        const curveStartedAt = clock.now();
        try {
          const plan = await prepareCurvePlan(
            capture,
            transaction.target,
            resolvedCurves[index],
            index
          );
          plan.timings.preflightReadMs = elapsed(curveStartedAt, clock.now());
          transaction.plans.push(plan);
          transaction.warnings.push(...plan.warnings);
        } catch (error) {
          throw withCurveFailure(
            error,
            index,
            resolvedCurves[index].requestedParameter,
            "preflight"
          );
        }
      }
      assertNoCurveOverlap(transaction.plans);
      if (input.dryRun) {
        await verifyHostInterpolationPreconditions(capture, transaction.plans);
      }
      failedCurveIndex = null;
    });

    const transactionTarget = requireResolvedCurveTarget(transaction.target);
    if (input.dryRun) {
      projectCurveDryRun(transaction, transactionTarget, input);
      return finish();
    }

    // 数学空操作（计划点与现有点完全一致且无 simplify）不开启 Undo 边界、不触碰宿主：
    // 反复预览/归一化曲线的调用方不应制造一串空 Undo 记录（黑盒审计 F-06）。
    if (transaction.plans.every((plan) => curvePlanIsNoOp(plan))) {
      await timed(timings, "preflightReadMs", clock.now, () =>
        verifyHostInterpolationPreconditions(capture, transaction.plans)
      );
      projectCurveNoChange(transaction);
      return finish();
    }

    await timed(timings, "preflightReadMs", clock.now, () =>
      assertSharedTargetMutationConfirmed(capture, transactionTarget, input.target)
    );
    // 封存基线与插值证据必须在首个 setter 前重新读取，不能拿较早的 journal 读回冒充。
    await timed(timings, "preflightReadMs", clock.now, () =>
      verifyHostInterpolationPreconditions(capture, transaction.plans)
    );
    phase = "execute";
    await timed(timings, "hostWriteMs", clock.now, async () => {
      await capture.call(transactionTarget.roots.project, "newUndoRecord", []);
      transaction.boundaryCalls += 1;
    });
    const chunkResult = await runChunkedMutation({
      // 所有曲线 journal 已在第一条写入前完成，这里只负责有序执行与逆序补偿。
      chunks: transaction.plans,
      applyChunk: async (plan) => {
        failedCurveIndex = plan.index;
        const curveStartedAt = clock.now();
        if (touched.length === 0) {
          clock.snapshotService?.store.invalidateGroup(clock.epoch, {
            targetGroupUuid: transactionTarget.groupUuid,
            trackIndex: transactionTarget.trackIndex,
            groupIndex: transactionTarget.groupIndex,
          }, input.target.contextId);
        }
        touched.push(plan);
        plan.status = "writing";
        try {
          await timed(timings, "hostWriteMs", clock.now, () => applyCurvePlan(capture, plan));
          plan.timings.hostWriteMs = elapsed(curveStartedAt, clock.now());
          plan.status = "written";
          return { ok: true };
        } catch (error) {
          plan.timings.hostWriteMs = elapsed(curveStartedAt, clock.now());
          const failure = withCurveFailure(error, plan.index, plan.typeName, "execute");
          if (isUnknownHostOutcomeError(error)) throw failure;
          return { ok: false, error: failure };
        }
      },
      verifyAll: async () => {
        phase = "verify";
        for (const plan of transaction.plans) {
          failedCurveIndex = plan.index;
          const curveStartedAt = clock.now();
          try {
            await timed(timings, "verificationMs", clock.now, async () => {
              const observedRead = await readPointsInRange(capture, plan.automation, plan.range, {
                maxPoints: MAX_JOURNAL_POINTS,
              });
              plan.observed = observedRead.points;
              const verification = await verifyCurve(
                capture,
                plan.automation,
                plan.planned,
                plan.observed,
                plan.definition,
                plan.simplifyThreshold,
                observedRead.truncated,
                plan.hostInterpolation,
                plan.hostInterpolationPreflight
              );
              plan.verification = verification;
              if (!verification.passed) {
              throw codedError(
                "POSTCONDITION_FAILED",
                `curve ${plan.typeName} did not match the requested points after write-back verification`
              );
            }
            plan.status = "succeeded";
            });
          } catch (error) {
            plan.timings.verificationMs = elapsed(curveStartedAt, clock.now());
            const failure = withCurveFailure(error, plan.index, plan.typeName, "verify");
            if (isUnknownHostOutcomeError(error)) throw failure;
            return { ok: false, error: failure };
          }
        }
        return { ok: true };
      },
      rollbackChunk: async (plan) => {
        const rollbackStartedAt = clock.now();
        const rollback = await timed(timings, "rollbackMs", clock.now, () =>
          rollbackCurve(
            capture,
            plan.automation,
            plan.range,
            plan.journal,
            plan.definition
          )
        );
        plan.timings.rollbackMs = elapsed(rollbackStartedAt, clock.now());
        plan.rollback = rollback;
        plan.status = rollback.verified ? "rolled_back" : "rollback_failed";
        transaction.rollback.curves.push({
          parameter: plan.typeName,
          verified: rollback.verified,
          ...(rollback.error ? { error: rollback.error } : {}),
        });
        return {
          ok: rollback.verified,
          ...(rollback.error ? { error: rollback.error } : {}),
        };
      },
      verifyRollback: async () => ({
        ok:
          transaction.rollback.curves.length === touched.length &&
          transaction.rollback.curves.every((curve) => curve.verified),
        evidence: { curves: transaction.rollback.curves },
      }),
      shouldRollback: (error) => input.atomic && !isUnknownHostOutcomeError(error),
      classifyUnknownOutcome: (error) =>
        isUnknownHostOutcomeError(error) ? "outcome_unknown" : "partial",
    });

    if (!chunkResult.ok) {
      const runnerFailure = chunkResult.error ?? {
        code: "CHUNK_APPLY_FAILED",
        message: "curve transaction chunk failed",
      };
      const runnerError = Object.assign(
        codedError(runnerFailure.code, runnerFailure.message),
        runnerFailure
      );
      transaction.failure = failureEvidence(
        runnerError,
        chunkResult.status === "outcome_unknown" ? "execute" : phase,
        failedCurveIndex
      );
      const runnerRollback = chunkResult.rollback;
      transaction.rollback = {
        attempted: runnerRollback.attempted,
        verified: runnerRollback.verified,
        curves: transaction.rollback.curves,
        ...(runnerRollback.failures.length > 0
          ? { failures: runnerRollback.failures }
          : {}),
      };
      transaction.status = chunkResult.status;
      transaction.effects =
        chunkResult.status === "rolled_back" ? "reverted" : chunkResult.effects;
      transaction.failure.outcome =
        chunkResult.status === "rolled_back"
          ? "unchanged"
          : chunkResult.status === "outcome_unknown"
            ? "unknown"
            : "partial";
      for (const plan of transaction.plans) {
        if (plan.status === "prepared") plan.status = "not_applied";
        else if (plan.status === "written") plan.status = "applied_unverified";
      }
      await timed(timings, "hostWriteMs", clock.now, () =>
        closeBoundary(
          capture,
          transactionTarget,
          transaction.warnings,
          () => (transaction.boundaryCalls += 1)
        )
      );
      return finish();
    }
    failedCurveIndex = null;

    await timed(timings, "hostWriteMs", clock.now, () =>
      closeBoundary(
        capture,
        transactionTarget,
        transaction.warnings,
        () => (transaction.boundaryCalls += 1)
      )
    );
    transaction.ok = true;
    transaction.status = "succeeded";
    transaction.effects = "verified";
    return finish();
  } catch (error) {
    transaction.failure = failureEvidence(error, phase, failedCurveIndex);
    const writeAttempted = touched.length > 0;
    if (!writeAttempted) {
      for (const plan of transaction.plans) {
        plan.status = plan.index === transaction.failure.curveIndex ? "failed" : "not_applied";
      }
      transaction.status =
        isRecord(error) && error.code === "TARGET_CONFLICT" ? "conflict" : "failed";
      return finish();
    }

    for (const plan of transaction.plans) {
      if (plan.status === "prepared") plan.status = "not_applied";
      else if (plan.index === transaction.failure.curveIndex) plan.status = "failed";
      else if (plan.status === "written") plan.status = "applied_unverified";
    }

    const unknown = isUnknownHostOutcomeError(error);
    if (unknown || !input.atomic) {
      await timed(timings, "hostWriteMs", clock.now, () =>
        closeBoundary(
          capture,
          requireResolvedCurveTarget(transaction.target),
          transaction.warnings,
          () => (transaction.boundaryCalls += 1)
        )
      );
      transaction.status = unknown ? "outcome_unknown" : "partial";
      transaction.effects = unknown ? "unknown" : "may_remain";
      transaction.failure.outcome = unknown ? "unknown" : "partial";
      return finish();
    }

    phase = "rollback";
    transaction.rollback.attempted = true;
    await timed(timings, "rollbackMs", clock.now, async () => {
      for (const plan of [...touched].reverse()) {
        const rollbackStartedAt = clock.now();
        const rollback = await rollbackCurve(
          capture,
          plan.automation,
          plan.range,
          plan.journal,
          plan.definition
        );
        plan.timings.rollbackMs = elapsed(rollbackStartedAt, clock.now());
        plan.rollback = rollback;
        plan.status = rollback.verified ? "rolled_back" : "rollback_failed";
        transaction.rollback.curves.push({
          parameter: plan.typeName,
          verified: rollback.verified,
          ...(rollback.error ? { error: rollback.error } : {}),
        });
      }
    });
    transaction.rollback.verified = transaction.rollback.curves.every((curve) => curve.verified);
    await timed(timings, "hostWriteMs", clock.now, () =>
      closeBoundary(
        capture,
        requireResolvedCurveTarget(transaction.target),
        transaction.warnings,
        () => (transaction.boundaryCalls += 1)
      )
    );
    transaction.status = transaction.rollback.verified ? "rolled_back" : "rollback_failed";
    transaction.effects = transaction.rollback.verified
      ? "reverted"
      : transaction.rollback.curves.some((curve) => curve.error?.code === "HOST_TIMEOUT")
        ? "unknown"
        : "may_remain";
    transaction.failure.outcome = transaction.rollback.verified
      ? "unchanged"
      : transaction.effects === "unknown"
        ? "unknown"
        : "partial";
    return finish();
  }
}

export async function prepareCurvePlan(
  capture: HostScope,
  target: unknown,
  input: unknown,
  index: number
): Promise<CurvePlan> {
  const resolvedTarget = requireCurvePlanningTarget(target);
  const curveInput = requireCurveInput(input);
  const resolved = await resolveAutomationForTarget(capture, resolvedTarget, curveInput.parameter);
  const checks = pipePositionChecks(capture, resolvedTarget);
  const range = await resolveCurveRange(checks, resolvedTarget, curveInput.range);
  const journalRead = await readPointsInRange(capture, resolved.automation, range, {
    maxPoints: MAX_JOURNAL_POINTS,
  });
  if (journalRead.truncated) {
    throw curveTooDense();
  }

  const resolvedInputPoints = curveInput.mode === "replace"
    ? await resolveCurvePoints(checks, resolvedTarget, curveInput.points, curveInput.range)
    : [];
  return buildCurvePlan(curveInput, index, resolved, range, journalRead.points, resolvedInputPoints);
}

function buildCurvePlan(
  curveInput: CurveInput, index: number, resolved: AutomationResolution,
  range: LocalRange, journal: CurvePoint[], resolvedInputPoints: ResolvedInputPoint[],
): CurvePlan {
  const [minValue, maxValue] = resolved.definition.range;
  let clampedCount = 0;
  let planned: CurvePoint[];
  if (curveInput.mode === "replace") {
    planned = resolvedInputPoints.map((point) => {
      const local = point.localBlick;
      if (local < range.fromLocal || local > range.toLocal) {
        throw codedError(
          "INVALID_ARGUMENTS",
          `replace point at local blick ${local} lies outside the requested range`
        );
      }
      if (point.value < minValue || point.value > maxValue) {
        throw codedError(
          "VALUE_OUT_OF_RANGE",
          `value ${point.value} is outside the official range [${minValue}, ${maxValue}] for ${resolved.typeName}`
        );
      }
      return { blick: local, value: point.value };
    });
  } else {
    // add/scale 只变换范围内现有控制点，不对连续曲线重新采样。
    planned = journal.map((point) => {
      const rawValue =
        curveInput.mode === "add"
          ? point.value + curveInput.amount
          : point.value * curveInput.amount;
      const value = Math.min(maxValue, Math.max(minValue, rawValue));
      if (value !== rawValue) clampedCount += 1;
      return { blick: point.blick, value };
    });
  }
  planned.sort((a, b) => a.blick - b.blick);
  for (let pointIndex = 1; pointIndex < planned.length; pointIndex += 1) {
    if (planned[pointIndex].blick === planned[pointIndex - 1].blick) {
      throw codedError("INVALID_ARGUMENTS", "points must have unique positions");
    }
  }
  const warnings = [];
  if (clampedCount > 0) {
    warnings.push({
      code: "CLAMPED_TO_RANGE",
      parameter: resolved.typeName,
      message: `${clampedCount} computed value(s) were clamped to the official range [${minValue}, ${maxValue}].`,
    });
  }
  const hostInterpolation = curveInput.mode === "replace"
    ? curveInput.hostInterpolation ?? null
    : null;
  const removalRange = automationRemovalRange(range);
  assertHostInterpolationPostconditionFitsCurve(hostInterpolation, {
    parameter: resolved.typeName,
    range,
  });
  assertHostInterpolationPostconditionMatchesPlanned(hostInterpolation, planned);
  return {
    index,
    status: "prepared",
    requestedParameter: curveInput.requestedParameter ?? curveInput.parameter,
    resolvedParameter: resolved.typeName,
    automation: resolved.automation,
    definition: resolved.definition,
    typeName: resolved.typeName,
    interpolationMethod: resolved.interpolationMethod,
    mode: curveInput.mode,
    inputRange: curveInput.range,
    range,
    removalRange,
    journal,
    planned,
    resolvedInputPoints,
    observed: null,
    simplifyThreshold: curveInput.simplifyThreshold,
    clampedCount,
    hostInterpolation,
    hostInterpolationPreflight: null,
    verification: null,
    rollback: null,
    warnings,
    timings: { preflightReadMs: 0, hostWriteMs: 0, verificationMs: 0, rollbackMs: 0 },
  };
}

async function verifyHostInterpolationPreconditions(
  capture: HostScope,
  plans: CurvePlan[]
): Promise<void> {
  for (const plan of plans) {
    if (plan.hostInterpolation === null) continue;
    try {
      plan.hostInterpolationPreflight = await preflightHostInterpolationPostcondition({
        postcondition: plan.hostInterpolation,
        readInterpolationMethod: () => capture.call(plan.automation, "getInterpolationMethod"),
        readValue: (blick) => capture.call(plan.automation, "get", [blick]),
      });
      const preflight = plan.hostInterpolationPreflight;
      if (preflight && typeof preflight.interpolationMethod === "string") {
        plan.interpolationMethod = preflight.interpolationMethod;
      }
    } catch (error) {
      throw withCurveFailure(error, plan.index, plan.typeName, "preflight");
    }
  }
}

function findOverlappingCurveRanges(
  plans: CurvePlan[]
): { previous: CurvePlan; current: CurvePlan } | null {
  const byParameter = new Map<string, CurvePlan[]>();
  for (const plan of plans) {
    const key = plan.typeName.toLowerCase();
    const ranges = byParameter.get(key) ?? [];
    ranges.push(plan);
    byParameter.set(key, ranges);
  }
  for (const ranges of byParameter.values()) {
    ranges.sort(
      (left, right) =>
        left.range.fromLocal - right.range.fromLocal || left.range.toLocal - right.range.toLocal
    );
    for (let index = 1; index < ranges.length; index += 1) {
      if (ranges[index].range.fromLocal <= ranges[index - 1].range.toLocal) {
        return { previous: ranges[index - 1], current: ranges[index] };
      }
    }
  }
  return null;
}

function pipePositionChecks(capture: HostScope, target: CurvePlanningTarget): CurvePositionChecks {
  return {
    time: () => ensureLiveMusicalContext(capture, target),
    note: (note) => verifyAnchoredNote(capture, target, note),
  };
}

async function resolveCurvePoints(
  checks: CurvePositionChecks,
  target: CurvePositionTarget,
  points: CurveInputPoint[],
  inputRange: CurveRange | Pick<BlickRange, "coordinate">
): Promise<ResolvedInputPoint[]> {
  const resolved: ResolvedInputPoint[] = [];
  for (const point of points) {
    if (point.kind === "blick") {
      const coordinate = ("coordinate" in inputRange ? inputRange.coordinate : undefined)
        ?? PARAMETER_CURVE_WRITE_POLICY.coordinate.default;
      const localBlick =
        coordinate === "absolute"
          ? point.blick - target.groupTimeOffsetBlick
          : point.blick;
      resolved.push({
        source: "blick",
        input: { blick: point.blick, coordinate },
        localBlick,
        absoluteBlick: localBlick + target.groupTimeOffsetBlick,
        value: point.value,
      });
      continue;
    }
    if (!target.contextOccurrence || !target.contextData) {
      throw codedError(
        "CONTEXT_REQUIRED",
        "semantic positions require a target from sv_snapshot_range"
      );
    }
    if (point.kind === "musical") {
      await checks.time();
      const musicalContext = requireMusicalContext(target.contextData);
      const absoluteBlick = musicalToBlick(
        point.musicalPosition,
        musicalContext.meterMarks,
        musicalContext.quarterBlick
      );
      resolved.push({
        source: "musicalPosition",
        input: { bar: point.musicalPosition.bar, beat: point.musicalPosition.beat },
        localBlick: absoluteBlick - target.groupTimeOffsetBlick,
        absoluteBlick,
        value: point.value,
      });
      continue;
    }
    if (point.kind === "rangeBoundary") {
      await checks.time();
      const boundaryKey = point.rangeBoundary === "start" ? "from" : "to";
      const absoluteBlick = target.contextData.range?.[boundaryKey]?.blick;
      if (!isSafeInteger(absoluteBlick)) {
        throw codedError("INVALID_CONTEXT", "range context has no usable boundary BLICK");
      }
      resolved.push({
        source: "rangeBoundary",
        input: point.rangeBoundary,
        localBlick: absoluteBlick - target.groupTimeOffsetBlick,
        absoluteBlick,
        value: point.value,
      });
      continue;
    }
    if (point.kind === "gap") {
      const after = findAnchorFingerprint(target, point.gap.afterNote);
      const before = findAnchorFingerprint(target, point.gap.beforeNote);
      if (after.indexInGroup + 1 !== before.indexInGroup) {
        throw codedError("INVALID_NOTE_GAP", "gap anchors must identify adjacent notes in order");
      }
      await checks.note(after);
      await checks.note(before);
      const gapStart = after.onsetBlick + after.durationBlick;
      const gapEnd = before.onsetBlick;
      if (gapEnd < gapStart) {
        throw codedError("INVALID_NOTE_GAP", "adjacent notes overlap and have no non-negative gap");
      }
      const localBase = resolveIntervalPosition(gapStart, gapEnd, point.gap.position, "gap");
      const absoluteBase = localBase + target.groupTimeOffsetBlick;
      if (point.gap.offset.unit !== "blick") await checks.time();
      const musicalContext = point.gap.offset.unit === "blick"
        ? { meterMarks: [], quarterBlick: 0 }
        : requireMusicalContext(target.contextData);
      const offsetBlick = resolveAnchorOffset(
        point.gap.offset,
        absoluteBase,
        musicalContext.meterMarks,
        musicalContext.quarterBlick
      );
      const localBlick = localBase + offsetBlick;
      resolved.push({
        source: "noteGap",
        input: point.gap,
        localBlick,
        absoluteBlick: localBlick + target.groupTimeOffsetBlick,
        value: point.value,
      });
      continue;
    }
    const fingerprint = findAnchorFingerprint(target, point.anchor.note);
    await checks.note(fingerprint);
    const localBase = resolveIntervalPosition(
      fingerprint.onsetBlick,
      fingerprint.onsetBlick + fingerprint.durationBlick,
      point.anchor.position,
      "note anchor"
    );
    const absoluteBase = localBase + target.groupTimeOffsetBlick;
    if (point.anchor.offset.unit !== "blick") await checks.time();
    const musicalContext = point.anchor.offset.unit === "blick"
      ? { meterMarks: [], quarterBlick: 0 }
      : requireMusicalContext(target.contextData);
    const offsetBlick = resolveAnchorOffset(
      point.anchor.offset,
      absoluteBase,
      musicalContext.meterMarks,
      musicalContext.quarterBlick
    );
    const localBlick = localBase + offsetBlick;
    resolved.push({
      source: "noteAnchor",
      input: point.anchor,
      localBlick,
      absoluteBlick: localBlick + target.groupTimeOffsetBlick,
      value: point.value,
    });
  }
  resolved.sort((left, right) => left.localBlick - right.localBlick);
  for (let index = 1; index < resolved.length; index += 1) {
    if (resolved[index].localBlick === resolved[index - 1].localBlick) {
      const error = codedError(
        "DUPLICATE_RESOLVED_POSITION",
        `multiple points resolve to local blick ${resolved[index].localBlick}`
      );
      (error as CurveError).resolvedPosition = {
        localBlick: resolved[index].localBlick,
        absoluteBlick: resolved[index].absoluteBlick,
      };
      throw error;
    }
  }
  return resolved;
}

// 锚点解析按组内 index。两种失败必须分开（§3.2 规则 5）：越界靠重试永远不会成功，
// 未捕获则需要重新捕获更宽的范围——合并成一个码会让模型分不清该怎么办。
function findAnchorFingerprint(
  target: CurvePositionTarget,
  noteIndex: number
): NoteFingerprintRecord {
  const occurrence = target.contextOccurrence;
  const fingerprints = occurrence?.noteFingerprints ?? [];
  const fingerprint = fingerprints.find((item) => item.indexInGroup === noteIndex);
  if (!fingerprint) {
    const groupNoteCount = occurrence?.groupNoteCount ?? fingerprints.length;
    if (noteIndex >= groupNoteCount) {
      throw codedError(
        "NOTE_INDEX_OUT_OF_RANGE",
        `note index ${noteIndex} is outside the note group`,
        { got: noteIndex, max: groupNoteCount - 1 }
      );
    }
    throw codedError(
      "NOTE_NOT_IN_CONTEXT",
      `note ${noteIndex} exists but was not captured in this occurrence`,
      { got: noteIndex }
    );
  }
  return fingerprint;
}

async function ensureLiveMusicalContext(
  capture: HostScope,
  target: CurvePlanningTarget
): Promise<void> {
  if (target.liveMusicalContextVerified) return;
  const timeAxis = await capture.call(target.roots.project, "getTimeAxis", [], {
    inferredType: "TimeAxis",
  });
  const contextData = target.contextData;
  if (!contextData) throw codedError("INVALID_CONTEXT", "musical context is unavailable");
  const quarterBlick = await capture.index("QUARTER");
  if (quarterBlick !== contextData.quarterBlick) {
    throw codedError("STALE_CONTEXT", "the musical timebase changed after snapshot");
  }
  // Capsule 仅封存实际依赖的时间映射；秒制曲线即使已编译成 BLICK 仍须校验 tempo。
  for (const [field, method, normalize] of [
    ["meterMarks", "getAllMeasureMarks", normalizeMeterMarks],
    ["tempoMarks", "getAllTempoMarks", normalizeTempoMarks],
  ] as const) {
    if (!contextData[field]) continue;
    const observed = normalize(await capture.call(timeAxis, method, [], {
      resultFormat: "typed-v2", resultShape: "array",
    }));
    if (!isDeepStrictEqual(observed, contextData[field])) {
      throw codedError("STALE_CONTEXT", `the ${field} map changed after snapshot`);
    }
  }
  target.liveMusicalContextVerified = true;
}

async function verifyAnchoredNote(
  capture: HostScope,
  target: CurvePlanningTarget,
  expected: NoteFingerprintRecord
): Promise<NoteFingerprintRecord> {
  // 缓存只省略对同一音符的重复宿主读取（按 indexInGroup 键），指纹比对每次调用都必须执行：
  // 若命中缓存即返回，同一 index 的第二份不同指纹会搭首份验证的车绕过比对（复审 R-P2）。
  target.anchorObservedByIndex ??= new Map();
  let observed = target.anchorObservedByIndex.get(expected.indexInGroup);
  if (!observed) {
    const note = await capture.call(target.group, "getNote", [expected.indexInGroup + 1], {
      inferredType: "Note",
    });
    if (!note?.__handle__) {
      throw codedError("STALE_CONTEXT", `anchored note ${expected.indexInGroup} no longer exists`);
    }
    observed = {
      indexInGroup: toExternalHostIndex(
        await capture.call(note, "getIndexInParent"),
        "Note.getIndexInParent"
      ),
      onsetBlick: await capture.call(note, "getOnset"),
      durationBlick: await capture.call(note, "getDuration"),
      pitch: await capture.call(note, "getPitch"),
      lyrics: await capture.call(note, "getLyrics"),
      phonemesOverride: await capture.call(note, "getPhonemes"),
      languageOverride: await capture.call(note, "getLanguageOverride"),
      detuneCents: await capture.call(note, "getDetune"),
    };
    target.anchorObservedByIndex.set(expected.indexInGroup, observed);
  }
  compareAnchoredNote(expected, observed);
  return observed;
}

function compareAnchoredNote(expected: NoteFingerprintRecord, observed: Pick<NoteFingerprintRecord,
  "indexInGroup" | "onsetBlick" | "durationBlick" | "pitch" | "lyrics" | "phonemesOverride" | "languageOverride" | "detuneCents"
>) {
  const comparableExpected = {
    indexInGroup: expected.indexInGroup,
    onsetBlick: expected.onsetBlick,
    durationBlick: expected.durationBlick,
    pitch: expected.pitch,
    lyrics: expected.lyrics,
    phonemesOverride: expected.phonemesOverride,
    languageOverride: expected.languageOverride,
    detuneCents: expected.detuneCents,
  };
  // 固定字段顺序，直连 JSON 对象的键顺序和 PIPE 不同。
  const comparableObserved = Object.fromEntries(Object.keys(comparableExpected).map((key) => [key, Object.getOwnPropertyDescriptor(observed, key)?.value]));
  if (JSON.stringify(comparableObserved) !== JSON.stringify(comparableExpected)) {
    const error = codedError(
      "STALE_CONTEXT",
      `anchored note ${expected.indexInGroup} changed after snapshot`
    );
    (error as CurveError).expectedFingerprint = comparableExpected;
    (error as CurveError).observedFingerprint = observed;
    throw error;
  }
  return observed;
}

function resolveIntervalPosition(
  startBlick: number,
  endBlick: number,
  position: RelativePosition,
  label: string
): number {
  if (position === "onset" || position === "start") return startBlick;
  if (position === "end") return endBlick;
  const ratio = position === "center" ? 0.5 : position.ratio;
  const fraction = numberToFraction(ratio, `${label} ratio`);
  const length = endBlick - startBlick;
  const numerator = length * fraction.numerator;
  if (!Number.isSafeInteger(numerator) || numerator % fraction.denominator !== 0) {
    throw codedError(
      "LOSSY_NOTE_ANCHOR",
      `${label} ratio ${ratio} cannot be represented exactly for interval ${length}`
    );
  }
  return startBlick + numerator / fraction.denominator;
}

function resolveAnchorOffset(
  offset: AnchorOffset,
  absoluteBase: number,
  meterMarks: MeterMark[],
  quarterBlick: number
): number {
  if (offset.unit === "blick") {
    if (!Number.isSafeInteger(offset.value)) {
      throw codedError("LOSSY_NOTE_ANCHOR", "blick offsets must be integers");
    }
    return offset.value;
  }
  let scale = quarterBlick;
  if (offset.unit === "beat") {
    let active = meterMarks[0];
    for (const mark of meterMarks) {
      if (mark.positionBlick <= absoluteBase) active = mark;
      else break;
    }
    scale = (quarterBlick * 4) / active.denominator;
  }
  const fraction = numberToFraction(offset.value, `${offset.unit} offset`);
  const numerator = fraction.numerator * scale;
  if (!Number.isSafeInteger(numerator) || numerator % fraction.denominator !== 0) {
    throw codedError(
      "LOSSY_NOTE_ANCHOR",
      `${offset.unit} offset ${offset.value} cannot be represented exactly in integer blicks`
    );
  }
  return numerator / fraction.denominator;
}

// 空操作判定必须精确：planned 与 journal 逐点 blick/value 全等（二者均按 blick 升序），
// 且未请求 simplify——simplify 即使在等值计划下也可能合法地删除控制点。
function curvePlanIsNoOp(plan: CurvePlan): boolean {
  if (plan.simplifyThreshold !== undefined) return false;
  if (plan.planned.length !== plan.journal.length) return false;
  return plan.planned.every(
    (point, index) =>
      point.blick === plan.journal[index].blick && point.value === plan.journal[index].value
  );
}

async function assertSharedTargetMutationConfirmed(
  capture: HostScope,
  resolved: ResolvedCurveTarget,
  requested: CurveTarget
): Promise<void> {
  assertCurveShareConfirmed(resolved, requested);
  resolved.projectTargetOccurrences = await scanTargetOccurrences(
    capture,
    resolved.roots.project,
    resolved.groupUuid
  );
  assertCurveShareConfirmed(resolved, requested);
}

function assertCurveShareConfirmed(resolved: CurveTransactionTarget, requested: CurveTarget): void {
  const confirmed = requested.allowSharedTargetMutation === true;
  if (!confirmed && resolved.sharedTargetOccurrences.length > 1) {
    const error = codedError(
      "SHARED_TARGET_REQUIRES_CONFIRMATION",
      "the target NoteGroup is referenced by multiple occurrences; set allowSharedTargetMutation:true to confirm that every reference may change"
    );
    (error as CurveError).sharedTargetOccurrences = resolved.sharedTargetOccurrences;
    throw error;
  }
  if (!confirmed && resolved.projectTargetOccurrences.length > 1) {
    const error = codedError(
      "SHARED_TARGET_REQUIRES_CONFIRMATION",
      "the target NoteGroup has multiple project occurrences; set allowSharedTargetMutation:true to confirm a project-wide edit"
    );
    (error as CurveError).projectTargetOccurrences = resolved.projectTargetOccurrences;
    throw error;
  }
}

export async function applyCurvePlan(capture: HostScope, plan: unknown): Promise<void> {
  const mutation = requireCurveMutationPlan(plan);
  await capture.call(mutation.automation, "remove", [
    mutation.removalRange.fromLocal,
    mutation.removalRange.toExclusive,
  ]);
  for (const point of mutation.planned) {
    await capture.call(mutation.automation, "add", [point.blick, point.value]);
  }
  if (mutation.simplifyThreshold !== undefined) {
    await capture.call(mutation.automation, "simplify", [
      mutation.range.fromLocal,
      mutation.range.toLocal,
      mutation.simplifyThreshold,
    ]);
  }
}

async function resolveAutomation(
  capture: HostScope,
  target: CurveTarget,
  parameter: string,
  context: ResolveTargetContext = {}
) {
  const resolvedTarget = await resolveCurveTarget(capture, target, context);
  // expectedGroupUuid 是读写共用的目标身份守卫：直连 target（无 contextId）在读取路径
  // 也必须校验，否则读端接受错误 UUID、写端 TARGET_CONFLICT，语义不一致（黑盒审计 F-02）。
  // 写路径的同一校验在 executeCurveTransaction 的 preflight 里。
  if (
    target.expectedGroupUuid !== undefined &&
    target.expectedGroupUuid !== resolvedTarget.groupUuid
  ) {
    throw codedError(
      "TARGET_CONFLICT",
      `expected group UUID ${target.expectedGroupUuid}, observed ${resolvedTarget.groupUuid}`
    );
  }
  // expectedNotes/expectedTimeOffsetBlick 与 expectedGroupUuid 同为读写共用守卫：读取路径也校验
  // 锚点音符与 reference 偏移未漂移，否则读端接受漂移、写端 STALE_CONTEXT，语义不一致。
  // 写路径的同一校验在 executeCurveTransaction。
  if (
    target.expectedTimeOffsetBlick !== undefined &&
    target.expectedTimeOffsetBlick !== resolvedTarget.groupTimeOffsetBlick
  ) {
    throw codedError(
      "STALE_CONTEXT",
      `the group reference moved after snapshot: expected timeOffsetBlick ${target.expectedTimeOffsetBlick}, observed ${resolvedTarget.groupTimeOffsetBlick}; re-snapshot and re-plan`
    );
  }
  if (target.expectedNotes) {
    for (const expected of target.expectedNotes) {
      await verifyAnchoredNote(capture, resolvedTarget, expected);
    }
  }
  const resolvedParameter = await resolveParameterName(capture, resolvedTarget, parameter);
  return {
    ...resolvedTarget,
    requestedParameter: parameter,
    resolvedParameter,
    ...(await resolveAutomationForTarget(capture, resolvedTarget, resolvedParameter)),
  };
}

export async function resolveParameterName(
  capture: HostScope,
  target: unknown,
  requestedParameter: string
): Promise<string> {
  const automationTarget = requireAutomationTarget(target);
  if (requestedParameter.toLowerCase().startsWith("vocalmode_")) {
    automationTarget.vocalModeParameterByLowercase ??= vocalModeParameterNames(
      await capture.call(automationTarget.reference, "getVoice", [], { resultFormat: "typed-v2" })
    );
  }
  return canonicalAutomationName(requestedParameter, automationTarget.vocalModeParameterByLowercase);
}

function vocalModeParameterNames(rawVoice: unknown): Map<string, string> {
  return new Map(getVocalModeNames(normalizeVoiceParameters(rawVoice)).map((name) => {
    const parameter = `vocalMode_${name}`;
    return [parameter.toLowerCase(), parameter];
  }));
}

function canonicalAutomationName(requested: string, vocalModes?: Map<string, string>): string {
  const lower = requested.toLowerCase();
  const builtin = BUILTIN_PARAMETER_BY_LOWERCASE.get(lower);
  if (builtin) return builtin;
  const name = vocalModes?.get(lower);
  if (name) return name;
  throw unknownParameterError(requested, lower.startsWith("vocalmode_") && vocalModes ? [...vocalModes.values()] : []);
}

function unknownParameterError(
  requestedParameter: string,
  vocalModeParameters: string[]
): CurveError {
  const available = [...BUILTIN_PARAMETER_BY_LOWERCASE.values(), ...vocalModeParameters];
  const error = codedError(
    "UNKNOWN_PARAMETER",
    `unknown Automation parameter "${requestedParameter}"; available parameters: ${available.join(", ")}`
  );
  (error as CurveError).requestedParameter = requestedParameter;
  (error as CurveError).availableParameters = available;
  return error;
}

function locateCurveTarget(target: CurveTarget, context: ResolveTargetContext) {
  let contextOccurrence: CurveOccurrence | null = null;
  let mutationScope: ResolvedMutationScope | null = null;
  let contextData: CurveContext | null = null;
  let trackIndex: number;
  let groupIndex: number;
  let expectedGroupUuid = target.expectedGroupUuid;
  if (target.contextId) {
    if (!context.scopeSource && !context.snapshotService) {
      throw codedError("CONTEXT_UNAVAILABLE", "range context resolution is not configured");
    }
    let source: ScopeSource;
    if (context.scopeSource) {
      source = context.scopeSource;
    } else {
      if (!context.snapshotService || !isSafeInteger(context.epoch)) {
        throw codedError("CONTEXT_UNAVAILABLE", "range context resolution is not configured");
      }
      source = {
        kind: "snapshot",
        stored: requireScopeStoreEntry(
          context.snapshotService.getContext(target.contextId, context.epoch)
        ),
      };
    }
    mutationScope = resolveMutationScope({
      source,
      occurrence: target.occurrence,
      expectedEpoch: context.epoch,
      requireCapturedNotes: false,
    });
    contextOccurrence = requireCurveOccurrence(mutationScope.occurrence);
    contextData = mutationScope.context as CurveContext;
    trackIndex = contextOccurrence.trackIndex;
    groupIndex = contextOccurrence.groupIndex;
    expectedGroupUuid ??= contextOccurrence.targetGroupUuid;
    if (
      mutationScope.sharedTargetOccurrences.length > 1
      && context.readOnly !== true
      && target.allowSharedTargetMutation !== true
    ) {
      const error = codedError(
        "SHARED_TARGET_REQUIRES_CONFIRMATION",
        "the target NoteGroup is referenced by multiple occurrences; set allowSharedTargetMutation:true to confirm that every reference may change"
      );
      (error as CurveError).sharedTargetOccurrences = mutationScope.sharedTargetOccurrences;
      throw error;
    }
  } else {
    if (!isNonNegativeSafeInteger(target.trackIndex) || !isNonNegativeSafeInteger(target.groupIndex)) {
      throw codedError("INVALID_TARGET", "direct curve target is incomplete");
    }
    trackIndex = target.trackIndex;
    groupIndex = target.groupIndex;
  }
  return { trackIndex, groupIndex, expectedGroupUuid, mutationScope, contextOccurrence, contextData };
}

async function resolveCurveTarget(
  capture: HostScope,
  target: CurveTarget,
  context: ResolveTargetContext = {}
): Promise<ResolvedCurveTarget> {
  const { trackIndex, groupIndex, expectedGroupUuid, mutationScope, contextOccurrence, contextData } = locateCurveTarget(target, context);
  const roots = await capture.roots();
  const trackCount = await capture.call(roots.project, "getNumTracks");
  if (trackIndex >= trackCount) {
    throw codedError(
      "TRACK_INDEX_OUT_OF_RANGE",
      `trackIndex ${trackIndex} is outside 0-${Math.max(0, trackCount - 1)} (native index ${trackIndex + 1})`
    );
  }
  const track = await capture.call(roots.project, "getTrack", [trackIndex + 1], {
    inferredType: "Track",
  });
  const groupCount = await capture.call(track, "getNumGroups");
  if (groupIndex >= groupCount) {
    throw codedError(
      "GROUP_INDEX_OUT_OF_RANGE",
      `groupIndex ${groupIndex} is outside 0-${Math.max(0, groupCount - 1)} (native index ${groupIndex + 1})`
    );
  }
  const reference = await capture.call(track, "getGroupReference", [groupIndex + 1], {
    inferredType: "NoteGroupReference",
  });
  if (await capture.call(reference, "isInstrumental")) {
    throw codedError("INVALID_TARGET", "instrumental groups have no parameter automation");
  }
  const group = await capture.call(reference, "getTarget", [], { inferredType: "NoteGroup" });
  const groupUuid = await capture.call(group, "getUUID");
  if (target.contextId && expectedGroupUuid !== undefined && expectedGroupUuid !== groupUuid) {
    throw codedError(
      target.contextId ? "STALE_CONTEXT" : "TARGET_CONFLICT",
      `expected group UUID ${expectedGroupUuid}, observed ${groupUuid}`
    );
  }
  const projectTargetOccurrences =
    context.readOnly === true && context.scanSharedTargets !== true
      ? []
      : await scanTargetOccurrences(capture, roots.project, groupUuid);
  const sharedTargetOccurrences = mutationScope?.sharedTargetOccurrences ?? [];
  const knownOccurrenceCount = Math.max(
    projectTargetOccurrences.length,
    sharedTargetOccurrences.length
  );
  if (
    knownOccurrenceCount > 1
    && context.readOnly !== true
    && target.allowSharedTargetMutation !== true
  ) {
    const error = codedError(
      "SHARED_TARGET_REQUIRES_CONFIRMATION",
      "the target NoteGroup has multiple project occurrences; set allowSharedTargetMutation:true to confirm a project-wide edit"
    );
    (error as CurveError).projectTargetOccurrences = projectTargetOccurrences;
    throw error;
  }
  return {
    roots,
    reference,
    group,
    groupOnsetBlick: await capture.call(reference, "getOnset"),
    // local → absolute 的真正偏移；getOnset 含首音符 onset，不能用。
    groupTimeOffsetBlick: await capture.call(reference, "getTimeOffset"),
    groupUuid,
    trackIndex,
    groupIndex,
    contextOccurrence,
    mutationScope,
    contextData,
    sharedTargetOccurrences,
    projectTargetOccurrences,
  };
}

async function resolveAutomationForTarget(
  capture: HostScope,
  target: AutomationTarget,
  parameter: string
): Promise<AutomationResolution> {
  const group = target.group;
  const automation = await capture.call(group, "getParameter", [parameter], {
    inferredType: "Automation",
  });
  if (!automation?.__handle__) {
    throw codedError("UNKNOWN_PARAMETER", `the host returned no Automation for "${parameter}"`);
  }
  const definition = await capture.call(automation, "getDefinition", [], {
    resultFormat: "typed-v2",
  });
  if (
    !definition ||
    !Array.isArray(definition.range) ||
    definition.range.length !== 2 ||
    !definition.range.every(Number.isFinite) ||
    typeof definition.typeName !== "string"
  ) {
    throw codedError(
      "HOST_DATA_INVALID",
      "Automation.getDefinition returned no usable typeName/range"
    );
  }
  const typeName = await capture.call(automation, "getType");
  assertAutomationType(parameter, typeName, definition);
  return {
    automation,
    definition,
    typeName,
    interpolationMethod: await capture.call(automation, "getInterpolationMethod"),
  };
}

function assertAutomationType(parameter: string, typeName: unknown, definition: CurveDefinition): void {
  if (
    typeof typeName !== "string" ||
    typeName.toLowerCase() !== parameter.toLowerCase() ||
    definition.typeName.toLowerCase() !== parameter.toLowerCase()
  ) {
    const error = codedError(
      "PARAMETER_RESOLUTION_MISMATCH",
      `requested Automation ${parameter}, but the host resolved getType=${String(typeName)} and definition.typeName=${definition.typeName}`
    );
    (error as CurveError).requestedParameter = parameter;
    (error as CurveError).observedTypeName = typeof typeName === "string" ? typeName : undefined;
    (error as CurveError).observedDefinitionTypeName = definition.typeName;
    throw error;
  }
}

function curveTooDense() {
  return codedError("CURVE_TOO_DENSE",
    `the range holds more than ${MAX_JOURNAL_POINTS} control points; narrow the range before patching`);
}

// 常见曲线一次 getAllPoints 后本地过滤，使耗时只与点数相关；超帧才按请求范围二分。
export async function readPointsInRange(
  capture: HostScope,
  automation: HostValue,
  range: unknown,
  { maxPoints }: { maxPoints: number }
) {
  const localRange = requireLocalRange(range);
  try {
    const raw = await capture.call(automation, "getAllPoints", [], {
      resultFormat: "typed-v2",
      resultShape: "array",
    });
    return limitPoints(
      normalizePoints(raw).filter(
        (point) => point.blick >= localRange.fromLocal && point.blick <= localRange.toLocal
      ),
      maxPoints
    );
  } catch (error) {
    if (!isRecord(error) || error.code !== "FRAME_TOO_LARGE") throw error;
    return readPointsChunked(capture, automation, localRange, { maxPoints });
  }
}

async function readPointsChunked(
  capture: HostScope,
  automation: HostValue,
  range: LocalRange,
  { maxPoints }: { maxPoints: number }
) {
  const points: CurvePoint[] = [];
  const windows: Array<{ from: number; to: number }> = [
    { from: range.fromLocal, to: range.toLocal },
  ];
  while (windows.length > 0) {
    const window = windows.pop();
    if (!window) continue;
    const { from: windowStart, to: windowEnd } = window;
    let raw;
    try {
      raw = await capture.call(automation, "getPoints", [windowStart, windowEnd], {
        resultFormat: "typed-v2",
        resultShape: "array",
      });
    } catch (error) {
      if (isRecord(error) && error.code === "FRAME_TOO_LARGE") {
        if (windowEnd - windowStart + 1 <= MIN_READ_WINDOW_BLICK) {
          throw codedError(
            "CURVE_TOO_DENSE",
            `curve density exceeds the pipe frame limit even within a ${MIN_READ_WINDOW_BLICK}-blick window`
          );
        }
        const midpoint = windowStart + Math.floor((windowEnd - windowStart) / 2);
        // 栈中先放右侧，保证弹出后仍按 blick 升序输出。
        windows.push({ from: midpoint + 1, to: windowEnd });
        windows.push({ from: windowStart, to: midpoint });
        continue;
      }
      throw error;
    }
    for (const point of normalizePoints(raw)) {
      if (points.length >= maxPoints) {
        return { points, truncated: true, nextFromBlick: point.blick };
      }
      points.push(point);
    }
  }
  return { points, truncated: false, nextFromBlick: null };
}

function limitPoints(points: CurvePoint[], maxPoints: number) {
  if (points.length <= maxPoints) {
    return { points, truncated: false, nextFromBlick: null };
  }
  return {
    points: points.slice(0, maxPoints),
    truncated: true,
    nextFromBlick: points[maxPoints].blick,
  };
}

export async function verifyCurve(
  capture: HostScope,
  automation: HostValue,
  planned: unknown,
  observed: unknown,
  definition: unknown,
  simplifyThreshold: number | undefined,
  observedTruncated: boolean,
  hostInterpolation: HostInterpolationPostcondition | null = null,
  hostInterpolationPreflight: Record<string, unknown> | null = null
): Promise<CompletedCurveVerification> {
  const plannedPoints = requireCurvePoints(planned);
  return formatCurveVerification(plannedPoints, requireCurvePoints(observed),
    curveValueTolerance(requireCurveDefinition(definition)), simplifyThreshold, observedTruncated, async () => {
      let maxDeviation = 0;
      for (const point of plannedPoints) {
        const value = await capture.call(automation, "get", [point.blick]);
        maxDeviation = Math.max(maxDeviation, Math.abs(value - point.value));
      }
      return maxDeviation;
    }, hostInterpolation, hostInterpolationPreflight, (blick) => capture.call(automation, "get", [blick]));
}

async function formatCurveVerification(
  plannedPoints: CurvePoint[], observedPoints: CurvePoint[], valueTolerance: number,
  simplifyThreshold: number | undefined, observedTruncated: boolean,
  sampleDeviation: () => number | Promise<number>,
  hostInterpolation: HostInterpolationPostcondition | null,
  hostInterpolationPreflight: Record<string, unknown> | null,
  readValue: (blick: number) => unknown | Promise<unknown>,
): Promise<CompletedCurveVerification> {
  // 读回被截断说明范围内点数远超计划，本身就是后置条件失败。
  if (observedTruncated) {
    return {
      attempted: true,
      passed: false,
      mode: simplifyThreshold === undefined ? "exact" : "tolerance_sampled",
      evidence: {
        observedPointCount: observedPoints.length,
        plannedPointCount: plannedPoints.length,
        observationTruncated: true,
      },
    };
  }
  if (simplifyThreshold === undefined) {
    const comparison = compareExactPoints(plannedPoints, observedPoints, valueTolerance);
    const verification: CompletedCurveVerification = {
      attempted: true,
      passed: comparison.firstMismatch === null,
      mode: "exact",
      evidence: {
        observedPointCount: observedPoints.length,
        plannedPointCount: plannedPoints.length,
        valueTolerance,
        maxValueDelta: comparison.maxValueDelta,
        ...(comparison.firstMismatch ? { firstMismatch: comparison.firstMismatch } : {}),
      },
    };
    return verifyHostInterpolationAfterWrite(
      verification,
      hostInterpolation,
      hostInterpolationPreflight,
      readValue
    );
  }
  // simplify 合法地移除控制点；验证退化为按计划点位置采样，偏差以 threshold 为界。
  // 官方契约保证 simplify 只删除点，因此读回点必须是计划点的子集；这也避免自行模拟
  // Linear/Cosine/Cubic 插值而产生错误的“已验证”结论。
  const maxDeviation = await sampleDeviation();
  const verification = compareSampledPoints(plannedPoints, observedPoints, simplifyThreshold, valueTolerance, maxDeviation);
  return verifyHostInterpolationAfterWrite(
    verification,
    hostInterpolation,
    hostInterpolationPreflight,
    readValue
  );
}

async function readAutomationSupportPoints(
  capture: HostScope,
  automation: HostValue,
  range: LocalRange,
  interpolationMethod: HostValue
): Promise<CurvePoint[]> {
  const supportCount = String(interpolationMethod).toLowerCase() === "cubic" ? 2 : 1;
  try {
    const raw = await capture.call(automation, "getAllPoints", [], {
      resultFormat: "typed-v2",
      resultShape: "array",
    });
    const allPoints = normalizePoints(raw);
    return [
      ...allPoints.filter((point) => point.blick < range.fromLocal).slice(-supportCount),
      ...allPoints.filter((point) => point.blick > range.toLocal).slice(0, supportCount),
    ];
  } catch (error) {
    // 大曲线的主区间读取已有分块回退；支撑点缺失由 planner 的 baseline 证据门禁如实拒绝，
    // 不能在这里猜测范围外插值值。
    if (isRecord(error) && error.code === "FRAME_TOO_LARGE") return [];
    throw error;
  }
}

async function verifyHostInterpolationAfterWrite(
  verification: CompletedCurveVerification,
  hostInterpolation: HostInterpolationPostcondition | null,
  hostInterpolationPreflight: Record<string, unknown> | null,
  readValue: (blick: number) => unknown | Promise<unknown>,
): Promise<CompletedCurveVerification> {
  if (!verification.passed || hostInterpolation === null) return verification;
  const hostEvidence = await verifyHostInterpolationPostcondition({
    postcondition: hostInterpolation,
    readValue,
  });
  if (!hostEvidence) return verification;
  return {
    ...verification,
    passed: hostEvidence.passed,
    evidence: {
      ...verification.evidence,
      hostInterpolation: {
        ...hostEvidence,
        ...(hostInterpolationPreflight ? { preflight: hostInterpolationPreflight } : {}),
      },
    },
  };
}

function curveValueTolerance(definition: CurveDefinition): number {
  const [minimum, maximum] = definition.range;
  return Math.max(
    MIN_VALUE_TOLERANCE,
    Math.abs(maximum - minimum) * RANGE_RELATIVE_TOLERANCE
  );
}

export async function rollbackCurve(
  capture: HostScope,
  automation: HostValue,
  range: unknown,
  journal: unknown,
  definition: unknown
): Promise<CurveRollback> {
  const localRange = requireLocalRange(range);
  const journalPoints = requireCurvePoints(journal);
  const curveDefinition = requireCurveDefinition(definition);
  const errors: Array<{ code: string; message: string }> = [];
  try {
    const removalRange = automationRemovalRange(localRange);
    await capture.call(automation, "remove", [removalRange.fromLocal, removalRange.toExclusive]);
  } catch (error) {
    if (isUnknownHostOutcomeError(error)) {
      return { verified: false, outcomeUnknown: true, error: rollbackError(error) };
    }
    errors.push(rollbackError(error));
  }
  // 单点补偿写失败不终止其余补偿；宿主超时/断开才放弃。
  for (const point of journalPoints) {
    try {
      await capture.call(automation, "add", [point.blick, point.value]);
    } catch (error) {
      if (isUnknownHostOutcomeError(error)) {
        return { verified: false, outcomeUnknown: true, error: rollbackError(error) };
      }
      errors.push(rollbackError(error));
    }
  }
  try {
    const observedRead = await readPointsInRange(capture, automation, localRange, {
      maxPoints: MAX_JOURNAL_POINTS,
    });
    const observed = observedRead.points;
    const valueTolerance = curveValueTolerance(curveDefinition);
    const verified =
      errors.length === 0
      && !observedRead.truncated
      && observed.length === journalPoints.length
      && journalPoints.every(
        (point, index) =>
          observed[index].blick === point.blick
          && Math.abs(observed[index].value - point.value) <= valueTolerance
      );
    return {
      verified,
      outcomeUnknown: false,
      ...(errors.length > 0 ? { error: errors[0], errors } : {}),
    };
  } catch (error) {
    return {
      verified: false,
      outcomeUnknown: isUnknownHostOutcomeError(error),
      error: rollbackError(error),
      ...(errors.length > 0 ? { errors } : {}),
    };
  }
}

async function closeBoundary(
  capture: HostScope,
  resolved: ResolvedCurveTarget,
  warnings: Warning[],
  onSuccess: () => void
): Promise<void> {
  try {
    await capture.call(resolved.roots.project, "newUndoRecord", []);
    onSuccess();
  } catch (error) {
    warnings.push({
      code: "UNDO_BOUNDARY_CLOSE_FAILED",
      message: error instanceof Error ? error.message : String(error),
    });
  }
}

function toLocalRange(range: BlickRange, groupOnsetBlick: number): LocalRange {
  const offset = range.coordinate === "absolute" ? groupOnsetBlick : 0;
  return { fromLocal: range.fromBlick - offset, toLocal: range.toBlick - offset };
}

async function resolveCurveRange(
  checks: CurvePositionChecks,
  target: CurvePositionTarget,
  range: CurveRange
): Promise<LocalRange> {
  if (range.kind !== "semantic") return toLocalRange(range, target.groupTimeOffsetBlick);
  if (!target.contextOccurrence || !target.contextData) {
    throw codedError("CONTEXT_REQUIRED", "semantic ranges require a target from sv_snapshot_range");
  }
  const [from] = await resolveCurvePoints(checks, target, [{ ...range.from, value: 0 }], {
    coordinate: "local",
  });
  const [to] = await resolveCurvePoints(checks, target, [{ ...range.to, value: 0 }], {
    coordinate: "local",
  });
  if (to.localBlick <= from.localBlick) {
    throw codedError(
      "INVALID_ARGUMENTS",
      "semantic range end must resolve after its start"
    );
  }
  return {
    fromLocal: from.localBlick,
    toLocal: to.localBlick,
    resolvedFrom: from,
    resolvedTo: to,
  };
}

function formatResolvedRange(inputRange: CurveRange, resolvedRange: LocalRange) {
  if (inputRange.kind === "semantic") {
    const resolvedFrom = resolvedRange.resolvedFrom;
    const resolvedTo = resolvedRange.resolvedTo;
    if (!resolvedFrom || !resolvedTo) {
      throw codedError("INVALID_CONTEXT", "semantic range resolution is incomplete");
    }
    return {
      coordinate: "semantic",
      from: {
        source: resolvedFrom.source,
        input: resolvedFrom.input,
        localBlick: resolvedFrom.localBlick,
        absoluteBlick: resolvedFrom.absoluteBlick,
      },
      to: {
        source: resolvedTo.source,
        input: resolvedTo.input,
        localBlick: resolvedTo.localBlick,
        absoluteBlick: resolvedTo.absoluteBlick,
      },
      localFromBlick: resolvedRange.fromLocal,
      localToBlick: resolvedRange.toLocal,
    };
  }
  return {
    coordinate: inputRange.coordinate,
    fromBlick: inputRange.fromBlick,
    toBlick: inputRange.toBlick,
    localFromBlick: resolvedRange.fromLocal,
    localToBlick: resolvedRange.toLocal,
  };
}

function normalizePoints(raw: unknown): CurvePoint[] {
  return (Array.isArray(raw) ? raw : [])
    .filter((entry) => Array.isArray(entry) && entry.length >= 2)
    .map((entry) => ({ blick: entry[0], value: entry[1] }))
    .filter((point) => Number.isFinite(point.blick) && Number.isFinite(point.value))
    .sort((a, b) => a.blick - b.blick);
}

function pointStats(points: CurvePoint[]) {
  if (points.length === 0) return { count: 0, min: null, max: null, mean: null };
  const values = points.map((point) => point.value);
  return {
    count: points.length,
    min: Math.min(...values),
    max: Math.max(...values),
    mean: values.reduce((sum, value) => sum + value, 0) / values.length,
  };
}

function formatBatchValidationFailure(
  request: unknown,
  error: unknown,
  { elapsedMs }: { elapsedMs: number }
) {
  const requestRecord = isRecord(request) ? request : {};
  const rawCurves = Array.isArray(requestRecord.curves) ? requestRecord.curves : [];
  const failure = failureEvidence(error, "validate", null);
  const targetRecord = isRecord(requestRecord.target) ? requestRecord.target : null;
  const target = targetRecord
    ? {
        ...(typeof targetRecord.contextId === "string"
          ? { contextId: targetRecord.contextId }
          : {}),
        ...(isSafeInteger(targetRecord.occurrence)
          ? { occurrence: targetRecord.occurrence }
          : {}),
        ...(isSafeInteger(targetRecord.trackIndex)
          ? { trackIndex: targetRecord.trackIndex }
          : {}),
        ...(isSafeInteger(targetRecord.groupIndex)
          ? { groupIndex: targetRecord.groupIndex }
          : {}),
        ...(typeof targetRecord.expectedGroupUuid === "string"
          ? { expectedGroupUuid: targetRecord.expectedGroupUuid }
          : {}),
      }
    : null;
  return {
    ok: false,
    status: "failed",
    effects: "none",
    atomicity: requestRecord.atomic === false ? "none" : "verified_compensation",
    indexBase: 0,
    target,
    curves: rawCurves.map((curve, index) => {
      const curveRecord = isRecord(curve) ? curve : {};
      const requestedParameter =
        typeof curveRecord.parameter === "string" ? curveRecord.parameter : null;
      return {
        parameter: requestedParameter,
        requestedParameter,
        resolvedParameter: null,
        status: failure.curveIndex === index ? "failed" : "not_attempted",
        ...(failure.curveIndex === index ? { error: failure } : {}),
      };
    }),
    clampedCount: 0,
    rollback: { attempted: false, verified: null, curves: [] },
    undo: undoEvidence(0),
    undoRecords: 0,
    undoLabel: typeof requestRecord.undoLabel === "string" ? requestRecord.undoLabel : null,
    undoLabelApplied: false,
    verification: {
      attempted: false,
      passed: null,
      verifiedCurves: 0,
      totalCurves: rawCurves.length,
    },
    error: failure,
    warnings: [],
    timings: {
      dispatcherQueueMs: null,
      validationMs: elapsedMs,
      coordinatorQueueMs: null,
      preflightReadMs: 0,
      hostWriteMs: 0,
      verificationMs: 0,
      rollbackMs: 0,
      operationMs: 0,
      serviceTotalMs: elapsedMs,
    },
  };
}

function formatBatchTransaction(
  transaction: CurveTransaction,
  input: BatchPatchInput
) {
  const plansByIndex = new Map(transaction.plans.map((plan) => [plan.index, plan]));
  const curves = input.curves.map((curve, index) =>
    formatBatchCurve(plansByIndex.get(index) ?? null, curve, index, transaction)
  );
  const verifiedPlans = transaction.plans.flatMap((plan) =>
    plan.verification?.attempted ? [{ plan, verification: plan.verification }] : []
  );
  const noChange = transaction.status === "no_change";
  const undo = noChange
    ? { boundaryCallsCompleted: 0, expectedUserUndoSteps: 0, automaticRollback: false }
    : undoEvidence(transaction.boundaryCalls, {
        automaticRollback: transaction.rollback.attempted,
      });
  const expectedUndoSteps = undo.expectedUserUndoSteps;
  return {
    ok: transaction.ok,
    status: transaction.status,
    effects: transaction.effects,
    atomicity: transaction.atomicity,
    indexBase: 0,
    target: {
      ...(input.target.contextId ? { contextId: input.target.contextId } : {}),
      ...(Number.isSafeInteger(input.target.occurrence)
        ? { occurrence: input.target.occurrence }
        : {}),
      ...(transaction.target
        ? {
            trackIndex: transaction.target.trackIndex,
            groupIndex: transaction.target.groupIndex,
          }
        : Number.isSafeInteger(input.target.trackIndex)
          ? { trackIndex: input.target.trackIndex, groupIndex: input.target.groupIndex }
          : {}),
      ...(input.target.expectedGroupUuid
        ? { expectedGroupUuid: input.target.expectedGroupUuid }
        : {}),
      ...(transaction.target ? { groupUuid: transaction.target.groupUuid } : {}),
      ...(transaction.target?.sharedTargetOccurrences?.length
        ? { sharedTargetOccurrences: transaction.target.sharedTargetOccurrences }
        : {}),
    },
    ...(transaction.target ? { targetUuid: transaction.target.groupUuid } : {}),
    curves,
    clampedCount: transaction.plans.reduce((sum, plan) => sum + plan.clampedCount, 0),
    rollback: transaction.rollback,
    undo,
    undoRecords: transaction.boundaryCalls === 0 ? 0 : expectedUndoSteps,
    undoLabel: input.undoLabel,
    undoLabelApplied: false,
    verification: {
      attempted: verifiedPlans.length > 0,
      passed:
        verifiedPlans.length === 0
          ? null
          : verifiedPlans.length === transaction.plans.length &&
            verifiedPlans.every((entry) => entry.verification.passed),
      verifiedCurves: verifiedPlans.filter((entry) => entry.verification.passed).length,
      totalCurves: input.curves.length,
    },
    ...(transaction.failure ? { error: transaction.failure } : {}),
    warnings: transaction.warnings,
    timings: transaction.timings,
  };
}

function externalizeBatchCurveDetails(
  response: ReturnType<typeof formatBatchTransaction>,
  {
    artifactStore,
    sessionId,
  }: { artifactStore: ArtifactStore | null; sessionId: string | null }
) {
  if (
    !response.ok ||
    !artifactStore ||
    !sessionId ||
    !Array.isArray(response.curves) ||
    Buffer.byteLength(JSON.stringify(response), "utf8") <= MAX_INLINE_BATCH_DETAIL_BYTES
  ) {
    return response;
  }
  try {
    const artifact = artifactStore.seal({
      kind: "curve-transaction-detail",
      schemaVersion: "1",
      sessionId,
      payload: {
        status: response.status,
        target: response.target,
        curves: response.curves,
      },
    });
      const statuses: Record<string, number> = {};
    let pointCount = 0;
    let verifiedCurves = 0;
    for (const curve of response.curves) {
      statuses[curve.status] = (statuses[curve.status] ?? 0) + 1;
      pointCount += curve.pointCount ?? 0;
      if (curve.verified === true) verifiedCurves += 1;
    }
    const { curves, ...summary } = response;
    return {
      ...summary,
      curveSummary: {
        total: curves.length,
        statuses,
        pointCount,
        verifiedCurves,
        clampedCount: response.clampedCount,
      },
      detailsOmitted: true,
      detailRef: artifactReference(artifact),
      warnings: [
        ...response.warnings,
        {
          code: "CURVE_DETAILS_EXTERNALIZED",
          message: `${curves.length} per-curve evidence records moved to detailRef; aggregate transaction, verification, Undo, and timing evidence remains inline.`,
        },
      ],
    };
  } catch (error) {
    // 写入结论已经成立；详情封存失败不能把已验证事务改判成失败或丢掉内联证据。
    return {
      ...response,
      warnings: [
        ...response.warnings,
        {
          code: "CURVE_DETAIL_ARTIFACT_UNAVAILABLE",
          message: error instanceof Error ? error.message : String(error),
        },
      ],
    };
  }
}

function formatBatchCurve(
  plan: CurvePlan | null,
  input: CurveInput,
  index: number,
  transaction: CurveTransaction
) {
  if (!plan) {
    const isFailure = transaction.failure?.curveIndex === index;
    return {
      parameter: input.parameter,
      requestedParameter: input.parameter,
      resolvedParameter: transaction.resolvedParameters[index] ?? null,
      status: isFailure ? "failed" : "not_attempted",
      ...(isFailure ? { error: transaction.failure } : {}),
    };
  }
  const output: Record<string, HostValue> = {
    parameter: plan.typeName,
    requestedParameter: plan.requestedParameter,
    resolvedParameter: plan.resolvedParameter,
    mode: plan.mode,
    status: plan.status,
    pointCount: (plan.observed ?? plan.planned).length,
    ...pointStatsCompact(plan.observed ?? plan.planned),
    clampedCount: plan.clampedCount,
    simplified: plan.simplifyThreshold !== undefined,
    verified: plan.verification?.passed ?? null,
    valueTolerance: plan.verification?.evidence?.valueTolerance ?? curveValueTolerance(plan.definition),
    timings: plan.timings,
  };
  // 单一形状（§10.6 规则 14）：证据字段恒定返回，不再由调用方选择档位。
  // 逐点明细不内联——它是唯一会随曲线长度无界增长的部分，按规则 10 归 Artifact。
  output.definition = plan.definition;
  output.interpolationMethod = plan.interpolationMethod;
  output.range = formatResolvedRange(plan.inputRange, plan.range);
  output.before = { pointCount: plan.journal.length, stats: pointStats(plan.journal) };
  output.planned = { pointCount: plan.planned.length, stats: pointStats(plan.planned) };
  output.after = plan.observed
    ? { pointCount: plan.observed.length, stats: pointStats(plan.observed) }
    : null;
  output.verification = plan.verification ?? { attempted: false, passed: null };
  if (plan.hostInterpolation !== null) {
    output.hostInterpolation = {
      required: true,
      preflight: plan.hostInterpolationPreflight ?? { attempted: false, passed: null },
    };
  }
  Object.assign(output, formatResolvedInputPositions(plan));
  if (plan.rollback) output.rollback = plan.rollback;
  return output;
}


function formatResolvedInputPositions(plan: CurvePlan) {
  if (!plan.resolvedInputPoints.some((point) => point.source !== "blick")) return {};
  return {
    resolvedPositions: plan.resolvedInputPoints.map((point) => ({
      source: point.source,
      input: point.input,
      localBlick: point.localBlick,
      absoluteBlick: point.absoluteBlick,
      value: point.value,
    })),
  };
}

function pointStatsCompact(points: CurvePoint[]) {
  const stats = pointStats(points);
  return { min: stats.min, max: stats.max, mean: stats.mean };
}

async function timed<T>(
  timings: TransactionTimings,
  key: keyof Pick<TransactionTimings, "preflightReadMs" | "hostWriteMs" | "verificationMs" | "rollbackMs">,
  now: () => number,
  task: () => T | Promise<T>
): Promise<T> {
  const startedAt = now();
  try {
    return await task();
  } finally {
    timings[key] += elapsed(startedAt, now());
  }
}

function withCurveFailure(
  error: unknown,
  curveIndex: number,
  parameter: unknown,
  phase: string
): CurveError {
  const wrapped = (error instanceof Error ? error : new Error(String(error))) as CurveError;
  wrapped.curveIndex = curveIndex;
  if (typeof parameter === "string") {
    wrapped.parameter = parameter;
    wrapped.requestedParameter = parameter;
  }
  wrapped.phase = phase;
  return wrapped;
}

function failureEvidence(
  error: unknown,
  fallbackPhase: string,
  fallbackCurveIndex: number | null
): FailureEvidence {
  const detail = isRecord(error) ? error : {};
  return {
    code: typeof detail.code === "string" ? detail.code : "HOST_CALL_FAILED",
    message: error instanceof Error ? error.message : String(error),
    phase: typeof detail.phase === "string" ? detail.phase : fallbackPhase,
    curveIndex: Number.isSafeInteger(detail.curveIndex)
      ? detail.curveIndex as number
      : fallbackCurveIndex,
    ...(typeof detail.parameter === "string" ? { parameter: detail.parameter } : {}),
    ...(typeof detail.requestedParameter === "string"
      ? { requestedParameter: detail.requestedParameter }
      : {}),
    ...(Array.isArray(detail.availableParameters)
      ? { availableParameters: detail.availableParameters }
      : {}),
    ...(typeof detail.observedTypeName === "string"
      ? { observedTypeName: detail.observedTypeName }
      : {}),
    ...(typeof detail.observedDefinitionTypeName === "string"
      ? { observedDefinitionTypeName: detail.observedDefinitionTypeName }
      : {}),
    ...(typeof detail.resolvedParameter === "string"
      ? { resolvedParameter: detail.resolvedParameter }
      : {}),
    ...(isRecord(detail.details) ? { details: detail.details } : {}),
    outcome: isUnknownHostOutcomeError(error) ? "unknown" : "unchanged",
  };
}

function normalizeGetRequest(request: unknown): GetCurveInput {
  if (!isRecord(request)) throw codedError("INVALID_ARGUMENTS", "request must be an object");
  const target = normalizeTarget(request.target);
  const parameter = normalizeParameter(request.parameter);
  if (request.range === undefined) {
    throw codedError(
      "INVALID_ARGUMENTS",
      "range is required; unbounded reads can exceed the 64 KiB pipe frame. Take group bounds from sv_snapshot_range."
    );
  }
  const range = normalizeRange(request.range);
  const maxPointsPolicy = PARAMETER_CURVE_READ_POLICY.maxPoints;
  const maxPoints = clampInteger(
    request.maxPoints,
    maxPointsPolicy.minimum,
    maxPointsPolicy.maximum,
    maxPointsPolicy.default
  );
  return { target, parameter, range, maxPoints };
}

function normalizeBatchPatchRequest(request: unknown): BatchPatchInput {
  if (!isRecord(request)) throw codedError("INVALID_ARGUMENTS", "request must be an object");
  const target = normalizeTarget(request.target);
  if (
    !Array.isArray(request.curves) ||
    request.curves.length < 1 ||
    request.curves.length > MAX_CURVE_OPERATIONS_PER_TRANSACTION
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `curves must contain between 1 and ${MAX_CURVE_OPERATIONS_PER_TRANSACTION} items`
    );
  }
  const curves = request.curves.map((curve, index) => {
    try {
      return normalizeCurveInput(curve);
    } catch (error) {
      throw withCurveFailure(error, index, curve?.parameter, "validate");
    }
  });
  if (request.atomic !== undefined && typeof request.atomic !== "boolean") {
    throw codedError("INVALID_ARGUMENTS", "atomic must be a boolean");
  }
  if (
    request.undoLabel !== undefined &&
    (typeof request.undoLabel !== "string" || request.undoLabel.length > 200)
  ) {
    throw codedError("INVALID_ARGUMENTS", "undoLabel must be a string of at most 200 characters");
  }
  return {
    target,
    curves,
    dryRun: dryRunFromAction(request.action),
    atomic: request.atomic !== false,
    undoLabel: request.undoLabel ?? null,
  };
}

export function normalizeCurveInput(request: unknown): CurveInput {
  if (!isRecord(request)) throw codedError("INVALID_ARGUMENTS", "curve must be an object");
  const allowedFields = new Set([
    "parameter",
    "mode",
    "range",
    "points",
    "amount",
    "simplifyThreshold",
    "hostInterpolation",
  ]);
  const unknownFields = Object.keys(request).filter((field) => !allowedFields.has(field));
  if (unknownFields.length > 0) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `curve contains unknown field: ${unknownFields.join(", ")}`
    );
  }
  const parameter = normalizeParameter(request.parameter);
  if (!isCurveMode(request.mode)) {
    throw codedError("INVALID_ARGUMENTS", "mode must be replace, add, or scale");
  }
  const mode = request.mode;
  const range = normalizeRange(request.range);
  let points: CurveInputPoint[] | null = null;
  let amount: number | null = null;
  if (mode === "replace") {
    const decodedPoints =
      isRecord(request.points) && request.points.encoding === "dense-table-v1"
        ? decodeDense(request.points)
        : request.points;
    if (!Array.isArray(decodedPoints)) {
      throw codedError(
        "INVALID_ARGUMENTS",
        "replace mode requires a points array or dense-table-v1 envelope"
      );
    }
    const maxPoints = PARAMETER_CURVE_WRITE_POLICY.points.maxItems;
    if (decodedPoints.length > maxPoints) {
      throw codedError("INVALID_ARGUMENTS", `points must contain at most ${maxPoints} items`);
    }
    points = decodedPoints.map((point, index) => normalizeCurvePoint(point, index));
  } else {
    if (!isFiniteNumber(request.amount)) {
      throw codedError("INVALID_ARGUMENTS", `${mode} mode requires a finite amount`);
    }
    amount = request.amount;
  }
  const simplifyThreshold = request.simplifyThreshold;
  if (
    simplifyThreshold !== undefined
    && (!isFiniteNumber(simplifyThreshold) || simplifyThreshold < 0)
  ) {
    throw codedError("INVALID_ARGUMENTS", "simplifyThreshold must be a non-negative number");
  }
  const hostInterpolation =
    request.hostInterpolation === undefined
      ? null
      : normalizeHostInterpolationPostcondition(request.hostInterpolation);
  if (hostInterpolation !== null && mode !== "replace") {
    throw codedError(
      "INVALID_ARGUMENTS",
      "hostInterpolation is only valid for a sealed pitchDelta replace curve"
    );
  }
  if (mode === "replace") {
    if (points === null) throw new Error("normalized replace curve has no points");
    return {
      parameter,
      mode,
      range,
      points,
      amount: null,
      simplifyThreshold,
      ...(hostInterpolation === null ? {} : { hostInterpolation }),
    };
  }
  if (amount === null) throw new Error("normalized curve transform has no amount");
  return {
    parameter,
    mode,
    range,
    points: null,
    amount,
    simplifyThreshold,
  };
}

function automationRemovalRange(range: LocalRange): RemovalRange {
  // Automation.remove 的上界是宿主右开区间；公共曲线范围保持闭区间。
  if (!Number.isSafeInteger(range.fromLocal) || !Number.isSafeInteger(range.toLocal)) {
    throw codedError("INVALID_ARGUMENTS", "Automation removal bounds must be safe integers");
  }
  if (range.toLocal >= Number.MAX_SAFE_INTEGER) {
    throw codedError(
      "AUTOMATION_REMOVE_RANGE_OVERFLOW",
      "the inclusive Automation range end cannot be converted to the host-exclusive endpoint"
    );
  }
  return { fromLocal: range.fromLocal, toExclusive: range.toLocal + 1 };
}

function normalizeCurvePoint(point: unknown, index: number | string): CurveInputPoint {
  if (!isRecord(point) || !isFiniteNumber(point.value)) {
    throw codedError("INVALID_ARGUMENTS", `points[${index}] must contain a finite value`);
  }
  const value = point.value;
  const allowedFields = new Set([
    "value",
    "blick",
    "anchor",
    "musicalPosition",
    "rangeBoundary",
    "gap",
  ]);
  const unknownFields = Object.keys(point).filter((field) => !allowedFields.has(field));
  if (unknownFields.length > 0) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `points[${index}] contains unknown field: ${unknownFields.join(", ")}`
    );
  }
  const positionFields = ["blick", "anchor", "musicalPosition", "rangeBoundary", "gap"]
    .filter((field) => point[field] !== undefined);
  if (positionFields.length !== 1) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `points[${index}] must specify exactly one position source`
    );
  }
  if (positionFields[0] === "blick") {
    if (!isSafeInteger(point.blick)) {
      throw codedError("INVALID_ARGUMENTS", `points[${index}].blick must be an integer`);
    }
    return { kind: "blick", blick: point.blick, value };
  }
  if (positionFields[0] === "musicalPosition") {
    if (isRecord(point.musicalPosition)) {
      assertKnownKeys(point.musicalPosition, ["bar", "beat"], `points[${index}].musicalPosition`);
      if (isRecord(point.musicalPosition.beat)) {
        assertKnownKeys(point.musicalPosition.beat, ["numerator", "denominator"], `points[${index}].musicalPosition.beat`);
      }
    }
    let musicalPosition: MusicalPoint;
    try {
      musicalPosition = normalizeMusicalPoint(
        point.musicalPosition,
        `points[${index}].musicalPosition`
      );
    } catch (error) {
      const detail = isRecord(error) ? error : {};
      throw codedError(
        typeof detail.code === "string" ? detail.code : "INVALID_ARGUMENTS",
        error instanceof Error ? error.message : String(error)
      );
    }
    return { kind: "musical", musicalPosition, value };
  }
  if (positionFields[0] === "rangeBoundary") {
    if (!isCurveRangeBoundary(point.rangeBoundary)) {
      throw codedError("INVALID_ARGUMENTS", `points[${index}].rangeBoundary must be start or end`);
    }
    return { kind: "rangeBoundary", rangeBoundary: point.rangeBoundary, value };
  }
  if (positionFields[0] === "gap") {
    return { kind: "gap", gap: normalizeNoteGap(point.gap, index), value };
  }
  return { kind: "anchor", anchor: normalizeNoteAnchor(point.anchor, index), value };
}

// Note/gap 语义位置的身份改为组内 index（§B2 步骤 7：只替换身份，不缩减坐标语义）。
// position/offset/ratio 的含义完全不变——变的只是"指哪个音符"的写法。
function normalizeNoteAnchor(anchor: unknown, index: number | string): NoteAnchor {
  const label = `points[${index}].anchor`;
  if (!isRecord(anchor) || !isNonNegativeSafeInteger(anchor.note)) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `${label}.note must be a non-negative note index in the group`
    );
  }
  assertKnownKeys(anchor, ["note", "position", "offset", ...(anchor.position === "ratio" ? ["ratio"] : [])], label);
  const position = normalizeRelativePosition(
    anchor.position === "ratio" ? { ratio: anchor.ratio } : anchor.position,
    label,
    NOTE_ANCHOR_FIXED_POSITIONS
  );
  const offset = normalizeAnchorOffset(anchor.offset, label);
  return { note: anchor.note, position, offset };
}

function normalizeNoteGap(gap: unknown, index: number | string): NoteGap {
  const label = `points[${index}].gap`;
  if (
    !isRecord(gap)
    || !isNonNegativeSafeInteger(gap.afterNote)
    || !isNonNegativeSafeInteger(gap.beforeNote)
    || gap.afterNote === gap.beforeNote
  ) {
    throw codedError("INVALID_ARGUMENTS", `${label} requires two distinct note indexes`);
  }
  assertKnownKeys(gap, ["afterNote", "beforeNote", "position", "offset", ...(gap.position === "ratio" ? ["ratio"] : [])], label);
  return {
    afterNote: gap.afterNote,
    beforeNote: gap.beforeNote,
    position: normalizeRelativePosition(
      gap.position === "ratio" ? { ratio: gap.ratio } : gap.position,
      label,
      NOTE_GAP_FIXED_POSITIONS
    ),
    offset: normalizeAnchorOffset(gap.offset, label),
  };
}

function normalizeRelativePosition(
  position: unknown,
  label: string,
  names: readonly string[]
): RelativePosition {
  if (typeof position === "string" && names.includes(position)) {
    return position as FixedPosition;
  }
  if (
    isRecord(position)
    && isFiniteNumber(position.ratio)
    && position.ratio >= 0
    && position.ratio <= 1
  ) {
    return { ratio: position.ratio };
  }
  throw codedError(
    "INVALID_ARGUMENTS",
    `${label}.position must be ${names.join(", ")}, or {ratio:0..1}`
  );
}

function normalizeAnchorOffset(offset: unknown, label: string): AnchorOffset {
  if (offset === undefined) return { unit: "blick", value: 0 };
  if (
    !isRecord(offset)
    || !isCurveOffsetUnit(offset.unit)
    || !isFiniteNumber(offset.value)
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `${label}.offset must be {unit:blick|quarter|beat,value:finite number}`
    );
  }
  assertKnownKeys(offset, ["unit", "value"], `${label}.offset`);
  return { unit: offset.unit, value: offset.value };
}

export function normalizeTarget(target: unknown): CurveTarget {
  const record = isRecord(target) ? target : null;
  if (record) {
    const identityFields = record.contextId !== undefined || record.occurrence !== undefined
      ? ["contextId", "occurrence"]
      : ["trackIndex", "groupIndex"];
    assertKnownKeys(record, [
      ...identityFields, "expectedGroupUuid", "expectedTimeOffsetBlick", "expectedNotes", "allowSharedTargetMutation",
    ], "target");
  }
  const expectedNotes = record ? normalizeExpectedNotes(record.expectedNotes) : undefined;
  if (
    record
    && record.expectedTimeOffsetBlick !== undefined
    && !isSafeInteger(record.expectedTimeOffsetBlick)
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      "target.expectedTimeOffsetBlick must be a safe integer (the occurrence timeOffsetBlick observed at snapshot time)"
    );
  }
  const expectedTimeOffsetBlick = record && isSafeInteger(record.expectedTimeOffsetBlick)
    ? record.expectedTimeOffsetBlick
    : undefined;
  if (record && (record.contextId !== undefined || record.occurrence !== undefined)) {
    if (
      typeof record.contextId !== "string"
      || record.contextId.length === 0
      || !isNonNegativeSafeInteger(record.occurrence)
    ) {
      throw codedError(
        "INVALID_ARGUMENTS",
        "context targets require a non-empty contextId and a non-negative occurrence ordinal"
      );
    }
    if (
      record.expectedGroupUuid !== undefined
      && (typeof record.expectedGroupUuid !== "string" || record.expectedGroupUuid.length === 0)
    ) {
      throw codedError("INVALID_ARGUMENTS", "target.expectedGroupUuid must be a non-empty string");
    }
    if (
      record.allowSharedTargetMutation !== undefined
      && typeof record.allowSharedTargetMutation !== "boolean"
    ) {
      throw codedError("INVALID_ARGUMENTS", "allowSharedTargetMutation must be a boolean");
    }
    return {
      contextId: record.contextId,
      occurrence: record.occurrence,
      allowSharedTargetMutation:
        record.allowSharedTargetMutation ?? SHARED_TARGET_CONFIRMATION_POLICY.default,
      ...(typeof record.expectedGroupUuid === "string"
        ? { expectedGroupUuid: record.expectedGroupUuid }
        : {}),
      ...(expectedTimeOffsetBlick !== undefined ? { expectedTimeOffsetBlick } : {}),
      ...(expectedNotes ? { expectedNotes } : {}),
    };
  }
  if (
    !record
    || !isNonNegativeSafeInteger(record.trackIndex)
    || !isNonNegativeSafeInteger(record.groupIndex)
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      "target must be {trackIndex, groupIndex} with non-negative integers (0-based)"
    );
  }
  if (
    record.expectedGroupUuid !== undefined
    && (typeof record.expectedGroupUuid !== "string" || record.expectedGroupUuid.length === 0)
  ) {
    throw codedError("INVALID_ARGUMENTS", "target.expectedGroupUuid must be a non-empty string");
  }
  if (
    record.allowSharedTargetMutation !== undefined
    && typeof record.allowSharedTargetMutation !== "boolean"
  ) {
    throw codedError("INVALID_ARGUMENTS", "allowSharedTargetMutation must be a boolean");
  }
  return {
    trackIndex: record.trackIndex,
    groupIndex: record.groupIndex,
    allowSharedTargetMutation:
      record.allowSharedTargetMutation ?? SHARED_TARGET_CONFIRMATION_POLICY.default,
    ...(typeof record.expectedGroupUuid === "string"
      ? { expectedGroupUuid: record.expectedGroupUuid }
      : {}),
    ...(expectedTimeOffsetBlick !== undefined ? { expectedTimeOffsetBlick } : {}),
    ...(expectedNotes ? { expectedNotes } : {}),
  };
}

function normalizeParameter(parameter: unknown): string {
  if (
    typeof parameter !== "string" ||
    parameter.length < 1 ||
    parameter.length > 200 ||
    parameter !== parameter.trim() ||
    /[\u0000-\u001f\u007f]/.test(parameter)
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      "parameter must be a non-empty Automation typeName without surrounding whitespace or control characters"
    );
  }
  return parameter;
}

function normalizeRange(range: unknown): CurveRange {
  if (isRecord(range)) {
    const semantic = range.from !== undefined || range.to !== undefined;
    assertKnownKeys(range, semantic ? ["from", "to"] : ["fromBlick", "toBlick", "coordinate"], "range");
  }
  if (isRecord(range) && (range.from !== undefined || range.to !== undefined)) {
    if (!isRecord(range.from) || !isRecord(range.to)) {
      throw codedError("INVALID_ARGUMENTS", "semantic range requires from and to position objects");
    }
    for (const [label, position] of [["from", range.from], ["to", range.to]] as const) {
      assertKnownKeys(position, ["blick", "anchor", "musicalPosition", "rangeBoundary", "gap"], `range.${label}`);
    }
    const from = normalizeCurvePoint({ ...range.from, value: 0 }, "range.from");
    const to = normalizeCurvePoint({ ...range.to, value: 0 }, "range.to");
    return {
      kind: "semantic",
      from: stripSyntheticValue(from),
      to: stripSyntheticValue(to),
    };
  }
  if (
    !isRecord(range)
    || !isSafeInteger(range.fromBlick)
    || !isSafeInteger(range.toBlick)
    || range.toBlick <= range.fromBlick
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      "range must be {fromBlick, toBlick, coordinate?} with integer toBlick > fromBlick"
    );
  }
  const coordinate = range.coordinate ?? PARAMETER_CURVE_WRITE_POLICY.coordinate.default;
  if (!isCurveCoordinate(coordinate)) {
    throw codedError("INVALID_ARGUMENTS", 'range.coordinate must be "local" or "absolute"');
  }
  return { kind: "blick", fromBlick: range.fromBlick, toBlick: range.toBlick, coordinate };
}

function stripSyntheticValue(point: CurveInputPoint): SemanticPosition {
  const { value, ...position } = point;
  return position;
}

function requireScopeStoreEntry(value: unknown): ScopeStoreEntry {
  if (
    !isRecord(value)
    || !isSafeInteger(value.epoch)
    || !isRecord(value.context)
    || value.context.kind !== "range"
    || !Array.isArray(value.context.occurrences)
  ) {
    throw codedError("INVALID_CONTEXT", "range context is incomplete");
  }
  return value as ScopeStoreEntry;
}

function requireCurveOccurrence(value: RangeOccurrence): CurveOccurrence {
  if (
    !isNonNegativeSafeInteger(value.trackIndex)
    || !isNonNegativeSafeInteger(value.groupIndex)
    || typeof value.targetGroupUuid !== "string"
    || value.targetGroupUuid.length === 0
  ) {
    throw codedError("INVALID_TARGET", "captured occurrence target is incomplete");
  }
  return value as CurveOccurrence;
}

function requireMusicalContext(
  value: CurveContext | null
): { meterMarks: MeterMark[]; quarterBlick: number } {
  if (
    !value
    || !Array.isArray(value.meterMarks)
    || !isSafeInteger(value.quarterBlick)
    || value.quarterBlick <= 0
  ) {
    throw codedError("INVALID_CONTEXT", "musical context is incomplete");
  }
  return { meterMarks: value.meterMarks, quarterBlick: value.quarterBlick };
}

function requireCurveInput(value: unknown): CurveInput {
  if (
    !isRecord(value)
    || typeof value.parameter !== "string"
    || (value.mode !== "replace" && value.mode !== "add" && value.mode !== "scale")
    || !isRecord(value.range)
  ) {
    throw codedError("INVALID_ARGUMENTS", "normalized curve input is incomplete");
  }
  if (value.mode === "replace" && !Array.isArray(value.points)) {
    throw codedError("INVALID_ARGUMENTS", "replace curve input has no points");
  }
  if (value.mode !== "replace" && typeof value.amount !== "number") {
    throw codedError("INVALID_ARGUMENTS", "curve transform input has no amount");
  }
  return value as CurveInput;
}

function requireAutomationTarget(value: unknown): AutomationTarget {
  if (!isAutomationTarget(value)) {
    throw codedError("INVALID_TARGET", "automation target is incomplete");
  }
  return value;
}

function requireCurvePlanningTarget(value: unknown): CurvePlanningTarget {
  if (!isCurvePlanningTarget(value)) {
    throw codedError("INVALID_TARGET", "resolved curve target is incomplete");
  }
  return value;
}

function requireResolvedCurveTarget(value: unknown): ResolvedCurveTarget {
  if (!isResolvedCurveTarget(value)) {
    throw codedError("INVALID_TARGET", "resolved curve target is incomplete");
  }
  return value;
}

function requireLocalRange(value: unknown): LocalRange {
  if (!isLocalRange(value)) {
    throw codedError("INVALID_ARGUMENTS", "resolved curve range is incomplete");
  }
  return value;
}

function requireCurvePoints(value: unknown): CurvePoint[] {
  if (
    !Array.isArray(value)
    || !value.every((point) =>
      isRecord(point)
      && typeof point.blick === "number"
      && typeof point.value === "number")
  ) {
    throw codedError("INVALID_ARGUMENTS", "curve points are incomplete");
  }
  return value as CurvePoint[];
}

function requireCurveDefinition(value: unknown): CurveDefinition {
  if (
    !isRecord(value)
    || typeof value.typeName !== "string"
    || !Array.isArray(value.range)
    || value.range.length !== 2
    || !value.range.every((entry) => typeof entry === "number")
  ) {
    throw codedError("HOST_DATA_INVALID", "curve definition is incomplete");
  }
  return value as CurveDefinition;
}

function requireCurveMutationPlan(value: unknown): CurveMutationPlan {
  if (!isRecord(value)) {
    throw codedError("INVALID_ARGUMENTS", "curve plan is incomplete");
  }
  return {
    automation: value.automation,
    removalRange: automationRemovalRange(requireLocalRange(value.range)),
    planned: requireCurvePoints(value.planned),
    range: requireLocalRange(value.range),
    ...(typeof value.simplifyThreshold === "number"
      ? { simplifyThreshold: value.simplifyThreshold }
      : {}),
  };
}

function isFiniteNumber(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

function isSafeInteger(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value);
}

function isNonNegativeSafeInteger(value: unknown): value is number {
  return isSafeInteger(value) && value >= 0;
}

function isCurveMode(value: unknown): value is CurveMode {
  return CURVE_EDIT_MODES.some((candidate) => candidate === value);
}

function isCurveCoordinate(value: unknown): value is CurveCoordinate {
  return CURVE_COORDINATES.some((candidate) => candidate === value);
}

function isCurveRangeBoundary(value: unknown): value is CurveRangeBoundary {
  return CURVE_RANGE_BOUNDARIES.some((candidate) => candidate === value);
}

function isCurveOffsetUnit(value: unknown): value is CurveOffsetUnit {
  return CURVE_OFFSET_UNITS.some((candidate) => candidate === value);
}

function isAutomationTarget(value: unknown): value is AutomationTarget {
  return isRecord(value)
    && "roots" in value
    && "reference" in value
    && "group" in value
    && typeof value.groupTimeOffsetBlick === "number";
}

function isCurvePlanningTarget(value: unknown): value is CurvePlanningTarget {
  return isRecord(value)
    && isAutomationTarget(value)
    && typeof value.groupOnsetBlick === "number"
    && typeof value.groupUuid === "string";
}

function isResolvedCurveTarget(value: unknown): value is ResolvedCurveTarget {
  return isRecord(value)
    && isCurvePlanningTarget(value)
    && typeof value.trackIndex === "number"
    && typeof value.groupIndex === "number"
    && Array.isArray(value.sharedTargetOccurrences)
    && Array.isArray(value.projectTargetOccurrences);
}

function isLocalRange(value: unknown): value is LocalRange {
  return isRecord(value)
    && typeof value.fromLocal === "number"
    && typeof value.toLocal === "number";
}

function clampInteger(
  value: unknown,
  minimum: number,
  maximum: number,
  fallback: number
): number {
  if (value === undefined) return fallback;
  if (!isSafeInteger(value) || value < minimum || value > maximum) {
    throw codedError("INVALID_ARGUMENTS", `integer must be between ${minimum} and ${maximum}`);
  }
  return value;
}
