import { canonicalHashHex } from "../../foundation/canonical-json.js";
import { inspectComputedPitchSeries } from "./computed-pitch-provenance.js";
import { decodeDense, encodeDense } from "../../foundation/dense-codec.js";
import type { Artifact, ArtifactStore } from "../../artifacts/artifact-store.js";
import { planReference } from "../../artifacts/artifact-store.js";
import { buildPlanArtifact } from "../../execution/plan-reference.js";
import { buildApplyEnvelope, planSealError, sealApplyEnvelope } from "../../execution/plan-envelope.js";
import { blickAtSeconds } from "../../foundation/musical-time.js";
import { getStoredComputedPitch } from "../../context/musical-range.js";
import { MAX_CURVE_OPERATIONS_PER_TRANSACTION } from "./parameter-curve.js";
import {
  unknownContextError,
  type SnapshotEntry,
  type SnapshotStore,
} from "../../context/snapshot.js";
import {
  resolveMutationScope,
  type RangeOccurrence,
  type ResolvedMutationScope,
  type ScopeStoreEntry,
} from "../../context/scope-source.js";
import { PITCH_DELTA_LIMIT_CENT } from "./techniques/model.js";
import {
  captureRemediation,
  createCapturedAutomationBaseline,
  evaluateCapturedAutomation,
  type CapturedAutomationBaseline,
} from "./techniques/automation-baseline.js";
import {
  buildHostInterpolationAdaptiveMidpoints,
  buildHostInterpolationPostcondition,
} from "./techniques/host-interpolation.js";
import {
  sameTechniqueSeconds as sameSeconds,
  TECHNIQUE_CENT_QUANTUM,
  TECHNIQUE_SECOND_QUANTUM,
} from "./techniques/numeric-policy.js";
import {
  buildUniformSecondsGrid,
  splitFiniteRuns,
  type FiniteRun,
  type ReadyUniformSecondsGrid,
} from "./techniques/time-grid.js";
import type { TempoMark } from "../../foundation/musical-time.js";
import { codedError } from "../../foundation/coded-error.js";
import { checkedInteger, checkedNumber } from "../../foundation/request-number.js";
import { isRecord } from "../../contracts/value-shape.js";

export const PITCH_CORRECTION_REQUEST_POLICY = Object.freeze({
  evidence: Object.freeze({
    minimumCoverage: Object.freeze({ minimum: 0, maximum: 1, default: 0.8 }),
    minimumRunFrames: Object.freeze({ minimum: 1, maximum: 1000, default: 3 }),
  }),
  regularization: Object.freeze({
    smoothnessLambda: Object.freeze({ minimum: 0, maximum: 100, default: 0.4 }),
    magnitudeMu: Object.freeze({ minimum: 0.000001, maximum: 100, default: 0.01 }),
    maxAbsCorrectionCent: Object.freeze({
      minimum: 0.000001,
      maximum: PITCH_DELTA_LIMIT_CENT,
      default: 50,
    }),
  }),
});

export const PITCH_CORRECTION_DEFAULTS = Object.freeze({
  evidence: Object.freeze({
    minimumCoverage: PITCH_CORRECTION_REQUEST_POLICY.evidence.minimumCoverage.default,
    minimumRunFrames: PITCH_CORRECTION_REQUEST_POLICY.evidence.minimumRunFrames.default,
  }),
  regularization: Object.freeze({
    smoothnessLambda: PITCH_CORRECTION_REQUEST_POLICY.regularization.smoothnessLambda.default,
    magnitudeMu: PITCH_CORRECTION_REQUEST_POLICY.regularization.magnitudeMu.default,
    maxAbsCorrectionCent:
      PITCH_CORRECTION_REQUEST_POLICY.regularization.maxAbsCorrectionCent.default,
  }),
});

export const PITCH_CORRECTION_POLICY = Object.freeze({
  version: "pitch-correction-policy-v1",
  minimumWriteAbsCent: 0.01,
  maxSlopeCentPerSecond: 1200,
  maxTotalPoints: 4000,
  maxPointsPerCurve: 2000,
  basis: "synthetic_corpus_v1_requires_live_host_calibration",
});

const CORRECTION_TARGET_SCHEMA_VERSION = 2;
const CORRECTION_DENSE_SCHEMA_VERSION = "1";
const MAX_CURVES_PER_PLAN = MAX_CURVE_OPERATIONS_PER_TRANSACTION;

const CORRECTION_CURVE_PROFILE = Object.freeze({
  schemaVersion: CORRECTION_DENSE_SCHEMA_VERSION,
  kind: "pitch-correction-automation-points",
  maxRows: PITCH_CORRECTION_POLICY.maxPointsPerCurve,
  columns: Object.freeze([
    Object.freeze({ name: "blick", unit: "blick", type: "integer", encoding: "delta" }),
    Object.freeze({
      name: "value",
      unit: "cent",
      type: "number",
      encoding: "qint",
      scale: TECHNIQUE_CENT_QUANTUM,
      maxError: TECHNIQUE_CENT_QUANTUM / 2,
    }),
  ]),
});

type NullableNumber = number | null;

interface EvidenceOptions {
  minimumCoverage: number;
  minimumRunFrames: number;
}

interface RegularizationOptions {
  smoothnessLambda: number;
  magnitudeMu: number;
  maxAbsCorrectionCent: number;
}

interface SolverOptions extends EvidenceOptions, RegularizationOptions {
  dataWeight: number;
}

interface CorrectionRequest {
  sourcePlanRef: string;
  observedContextId: string;
  evidence: EvidenceOptions;
  regularization: RegularizationOptions;
}

interface SolverInput {
  targetAbsoluteCent: unknown[];
  observedComputedMidi: unknown[];
  currentPitchDeltaCent: unknown[];
}

interface NormalizedSolverInput extends SolverInput {
  options: SolverOptions;
}

interface SolvedCorrection {
  coverage: number;
  finiteCount: number;
  runs: FiniteRun[];
  skippedRuns: FiniteRun[];
  correctionCent: NullableNumber[];
  clampedPoints: number;
}

interface CorrectionTargetGrid {
  timeGrid: "uniform_seconds";
  startSeconds: number;
  sampleIntervalSeconds: number;
  frames: number;
}

interface CorrectionTarget {
  grid: CorrectionTargetGrid;
  values: NullableNumber[];
}

interface SourceOccurrence extends RangeOccurrence {
  targetGroupUuid: string;
  timeOffsetBlick: number;
}

interface SourceExpectedNote extends Record<string, unknown> {
  indexInGroup?: unknown;
}

interface CorrectionSource {
  artifact: Artifact;
  payload: Record<string, unknown>;
  occurrence: SourceOccurrence;
  expectedNotes: SourceExpectedNote[];
  target: CorrectionTarget;
}

interface ComputedPitchSeries extends Record<string, unknown> {
  startBlick: number;
  intervalBlick: number;
  frames: number;
  values: unknown[];
}

interface RangeCorrectionContext extends Record<string, unknown> {
  kind: "range";
  occurrences: RangeOccurrence[];
  quarterBlick: unknown;
  tempoMarks: unknown;
  automationCaptured?: boolean;
  automationByOccurrence?: Record<number, unknown[]>;
}

type RangeCorrectionStored = SnapshotEntry & ScopeStoreEntry & {
  context: RangeCorrectionContext;
};

interface CorrectionContext extends Record<string, unknown> {
  kind: "range";
  occurrences: RangeOccurrence[];
  quarterBlick: number;
  tempoMarks: TempoMark[];
  automationCaptured?: boolean;
  automationByOccurrence?: Record<number, unknown[]>;
}

type CorrectionStored = SnapshotEntry & ScopeStoreEntry & {
  context: CorrectionContext;
};

interface ObservedSource {
  stored: CorrectionStored;
  scope: ResolvedMutationScope;
  occurrence: SourceOccurrence;
  ordinal: number;
  series: ComputedPitchSeries;
}

interface CorrectionPoint {
  blick: number;
  value: number;
}

interface CorrectionCurveRequest extends Record<string, unknown> {
  parameter: "pitchDelta";
  mode: "replace";
  range: { fromBlick: number; toBlick: number; coordinate: "local" };
  points: unknown;
  hostInterpolation?: unknown;
}

interface CorrectionCurve extends CorrectionCurveRequest {
  pointCount: number;
}

interface CorrectionObjective {
  beforeRmseCent: number;
  predictedRmseCent: number;
  provenance: "model_prediction_after_projected_correction";
}

interface CorrectionSummary {
  points: number;
  maxAbsCent: number;
}

interface CorrectionServiceOptions {
  store?: SnapshotStore;
  artifactStore?: ArtifactStore | null;
  sessionId?: string | null;
}

interface CorrectionSourceOptions {
  artifactStore: ArtifactStore | null;
  sessionId: string | null;
  sourcePlanRef: string;
}

interface BandedSystem {
  main: number[];
  firstUpper: number[];
  secondUpper: number[];
  rightHand: number[];
  options: SolverOptions;
  length: number;
}

interface BuildCorrectionCurvesOptions {
  solved: SolvedCorrection;
  localBlicks: number[];
  currentPitchDeltaCent: NullableNumber[];
  baseline: CapturedAutomationBaseline;
}

interface SealCorrectionPlanOptions {
  input: CorrectionRequest;
  source: CorrectionSource;
  observed: ObservedSource;
  solved: SolvedCorrection;
  targetTimes: number[];
  observedComputedMidi: NullableNumber[];
  currentPitchDeltaCent: NullableNumber[];
  objective: CorrectionObjective;
  correction: CorrectionSummary;
  curves: CorrectionCurve[];
  artifactStore: ArtifactStore | null;
  sessionId: string | null;
}

interface NoChangeOptions {
  solved: SolvedCorrection;
  objective: CorrectionObjective;
  correction: CorrectionSummary;
  totalFrames: number;
}

export class PitchCorrectionPlanService {
  readonly store: SnapshotStore;
  readonly artifactStore: ArtifactStore | null;
  readonly sessionId: string | null;
  constructor({
    store,
    artifactStore = null,
    sessionId = null,
  }: CorrectionServiceOptions = {}) {
    if (!store) throw new Error("PitchCorrectionPlanService requires the shared SnapshotStore");
    this.store = store;
    this.artifactStore = artifactStore;
    this.sessionId = sessionId;
  }

  async plan(request: unknown = {}) {
    const input = normalizeRequest(request);
    const source = resolveCorrectionSource({
      artifactStore: this.artifactStore,
      sessionId: this.sessionId,
      sourcePlanRef: input.sourcePlanRef,
    });
    const observed = resolveObservedSource(this.store, input.observedContextId, source);
    const targetTimes = targetTimeAxis(source.target.grid);
    const observedGrid = buildObservedGrid(observed);
    const observedComputedMidi = resampleObservedGrid(observedGrid, targetTimes);
    const localBlicks = targetTimes.map((seconds, index) =>
      localBlickAtSeconds(seconds, observed, index)
    );
    const baseline = loadObservedPitchDeltaBaseline(observed);
    const currentPitchDeltaCent = localBlicks.map((blick) => {
      try {
        const value = evaluateCapturedAutomation(baseline, blick);
        return Number.isFinite(value) ? value : null;
      } catch {
        return null;
      }
    });

    let solved: SolvedCorrection;
    try {
      solved = solveBandedOpenLoopCorrection({
        targetAbsoluteCent: source.target.values,
        observedComputedMidi,
        currentPitchDeltaCent,
      }, {
        ...input.regularization,
        ...input.evidence,
      });
    } catch (error) {
      if (isRecord(error) && error.code === "INSUFFICIENT_COMPUTED_PITCH") {
        return insufficientEvidenceResponse(error.details, source.target.grid.frames);
      }
      throw error;
    }

    const objective = correctionObjective({
      targetAbsoluteCent: source.target.values,
      observedComputedMidi,
      correctionCent: solved.correctionCent,
    });
    const correction = correctionSummary(solved.correctionCent);
    if (
      objective.predictedRmseCent >= objective.beforeRmseCent - TECHNIQUE_CENT_QUANTUM
      || correction.maxAbsCent < PITCH_CORRECTION_POLICY.minimumWriteAbsCent
    ) {
      return noChangeResponse({
        solved,
        objective,
        correction,
        totalFrames: source.target.grid.frames,
      });
    }

    assertCorrectionSlope(solved.correctionCent, targetTimes);
    const curves = buildCorrectionCurves({
      solved,
      localBlicks,
      currentPitchDeltaCent,
      baseline,
    });
    const pointCount = curves.reduce((total, curve) => total + curve.pointCount, 0);
    if (pointCount > PITCH_CORRECTION_POLICY.maxTotalPoints) {
      throw codedError(
        "PITCH_DELTA_POINT_BUDGET_EXCEEDED",
        "correction points exceed the hard transaction budget",
        { maximum: PITCH_CORRECTION_POLICY.maxTotalPoints, actual: pointCount },
      );
    }
    if (curves.length > MAX_CURVES_PER_PLAN) {
      throw codedError(
        "CORRECTION_FRAGMENT_LIMIT",
        "finite correction runs exceed the transaction curve-operation budget",
        { maximum: MAX_CURVES_PER_PLAN, actual: curves.length },
      );
    }

    return sealCorrectionPlan({
      input,
      source,
      observed,
      solved,
      targetTimes,
      observedComputedMidi,
      currentPitchDeltaCent,
      objective,
      correction,
      curves,
      artifactStore: this.artifactStore,
      sessionId: this.sessionId,
    });
  }
}

export function solveBandedOpenLoopCorrection(
  input: unknown,
  parameters: unknown = {}
): SolvedCorrection {
  const normalized = normalizeSolverInput(input, parameters);
  const {
    targetAbsoluteCent,
    observedComputedMidi,
    currentPitchDeltaCent,
    options,
  } = normalized;
  const mask = targetAbsoluteCent.map((target, index) => {
    const observed = observedComputedMidi[index];
    const current = currentPitchDeltaCent[index];
    if (
      typeof target !== "number"
      || typeof observed !== "number"
      || typeof current !== "number"
    ) {
      return false;
    }
    const observedCent = observed * 100;
    const errorCent = target - observedCent;
    return Number.isFinite(target)
      && Number.isFinite(observed)
      && Number.isFinite(current)
      && Number.isFinite(observedCent)
      && Number.isFinite(errorCent);
  });
  const finiteCount = mask.filter(Boolean).length;
  const coverage = mask.length === 0 ? 0 : finiteCount / mask.length;
  const requiredFiniteCount = Math.max(3, Math.ceil(options.minimumCoverage * mask.length));
  if (finiteCount < requiredFiniteCount) {
    throw codedError(
      "INSUFFICIENT_COMPUTED_PITCH",
      "computed pitch coverage is below minimumCoverage",
      {
        reason: "FINITE_FRAME_REQUIREMENT_NOT_MET",
        observedCoverage: coverage,
        requiredCoverage: options.minimumCoverage,
        observedFiniteFrames: finiteCount,
        requiredFiniteFrames: requiredFiniteCount,
      },
    );
  }

  const allFiniteRuns = splitFiniteRuns(mask, 1);
  const runs = splitFiniteRuns(mask, options.minimumRunFrames);
  const eligible = new Set(runs.map((run) => `${run.start}:${run.endExclusive}`));
  const skippedRuns = allFiniteRuns.filter((run) => !eligible.has(`${run.start}:${run.endExclusive}`));
  if (runs.length === 0) {
    throw codedError(
      "INSUFFICIENT_COMPUTED_PITCH",
      "all finite runs are shorter than minimumRunFrames",
      {
        reason: "NO_ELIGIBLE_FINITE_RUN",
        observedCoverage: coverage,
        requiredCoverage: options.minimumCoverage,
        minimumRunFrames: options.minimumRunFrames,
        skippedRuns,
      },
    );
  }

  const correctionCent: NullableNumber[] = Array(mask.length).fill(null);
  let clampedPoints = 0;
  for (const run of runs) {
    const current = currentPitchDeltaCent
      .slice(run.start, run.endExclusive)
      .map((value) => finiteSolverValue(value));
    const error = targetAbsoluteCent
      .slice(run.start, run.endExclusive)
      .map((target, localIndex) => (
        finiteSolverValue(target)
        - finiteSolverValue(observedComputedMidi[run.start + localIndex]) * 100
      ));
    const raw = solveBandedCorrectionRun(current, error, options);
    for (let localIndex = 0; localIndex < raw.length; localIndex += 1) {
      const projected = clamp(
        raw[localIndex],
        -options.maxAbsCorrectionCent,
        options.maxAbsCorrectionCent,
      );
      if (projected !== raw[localIndex]) clampedPoints += 1;
      correctionCent[run.start + localIndex] = projected;
    }
  }
  return {
    coverage,
    finiteCount,
    runs,
    skippedRuns,
    correctionCent,
    clampedPoints,
  };
}

function normalizeRequest(request: unknown): CorrectionRequest {
  if (!isRecord(request)) throw codedError("INVALID_ARGUMENTS", "request must be an object");
  assertKnownKeys(
    request,
    ["sourcePlanRef", "observedContextId", "evidence", "regularization"],
    "request",
  );
  if (typeof request.sourcePlanRef !== "string" || !/^a_[A-Za-z0-9_-]+$/.test(request.sourcePlanRef)) {
    throw codedError("INVALID_ARGUMENTS", "sourcePlanRef must be a PlanRef artifactId");
  }
  if (typeof request.observedContextId !== "string" || request.observedContextId.length === 0) {
    throw codedError("INVALID_ARGUMENTS", "observedContextId must be a non-empty string");
  }
  const evidence = normalizeEvidence(request.evidence);
  const regularization = normalizeRegularization(request.regularization);
  return {
    sourcePlanRef: request.sourcePlanRef,
    observedContextId: request.observedContextId,
    evidence,
    regularization,
  };
}

function normalizeEvidence(value: unknown): EvidenceOptions {
  if (value === undefined) return { ...PITCH_CORRECTION_DEFAULTS.evidence };
  if (!isRecord(value)) throw codedError("INVALID_ARGUMENTS", "evidence must be an object");
  assertKnownKeys(value, ["minimumCoverage", "minimumRunFrames"], "evidence");
  return {
    minimumCoverage: checkedNumber(
      value.minimumCoverage,
      PITCH_CORRECTION_REQUEST_POLICY.evidence.minimumCoverage.minimum,
      PITCH_CORRECTION_REQUEST_POLICY.evidence.minimumCoverage.maximum,
      PITCH_CORRECTION_DEFAULTS.evidence.minimumCoverage,
      "evidence.minimumCoverage",
    ),
    minimumRunFrames: checkedInteger(
      value.minimumRunFrames,
      PITCH_CORRECTION_REQUEST_POLICY.evidence.minimumRunFrames.minimum,
      PITCH_CORRECTION_REQUEST_POLICY.evidence.minimumRunFrames.maximum,
      PITCH_CORRECTION_DEFAULTS.evidence.minimumRunFrames,
      "evidence.minimumRunFrames",
    ),
  };
}

function normalizeRegularization(value: unknown): RegularizationOptions {
  if (value === undefined) return { ...PITCH_CORRECTION_DEFAULTS.regularization };
  if (!isRecord(value)) throw codedError("INVALID_ARGUMENTS", "regularization must be an object");
  assertKnownKeys(value, ["smoothnessLambda", "magnitudeMu", "maxAbsCorrectionCent"], "regularization");
  return {
    smoothnessLambda: checkedNumber(
      value.smoothnessLambda,
      PITCH_CORRECTION_REQUEST_POLICY.regularization.smoothnessLambda.minimum,
      PITCH_CORRECTION_REQUEST_POLICY.regularization.smoothnessLambda.maximum,
      PITCH_CORRECTION_DEFAULTS.regularization.smoothnessLambda,
      "regularization.smoothnessLambda",
    ),
    magnitudeMu: checkedNumber(
      value.magnitudeMu,
      PITCH_CORRECTION_REQUEST_POLICY.regularization.magnitudeMu.minimum,
      PITCH_CORRECTION_REQUEST_POLICY.regularization.magnitudeMu.maximum,
      PITCH_CORRECTION_DEFAULTS.regularization.magnitudeMu,
      "regularization.magnitudeMu",
    ),
    maxAbsCorrectionCent: checkedNumber(
      value.maxAbsCorrectionCent,
      PITCH_CORRECTION_REQUEST_POLICY.regularization.maxAbsCorrectionCent.minimum,
      PITCH_CORRECTION_REQUEST_POLICY.regularization.maxAbsCorrectionCent.maximum,
      PITCH_CORRECTION_DEFAULTS.regularization.maxAbsCorrectionCent,
      "regularization.maxAbsCorrectionCent",
    ),
  };
}

function resolveCorrectionSource({
  artifactStore,
  sessionId,
  sourcePlanRef,
}: CorrectionSourceOptions): CorrectionSource {
  if (!artifactStore || !sessionId) throw planSealError();
  const artifact = artifactStore.resolve({
    artifactId: sourcePlanRef,
    expectedKind: "plan",
    sessionId,
  });
  const ledger = readPlanLedgerEntry(artifactStore.planLedger, sourcePlanRef);
  if (ledger?.state !== "committed") {
    throw codedError(
      "PLAN_NOT_COMMITTED",
      "sourcePlanRef must be a successfully committed pitch-gesture plan",
      { state: ledger?.state ?? "missing" },
    );
  }
  const payload = isRecord(artifact.payload) ? artifact.payload : {};
  const mutationRequest = isRecord(payload.mutationRequest) ? payload.mutationRequest : {};
  const sourceCurves = mutationRequest.curves;
  const hasVibratoEnvelope = Array.isArray(sourceCurves) && sourceCurves.some(
    (curve) => isRecord(curve) && curve.parameter === "vibratoEnv",
  );
  const pitchTechniques = isRecord(payload.pitchTechniques) ? payload.pitchTechniques : {};
  const correctionTarget = pitchTechniques.correctionTarget;
  if (!correctionTarget) {
    if (hasVibratoEnvelope) {
      throw codedError(
        "CORRECTION_TARGET_UNAVAILABLE",
        "the source plan touches vibratoEnv and has no complete additive pitchDelta target",
      );
    }
    throw codedError(
      "CORRECTION_TARGET_NOT_RETAINED",
      "sourcePlanRef was not created with retainCorrectionTarget:true",
    );
  }
  if (payload.targetTool !== "sv_patch_parameter_curves") {
    throw codedError("CORRECTION_TARGET_NOT_RETAINED", "sourcePlanRef is not a pitch Automation plan");
  }
  const provenance = isRecord(pitchTechniques.provenance) ? pitchTechniques.provenance : {};
  if (
    !Array.isArray(sourceCurves)
    || sourceCurves.length === 0
    || !sourceCurves.every(
      (curve) => isRecord(curve) && curve.parameter === "pitchDelta" && curve.mode === "replace",
    )
    || provenance.writeSurface !== "pitchDelta"
    || provenance.composition !== "baseline_plus_contribution"
  ) {
    throw codedError(
      "CORRECTION_TARGET_UNAVAILABLE",
      "sourcePlanRef is not a pure additive pitchDelta plan",
    );
  }
  const capsule = isRecord(payload.capsule) ? payload.capsule : {};
  const capsuleContext = isRecord(capsule.context) ? capsule.context : {};
  const capsuleOccurrences = Array.isArray(capsuleContext.occurrences)
    ? capsuleContext.occurrences
    : [];
  const occurrence = capsuleOccurrences[0];
  if (!isSourceOccurrence(occurrence)) {
    throw codedError("CORRECTION_TARGET_UNAVAILABLE", "source plan capsule lacks target identity");
  }
  return {
    artifact,
    payload,
    occurrence,
    expectedNotes: normalizeSourceExpectedNotes(
      isRecord(mutationRequest.target) ? mutationRequest.target.expectedNotes : undefined,
    ),
    target: normalizeCorrectionTarget(correctionTarget),
  };
}

function normalizeSourceExpectedNotes(value: unknown): SourceExpectedNote[] {
  if (value === undefined) return [];
  if (!Array.isArray(value)) {
    throw codedError("CORRECTION_TARGET_UNAVAILABLE", "source plan expectedNotes must be an array");
  }
  return value.map((note) => (isRecord(note) ? { ...note } : {}));
}

function readPlanLedgerEntry(ledger: unknown, planRef: string): Record<string, unknown> | null {
  if (!isRecord(ledger) || typeof ledger.get !== "function") return null;
  const entry = ledger.get(planRef);
  return isRecord(entry) ? entry : null;
}

function isSourceOccurrence(value: unknown): value is SourceOccurrence {
  return isRecord(value)
    && typeof value.targetGroupUuid === "string"
    && value.targetGroupUuid.length > 0
    && typeof value.timeOffsetBlick === "number"
    && Number.isSafeInteger(value.timeOffsetBlick);
}

function normalizeCorrectionTarget(value: unknown): CorrectionTarget {
  if (!isRecord(value)) {
    throw codedError("CORRECTION_TARGET_UNAVAILABLE", "source correction target is malformed");
  }
  assertKnownKeys(value, ["schemaVersion", "encoding", "points", "finiteFrames", "grid"], "correctionTarget");
  if (value.schemaVersion !== CORRECTION_TARGET_SCHEMA_VERSION || value.encoding !== "dense-table-v1") {
    throw codedError(
      "CORRECTION_TARGET_UNAVAILABLE",
      "source correction target does not retain the required uniform-seconds grid",
    );
  }
  const grid = normalizeTargetGrid(value.grid);
  let rows;
  try {
    rows = decodeDense(value.points);
  } catch (error) {
    throw codedError("CORRECTION_TARGET_UNAVAILABLE", "source correction target points are malformed", {
      cause: error instanceof Error ? error.message : String(error),
    });
  }
  const encodedPoints = isRecord(value.points) ? value.points : {};
  if (
    encodedPoints.kind !== "pitch-technique-correction-target"
    || !Array.isArray(encodedPoints.columns)
    || encodedPoints.columns.length !== 2
    || !isRecord(encodedPoints.columns[0])
    || encodedPoints.columns[0].name !== "frame"
    || !isRecord(encodedPoints.columns[1])
    || encodedPoints.columns[1].name !== "targetCent"
  ) {
    throw codedError("CORRECTION_TARGET_UNAVAILABLE", "source correction target uses an unsupported table profile");
  }
  if (!Number.isSafeInteger(value.finiteFrames) || value.finiteFrames !== rows.length) {
    throw codedError("CORRECTION_TARGET_UNAVAILABLE", "source correction target finite-frame evidence disagrees");
  }
  const values: NullableNumber[] = Array(grid.frames).fill(null);
  let previousFrame = -1;
  for (const row of rows) {
    const frame = row.frame;
    const targetCent = row.targetCent;
    if (
      typeof frame !== "number"
      || !Number.isSafeInteger(frame)
      || frame < 0
      || frame >= grid.frames
      || frame <= previousFrame
      || typeof targetCent !== "number"
      || !Number.isFinite(targetCent)
    ) {
      throw codedError("CORRECTION_TARGET_UNAVAILABLE", "source correction target rows are invalid");
    }
    values[frame] = targetCent;
    previousFrame = frame;
  }
  if (rows.length === 0) {
    throw codedError("CORRECTION_TARGET_UNAVAILABLE", "source correction target has no finite frames");
  }
  return { grid, values };
}

function normalizeTargetGrid(value: unknown): CorrectionTargetGrid {
  if (!isRecord(value)) {
    throw codedError("CORRECTION_TARGET_UNAVAILABLE", "source correction target has no grid metadata");
  }
  assertKnownKeys(value, ["timeGrid", "startSeconds", "sampleIntervalSeconds", "frames"], "correctionTarget.grid");
  const startSeconds = value.startSeconds;
  const sampleIntervalSeconds = value.sampleIntervalSeconds;
  const frames = value.frames;
  if (
    value.timeGrid !== "uniform_seconds"
    || typeof startSeconds !== "number"
    || !Number.isFinite(startSeconds)
    || typeof sampleIntervalSeconds !== "number"
    || !Number.isFinite(sampleIntervalSeconds)
    || sampleIntervalSeconds <= 0
    || typeof frames !== "number"
    || !Number.isSafeInteger(frames)
    || frames < 1
    || frames > PITCH_CORRECTION_POLICY.maxTotalPoints
    || !Number.isFinite(startSeconds + (frames - 1) * sampleIntervalSeconds)
  ) {
    throw codedError("CORRECTION_TARGET_UNAVAILABLE", "source correction target grid is invalid");
  }
  return {
    timeGrid: "uniform_seconds",
    startSeconds,
    sampleIntervalSeconds,
    frames,
  };
}

function resolveObservedSource(
  store: SnapshotStore,
  contextId: string,
  source: CorrectionSource
): ObservedSource {
  const stored = store.get(contextId);
  if (!stored) throw unknownContextError(store, contextId, "observed");
  if (!isRangeCorrectionStored(stored)) {
    throw codedError(
      "INVALID_CONTEXT",
      'observedContextId needs a range context captured with include ["notes","automation","computedPitch"]',
    );
  }
  const occurrences = Array.isArray(stored.context.occurrences) ? stored.context.occurrences : [];
  const candidates = occurrences.flatMap((occurrence, ordinal) => (
    isMatchingOccurrence(occurrence, source.occurrence)
      ? [{ occurrence, ordinal }]
      : []
  ));
  if (candidates.length === 0) {
    throw codedError(
      "PLAN_TARGET_MISMATCH",
      "observed context does not contain the target occurrence sealed by sourcePlanRef",
    );
  }
  if (candidates.length > 1) {
    throw codedError(
      "AMBIGUOUS_PLAN_TARGET",
      "observed context contains multiple occurrences that match sourcePlanRef",
      { candidateOrdinals: candidates.map((candidate) => candidate.ordinal) },
    );
  }
  const { occurrence, ordinal } = candidates[0];
  const scope = resolveMutationScope({ source: { kind: "snapshot", stored }, occurrence: ordinal });
  const series = getStoredComputedPitch(stored, ordinal);
  if (!series) {
    throw codedError(
      "COMPUTED_PITCH_NOT_CAPTURED",
      'observedContextId has no computed pitch for the matched occurrence; re-run sv_snapshot_range with include ["notes","automation","computedPitch"]',
    );
  }
  assertComputedPitchSeries(series);
  assertCorrectionTimebase(stored);
  assertExpectedNotesPresent(source.expectedNotes, scope);
  return { stored, scope, occurrence, ordinal, series };
}

function assertExpectedNotesPresent(
  expectedNotes: SourceExpectedNote[],
  scope: ResolvedMutationScope
): void {
  for (const expected of expectedNotes) {
    const indexInGroup = expected.indexInGroup;
    if (
      typeof indexInGroup !== "number"
      || !Number.isSafeInteger(indexInGroup)
      || !scope.noteByIndex.has(indexInGroup)
    ) {
      throw codedError(
        "PLAN_TARGET_MISMATCH",
        "observed context does not contain every source-plan anchor note",
        { indexInGroup: indexInGroup ?? null },
      );
    }
  }
}

function assertComputedPitchSeries(
  series: unknown
): asserts series is ComputedPitchSeries {
  const inspection = inspectComputedPitchSeries(series);
  if (inspection.status === "incomplete") {
    throw codedError("COMPUTED_PITCH_NOT_CAPTURED", "observed computed-pitch sampling provenance is incomplete");
  }
  if (inspection.status === "mismatch") {
    throw codedError("COMPUTED_PITCH_NOT_CAPTURED", "observed computed-pitch sampling provenance disagrees");
  }
}

function isRangeCorrectionStored(value: SnapshotEntry): value is RangeCorrectionStored {
  return isRecord(value.context)
    && value.context.kind === "range"
    && Array.isArray(value.context.occurrences);
}

function isMatchingOccurrence(
  value: RangeOccurrence,
  source: SourceOccurrence
): value is SourceOccurrence {
  return value.targetGroupUuid === source.targetGroupUuid
    && value.timeOffsetBlick === source.timeOffsetBlick;
}

function assertCorrectionTimebase(
  stored: RangeCorrectionStored
): asserts stored is CorrectionStored {
  const quarterBlick = stored.context.quarterBlick;
  if (
    typeof quarterBlick !== "number"
    || !Number.isSafeInteger(quarterBlick)
    || quarterBlick <= 0
  ) {
    throw codedError("INVALID_CONTEXT", "observed context is missing a usable SV.QUARTER timebase");
  }
  const tempoMarks = stored.context.tempoMarks;
  if (!Array.isArray(tempoMarks) || tempoMarks.length === 0 || !tempoMarks.every(isTempoMark)) {
    throw codedError("INVALID_CONTEXT", "observed context is missing a usable tempo map");
  }
}

function isTempoMark(value: unknown): value is TempoMark {
  return isRecord(value) && typeof value.positionBlick === "number";
}

function buildObservedGrid(observed: ObservedSource): ReadyUniformSecondsGrid {
  const grid = buildUniformSecondsGrid({
    startBlick: observed.series.startBlick,
    intervalBlick: observed.series.intervalBlick,
    values: observed.series.values,
    tempoMarks: observed.stored.context.tempoMarks,
    quarterBlick: observed.stored.context.quarterBlick,
  });
  if (grid.status !== "ready") {
    throw codedError(
      "SAMPLING_GRID_MISALIGNED",
      "observed computed-pitch sampling cannot form a uniform-seconds grid",
      { reason: grid.reason },
    );
  }
  return grid;
}

function targetTimeAxis(grid: CorrectionTargetGrid): number[] {
  return Array.from(
    { length: grid.frames },
    (_, index) => grid.startSeconds + index * grid.sampleIntervalSeconds,
  );
}

function resampleObservedGrid(
  grid: ReadyUniformSecondsGrid,
  targetTimes: number[]
): NullableNumber[] {
  const start = grid.timeSeconds[0]!;
  const end = grid.timeSeconds[grid.timeSeconds.length - 1]!;
  const targetStart = targetTimes[0]!;
  const targetEnd = targetTimes[targetTimes.length - 1]!;
  if (
    targetEnd < start - TECHNIQUE_SECOND_QUANTUM
    || targetStart > end + TECHNIQUE_SECOND_QUANTUM
  ) {
    throw codedError(
      "SAMPLING_GRID_MISALIGNED",
      "source and observed uniform-seconds grids have no overlapping time coverage",
      {
        source: { startSeconds: targetStart, endSeconds: targetEnd },
        observed: { startSeconds: start, endSeconds: end },
      },
    );
  }
  const values: NullableNumber[] = Array(targetTimes.length).fill(null);
  const runs = splitFiniteRuns(grid.mask, 1);
  for (const run of runs) {
    const runStart = grid.timeSeconds[run.start];
    const runEnd = grid.timeSeconds[run.endExclusive - 1];
    let sourceIndex = run.start;
    for (let targetIndex = 0; targetIndex < targetTimes.length; targetIndex += 1) {
      const seconds = targetTimes[targetIndex];
      if (
        seconds < runStart - TECHNIQUE_SECOND_QUANTUM
        || seconds > runEnd + TECHNIQUE_SECOND_QUANTUM
      ) {
        continue;
      }
      while (
        sourceIndex + 1 < run.endExclusive
        && grid.timeSeconds[sourceIndex + 1] < seconds - TECHNIQUE_SECOND_QUANTUM
      ) {
        sourceIndex += 1;
      }
      if (sameSeconds(seconds, grid.timeSeconds[sourceIndex])) {
        values[targetIndex] = grid.values[sourceIndex];
        continue;
      }
      if (sourceIndex + 1 >= run.endExclusive) continue;
      const leftSeconds = grid.timeSeconds[sourceIndex];
      const rightSeconds = grid.timeSeconds[sourceIndex + 1];
      const ratio = (seconds - leftSeconds) / (rightSeconds - leftSeconds);
      const leftValue = grid.values[sourceIndex];
      const rightValue = grid.values[sourceIndex + 1];
      if (typeof leftValue !== "number" || typeof rightValue !== "number") continue;
      const value = leftValue + ratio * (rightValue - leftValue);
      if (Number.isFinite(value)) values[targetIndex] = value;
    }
  }
  return values;
}

function localBlickAtSeconds(
  seconds: number,
  observed: ObservedSource,
  frame: number
): number {
  const absoluteBlick = blickAtSeconds(
    observed.stored.context.tempoMarks,
    observed.stored.context.quarterBlick,
    seconds,
  );
  const rounded = typeof absoluteBlick === "number" && Number.isFinite(absoluteBlick)
    ? Math.round(absoluteBlick)
    : null;
  const local = rounded === null ? null : rounded - observed.occurrence.timeOffsetBlick;
  if (typeof local !== "number" || !Number.isSafeInteger(local)) {
    throw codedError(
      "SAMPLING_GRID_MISALIGNED",
      "target uniform-seconds frame cannot map to an integer local BLICK",
      { frame, seconds, absoluteBlick: absoluteBlick ?? null },
    );
  }
  return local;
}

function loadObservedPitchDeltaBaseline(
  observed: ObservedSource
): CapturedAutomationBaseline {
  if (observed.stored.context.automationCaptured !== true) {
    throw codedError("CAPTURE_EVIDENCE_REQUIRED", "captured pitchDelta Automation is required", {
      remediation: captureRemediation(["pitchDelta"]),
    });
  }
  const captured = observed.stored.context.automationByOccurrence?.[observed.ordinal] ?? [];
  const curve = captured.find(
    (item) => isRecord(item) && item.resolvedParameter === "pitchDelta",
  );
  if (!curve) {
    throw codedError("CAPTURE_EVIDENCE_REQUIRED", "captured pitchDelta Automation is required", {
      remediation: captureRemediation(["pitchDelta"]),
    });
  }
  return createCapturedAutomationBaseline({
    curve,
    contextId: observed.stored.contextId,
    parameter: "pitchDelta",
  });
}

function normalizeSolverInput(
  input: unknown,
  parameters: unknown
): NormalizedSolverInput {
  if (!isRecord(input)) throw codedError("INVALID_ARGUMENTS", "solver input must be an object");
  assertKnownKeys(
    input,
    ["targetAbsoluteCent", "observedComputedMidi", "currentPitchDeltaCent"],
    "solver input",
  );
  const targetAbsoluteCent = input.targetAbsoluteCent;
  const observedComputedMidi = input.observedComputedMidi;
  const currentPitchDeltaCent = input.currentPitchDeltaCent;
  if (
    !Array.isArray(targetAbsoluteCent)
    || !Array.isArray(observedComputedMidi)
    || !Array.isArray(currentPitchDeltaCent)
    || targetAbsoluteCent.length !== observedComputedMidi.length
    || targetAbsoluteCent.length !== currentPitchDeltaCent.length
  ) {
    throw codedError("INVALID_ARGUMENTS", "correction arrays must have equal lengths");
  }
  if (!isRecord(parameters)) throw codedError("INVALID_ARGUMENTS", "solver parameters must be an object");
  assertKnownKeys(
    parameters,
    [
      "smoothnessLambda",
      "magnitudeMu",
      "dataWeight",
      "minimumCoverage",
      "minimumRunFrames",
      "maxAbsCorrectionCent",
    ],
    "solver parameters",
  );
  const smoothnessLambda = parameters.smoothnessLambda
    ?? PITCH_CORRECTION_DEFAULTS.regularization.smoothnessLambda;
  const magnitudeMu = parameters.magnitudeMu
    ?? PITCH_CORRECTION_DEFAULTS.regularization.magnitudeMu;
  const dataWeight = parameters.dataWeight ?? 1;
  const minimumCoverage = parameters.minimumCoverage
    ?? PITCH_CORRECTION_DEFAULTS.evidence.minimumCoverage;
  const minimumRunFrames = parameters.minimumRunFrames
    ?? PITCH_CORRECTION_DEFAULTS.evidence.minimumRunFrames;
  const maxAbsCorrectionCent = parameters.maxAbsCorrectionCent
    ?? PITCH_CORRECTION_DEFAULTS.regularization.maxAbsCorrectionCent;
  requireFinite("smoothnessLambda", smoothnessLambda);
  requireAtLeast("magnitudeMu", magnitudeMu, 0.000001);
  requirePositive("dataWeight", dataWeight);
  requireFinite("minimumCoverage", minimumCoverage);
  requirePositive("maxAbsCorrectionCent", maxAbsCorrectionCent);
  if (smoothnessLambda < 0) {
    throw codedError("INVALID_ARGUMENTS", "smoothnessLambda must be >= 0");
  }
  if (
    typeof minimumRunFrames !== "number"
    || !Number.isSafeInteger(minimumRunFrames)
    || minimumRunFrames < 1
  ) {
    throw codedError("INVALID_ARGUMENTS", "minimumRunFrames must be a positive safe integer");
  }
  if (minimumCoverage < 0 || minimumCoverage > 1) {
    throw codedError("INVALID_ARGUMENTS", "minimumCoverage must be inside [0, 1]");
  }
  const options: SolverOptions = {
    smoothnessLambda,
    magnitudeMu,
    dataWeight,
    minimumCoverage,
    minimumRunFrames,
    maxAbsCorrectionCent,
  };
  return { targetAbsoluteCent, observedComputedMidi, currentPitchDeltaCent, options };
}

function solveBandedCorrectionRun(
  current: number[],
  error: number[],
  options: SolverOptions
): number[] {
  const length = current.length;
  const main = Array(length).fill(options.dataWeight + options.magnitudeMu);
  const firstUpper = Array(Math.max(0, length - 1)).fill(0);
  const secondUpper = Array(Math.max(0, length - 2)).fill(0);
  const secondDifferenceCurrent = Array(length).fill(0);
  for (let row = 0; row + 2 < length; row += 1) {
    main[row] += options.smoothnessLambda;
    main[row + 1] += options.smoothnessLambda * 4;
    main[row + 2] += options.smoothnessLambda;
    firstUpper[row] -= options.smoothnessLambda * 2;
    firstUpper[row + 1] -= options.smoothnessLambda * 2;
    secondUpper[row] += options.smoothnessLambda;
    const value = current[row] - 2 * current[row + 1] + current[row + 2];
    if (!Number.isFinite(value)) throw correctionOverflow();
    secondDifferenceCurrent[row] += value;
    secondDifferenceCurrent[row + 1] -= value * 2;
    secondDifferenceCurrent[row + 2] += value;
  }
  const rightHand = error.map((value, index) => {
    const result = options.dataWeight * value - options.smoothnessLambda * secondDifferenceCurrent[index];
    if (!Number.isFinite(result)) throw correctionOverflow();
    return result;
  });
  if (
    main.some((value) => !Number.isFinite(value))
    || firstUpper.some((value) => !Number.isFinite(value))
    || secondUpper.some((value) => !Number.isFinite(value))
  ) {
    throw correctionOverflow();
  }
  return solvePentadiagonalCholesky({ main, firstUpper, secondUpper, rightHand, options, length });
}

function solvePentadiagonalCholesky({
  main,
  firstUpper,
  secondUpper,
  rightHand,
  options,
  length,
}: BandedSystem): number[] {
  const diagonal = Array(length).fill(0);
  const firstLower = Array(length).fill(0);
  const secondLower = Array(length).fill(0);
  for (let index = 0; index < length; index += 1) {
    if (index >= 2) {
      secondLower[index] = secondUpper[index - 2] / diagonal[index - 2];
    }
    if (index >= 1) {
      const shared = index >= 2 ? secondLower[index] * firstLower[index - 1] : 0;
      firstLower[index] = (firstUpper[index - 1] - shared) / diagonal[index - 1];
    }
    const candidate = main[index] - firstLower[index] ** 2 - secondLower[index] ** 2;
    if (!Number.isFinite(candidate)) throw correctionOverflow();
    if (!(candidate > 0)) {
      throw codedError(
        "SOLVER_NOT_POSITIVE_DEFINITE",
        "correction normal equation is not positive definite",
        {
          smoothnessLambda: options.smoothnessLambda,
          magnitudeMu: options.magnitudeMu,
          dataWeight: options.dataWeight,
          finiteFrames: length,
        },
      );
    }
    diagonal[index] = Math.sqrt(candidate);
    if (!Number.isFinite(diagonal[index]) || diagonal[index] === 0) throw correctionOverflow();
  }
  const intermediate = Array(length).fill(0);
  for (let index = 0; index < length; index += 1) {
    const value = (
      rightHand[index]
      - (index >= 1 ? firstLower[index] * intermediate[index - 1] : 0)
      - (index >= 2 ? secondLower[index] * intermediate[index - 2] : 0)
    ) / diagonal[index];
    if (!Number.isFinite(value)) throw correctionOverflow();
    intermediate[index] = value;
  }
  const solution = Array(length).fill(0);
  for (let index = length - 1; index >= 0; index -= 1) {
    const value = (
      intermediate[index]
      - (index + 1 < length ? firstLower[index + 1] * solution[index + 1] : 0)
      - (index + 2 < length ? secondLower[index + 2] * solution[index + 2] : 0)
    ) / diagonal[index];
    if (!Number.isFinite(value)) throw correctionOverflow();
    solution[index] = value;
  }
  return solution;
}

function correctionObjective({
  targetAbsoluteCent,
  observedComputedMidi,
  correctionCent,
}: {
  targetAbsoluteCent: unknown[];
  observedComputedMidi: unknown[];
  correctionCent: NullableNumber[];
}): CorrectionObjective {
  const before: number[] = [];
  const after: number[] = [];
  for (let index = 0; index < targetAbsoluteCent.length; index += 1) {
    const target = targetAbsoluteCent[index];
    const observed = observedComputedMidi[index];
    if (typeof target !== "number" || typeof observed !== "number") continue;
    if (!Number.isFinite(target) || !Number.isFinite(observed)) continue;
    const error = target - observed * 100;
    if (!Number.isFinite(error)) continue;
    before.push(error);
    const rawCorrection = correctionCent[index];
    const correction = typeof rawCorrection === "number" && Number.isFinite(rawCorrection)
      ? rawCorrection
      : 0;
    after.push(error - correction);
  }
  return {
    beforeRmseCent: rmse(before),
    predictedRmseCent: rmse(after),
    provenance: "model_prediction_after_projected_correction",
  };
}

function correctionSummary(correctionCent: NullableNumber[]): CorrectionSummary {
  const finite = correctionCent.filter((value): value is number =>
    typeof value === "number" && Number.isFinite(value)
  );
  return {
    points: finite.length,
    maxAbsCent: finite.length === 0 ? 0 : Math.max(...finite.map(Math.abs)),
  };
}

function assertCorrectionSlope(
  correctionCent: NullableNumber[],
  timeSeconds: number[]
): void {
  let maximumObserved = 0;
  for (const run of splitFiniteRuns(correctionCent.map(Number.isFinite), 1)) {
    for (let index = run.start + 1; index < run.endExclusive; index += 1) {
      const elapsed = timeSeconds[index] - timeSeconds[index - 1];
      if (!Number.isFinite(elapsed) || elapsed <= 0) {
        throw codedError("SAMPLING_GRID_MISALIGNED", "correction target time grid is not strictly increasing");
      }
      const slope = Math.abs(
        finiteSolverValue(correctionCent[index]) - finiteSolverValue(correctionCent[index - 1])
      ) / elapsed;
      if (!Number.isFinite(slope)) throw correctionOverflow();
      maximumObserved = Math.max(maximumObserved, slope);
    }
  }
  if (
    maximumObserved
    > PITCH_CORRECTION_POLICY.maxSlopeCentPerSecond + TECHNIQUE_CENT_QUANTUM
  ) {
    throw codedError(
      "CORRECTION_SLOPE_LIMIT",
      "projected correction exceeds the server slope policy",
      {
        maximumObservedSlopeCentPerSecond: maximumObserved,
        maxSlopeCentPerSecond: PITCH_CORRECTION_POLICY.maxSlopeCentPerSecond,
        policyVersion: PITCH_CORRECTION_POLICY.version,
      },
    );
  }
}

function buildCorrectionCurves({
  solved,
  localBlicks,
  currentPitchDeltaCent,
  baseline,
}: BuildCorrectionCurvesOptions): CorrectionCurve[] {
  const curves: CorrectionCurve[] = [];
  for (const run of solved.runs) {
    const points: CorrectionPoint[] = [];
    for (let index = run.start; index < run.endExclusive; index += 1) {
      const localBlick = localBlicks[index];
      const finalValue = finiteSolverValue(currentPitchDeltaCent[index])
        + finiteSolverValue(solved.correctionCent[index]);
      if (!Number.isSafeInteger(localBlick) || !Number.isFinite(finalValue)) throw correctionOverflow();
      if (Math.abs(finalValue) > PITCH_DELTA_LIMIT_CENT) {
        throw codedError(
          "PITCH_DELTA_RANGE_EXCEEDED",
          "projected pitchDelta exceeds the supported Automation range",
          { index, finalValue, maximumAbsCents: PITCH_DELTA_LIMIT_CENT },
        );
      }
      if (points.length > 0 && localBlick <= points[points.length - 1].blick) {
        throw codedError(
          "SAMPLING_GRID_MISALIGNED",
          "multiple correction samples collapse to one local BLICK",
          { index, localBlick },
        );
      }
      points.push({ blick: localBlick, value: quantize(finalValue) });
    }
    if (points.length < 2) {
      throw codedError(
        "CORRECTION_TIME_RESOLUTION_TOO_COARSE",
        "an eligible correction run cannot form a non-empty bounded Automation range",
        { start: run.start, endExclusive: run.endExclusive },
      );
    }
    if (points.length > PITCH_CORRECTION_POLICY.maxPointsPerCurve) {
      throw codedError(
        "PITCH_DELTA_CURVE_POINT_BUDGET_EXCEEDED",
        "one correction run exceeds the per-curve point budget",
        { maximum: PITCH_CORRECTION_POLICY.maxPointsPerCurve, actual: points.length },
      );
    }
    const curve: CorrectionCurveRequest = {
      parameter: "pitchDelta",
      mode: "replace",
      range: {
        fromBlick: points[0].blick,
        toBlick: points[points.length - 1].blick,
        coordinate: "local",
      },
      points: encodeDense(points, CORRECTION_CURVE_PROFILE),
    };
    const hostInterpolation = maybeBuildHostInterpolation(baseline, points);
    curves.push({
      ...(hostInterpolation ? { ...curve, hostInterpolation } : curve),
      pointCount: points.length,
    });
  }
  return curves;
}

function maybeBuildHostInterpolation(
  baseline: CapturedAutomationBaseline,
  points: CorrectionPoint[]
) {
  const mandatorySamples = samplePoints(points, 256);
  const adaptiveMidpoints = buildHostInterpolationAdaptiveMidpoints({
    points,
    interpolationMethod: baseline.method,
    defaultValue: baseline.defaultValue,
    excludedBlicks: mandatorySamples.map((sample) => sample.blick),
  });
  if (mandatorySamples.length < 2 || adaptiveMidpoints.length === 0) return null;
  return buildHostInterpolationPostcondition({
    interpolationEvidence: baseline.interpolationEvidence,
    baselineSamples: mandatorySamples.map((point) => ({
      blick: point.blick,
      value: evaluateCapturedAutomation(baseline, point.blick),
    })),
    mandatorySamples,
    adaptiveMidpoints,
    maxFitErrorCent: 1,
  });
}

function samplePoints(points: CorrectionPoint[], maximum: number): CorrectionPoint[] {
  if (points.length <= maximum) return points.map((point) => ({ ...point }));
  const sampled: CorrectionPoint[] = [];
  for (let index = 0; index < maximum; index += 1) {
    sampled.push({ ...points[Math.round(index * (points.length - 1) / (maximum - 1))] });
  }
  return sampled;
}

function sealCorrectionPlan({
  input,
  source,
  observed,
  solved,
  targetTimes,
  observedComputedMidi,
  currentPitchDeltaCent,
  objective,
  correction,
  curves,
  artifactStore,
  sessionId,
}: SealCorrectionPlanOptions) {
  if (!artifactStore || !sessionId) throw planSealError();
  const curveRequests = curves.map(({ pointCount: _pointCount, ...curve }) => curve);
  const planId = `correction_${canonicalHashHex({
    sourcePlanRef: input.sourcePlanRef,
    observedContextId: input.observedContextId,
    evidence: input.evidence,
    regularization: input.regularization,
    curves: curveRequests,
  }).slice(0, 16)}`;
  const expectedNotes = source.expectedNotes;
  const mutationRequest = {
    target: {
      contextId: observed.stored.contextId,
      occurrence: observed.ordinal,
      expectedGroupUuid: source.occurrence.targetGroupUuid,
      expectedTimeOffsetBlick: source.occurrence.timeOffsetBlick,
      ...(expectedNotes.length > 0 ? { expectedNotes } : {}),
    },
    curves: curveRequests,
    action: "dry_run",
    atomic: true,
    undoLabel: `sv_plan_pitch_correction ${planId}`,
  };
  let artifact: Artifact;
  try {
    const sealed = buildPlanArtifact({
      targetTool: "sv_patch_parameter_curves",
      mutationRequest,
      targetGroupUuid: source.occurrence.targetGroupUuid,
      occurrence: observed.ordinal,
      expectedTimeOffsetBlick: source.occurrence.timeOffsetBlick,
      fingerprints: expectedNotes.length > 0 ? { expectedNotes } : {},
      capsule: {
        stored: observed.stored,
        occurrence: observed.occurrence,
        tempoDependent: true,
        ...(expectedNotes.length > 0
          ? { noteIndexes: expectedNotes.map(requireExpectedNoteIndex) }
          : {}),
      },
    });
    Object.assign(sealed.payload, { pitchCorrection: {
      schemaVersion: 1,
      planId,
      iterationBasis: "single_open_loop_step",
      sourcePlanRef: input.sourcePlanRef,
      sourcePlanContentHash: source.artifact.contentHash,
      targetGrid: source.target.grid,
      evidence: input.evidence,
      regularization: input.regularization,
      policy: PITCH_CORRECTION_POLICY,
      runs: solved.runs,
      skippedRuns: solved.skippedRuns,
      objective,
      correction: { ...correction, clampedPoints: solved.clampedPoints },
      dense: {
        targetAbsoluteCent: encodeFrameSeries(source.target.values, "target-absolute-cent", "cent"),
        observedComputedMidi: encodeFrameSeries(observedComputedMidi, "observed-computed-midi", "midi"),
        currentPitchDeltaCent: encodeFrameSeries(currentPitchDeltaCent, "current-pitch-delta-cent", "cent"),
        correctionCent: encodeFrameSeries(solved.correctionCent, "correction-cent", "cent"),
      },
      targetTimes: encodeFrameSeries(targetTimes, "target-seconds", "second"),
    } });
    artifact = artifactStore.seal({
      kind: "plan",
      schemaVersion: "1",
      sessionId,
      sourceEpoch: observed.stored.epoch,
      payload: sealed.payload,
    });
  } catch (error) {
    throw planSealError(error);
  }
  const apply = sealApplyEnvelope(
    buildApplyEnvelope([
      { tool: "sv_patch_parameter_curves", arguments: mutationRequest },
    ], {
      sharedTargetConfirmationRequired: (observed.occurrence.sharedTargetOccurrences ?? []).length > 1,
    }),
    planReference(artifact),
    artifact.expiresAt,
  );
  return {
    ok: true,
    status: "planned",
    effects: "none",
    data: {
      iterationBasis: "single_open_loop_step",
      runs: { solved: solved.runs.length, skipped: solved.skippedRuns.length },
      frames: {
        total: source.target.grid.frames,
        finite: solved.finiteCount,
        coverage: solved.coverage,
      },
      objective,
      correction: {
        points: correction.points,
        maxAbsCent: correction.maxAbsCent,
        clampedPoints: solved.clampedPoints,
        maxSlopeCentPerSecond: PITCH_CORRECTION_POLICY.maxSlopeCentPerSecond,
        policyVersion: PITCH_CORRECTION_POLICY.version,
      },
    },
    apply,
    warnings: [{
      code: "PREDICTED_IMPROVEMENT_ONLY",
      message: "predictedRmseCent is a model prediction; re-snapshot and compare computed pitch after commit to measure observed improvement.",
    }],
  };
}

function encodeFrameSeries(
  values: unknown[],
  kind: string,
  unit: "cent" | "midi" | "second"
) {
  const profile = {
    schemaVersion: CORRECTION_DENSE_SCHEMA_VERSION,
    kind: `pitch-correction-${kind}`,
    maxRows: PITCH_CORRECTION_POLICY.maxTotalPoints,
    columns: [
      { name: "frame", type: "integer", encoding: "delta" },
      {
        name: "value",
        unit,
        type: "number",
        encoding: "qint",
        scale: unit === "second" ? TECHNIQUE_SECOND_QUANTUM : TECHNIQUE_CENT_QUANTUM,
        maxError: unit === "second"
          ? TECHNIQUE_SECOND_QUANTUM / 2
          : TECHNIQUE_CENT_QUANTUM / 2,
      },
    ],
  };
  return encodeDense(
    values.flatMap((value, frame) => (
      typeof value === "number" && Number.isFinite(value) ? [{ frame, value }] : []
    )),
    profile,
  );
}

function insufficientEvidenceResponse(details: unknown, totalFrames: number) {
  const evidence = isRecord(details) ? details : {};
  return {
    ok: true,
    status: "insufficient_evidence",
    effects: "none",
    data: {
      iterationBasis: "single_open_loop_step",
      runs: {
        solved: 0,
        skipped: Array.isArray(evidence.skippedRuns) ? evidence.skippedRuns.length : 0,
      },
      frames: {
        total: totalFrames,
        finite: typeof evidence.observedFiniteFrames === "number"
          ? evidence.observedFiniteFrames
          : 0,
        coverage: typeof evidence.observedCoverage === "number"
          ? evidence.observedCoverage
          : 0,
      },
      evidence: {
        code: "INSUFFICIENT_COMPUTED_PITCH",
        ...evidence,
      },
    },
    apply: null,
  };
}

function noChangeResponse({
  solved,
  objective,
  correction,
  totalFrames,
}: NoChangeOptions) {
  return {
    ok: true,
    status: "no_change",
    effects: "none",
    data: {
      iterationBasis: "single_open_loop_step",
      runs: { solved: solved.runs.length, skipped: solved.skippedRuns.length },
      frames: { total: totalFrames, finite: solved.finiteCount, coverage: solved.coverage },
      objective,
      correction: {
        points: 0,
        maxAbsCent: correction.maxAbsCent,
        clampedPoints: solved.clampedPoints,
        minimumWriteAbsCent: PITCH_CORRECTION_POLICY.minimumWriteAbsCent,
      },
    },
    apply: null,
  };
}

function requireFinite(label: string, value: unknown): asserts value is number {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw codedError("INVALID_ARGUMENTS", `${label} must be finite`);
  }
}

function requirePositive(label: string, value: unknown): asserts value is number {
  if (typeof value !== "number" || !Number.isFinite(value) || value <= 0) {
    throw codedError("INVALID_ARGUMENTS", `${label} must be positive and finite`);
  }
}

function requireAtLeast(
  label: string,
  value: unknown,
  minimum: number
): asserts value is number {
  if (typeof value !== "number" || !Number.isFinite(value) || value < minimum) {
    throw codedError("INVALID_ARGUMENTS", `${label} must be finite and >= ${minimum}`);
  }
}

function rmse(values: number[]): number {
  if (values.length === 0) return Infinity;
  const sum = values.reduce((total, value) => total + value ** 2, 0);
  const result = Math.sqrt(sum / values.length);
  if (!Number.isFinite(result)) throw correctionOverflow();
  return result;
}

function quantize(value: number): number {
  const result = Number((
    Math.round(value / TECHNIQUE_CENT_QUANTUM) * TECHNIQUE_CENT_QUANTUM
  ).toFixed(6));
  return Object.is(result, -0) ? 0 : result;
}

function clamp(value: number, minimum: number, maximum: number): number {
  return Math.max(minimum, Math.min(maximum, value));
}

function requireExpectedNoteIndex(note: SourceExpectedNote): number {
  const indexInGroup = note.indexInGroup;
  if (typeof indexInGroup !== "number" || !Number.isSafeInteger(indexInGroup)) {
    throw codedError(
      "PLAN_TARGET_MISMATCH",
      "observed context does not contain every source-plan anchor note",
      { indexInGroup: indexInGroup ?? null },
    );
  }
  return indexInGroup;
}

function finiteSolverValue(value: unknown): number {
  if (typeof value !== "number" || !Number.isFinite(value)) throw correctionOverflow();
  return value;
}

function correctionOverflow() {
  return codedError("CORRECTION_NUMERIC_OVERFLOW", "correction arithmetic exceeds the finite numeric domain");
}

function assertKnownKeys(
  value: Record<string, unknown>,
  allowed: Iterable<string>,
  label: string
): void {
  const allowedSet = new Set(allowed);
  const unknown = Object.keys(value).filter((key) => !allowedSet.has(key));
  if (unknown.length > 0) {
    throw codedError("INVALID_ARGUMENTS", `${label} contains unknown field: ${unknown.join(", ")}`, { unknown });
  }
}
