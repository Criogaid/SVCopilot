import {
  COMPUTED_PITCH_SAMPLING_FIELDS,
  getStoredComputedPitch,
} from "../../context/musical-range.js";
import { codedError, type CodedError } from "../../foundation/coded-error.js";
import { isRecord } from "../../contracts/value-shape.js";
import { assertKnownKeys } from "../../contracts/assert-known-keys.js";
import { ServiceTiming } from "../../foundation/service-timing.js";
import { resolveMutationScope } from "../../context/scope-source.js";
import { dryRunFromAction } from "../../execution/mutation-action.js";
import { checkedInteger, checkedNumber } from "../../foundation/request-number.js";
import type {
  RangeOccurrence,
  ResolvedMutationScope,
  ScopeStoreEntry,
} from "../../context/scope-source.js";
import { DirectHostSession, type DirectLease } from "../../host/direct/direct-session.js";
import { assertPitchOffsets, capturePitchEdit, requirePitchOccurrence } from "../pitch/pitch-control-capture.js";
import { PitchControlPatchService } from "../pitch/pitch-control-patch.js";
import type { SnapshotEntry } from "../../context/snapshot.js";

// sv_bake_computed_pitch —— 把宿主 computed pitch 显式固化为一条 SVCopilot 自有的
// PitchControlCurve（主计划 P1-C Phase 4）。
//
// 安全契约：
// - 覆盖不足 / 全 null / 空数组 / 采样身份不匹配一律零写入（INSUFFICIENT_COMPUTED_PITCH）。
//   全 null 绝不解释为零音高、已完成或可 bake 数据。
// - 写面复用 sv_patch_pitch_controls 事务核（预检 / 一个 Undo / 读回 / 逆序补偿），本模块
//   只负责"算"与"编排"，不重实现事务。一次调用 = 一个事务，不用循环伪装。
// - 坐标换算：computed pitch 是绝对(sounding) MIDI，curve 需要 group-relative semitone
//   （groupRelative = absolute - pitchOffsetSemitone）；frame 绝对 BLICK 转 group-local
//   （local = absolute - timeOffsetBlick）。anchor 取首个有效帧，points 相对 anchor。
// - 确定性简化（Ramer-Douglas-Peucker）：保留端点与有效区间边界，拟合误差 ≤ tolerance，
//   不用固定 BLICK 间隔遍历巨大范围；报告 maxFitError 与 coverage。
// - 既有 pitchDelta 默认保留（preserve）。clear 需要 PitchControl + Automation 跨类型
//   journal/Undo/rollback，本版显式拒绝（PITCH_DELTA_CLEAR_UNSUPPORTED）而不是静默忽略。

export const BAKE_STRATEGIES = Object.freeze(
  ["preserve_existing", "replace_owned", "replace_explicit"] as const
);
export const BAKE_PITCH_DELTA_HANDLINGS = Object.freeze(["preserve"] as const);
export const BAKE_COMPUTED_PITCH_REQUEST_POLICY = Object.freeze({
  strategyDefault: BAKE_STRATEGIES[0],
  coverageThreshold: Object.freeze({ minimum: 0.01, maximum: 1, default: 0.8 }),
  toleranceSemitone: Object.freeze({ minimum: 0.001, maximum: 2, default: 0.05 }),
  maxPoints: Object.freeze({ minimum: 8, maximum: 400, default: 400 }),
  pitchDeltaHandlingDefault: BAKE_PITCH_DELTA_HANDLINGS[0],
});

const PROVENANCE = Object.freeze({
  baker: "deterministic_computed_pitch_bake",
  simplification: "ramer_douglas_peucker_bounded",
  hostWriteSurfaces: Object.freeze(["pitchControl"]),
  perception: "human_only",
});

type BakeStrategy = (typeof BAKE_STRATEGIES)[number];
type PitchDeltaHandling = (typeof BAKE_PITCH_DELTA_HANDLINGS)[number];
type ServiceTimings = ReturnType<ServiceTiming["finish"]>;

interface BakeSampling {
  startBlick: number;
  intervalBlick: number;
  frames: number;
}

interface ExplicitTarget {
  controlId: string;
  expectedFingerprint: string;
}

interface OwnedTarget {
  controlId: string;
  fingerprint: string;
}

interface BakeInput {
  contextId: string;
  occurrence?: number;
  sampling: BakeSampling | null;
  strategy: BakeStrategy;
  explicitTargets: ExplicitTarget[];
  coverageThreshold: number;
  toleranceSemitone: number;
  maxPoints: number;
  pitchDeltaHandling: PitchDeltaHandling;
  allowSharedTargetMutation: boolean;
  dryRun: boolean;
}

interface ComputedPitchSeries {
  startBlick: number;
  intervalBlick: number;
  frames: number;
  values: Array<number | null>;
}

interface BakeOccurrence extends RangeOccurrence {
  trackIndex: number;
  groupIndex: number;
  targetGroupUuid: string;
  pitchOffsetSemitone?: number;
  pitchControlGroupFingerprint?: string;
}

type BakeStored = SnapshotEntry & ScopeStoreEntry & {
  contextId: string;
  context: SnapshotEntry["context"] & ScopeStoreEntry["context"] & {
    pitchControlsByOccurrence?: Record<number, unknown>;
  };
};

interface BakeLoaded {
  stored: BakeStored;
  occurrence: BakeOccurrence;
  occurrenceOrdinal: number;
  series: ComputedPitchSeries;
  samplingSource: "live" | "snapshot";
  groupFingerprint: string | null;
}

interface BakeHostCall {
  handle?: unknown;
  method?: unknown;
  args?: unknown;
  resultFormat?: unknown;
  resultShape?: unknown;
  resultLength?: unknown;
}

interface BakeHost {
  epoch(): number;
  roots(): Promise<Record<string, unknown>>;
  call(request: BakeHostCall): Promise<unknown>;
}

interface BakeSession {
  withExclusive<T>(callback: (host: BakeHost) => T | Promise<T>): Promise<T>;
  getStatus?: () => Record<string, unknown>;
}

interface BakeSnapshotService {
  getContext(contextId: string, epoch: number): SnapshotEntry;
}

interface PatchResult extends Record<string, unknown> {
  ok: boolean;
  status: string;
  effects: unknown;
  operations: unknown;
  undo: unknown;
  verification: unknown;
  rollback: unknown;
  error?: unknown;
  warnings?: unknown[];
}

interface BakePatchService {
  patch(request: Record<string, unknown>): Promise<PatchResult>;
}

interface BakeServiceOptions {
  now?: () => number;
  sleepFn?: unknown;
}

interface BakeFrame {
  localBlick: number;
  groupRelativeSemitone: number;
}

interface CurvePoint {
  timeFromAnchorBlick: number;
  pitchFromAnchorSemitone: number;
}

interface BakeCurve {
  kind: "curve";
  anchorPositionBlick: number;
  anchorPitchSemitone: number;
  points: CurvePoint[];
  generator: "sv_bake_computed_pitch";
}

type BakeOperation =
  | { op: "delete"; controlId: string; expectedFingerprint: string }
  | { op: "add"; control: BakeCurve };

interface BakePlan {
  operations: BakeOperation[];
  curve: BakeCurve;
  evidence: {
    totalFrames: number;
    finiteFrames: number;
    nullFrames: number;
    coverage: number;
    threshold: number;
  };
  fitError: { maxSemitone: number; toleranceSemitone: number };
  pointCount: number;
  modifiedRange: {
    localFromBlick: number;
    localToBlick: number;
    absoluteFromBlick: number;
    absoluteToBlick: number;
  };
}

export class BakeComputedPitchService {
  readonly session: BakeSession | DirectHostSession;
  readonly snapshotService: BakeSnapshotService;
  readonly patchService: BakePatchService;
  readonly now: () => number;
  readonly sleep: unknown;

  constructor(
    session: BakeSession | DirectHostSession,
    snapshotService: BakeSnapshotService,
    patchService: BakePatchService,
    { now = () => Date.now(), sleepFn }: BakeServiceOptions = {}
  ) {
    this.session = session;
    this.snapshotService = snapshotService;
    this.patchService = patchService;
    this.now = now;
    this.sleep = sleepFn;
  }

  async bake(request: unknown = {}) {
    const timer = new ServiceTiming({ now: this.now, phaseNames: ["loadMs", "simplifyMs"] });
    const input = normalizeBakeRequest(request);
    timer.requestCoordinator();
    if (this.session instanceof DirectHostSession && input.sampling) {
      const patch = this.patchService;
      if (!(patch instanceof PitchControlPatchService)) throw new TypeError("Direct bake requires the pitch-control transaction service");
      const sampling = input.sampling;
      return this.session.withExclusive((lease) => this.bakeLiveDirect(lease, input, sampling, patch, timer));
    }
    const loaded = await timer.measure("loadMs", () => this._load(input));
    return this.bakeLoaded(loaded, input, timer, (request) => this.patchService.patch(request));
  }

  private async bakeLiveDirect(
    lease: DirectLease, input: BakeInput, sampling: BakeSampling, patch: PitchControlPatchService, timer: ServiceTiming,
  ) {
    timer.acquiredCoordinator();
    const epoch = lease.epoch();
    const stored = asBakeStored(this.snapshotService.getContext(input.contextId, epoch));
    const { occurrence, occurrenceOrdinal } = resolveBakeScope(stored, input.occurrence, epoch);
    const { trackIndex, groupIndex, targetGroupUuid } = requirePitchOccurrence(occurrence);
    const capture = await timer.measure("loadMs", () => capturePitchEdit(lease, epoch, {
      path: { trackIndex, groupIndex }, expectedUuid: targetGroupUuid, indices: [], sampling,
      ...(input.dryRun ? { sampleOnly: true } : {}),
    }));
    assertPitchOffsets(bakeExpectedOffsets(occurrence), capture.data.group);
    const loaded: BakeLoaded = {
      stored, occurrence, occurrenceOrdinal, samplingSource: "live",
      groupFingerprint: occurrence.pitchControlGroupFingerprint ?? null,
      series: { ...sampling, values: capture.data.sampled ?? [] },
    };
    return this.bakeLoaded(loaded, input, timer, (request) => patch.commitPrepared(lease, request, capture));
  }

  private async bakeLoaded(loaded: BakeLoaded, input: BakeInput, timer: ServiceTiming,
    commit: (request: Record<string, unknown>) => Promise<PatchResult>,
  ) {
    const plan = await timer.measure("simplifyMs", async () => buildBakePlan(loaded, input));
    if (input.dryRun) {
      return formatBakeResponse(loaded, input, plan, null, timer.finish());
    }
    // 写面：把整个 operation 集合一次提交给事务核（一个 Undo、读回、补偿），不用循环伪装。
    const patchResult = await commit({
      contextId: input.contextId,
      occurrence: loaded.occurrenceOrdinal,
      target: {
        ...(loaded.occurrence.targetGroupUuid ? { expectedGroupUuid: loaded.occurrence.targetGroupUuid } : {}),
        ...(loaded.groupFingerprint ? { expectedPitchControlFingerprint: loaded.groupFingerprint } : {}),
        ...bakeExpectedOffsets(loaded.occurrence),
        allowSharedTargetMutation: input.allowSharedTargetMutation === true,
      },
      operations: plan.operations,
      action: "commit",
      atomic: true,
    });
    return formatBakeResponse(loaded, input, plan, patchResult, timer.finish());
  }

  async _load(input: BakeInput): Promise<BakeLoaded> {
    // 采样来源：显式 sampling → 现场读；否则继承 snapshot 捕获的 computed pitch。
    const liveSampling = input.sampling;
    if (liveSampling && !(this.session instanceof DirectHostSession)) {
      return this.session.withExclusive(async (host) => {
        const stored = asBakeStored(
          this.snapshotService.getContext(input.contextId, host.epoch())
        );
        const mutationScope = resolveBakeScope(stored, input.occurrence, host.epoch());
        const occurrence = mutationScope.occurrence;
        const series = await readLiveComputedPitch(host, occurrence, liveSampling);
        return {
          stored,
          occurrence,
          occurrenceOrdinal: mutationScope.occurrenceOrdinal,
          series,
          samplingSource: "live",
          groupFingerprint: occurrence.pitchControlGroupFingerprint ?? null,
        };
      });
    }
    // 继承路径不需要持锁：stored context 已有 computed pitch 与 occurrence 指纹。
    const statusEpoch = this.session.getStatus?.().epoch;
    const epoch = typeof statusEpoch === "number" ? statusEpoch : 0;
    const stored = asBakeStored(this.snapshotService.getContext(input.contextId, epoch));
    const mutationScope = resolveBakeScope(stored, input.occurrence, epoch);
    const occurrence = mutationScope.occurrence;
    const series: ComputedPitchSeries | null = getStoredComputedPitch(
      stored,
      mutationScope.occurrenceOrdinal
    );
    if (!series) {
      throw codedError(
        "COMPUTED_PITCH_NOT_CAPTURED",
        'the occurrence has no stored computed pitch; re-run sv_snapshot_range with include ["computedPitch"], or pass explicit sampling'
      );
    }
    return {
      stored,
      occurrence,
      occurrenceOrdinal: mutationScope.occurrenceOrdinal,
      series,
      samplingSource: "snapshot",
      groupFingerprint: occurrence.pitchControlGroupFingerprint ?? null,
    };
  }
}

function bakeExpectedOffsets(occurrence: BakeOccurrence) {
  return {
    expectedTimeOffsetBlick: occurrence.timeOffsetBlick ?? 0,
    ...(Number.isFinite(occurrence.pitchOffsetSemitone)
      ? { expectedPitchOffsetSemitone: occurrence.pitchOffsetSemitone }
      : {}),
  };
}

function resolveBakeScope(
  stored: BakeStored,
  requestedOrdinal: number | undefined,
  epoch: number
): ResolvedMutationScope & { occurrence: BakeOccurrence } {
  const mutationScope = resolveMutationScope({
    source: { kind: "snapshot", stored },
    occurrence: requestedOrdinal,
    expectedEpoch: epoch,
    requireCapturedNotes: false,
  });
  if (
    typeof mutationScope.occurrence.targetGroupUuid !== "string" ||
    mutationScope.occurrence.targetGroupUuid.length === 0
  ) {
    throw codedError("INVALID_TARGET", "instrumental occurrences cannot be baked");
  }
  return mutationScope as ResolvedMutationScope & { occurrence: BakeOccurrence };
}

async function readLiveComputedPitch(
  host: BakeHost,
  occurrence: BakeOccurrence,
  sampling: BakeSampling
): Promise<ComputedPitchSeries> {
  const roots = await host.roots();
  // 需要 reference handle：computed pitch 是对 occurrence reference 采样的。
  const track = await host.call({
    handle: roots.project,
    method: "getTrack",
    args: [occurrence.trackIndex + 1],
  });
  const reference = await host.call({
    handle: track,
    method: "getGroupReference",
    args: [occurrence.groupIndex + 1],
  });
  const raw = await host.call({
    handle: roots.sv,
    method: "getComputedPitchForGroup",
    args: [reference, sampling.startBlick, sampling.intervalBlick, sampling.frames],
    resultFormat: "typed-v2",
    resultShape: "array",
    resultLength: sampling.frames,
  });
  const values = (Array.isArray(raw) ? raw : []).map((value): number | null =>
    typeof value === "number" && Number.isFinite(value) ? value : null
  );
  return {
    startBlick: sampling.startBlick,
    intervalBlick: sampling.intervalBlick,
    frames: sampling.frames,
    values,
  };
}

// ---------- 计划：覆盖校验 + 坐标换算 + RDP 简化 ----------

function buildBakePlan(loaded: BakeLoaded, input: BakeInput): BakePlan {
  const { occurrence, series } = loaded;
  const values = Array.isArray(series.values) ? series.values : [];
  const totalFrames = values.length;
  const finiteIndices: number[] = [];
  for (let index = 0; index < totalFrames; index += 1) {
    if (typeof values[index] === "number" && Number.isFinite(values[index])) {
      finiteIndices.push(index);
    }
  }
  const finiteFrames = finiteIndices.length;
  const nullFrames = totalFrames - finiteFrames;
  const coverage = totalFrames === 0 ? 0 : finiteFrames / totalFrames;
  const evidence = {
    totalFrames,
    finiteFrames,
    nullFrames,
    coverage,
    threshold: input.coverageThreshold,
  };
  if (totalFrames === 0 || finiteFrames === 0 || coverage < input.coverageThreshold) {
    const error = codedError(
      "INSUFFICIENT_COMPUTED_PITCH",
      `computed pitch coverage ${(coverage * 100).toFixed(1)}% is below the ${(input.coverageThreshold * 100).toFixed(0)}% threshold (finite ${finiteFrames}/${totalFrames}); wait for processing and re-snapshot, or widen sampling — nothing was written`
    );
    error.details = evidence;
    (error as CodedError & { insufficientData: boolean }).insufficientData = true;
    throw error;
  }

  const timeOffset = occurrence.timeOffsetBlick ?? 0;
  const pitchOffset = occurrence.pitchOffsetSemitone ?? 0;
  // 有效区间：[firstFinite, lastFinite]。anchor 取首个有效帧（group-local / group-relative）。
  const firstIndex = finiteIndices[0];
  const lastIndex = finiteIndices[finiteIndices.length - 1];
  const frames = finiteIndices.map((index) => ({
    localBlick: series.startBlick + index * series.intervalBlick - timeOffset,
    groupRelativeSemitone: requireFiniteSeriesValue(values[index]) - pitchOffset,
  }));
  const anchorLocalBlick = frames[0].localBlick;
  const anchorSemitone = frames[0].groupRelativeSemitone;

  // RDP 简化（tolerance 内），保留端点；输出相对 anchor 的有序点。
  const simplified = rdpSimplify(frames, input.toleranceSemitone, input.maxPoints);
  const points = simplified.map((frame) => ({
    timeFromAnchorBlick: frame.localBlick - anchorLocalBlick,
    pitchFromAnchorSemitone: frame.groupRelativeSemitone - anchorSemitone,
  }));
  // 拟合误差：简化曲线在每个有效帧处的最大偏差（semitone）。
  const maxFitError = computeMaxFitError(frames, anchorLocalBlick, anchorSemitone, points);

  const curve: BakeCurve = {
    kind: "curve",
    anchorPositionBlick: anchorLocalBlick,
    anchorPitchSemitone: anchorSemitone,
    points,
    generator: "sv_bake_computed_pitch",
  };
  const operations: BakeOperation[] = [];
  // 策略决定删除面；add 永远在最后。
  if (input.strategy === "replace_owned") {
    for (const target of resolveOwnedTargets(loaded, anchorLocalBlick, frames)) {
      operations.push({ op: "delete", controlId: target.controlId, expectedFingerprint: target.fingerprint });
    }
  } else if (input.strategy === "replace_explicit") {
    for (const target of input.explicitTargets) {
      operations.push({ op: "delete", controlId: target.controlId, expectedFingerprint: target.expectedFingerprint });
    }
  }
  operations.push({ op: "add", control: curve });

  return {
    operations,
    curve,
    evidence,
    fitError: { maxSemitone: maxFitError, toleranceSemitone: input.toleranceSemitone },
    pointCount: points.length,
    modifiedRange: {
      localFromBlick: anchorLocalBlick,
      localToBlick: frames[frames.length - 1].localBlick,
      absoluteFromBlick: series.startBlick + firstIndex * series.intervalBlick,
      absoluteToBlick: series.startBlick + lastIndex * series.intervalBlick,
    },
  };
}

// replace_owned：删除 bake 范围内（anchor 落在有效区间）的 SVCopilot 自有 control。
// 依据 stored context 的 ownership；事务核对每个 expectedFingerprint 对活宿主重新校验。
function resolveOwnedTargets(
  loaded: BakeLoaded,
  fromBlick: number,
  toBlickFrames: BakeFrame[]
): OwnedTarget[] {
  const toBlick = toBlickFrames[toBlickFrames.length - 1].localBlick;
  const stored = loaded.stored;
  const byOccurrence = stored?.context?.pitchControlsByOccurrence;
  if (!byOccurrence || !Object.hasOwn(byOccurrence, loaded.occurrenceOrdinal)) {
    throw codedError(
      "PITCH_CONTROLS_NOT_CAPTURED",
      'replace_owned needs the snapshot to capture pitch controls; re-run sv_snapshot_range with include ["pitchControls","computedPitch"]'
    );
  }
  const rawList = byOccurrence[loaded.occurrenceOrdinal];
  const list = Array.isArray(rawList) ? rawList : [];
  return list
    .filter(isOwnedPitchControl)
    .filter((control) => {
      const position = control.kind === "curve"
        ? control.anchor?.groupLocalBlick
        : control.position?.groupLocalBlick;
      return typeof position === "number"
        && Number.isSafeInteger(position)
        && position >= fromBlick
        && position <= toBlick;
    })
    .map((control) => ({ controlId: control.controlId, fingerprint: control.fingerprint }));
}

// Ramer-Douglas-Peucker（迭代实现，避免深递归）。点数预算不能改变调用者要求的容差。
function rdpSimplify(frames: BakeFrame[], tolerance: number, maxPoints: number): BakeFrame[] {
  const kept = rdp(frames, tolerance);
  if (kept.length > maxPoints) {
    const error = codedError(
      "BAKE_POINT_BUDGET_EXCEEDED",
      `the requested ${tolerance}-semitone fit needs ${kept.length} points, exceeding maxPoints ${maxPoints}; increase maxPoints or toleranceSemitone — nothing was written`
    );
    error.details = {
      requiredPoints: kept.length,
      maxPoints,
      toleranceSemitone: tolerance,
    };
    throw error;
  }
  return kept;
}

function rdp(points: BakeFrame[], epsilon: number): BakeFrame[] {
  if (points.length <= 2) return [...points];
  const keep = new Array(points.length).fill(false);
  keep[0] = keep[points.length - 1] = true;
  const stack: Array<[number, number]> = [[0, points.length - 1]];
  while (stack.length > 0) {
    const range = stack.pop();
    if (!range) continue;
    const [start, end] = range;
    if (end <= start + 1) continue;
    const a = points[start];
    const b = points[end];
    let maxDistance = -1;
    let maxIndex = -1;
    for (let index = start + 1; index < end; index += 1) {
      const distance = perpendicularDistance(points[index], a, b);
      if (distance > maxDistance) {
        maxDistance = distance;
        maxIndex = index;
      }
    }
    if (maxDistance > epsilon) {
      keep[maxIndex] = true;
      stack.push([start, maxIndex]);
      stack.push([maxIndex, end]);
    }
  }
  return points.filter((_, index) => keep[index]);
}

// 点到直线（anchor 时间-音高平面）的垂直距离；时间量纲大，用参数化投影而非欧氏距离，
// 只比较音高偏差（semitone），与 tolerance 同量纲。
function perpendicularDistance(point: BakeFrame, a: BakeFrame, b: BakeFrame): number {
  const spanTime = b.localBlick - a.localBlick;
  if (spanTime === 0) return Math.abs(point.groupRelativeSemitone - a.groupRelativeSemitone);
  const t = (point.localBlick - a.localBlick) / spanTime;
  const interpolated = a.groupRelativeSemitone + t * (b.groupRelativeSemitone - a.groupRelativeSemitone);
  return Math.abs(point.groupRelativeSemitone - interpolated);
}

function computeMaxFitError(
  frames: BakeFrame[],
  anchorLocalBlick: number,
  anchorSemitone: number,
  points: CurvePoint[]
): number {
  let maxError = 0;
  for (const frame of frames) {
    const fitted = evaluateCurve(points, frame.localBlick - anchorLocalBlick) + anchorSemitone;
    maxError = Math.max(maxError, Math.abs(fitted - frame.groupRelativeSemitone));
  }
  return maxError;
}

// 线性插值求 anchor 相对时间 t 处的曲线值（相对 anchor 音高）。读模型端只用于拟合误差报告。
function evaluateCurve(points: CurvePoint[], timeFromAnchor: number): number {
  if (points.length === 0) return 0;
  if (timeFromAnchor <= points[0].timeFromAnchorBlick) return points[0].pitchFromAnchorSemitone;
  const last = points[points.length - 1];
  if (timeFromAnchor >= last.timeFromAnchorBlick) return last.pitchFromAnchorSemitone;
  for (let index = 1; index < points.length; index += 1) {
    const current = points[index];
    if (timeFromAnchor === current.timeFromAnchorBlick) return current.pitchFromAnchorSemitone;
    if (timeFromAnchor < current.timeFromAnchorBlick) {
      const previous = points[index - 1];
      const span = current.timeFromAnchorBlick - previous.timeFromAnchorBlick;
      const t = (timeFromAnchor - previous.timeFromAnchorBlick) / span;
      return previous.pitchFromAnchorSemitone + t * (current.pitchFromAnchorSemitone - previous.pitchFromAnchorSemitone);
    }
  }
  return last.pitchFromAnchorSemitone;
}

// ---------- 响应组装 ----------

function formatBakeResponse(
  loaded: BakeLoaded,
  input: BakeInput,
  plan: BakePlan,
  patchResult: PatchResult | null,
  timings: ServiceTimings
) {
  const sharedTargetOccurrences = loaded.occurrence.sharedTargetOccurrences ?? [];
  const base = {
    contextId: loaded.stored.contextId,
    occurrence: {
      occurrence: loaded.occurrenceOrdinal,
      trackIndex: loaded.occurrence.trackIndex,
      groupIndex: loaded.occurrence.groupIndex,
      targetGroupUuid: loaded.occurrence.targetGroupUuid,
      timeOffsetBlick: loaded.occurrence.timeOffsetBlick ?? 0,
      pitchOffsetSemitone: loaded.occurrence.pitchOffsetSemitone ?? 0,
      sharedTargetOccurrences,
    },
    sourceSampling: {
      source: loaded.samplingSource,
      startBlick: loaded.series.startBlick,
      intervalBlick: loaded.series.intervalBlick,
      frames: loaded.series.frames,
    },
    coverage: plan.evidence.coverage,
    finiteFrames: plan.evidence.finiteFrames,
    nullFrames: plan.evidence.nullFrames,
    totalFrames: plan.evidence.totalFrames,
    coverageThreshold: input.coverageThreshold,
    fitError: plan.fitError,
    strategy: input.strategy,
    pitchDeltaHandling: input.pitchDeltaHandling,
    bakedCurve: {
      anchorPositionBlick: plan.curve.anchorPositionBlick,
      anchorPitchSemitone: plan.curve.anchorPitchSemitone,
      pointCount: plan.pointCount,
    },
    modifiedRange: plan.modifiedRange,
    provenance: PROVENANCE,
    timings,
  };
  if (input.dryRun || patchResult === null) {
    return {
      ok: true,
      status: "dry_run",
      effects: "none",
      ...base,
      plannedOperations: plan.operations.map((operation) => ({
        op: operation.op,
        ...(operation.op === "add" ? { kind: "curve", pointCount: operation.control.points.length } : { controlId: operation.controlId }),
      })),
      review: {
        requiresHumanAudition: true,
        requiresSharedTargetConfirmation: sharedTargetOccurrences.length > 1,
        checklist: [
          "This bakes the host's computed pitch into ONE new svcopilot-owned curve; the host may still be recomputing (see coverage).",
          "Existing pitchDelta automation is preserved; the baked curve and pitchDelta both affect pitch — audit for double-counting if pitchDelta drove the computed pitch.",
          "Commit the identical request with action commit to write inside one Undo with read-back and reverse compensation.",
          "Musical quality is human-only; audition the result.",
        ],
      },
      warnings: [],
    };
  }
  // commit：如实透出事务核结果（effects/undo/verification/rollback），不重复包装。
  return {
    ok: patchResult.ok,
    status: patchResult.status,
    effects: patchResult.effects,
    ...base,
    operations: patchResult.operations,
    undo: patchResult.undo,
    verification: patchResult.verification,
    rollback: patchResult.rollback,
    ...(patchResult.error ? { error: patchResult.error } : {}),
    warnings: patchResult.warnings ?? [],
  };
}

// ---------- 请求校验 ----------

function normalizeBakeRequest(request: unknown): BakeInput {
  if (!isRecord(request)) throw codedError("INVALID_ARGUMENTS", "request must be an object");
  assertKnownKeys(
    request,
    [
      "contextId",
      "occurrence",
      "sampling",
      "strategy",
      "explicitTargets",
      "coverageThreshold",
      "toleranceSemitone",
      "maxPoints",
      "pitchDeltaHandling",
      "allowSharedTargetMutation",
      "action",
    ],
    "request"
  );
  if (typeof request.contextId !== "string" || !request.contextId) {
    throw codedError("INVALID_ARGUMENTS", "contextId is required; take it from sv_snapshot_range");
  }
  const occurrence = request.occurrence;
  if (occurrence !== undefined && !isNonNegativeSafeInteger(occurrence)) {
    throw codedError(
      "INVALID_ARGUMENTS",
      "occurrence must be a non-negative occurrence ordinal when provided"
    );
  }
  const rawStrategy =
    request.strategy ?? BAKE_COMPUTED_PITCH_REQUEST_POLICY.strategyDefault;
  if (!isBakeStrategy(rawStrategy)) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `strategy must be one of ${BAKE_STRATEGIES.join(", ")}`
    );
  }
  const strategy = rawStrategy;
  let explicitTargets: ExplicitTarget[] = [];
  if (strategy === "replace_explicit") {
    if (!Array.isArray(request.explicitTargets) || request.explicitTargets.length === 0) {
      throw codedError(
        "INVALID_ARGUMENTS",
        "replace_explicit requires a non-empty explicitTargets array of caller-confirmed controls"
      );
    }
    explicitTargets = request.explicitTargets.map((target, index) => {
      const label = `explicitTargets[${index}]`;
      if (!isRecord(target) || typeof target.controlId !== "string" || !target.controlId) {
        throw codedError("INVALID_ARGUMENTS", `${label}.controlId must be a non-empty string`);
      }
      if (typeof target.expectedFingerprint !== "string" || !target.expectedFingerprint) {
        throw codedError("INVALID_ARGUMENTS", `${label}.expectedFingerprint must be a non-empty string`);
      }
      return { controlId: target.controlId, expectedFingerprint: target.expectedFingerprint };
    });
  }
  const rawPitchDeltaHandling =
    request.pitchDeltaHandling ?? BAKE_COMPUTED_PITCH_REQUEST_POLICY.pitchDeltaHandlingDefault;
  if (rawPitchDeltaHandling === "clear") {
    throw codedError(
      "PITCH_DELTA_CLEAR_UNSUPPORTED",
      "clearing pitchDelta requires a cross-type (PitchControl + Automation) journal/Undo/rollback, which this version does not implement; use pitchDeltaHandling:\"preserve\" (the default)"
    );
  }
  if (!isPitchDeltaHandling(rawPitchDeltaHandling)) {
    throw codedError("INVALID_ARGUMENTS", "pitchDeltaHandling must be preserve");
  }
  const pitchDeltaHandling = rawPitchDeltaHandling;
  let sampling: BakeSampling | null = null;
  if (request.sampling !== undefined) {
    if (!isRecord(request.sampling)) {
      throw codedError("INVALID_ARGUMENTS", "sampling must be an object");
    }
    assertKnownKeys(request.sampling, COMPUTED_PITCH_SAMPLING_FIELDS, "sampling");
    const startBlick = requireNonNegativeSafeInteger(
      request.sampling.startBlick,
      "sampling.startBlick"
    );
    const intervalBlick = requireNonNegativeSafeInteger(
      request.sampling.intervalBlick,
      "sampling.intervalBlick"
    );
    const frames = requireNonNegativeSafeInteger(
      request.sampling.frames,
      "sampling.frames"
    );
    if (frames < 1 || intervalBlick < 1) {
      throw codedError(
        "INVALID_ARGUMENTS",
        "sampling.frames and sampling.intervalBlick must be >= 1"
      );
    }
    sampling = { startBlick, intervalBlick, frames };
  }
  return {
    contextId: request.contextId,
    occurrence,
    sampling,
    strategy,
    explicitTargets,
    coverageThreshold: checkedNumber(
      request.coverageThreshold,
      BAKE_COMPUTED_PITCH_REQUEST_POLICY.coverageThreshold.minimum,
      BAKE_COMPUTED_PITCH_REQUEST_POLICY.coverageThreshold.maximum,
      BAKE_COMPUTED_PITCH_REQUEST_POLICY.coverageThreshold.default,
      "coverageThreshold"
    ),
    toleranceSemitone: checkedNumber(
      request.toleranceSemitone,
      BAKE_COMPUTED_PITCH_REQUEST_POLICY.toleranceSemitone.minimum,
      BAKE_COMPUTED_PITCH_REQUEST_POLICY.toleranceSemitone.maximum,
      BAKE_COMPUTED_PITCH_REQUEST_POLICY.toleranceSemitone.default,
      "toleranceSemitone"
    ),
    maxPoints: checkedInteger(
      request.maxPoints,
      BAKE_COMPUTED_PITCH_REQUEST_POLICY.maxPoints.minimum,
      BAKE_COMPUTED_PITCH_REQUEST_POLICY.maxPoints.maximum,
      BAKE_COMPUTED_PITCH_REQUEST_POLICY.maxPoints.default,
      "maxPoints"
    ),
    pitchDeltaHandling,
    allowSharedTargetMutation: request.allowSharedTargetMutation === true,
    dryRun: dryRunFromAction(request.action),
  };
}

function asBakeStored(stored: SnapshotEntry): BakeStored {
  return stored as BakeStored;
}

function isBakeStrategy(value: unknown): value is BakeStrategy {
  return BAKE_STRATEGIES.some((candidate) => candidate === value);
}

function isPitchDeltaHandling(value: unknown): value is PitchDeltaHandling {
  return BAKE_PITCH_DELTA_HANDLINGS.some((candidate) => candidate === value);
}

function isNonNegativeSafeInteger(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value) && value >= 0;
}

function requireNonNegativeSafeInteger(value: unknown, label: string): number {
  if (!isNonNegativeSafeInteger(value)) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `${label} must be a non-negative safe integer`
    );
  }
  return value;
}

function requireFiniteSeriesValue(value: number | null): number {
  if (value === null) {
    throw codedError("INSUFFICIENT_COMPUTED_PITCH", "computed pitch frame is not finite");
  }
  return value;
}

function isOwnedPitchControl(value: unknown): value is {
  kind: string;
  anchor?: { groupLocalBlick?: number };
  position?: { groupLocalBlick?: number };
  ownership?: { owner?: string };
  controlId: string;
  fingerprint: string;
} {
  if (!isRecord(value) || !isRecord(value.ownership)) return false;
  if (value.ownership.owner !== "svcopilot") return false;
  return typeof value.controlId === "string" && typeof value.fingerprint === "string";
}
