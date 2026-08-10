import { canonicalHashHex, contentHash } from "../../foundation/canonical-json.js";
import { inspectComputedPitchSeries } from "./computed-pitch-provenance.js";
import { deepFreezeJsonValue as deepFreeze } from "../../foundation/deep-freeze.js";
import { encodeDense, decodeDense } from "../../foundation/dense-codec.js";
import {
  planReference,
  type ArtifactStore,
} from "../../artifacts/artifact-store.js";
import { buildPlanArtifact } from "../../execution/plan-reference.js";
import { buildApplyEnvelope, planSealError, sealApplyEnvelope } from "../../execution/plan-envelope.js";
import { blickAtSeconds, secondsAtBlick } from "../../foundation/musical-time.js";
import { analyzeVocalEventSequence } from "../../contracts/vocal-event-semantics.js";
import {
  unknownContextError,
  type SnapshotEntry,
  type SnapshotStore,
} from "../../context/snapshot.js";
import {
  projectNoteFingerprint,
  type NoteFingerprintRecord,
} from "../notes/note-fingerprint-reader.js";
import {
  resolveMutationScope,
  resolveNoteIndex,
  type RangeOccurrence,
  type ResolvedMutationScope,
} from "../../context/scope-source.js";
import type { TempoMark } from "../../foundation/musical-time.js";
import {
  CANONICAL_PHASE_LIMIT_RAD,
  PITCH_DELTA_LIMIT_CENT,
  TRANSIENT_TAPER_RATIO,
  compileFirstPeakTransient,
  compilePitchDeltaTransition,
  timeVaryingVibrato,
} from "./techniques/model.js";
import {
  normalizeTechniqueIr,
  TECHNIQUE_IR_MAX_TECHNIQUES,
  type NormalizedTechniqueIr,
  type TechniqueIrTarget,
} from "./techniques/ir.js";
import {
  composeTechniqueContributions,
  type TechniqueCompositionResult,
} from "./techniques/compose.js";
import { compilePitchDeltaMutationPlan } from "./techniques/pitch-delta-compiler.js";
import {
  buildHostInterpolationAdaptiveMidpoints,
  buildHostInterpolationPostcondition,
  HOST_INTERPOLATION_MAX_MANDATORY_SAMPLES,
} from "./techniques/host-interpolation.js";
import {
  sameTechniqueCents as sameValue,
  TECHNIQUE_CENT_QUANTUM,
  TECHNIQUE_SECOND_QUANTUM,
} from "./techniques/numeric-policy.js";
import { buildUniformSecondsGrid } from "./techniques/time-grid.js";
import {
  createCapturedAutomationBaseline,
  evaluateCapturedAutomation,
  PITCH_TECHNIQUE_CAPTURE_INCLUDE,
  pitchTechniqueCaptureEvidenceRequired,
  replaceAutomationPoints,
  requiredPitchTechniqueAutomationParameters,
  type AutomationPoint,
  type CapturedAutomationBaseline,
  type PitchTechniqueAutomationParameter,
} from "./techniques/automation-baseline.js";
import { codedError } from "../../foundation/coded-error.js";
import { isPlainRecord } from "../../contracts/value-shape.js";

export const PITCH_GESTURE_REQUEST_POLICY = deepFreeze({
  retainCorrectionTarget: { default: false },
  constraints: {
    maxAbsPeakSemitone: { minimum: 0.000001, maximum: 1.5, default: 1.5 },
    maxTotalPoints: { minimum: 2, maximum: 4000, default: 1200 },
    maxFitErrorCent: { minimum: 0.000001, maximum: 20, default: 1 },
  },
  priority: { minimum: -100, maximum: 100, default: 0 },
  transition: {
    widthSeconds: { minimum: 1e-9, maximum: 2 },
    richards: {
      inflectionRatio: { minimum: 0.05, maximum: 0.95, default: 0.5 },
      sharpness: { minimum: 1, maximum: 40, default: 6 },
      asymmetryLogB: { minimum: -3, maximum: 3, default: 0 },
    },
  },
  transient: {
    peakSemitone: { minimum: -1.5, maximum: 1.5 },
    peakTimeSeconds: { minimum: 0.005, maximum: 0.5 },
    dampingRatio: {
      minimum: 0,
      maximum: 1,
      defaultsByIntent: { overshoot: 0.5422, preparation: 0.6681 },
    },
    onsetSeconds: { minimum: -0.5, maximum: 0.5, default: 0 },
    spanSeconds: { minimum: 1e-9, maximum: 2 },
    tailPolicy: { default: "reject" },
  },
  vibrato: {
    startRatio: { minimum: 0, maximum: 1, default: 0 },
    endRatio: { minimum: 0, maximum: 1, default: 1 },
    rateHz: { minimum: 0.5, maximum: 12, default: 5.5 },
    depthSemitone: { minimum: 0.01, maximum: 2, default: 0.3 },
    centerDriftSemitone: { minimum: -1, maximum: 1, default: 0 },
    phaseRad: {
      minimum: -CANONICAL_PHASE_LIMIT_RAD,
      maximum: CANONICAL_PHASE_LIMIT_RAD,
      default: 0,
    },
    fadeInSeconds: { minimum: 1e-9, maximum: 1, default: 0.3 },
    fadeOutSeconds: { minimum: 1e-9, maximum: 1, default: 0.2 },
    envelopeScale: { minimum: 0, maximum: 2, default: 1 },
  },
});
export const PITCH_GESTURE_TYPES = Object.freeze(["transition", "transient", "vibrato"] as const);
export const TRANSIENT_INTENTS = Object.freeze(["overshoot", "preparation"] as const);
export const TRANSIENT_TAIL_POLICIES = Object.freeze(["reject", "continuous_taper"] as const);

const BASE_SAMPLE_INTERVAL_SECONDS = 0.004;

const DENSE_POINT_PROFILE = Object.freeze({
  schemaVersion: "1",
  kind: "pitch-technique-automation-points",
  maxRows: 2000,
  columns: Object.freeze([
    Object.freeze({ name: "blick", unit: "blick", type: "integer", encoding: "delta" }),
    Object.freeze({
      name: "value",
      unit: "parameter_value",
      type: "number",
      encoding: "qint",
      scale: TECHNIQUE_CENT_QUANTUM,
      maxError: TECHNIQUE_CENT_QUANTUM / 2,
    }),
  ]),
});

const CORRECTION_TARGET_PROFILE = Object.freeze({
  schemaVersion: "1",
  kind: "pitch-technique-correction-target",
  maxRows: 4000,
  columns: Object.freeze([
    Object.freeze({ name: "frame", type: "integer", encoding: "delta" }),
    Object.freeze({
      name: "targetCent",
      unit: "cent",
      type: "number",
      encoding: "qint",
      scale: TECHNIQUE_CENT_QUANTUM,
      maxError: TECHNIQUE_CENT_QUANTUM / 2,
    }),
  ]),
});

// P2 固定写 Automation：PitchControlCurve 仍是 H3 门禁后的独立增量，不能借旧 planner 偷渡。
const PROVENANCE = Object.freeze({
  planner: "pitch_technique_automation_v1",
  writeSurface: "pitchDelta",
  composition: "baseline_plus_contribution",
  verification: "captured_interpolation_then_host_get",
  perception: "human_only",
});

type DomainWarning = { code: string; message?: string; [key: string]: unknown };
type CompositionWarning = TechniqueCompositionResult["warnings"][number];
type Warning = DomainWarning | CompositionWarning;
type GestureType = (typeof PITCH_GESTURE_TYPES)[number];
type TransientIntent = (typeof TRANSIENT_INTENTS)[number];
type TransientTailPolicy = (typeof TRANSIENT_TAIL_POLICIES)[number];
type ServiceTimings = ReturnType<typeof Date.now>;
type CompiledTransition = ReturnType<typeof compilePitchDeltaTransition>;
type CompiledTransient = ReturnType<typeof compileFirstPeakTransient>;
type DenseTable = ReturnType<typeof encodeDense>;

interface NumericPolicy {
  minimum: number;
  maximum: number;
  default?: number;
}

interface PlanConstraints {
  maxAbsPeakSemitone: number;
  maxTotalPoints: number;
  maxFitErrorCent: number;
}

interface TransitionGesture {
  type: "transition";
  from: number;
  to: number;
  priority: number;
  width: { seconds: number };
  curve:
    | { family: "linear" }
    | {
        family: "richards";
        inflectionRatio: number;
        sharpness: number;
        asymmetryLogB: number;
      };
}

interface TransientGesture {
  type: "transient";
  note: number;
  intent: TransientIntent;
  priority: number;
  peakSemitone: number;
  peakTimeSeconds: number;
  dampingRatio: number;
  onsetSeconds: number;
  spanSeconds: number;
  tailPolicy: TransientTailPolicy;
}

interface ExplicitVibratoGesture {
  type: "vibrato";
  source: "explicit_pitch_delta";
  note: number;
  priority: number;
  startRatio: number;
  endRatio: number;
  rateHz: number;
  endRateHz: number;
  depthSemitone: number;
  endDepthSemitone: number;
  centerDriftSemitone: number;
  phaseRad: number;
  fadeInSeconds: number;
  fadeOutSeconds: number;
}

interface EnvelopeVibratoGesture {
  type: "vibrato";
  source: "host_envelope";
  note: number;
  priority: number;
  startRatio: number;
  endRatio: number;
  envelopeScale: number;
}

type PlanGesture =
  | TransitionGesture
  | TransientGesture
  | ExplicitVibratoGesture
  | EnvelopeVibratoGesture;

interface PlanInput {
  contextId: string;
  occurrence: number;
  gestures: PlanGesture[];
  retainCorrectionTarget: boolean;
  constraints: PlanConstraints;
}

interface PlannerOccurrence extends RangeOccurrence {
  targetGroupUuid?: string | null;
  timeOffsetBlick: number;
  noteFingerprints?: NoteFingerprintRecord[];
}

interface CapturedAutomationRecord extends Record<string, unknown> {
  resolvedParameter?: unknown;
}

interface ComputedPitchCapture extends Record<string, unknown> {
  startBlick: number;
  intervalBlick: number;
  values: Array<number | null>;
  evidence?: unknown;
}

interface PlannerContext extends Record<string, unknown> {
  kind: "range";
  occurrences: PlannerOccurrence[];
  quarterBlick: number;
  tempoMarks: TempoMark[];
  automationCaptured?: boolean;
  automationByOccurrence?: Record<number, CapturedAutomationRecord[]>;
  computedPitchByOccurrence?: Record<number, ComputedPitchCapture>;
}

type PlannerStored = SnapshotEntry & { context: PlannerContext };

interface LoadedNote {
  fingerprint: NoteFingerprintRecord;
  indexInGroup: number;
  onsetBlick: number;
  durationBlick: number;
  endBlick: number;
  pitchSemitone: number;
  lyrics: string | null;
}

interface TimedLoadedNote extends LoadedNote {
  onsetSeconds: number;
  endSeconds: number;
}

type VocalEvent = ReturnType<typeof analyzeVocalEventSequence>["events"][number];

interface PlannerLoaded {
  stored: PlannerStored;
  scope: ResolvedMutationScope;
  occurrence: PlannerOccurrence;
  quarterBlick: number;
  tempoMarks: TempoMark[];
  timeOffsetBlick: number;
  notes: LoadedNote[];
  noteByIndex: Map<number, LoadedNote>;
  eventByIndex: Map<number, VocalEvent>;
}

interface SelectedGesture {
  requestIndex: number;
  gesture: PlanGesture;
  notes: LoadedNote[];
}

interface TechniqueCandidate extends Record<string, unknown> {
  id: string;
  requestIndex: number;
  kind: "portamento" | "transient" | "vibrato";
  anchors: Record<string, unknown>;
  priority: number;
  exclusive: boolean;
  model: Record<string, unknown>;
  span: { fromSeconds: number; toSeconds: number };
}

interface PlannerTechniqueBase extends Record<string, unknown> {
  id: string;
  canonicalKey: string;
  priority: number;
  exclusive: boolean;
  span: { fromSeconds: number; toSeconds: number };
}

interface PortamentoTechnique extends PlannerTechniqueBase {
  kind: "portamento";
  anchors: { fromNote: number; toNote: number };
  model:
    | { source?: never; family: "linear" }
    | {
        source?: never;
        family: "richards_segment_normalized";
        inflectionRatio: number;
        sharpness: number;
        asymmetryLogB: number;
      };
}

interface TransientTechnique extends PlannerTechniqueBase {
  kind: "transient";
  anchors: { note: number };
  model: {
    source?: never;
    family: "first_peak_transient";
    intent: TransientIntent;
    peakSemitone: number;
    peakTimeSeconds: number;
    dampingRatio: number;
    onsetSeconds: number;
    spanSeconds: number;
    tailPolicy: TransientTailPolicy;
    taperRatio: number;
    maxFitErrorCent: number;
    sampleIntervalSeconds: number;
  };
}

interface ExplicitVibratoTechnique extends PlannerTechniqueBase {
  kind: "vibrato";
  anchors: { note: number };
  model: {
    source: "explicit_pitch_delta";
    family: "time_varying_vibrato";
    startRatio: number;
    endRatio: number;
    startSeconds: number;
    endSeconds: number;
    rateHz: number;
    endRateHz: number;
    depthSemitone: number;
    endDepthSemitone: number;
    centerDriftSemitone: number;
    phaseRad: number;
    fadeInSeconds: number;
    fadeOutSeconds: number;
  };
}

interface EnvelopeVibratoTechnique extends PlannerTechniqueBase {
  kind: "vibrato";
  anchors: { note: number };
  model: {
    source: "host_envelope";
    family: "host_envelope";
    startRatio: number;
    endRatio: number;
    startSeconds: number;
    endSeconds: number;
    envelopeScale: number;
    rateHz?: never;
    endRateHz?: never;
  };
}

type PlannerTechnique =
  | PortamentoTechnique
  | TransientTechnique
  | ExplicitVibratoTechnique
  | EnvelopeVibratoTechnique;

type PlannerIr = Omit<NormalizedTechniqueIr, "techniques"> & {
  techniques: PlannerTechnique[];
};

type BaselineMap = Map<PitchTechniqueAutomationParameter, CapturedAutomationBaseline>;

interface ReplaceCurve extends Record<string, unknown> {
  parameter: string;
  mode: "replace";
  range: { fromBlick: number; toBlick: number; coordinate: "local" };
  points: DenseTable;
}

interface PlannerDetail {
  ir: PlannerIr;
  composition: TechniqueCompositionResult;
  evidence: Record<string, unknown>;
  compiler: ReturnType<typeof compilePitchDeltaMutationPlan>;
}

interface CompiledAutomationPlan {
  curves: ReplaceCurve[];
  warnings: Warning[];
  pointCount: number;
  detail: PlannerDetail | null;
}

type TransitionSide = "auto" | "before" | "at";

interface TransitionDescriptor {
  technique: PortamentoTechnique;
  compiled: CompiledTransition;
  evaluate(seconds: number, side?: TransitionSide): number;
}

interface TransientDescriptor {
  technique: TransientTechnique;
  compiled: CompiledTransient;
  evaluate(seconds: number, side?: TransitionSide): number;
}

interface VibratoDescriptor {
  technique: ExplicitVibratoTechnique;
  evaluate(seconds: number, side?: TransitionSide): number;
}

type PitchDescriptor = TransitionDescriptor | TransientDescriptor | VibratoDescriptor;
type DescriptorMap = Map<string, PitchDescriptor>;

interface MandatoryAnchor {
  canonicalKey: string;
  role: string;
  timeSeconds: number;
  contributionCents: number;
  baselineCents: number;
}

interface TechniqueGrid {
  seconds: number[];
  finiteMask: boolean[];
}

interface GridSample { seconds: number; finite: boolean }
interface TimeSpan { fromSeconds: number; toSeconds: number }

interface VibratoGate {
  suppression: { value: number } | null;
}

interface HostProfile extends Record<string, unknown> {
  profileHash?: unknown;
  evidenceSha256?: unknown;
  profileId?: unknown;
  semantics?: Record<string, unknown>;
}

interface ServiceOptions {
  store?: SnapshotStore;
  now?: () => number;
  artifactStore?: ArtifactStore | null;
  sessionId?: string | null;
  hostProfile?: HostProfile | null;
  hostProfileProvider?: (() => HostProfile | null) | null;
  hostProfileHash?: string | null;
}

interface SealResponseOptions {
  input: PlanInput;
  loaded: PlannerLoaded;
  ir: PlannerIr;
  compiled: CompiledAutomationPlan;
  warnings: Warning[];
  artifactStore: ArtifactStore | null;
  sessionId: string | null;
}

interface InterpolationComposition {
  seconds: number[];
  finiteMask: boolean[];
  contributionCents: Array<number | null>;
}


export class PitchGesturePlanService {
  readonly store: SnapshotStore;
  readonly now: () => number;
  readonly artifactStore: ArtifactStore | null;
  readonly sessionId: string | null;
  readonly hostProfile: HostProfile | null;
  readonly hostProfileProvider: (() => HostProfile | null) | null;
  readonly hostProfileHash: string;
  constructor({
    store,
    now = () => Date.now(),
    artifactStore = null,
    sessionId = null,
    hostProfile = null,
    hostProfileProvider = null,
    hostProfileHash = null,
  }: ServiceOptions = {}) {
    if (!store) throw new Error("PitchGesturePlanService requires the shared SnapshotStore");
    this.store = store;
    this.now = now;
    this.artifactStore = artifactStore;
    this.sessionId = sessionId;
    this.hostProfile = hostProfile;
    this.hostProfileProvider = typeof hostProfileProvider === "function" ? hostProfileProvider : null;
    this.hostProfileHash = hostProfileHash ?? profileHash(hostProfile);
  }

  async plan(request: unknown = {}) {
    const input = normalizePlanRequest(request);
    const warnings: Warning[] = [];
    const loaded = resolvePlanSource(this.store, input);
    // 重连后同一版本号也可能不再代表同一宿主产品，故在每次规划时重新选择 profile。
    const hostProfile = this.hostProfileProvider ? this.hostProfileProvider() : this.hostProfile;
    const hostProfileHash = this.hostProfileProvider
      ? profileHash(hostProfile)
      : this.hostProfileHash;
    const selected = resolveAndSelectGestures(input.gestures, loaded, warnings);
    if (selected.length === 0) {
      return noChangeResponse(input, warnings);
    }

    const requiresVibratoEnvelope = selected.some(({ gesture }) => gesture.type === "vibrato");
    const baselines = loadCapturedBaselines(loaded, requiresVibratoEnvelope);
    const techniques = buildTechniqueCandidates(selected, loaded, input);
    const ir = buildTechniqueIr({
      input,
      loaded,
      techniques,
      baselines,
      hostProfileHash,
    });
    const vibratoGate = requiresVibratoEnvelope
      ? requireVibratoGate(hostProfile, selected)
      : null;

    const compiled = compileAutomationPlan({
      input,
      loaded,
      ir,
      baselines,
      vibratoGate,
    });
    warnings.push(...compiled.warnings);
    if (compiled.curves.length === 0) {
      return noChangeResponse(input, warnings, { techniques: ir.techniques.length });
    }
    return sealPlanResponse({
      input,
      loaded,
      ir,
      compiled,
      warnings,
      artifactStore: this.artifactStore,
      sessionId: this.sessionId,
    });
  }
}

function normalizePlanRequest(request: unknown): PlanInput {
  if (!isPlainRecord(request)) throw codedError("INVALID_ARGUMENTS", "request must be an object");
  assertKnownKeys(
    request,
    ["contextId", "occurrence", "gestures", "retainCorrectionTarget", "constraints"],
    "request",
  );
  if (typeof request.contextId !== "string" || request.contextId.length === 0) {
    throw codedError("INVALID_ARGUMENTS", "contextId must be a non-empty string");
  }
  if (
    typeof request.occurrence !== "number"
    || !Number.isSafeInteger(request.occurrence)
    || request.occurrence < 0
  ) {
    throw codedError("INVALID_ARGUMENTS", "occurrence must be a non-negative safe integer");
  }
  if (
    !Array.isArray(request.gestures)
    || request.gestures.length === 0
    || request.gestures.length > TECHNIQUE_IR_MAX_TECHNIQUES
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `gestures must contain 1-${TECHNIQUE_IR_MAX_TECHNIQUES} items`
    );
  }
  if (
    request.retainCorrectionTarget !== undefined
    && typeof request.retainCorrectionTarget !== "boolean"
  ) {
    throw codedError("INVALID_ARGUMENTS", "retainCorrectionTarget must be a boolean");
  }
  return {
    contextId: request.contextId,
    occurrence: request.occurrence,
    gestures: request.gestures.map(normalizeGesture),
    retainCorrectionTarget:
      request.retainCorrectionTarget ?? PITCH_GESTURE_REQUEST_POLICY.retainCorrectionTarget.default,
    constraints: normalizeConstraints(request.constraints),
  };
}

function normalizeGesture(value: unknown, index: number): PlanGesture {
  const path = `gestures[${index}]`;
  if (!isPlainRecord(value)) throw codedError("INVALID_ARGUMENTS", `${path} must be an object`);
  if (!isAllowedValue(value.type, PITCH_GESTURE_TYPES)) {
    throw codedError("INVALID_ARGUMENTS", `${path}.type must be transition, transient, or vibrato`);
  }
  if (value.type === "transition") return normalizeTransition(value, path);
  if (value.type === "transient") return normalizeTransient(value, path);
  return normalizeVibrato(value, path);
}

function normalizeTransition(value: Record<string, unknown>, path: string): TransitionGesture {
  assertKnownKeys(value, ["type", "from", "to", "priority", "width", "curve"], path);
  requireNoteIndex(value.from, `${path}.from`);
  requireNoteIndex(value.to, `${path}.to`);
  if (value.from === value.to) {
    throw codedError("INVALID_ARGUMENTS", `${path}.from and ${path}.to must differ`);
  }
  if (!isPlainRecord(value.width)) throw codedError("INVALID_ARGUMENTS", `${path}.width must be an object`);
  assertKnownKeys(value.width, ["seconds"], `${path}.width`);
  requireNumber(
    value.width.seconds,
    PITCH_GESTURE_REQUEST_POLICY.transition.widthSeconds,
    `${path}.width.seconds`
  );
  if (!isPlainRecord(value.curve)) throw codedError("INVALID_ARGUMENTS", `${path}.curve must be an object`);
  if (value.curve.family === "linear") {
    assertKnownKeys(value.curve, ["family"], `${path}.curve`);
    return {
      type: "transition",
      from: value.from,
      to: value.to,
      priority: normalizePriority(value.priority, `${path}.priority`),
      width: { seconds: value.width.seconds },
      curve: { family: "linear" },
    };
  }
  if (value.curve.family !== "richards") {
    throw codedError("INVALID_ARGUMENTS", `${path}.curve.family must be linear or richards`);
  }
  assertKnownKeys(
    value.curve,
    ["family", "inflectionRatio", "sharpness", "asymmetryLogB"],
    `${path}.curve`,
  );
  return {
    type: "transition",
    from: value.from,
    to: value.to,
    priority: normalizePriority(value.priority, `${path}.priority`),
    width: { seconds: value.width.seconds },
    curve: {
      family: "richards",
      inflectionRatio: optionalNumber(
        value.curve.inflectionRatio,
        PITCH_GESTURE_REQUEST_POLICY.transition.richards.inflectionRatio,
        `${path}.curve.inflectionRatio`
      ),
      sharpness: optionalNumber(
        value.curve.sharpness,
        PITCH_GESTURE_REQUEST_POLICY.transition.richards.sharpness,
        `${path}.curve.sharpness`
      ),
      asymmetryLogB: optionalNumber(
        value.curve.asymmetryLogB,
        PITCH_GESTURE_REQUEST_POLICY.transition.richards.asymmetryLogB,
        `${path}.curve.asymmetryLogB`
      ),
    },
  };
}

function normalizeTransient(value: Record<string, unknown>, path: string): TransientGesture {
  assertKnownKeys(
    value,
    [
      "type",
      "note",
      "intent",
      "priority",
      "peakSemitone",
      "peakTimeSeconds",
      "dampingRatio",
      "onsetSeconds",
      "spanSeconds",
      "tailPolicy",
    ],
    path,
  );
  requireNoteIndex(value.note, `${path}.note`);
  if (!isAllowedValue(value.intent, TRANSIENT_INTENTS)) {
    throw codedError("INVALID_ARGUMENTS", `${path}.intent must be overshoot or preparation`);
  }
  const policy = PITCH_GESTURE_REQUEST_POLICY.transient;
  requireNumber(value.peakSemitone, policy.peakSemitone, `${path}.peakSemitone`);
  requireNumber(value.peakTimeSeconds, policy.peakTimeSeconds, `${path}.peakTimeSeconds`);
  requireNumber(value.spanSeconds, policy.spanSeconds, `${path}.spanSeconds`);
  const dampingRatio = optionalNumber(
    value.dampingRatio,
    policy.dampingRatio,
    `${path}.dampingRatio`,
    policy.dampingRatio.defaultsByIntent[value.intent]
  );
  const tailPolicy = value.tailPolicy ?? policy.tailPolicy.default;
  if (!isAllowedValue(tailPolicy, TRANSIENT_TAIL_POLICIES)) {
    throw codedError("INVALID_ARGUMENTS", `${path}.tailPolicy must be reject or continuous_taper`);
  }
  if (dampingRatio === 0 && tailPolicy !== "continuous_taper") {
    throw codedError(
      "UNDAMPED_TAIL_REQUIRES_TAPER",
      `${path}: dampingRatio 0 requires tailPolicy continuous_taper`,
      { dampingRatio, tailPolicy },
    );
  }
  if (value.peakTimeSeconds >= value.spanSeconds) {
    throw codedError("INVALID_ARGUMENTS", `${path}.peakTimeSeconds must be below spanSeconds`);
  }
  return {
    type: "transient",
    note: value.note,
    intent: value.intent,
    priority: normalizePriority(value.priority, `${path}.priority`),
    peakSemitone: value.peakSemitone,
    peakTimeSeconds: value.peakTimeSeconds,
    dampingRatio,
    onsetSeconds: optionalNumber(value.onsetSeconds, policy.onsetSeconds, `${path}.onsetSeconds`),
    spanSeconds: value.spanSeconds,
    tailPolicy,
  };
}

function normalizeVibrato(value: Record<string, unknown>, path: string): ExplicitVibratoGesture | EnvelopeVibratoGesture {
  if (value.source === "explicit_pitch_delta") {
    assertKnownKeys(
      value,
      [
        "type",
        "source",
        "note",
        "priority",
        "startRatio",
        "endRatio",
        "rateHz",
        "endRateHz",
        "depthSemitone",
        "endDepthSemitone",
        "centerDriftSemitone",
        "phaseRad",
        "fadeInSeconds",
        "fadeOutSeconds",
      ],
      path,
    );
    requireNoteIndex(value.note, `${path}.note`);
    const policy = PITCH_GESTURE_REQUEST_POLICY.vibrato;
    const startRatio = optionalNumber(value.startRatio, policy.startRatio, `${path}.startRatio`);
    const endRatio = optionalNumber(value.endRatio, policy.endRatio, `${path}.endRatio`);
    assertStrictOrder(startRatio, endRatio, "startRatio", "endRatio", path);
    const rateHz = optionalNumber(value.rateHz, policy.rateHz, `${path}.rateHz`);
    const depthSemitone = optionalNumber(
      value.depthSemitone,
      policy.depthSemitone,
      `${path}.depthSemitone`
    );
    return {
      type: "vibrato",
      source: "explicit_pitch_delta",
      note: value.note,
      priority: normalizePriority(value.priority, `${path}.priority`),
      startRatio,
      endRatio,
      rateHz,
      endRateHz: optionalNumber(value.endRateHz, policy.rateHz, `${path}.endRateHz`, rateHz),
      depthSemitone,
      endDepthSemitone: optionalNumber(
        value.endDepthSemitone,
        policy.depthSemitone,
        `${path}.endDepthSemitone`,
        depthSemitone
      ),
      centerDriftSemitone: optionalNumber(
        value.centerDriftSemitone,
        policy.centerDriftSemitone,
        `${path}.centerDriftSemitone`
      ),
      phaseRad: optionalNumber(
        value.phaseRad,
        policy.phaseRad,
        `${path}.phaseRad`
      ),
      fadeInSeconds: optionalNumber(value.fadeInSeconds, policy.fadeInSeconds, `${path}.fadeInSeconds`),
      fadeOutSeconds: optionalNumber(value.fadeOutSeconds, policy.fadeOutSeconds, `${path}.fadeOutSeconds`),
    };
  }
  if (value.source !== "host_envelope") {
    throw codedError("INVALID_ARGUMENTS", `${path}.source must be explicit_pitch_delta or host_envelope`);
  }
  assertKnownKeys(
    value,
    ["type", "source", "note", "priority", "startRatio", "endRatio", "envelopeScale"],
    path,
  );
  requireNoteIndex(value.note, `${path}.note`);
  const policy = PITCH_GESTURE_REQUEST_POLICY.vibrato;
  const startRatio = optionalNumber(value.startRatio, policy.startRatio, `${path}.startRatio`);
  const endRatio = optionalNumber(value.endRatio, policy.endRatio, `${path}.endRatio`);
  assertStrictOrder(startRatio, endRatio, "startRatio", "endRatio", path);
  return {
    type: "vibrato",
    source: "host_envelope",
    note: value.note,
    priority: normalizePriority(value.priority, `${path}.priority`),
    startRatio,
    endRatio,
    envelopeScale: optionalNumber(value.envelopeScale, policy.envelopeScale, `${path}.envelopeScale`),
  };
}

function normalizeConstraints(value: unknown): PlanConstraints {
  const policy = PITCH_GESTURE_REQUEST_POLICY.constraints;
  if (value === undefined) {
    return {
      maxAbsPeakSemitone: policy.maxAbsPeakSemitone.default,
      maxTotalPoints: policy.maxTotalPoints.default,
      maxFitErrorCent: policy.maxFitErrorCent.default,
    };
  }
  if (!isPlainRecord(value)) throw codedError("INVALID_ARGUMENTS", "constraints must be an object");
  assertKnownKeys(value, ["maxAbsPeakSemitone", "maxTotalPoints", "maxFitErrorCent"], "constraints");
  return {
    maxAbsPeakSemitone: optionalNumber(
      value.maxAbsPeakSemitone,
      policy.maxAbsPeakSemitone,
      "constraints.maxAbsPeakSemitone"
    ),
    maxTotalPoints: optionalInteger(
      value.maxTotalPoints,
      policy.maxTotalPoints,
      "constraints.maxTotalPoints"
    ),
    maxFitErrorCent: optionalNumber(
      value.maxFitErrorCent,
      policy.maxFitErrorCent,
      "constraints.maxFitErrorCent"
    ),
  };
}

function resolvePlanSource(store: SnapshotStore, input: PlanInput): PlannerLoaded {
  const stored = store.get(input.contextId);
  if (!stored) throw unknownContextError(store, input.contextId);
  if (stored.context?.kind !== "range") {
    throw codedError(
      "INVALID_CONTEXT",
      'sv_plan_pitch_gesture needs a range context from sv_snapshot_range with include ["notes", "automation"]',
    );
  }
  assertPlannerStored(stored);
  const scope = resolveMutationScope({ source: { kind: "snapshot", stored }, occurrence: input.occurrence });
  const occurrence = scope.occurrence;
  const quarterBlick = stored.context.quarterBlick;
  if (!Number.isSafeInteger(quarterBlick) || quarterBlick <= 0) {
    throw codedError("INVALID_CONTEXT", "context is missing a usable SV.QUARTER timebase");
  }
  const tempoMarks = stored.context.tempoMarks;
  if (!Array.isArray(tempoMarks) || tempoMarks.length === 0) {
    throw codedError("INVALID_CONTEXT", "context is missing a usable tempo map");
  }
  const timeOffsetBlick = occurrence.timeOffsetBlick;
  if (!Number.isSafeInteger(timeOffsetBlick)) {
    throw codedError("INVALID_CONTEXT", "occurrence is missing timeOffsetBlick");
  }
  assertPlannerOccurrence(occurrence);
  const notes = (occurrence.noteFingerprints ?? [])
    .map((fingerprint) => ({
      fingerprint,
      indexInGroup: fingerprint.indexInGroup,
      onsetBlick: fingerprint.onsetBlick,
      durationBlick: fingerprint.durationBlick,
      endBlick: fingerprint.onsetBlick + fingerprint.durationBlick,
      pitchSemitone: fingerprint.pitch + fingerprint.detuneCents / 100,
      lyrics: fingerprint.lyrics,
    }))
    .sort((left, right) => left.onsetBlick - right.onsetBlick || left.indexInGroup - right.indexInGroup);
  const noteByIndex = new Map(notes.map((note) => [note.indexInGroup, note]));
  const semanticEvents = analyzeVocalEventSequence(notes);
  const eventByIndex = new Map(
    semanticEvents.events.map((event) => [requireEventNoteIndex(event), event])
  );
  return {
    stored,
    scope,
    occurrence,
    quarterBlick,
    tempoMarks,
    timeOffsetBlick: occurrence.timeOffsetBlick,
    notes,
    noteByIndex,
    eventByIndex,
  };
}

function resolveAndSelectGestures(
  gestures: PlanGesture[],
  loaded: PlannerLoaded,
  warnings: Warning[]
): SelectedGesture[] {
  const selected = [];
  for (const [requestIndex, gesture] of gestures.entries()) {
    const indexes = gesture.type === "transition" ? [gesture.from, gesture.to] : [gesture.note];
    const notes = indexes.map((index, position) => {
      const field = gesture.type === "transition" ? (position === 0 ? "from" : "to") : "note";
      resolveNoteIndex(loaded.scope, index, `/gestures/${requestIndex}/${field}`);
      const note = loaded.noteByIndex.get(index);
      if (!note) throw codedError("INTERNAL_ERROR", "resolved note is missing from the planner view");
      return note;
    });
    const nonMelodic = notes
      .map((note) => ({ note, event: loaded.eventByIndex.get(note.indexInGroup) }))
      .find(({ event }) => event && !event.melodicEligible);
    if (nonMelodic?.event) {
      warnings.push({
        code: "NON_MELODIC_SPECIAL_EVENT_SKIPPED",
        noteIndex: nonMelodic.note.indexInGroup,
        semanticRole: nonMelodic.event.semanticRole,
        evidence: nonMelodic.event.semanticEvidence,
        message: "Skipped a pitch technique that targets a non-melodic special lyric event.",
      });
      continue;
    }
    selected.push({ requestIndex, gesture, notes });
  }
  return selected;
}

function loadCapturedBaselines(
  loaded: PlannerLoaded,
  requiresVibratoEnvelope: boolean
): BaselineMap {
  const parameters = requiredPitchTechniqueAutomationParameters(requiresVibratoEnvelope);
  if (loaded.stored.context.automationCaptured !== true) {
    throw pitchTechniqueCaptureEvidenceRequired(parameters, ["automation"]);
  }
  const captured = loaded.stored.context.automationByOccurrence?.[loaded.scope.occurrenceOrdinal] ?? [];
  const baselines = new Map();
  for (const parameter of parameters) {
    const curve = captured.find((item) => item?.resolvedParameter === parameter);
    if (!curve) throw pitchTechniqueCaptureEvidenceRequired(parameters, [parameter]);
    baselines.set(
      parameter,
      createCapturedAutomationBaseline({
        curve,
        contextId: loaded.stored.contextId,
        parameter,
      }),
    );
  }
  return baselines;
}

function buildTechniqueCandidates(
  selected: SelectedGesture[],
  loaded: PlannerLoaded,
  input: PlanInput
): TechniqueCandidate[] {
  return selected.map(({ requestIndex, gesture, notes }) => {
    if (gesture.type === "transition") {
      const [fromNote, toNote] = notes;
      const from = noteWithSeconds(fromNote, loaded);
      const to = noteWithSeconds(toNote, loaded);
      const transition = compilePitchDeltaTransition({
        fromNote: from,
        toNote: to,
        widthSeconds: gesture.width.seconds,
        curve: gesture.curve,
        maxAbsPitchDeltaCent: input.constraints.maxAbsPeakSemitone * 100,
      });
      return {
        id: `request_${requestIndex}`,
        requestIndex,
        kind: "portamento",
        anchors: { fromNote: fromNote.indexInGroup, toNote: toNote.indexInGroup },
        priority: gesture.priority,
        exclusive: false,
        model: gesture.curve.family === "linear"
          ? { family: "linear" }
          : {
              family: "richards_segment_normalized",
              inflectionRatio: gesture.curve.inflectionRatio,
              sharpness: gesture.curve.sharpness,
              asymmetryLogB: gesture.curve.asymmetryLogB,
            },
        span: { fromSeconds: transition.fromSeconds, toSeconds: transition.toSeconds },
      };
    }
    const [note] = notes;
    const noteTiming = noteWithSeconds(note, loaded);
    if (gesture.type === "transient") {
      const fromSeconds = noteTiming.onsetSeconds + gesture.onsetSeconds;
      const toSeconds = fromSeconds + gesture.spanSeconds;
      assertProjectSeconds(fromSeconds, toSeconds, loaded, "transient");
      if (Math.abs(gesture.peakSemitone) > input.constraints.maxAbsPeakSemitone) {
        throw codedError("CONSTRAINT_VIOLATION", "transient peak exceeds constraints.maxAbsPeakSemitone", {
          peakSemitone: gesture.peakSemitone,
          maxAbsPeakSemitone: input.constraints.maxAbsPeakSemitone,
        });
      }
      // 编译一次以提前报告 tail/taper 关系错误，避免把失败拖到密封之后。
      compileFirstPeakTransient({
        peakSemitone: gesture.peakSemitone,
        peakTimeSeconds: gesture.peakTimeSeconds,
        dampingRatio: gesture.dampingRatio,
        onsetSeconds: fromSeconds,
        spanSeconds: gesture.spanSeconds,
        tailPolicy: gesture.tailPolicy,
        maxFitErrorCent: input.constraints.maxFitErrorCent,
        sampleIntervalSeconds: BASE_SAMPLE_INTERVAL_SECONDS,
      });
      return {
        id: `request_${requestIndex}`,
        requestIndex,
        kind: "transient",
        anchors: { note: note.indexInGroup },
        priority: gesture.priority,
        exclusive: false,
        model: {
          family: "first_peak_transient",
          intent: gesture.intent,
          peakSemitone: gesture.peakSemitone,
          peakTimeSeconds: gesture.peakTimeSeconds,
          dampingRatio: gesture.dampingRatio,
          onsetSeconds: fromSeconds,
          spanSeconds: gesture.spanSeconds,
          tailPolicy: gesture.tailPolicy,
          taperRatio: TRANSIENT_TAPER_RATIO,
          maxFitErrorCent: input.constraints.maxFitErrorCent,
          sampleIntervalSeconds: BASE_SAMPLE_INTERVAL_SECONDS,
        },
        span: { fromSeconds, toSeconds },
      };
    }
    const durationSeconds = noteTiming.endSeconds - noteTiming.onsetSeconds;
    const startSeconds = noteTiming.onsetSeconds + durationSeconds * gesture.startRatio;
    const endSeconds = noteTiming.onsetSeconds + durationSeconds * gesture.endRatio;
    assertProjectSeconds(startSeconds, endSeconds, loaded, "vibrato");
    if (gesture.source === "explicit_pitch_delta") {
      if (
        Math.max(Math.abs(gesture.depthSemitone), Math.abs(gesture.endDepthSemitone))
        > input.constraints.maxAbsPeakSemitone
      ) {
        throw codedError("CONSTRAINT_VIOLATION", "vibrato depth exceeds constraints.maxAbsPeakSemitone", {
          maximumDepthSemitone: Math.max(Math.abs(gesture.depthSemitone), Math.abs(gesture.endDepthSemitone)),
          maxAbsPeakSemitone: input.constraints.maxAbsPeakSemitone,
        });
      }
      return {
        id: `request_${requestIndex}`,
        requestIndex,
        kind: "vibrato",
        anchors: { note: note.indexInGroup },
        priority: gesture.priority,
        exclusive: false,
        model: {
          family: "time_varying_vibrato",
          source: "explicit_pitch_delta",
          startRatio: gesture.startRatio,
          endRatio: gesture.endRatio,
          startSeconds,
          endSeconds,
          rateHz: gesture.rateHz,
          endRateHz: gesture.endRateHz,
          depthSemitone: gesture.depthSemitone,
          endDepthSemitone: gesture.endDepthSemitone,
          centerDriftSemitone: gesture.centerDriftSemitone,
          phaseRad: gesture.phaseRad,
          fadeInSeconds: gesture.fadeInSeconds,
          fadeOutSeconds: gesture.fadeOutSeconds,
        },
        span: { fromSeconds: startSeconds, toSeconds: endSeconds },
      };
    }
    return {
      id: `request_${requestIndex}`,
      requestIndex,
      kind: "vibrato",
      anchors: { note: note.indexInGroup },
      priority: gesture.priority,
      exclusive: false,
      model: {
        family: "host_envelope",
        source: "host_envelope",
        startRatio: gesture.startRatio,
        endRatio: gesture.endRatio,
        startSeconds,
        endSeconds,
        envelopeScale: gesture.envelopeScale,
      },
      span: { fromSeconds: startSeconds, toSeconds: endSeconds },
    };
  });
}

function buildTechniqueIr({ input, loaded, techniques, baselines, hostProfileHash }: {
  input: PlanInput;
  loaded: PlannerLoaded;
  techniques: TechniqueCandidate[];
  baselines: BaselineMap;
  hostProfileHash: string;
}): PlannerIr {
  const requiredParameters = requiredPitchTechniqueAutomationParameters(
    techniques.some((technique) => technique.kind === "vibrato")
  );
  return normalizeTechniqueIr({
    schemaVersion: 1,
    modelVersion: "pitch-techniques-v1",
    scope: {
      contextId: input.contextId,
      occurrence: input.occurrence,
      expectedTargetGroupUuid: loaded.occurrence.targetGroupUuid,
    },
    timeDomain: "seconds",
    referenceFrame: "pitch_delta_contribution_cents",
    techniques,
    composition: {
      rule: "sum_then_clamp",
      maxAbsCents: input.constraints.maxAbsPeakSemitone * 100,
      overlapPolicy: "explicit_priority_then_canonical_key",
    },
    target: {
      surface: "pitchDelta",
      compositionMode: "baseline_plus_contribution",
      mutationMode: "replace",
      referenceFrame: "pitch_delta_contribution_cents",
      requiredInclude: {
        include: [...PITCH_TECHNIQUE_CAPTURE_INCLUDE],
        automationParameters: requiredParameters,
      },
      baselineGuard: Object.fromEntries(requiredParameters.map((parameter) => [
        `${parameter}Fingerprint`,
        requireBaseline(baselines, parameter).fingerprint,
      ])),
      interpolationEvidence: Object.fromEntries(requiredParameters.map((parameter) => [
        parameter,
        requireBaseline(baselines, parameter).interpolationEvidence,
      ])),
      hostProfileHash,
    },
  }) as PlannerIr;
}

function compileAutomationPlan({ input, loaded, ir, baselines, vibratoGate }: {
  input: PlanInput;
  loaded: PlannerLoaded;
  ir: PlannerIr;
  baselines: BaselineMap;
  vibratoGate: VibratoGate | null;
}): CompiledAutomationPlan {
  const warnings: Warning[] = [];
  const pitchTechniques = ir.techniques.filter(isPitchTechnique);
  const envelopeTechniques = ir.techniques.filter(isEnvelopeTechnique);
  const curves: ReplaceCurve[] = [];
  let pitchDetail: PlannerDetail | null = null;
  if (pitchTechniques.length > 0) {
    const pitchIr = normalizeTechniqueIr({
      ...ir,
      techniques: pitchTechniques.map((technique) => ({
        id: technique.id,
        kind: technique.kind,
        anchors: technique.anchors,
        priority: technique.priority,
        exclusive: technique.exclusive,
        model: technique.model,
        span: technique.span,
      })),
      target: pitchOnlyTarget(ir.target),
    }) as PlannerIr;
    const pitch = compilePitchDeltaCurves({
      input,
      loaded,
      ir: pitchIr,
      baseline: requireBaseline(baselines, "pitchDelta"),
    });
    curves.push(...pitch.curves);
    warnings.push(...pitch.warnings);
    pitchDetail = pitch.detail;
  }
  if (envelopeTechniques.length > 0) {
    const envelope = compileEnvelopeScaleCurves({
      input,
      loaded,
      techniques: envelopeTechniques,
      baseline: requireBaseline(baselines, "vibratoEnv"),
    });
    curves.push(...envelope.curves);
    warnings.push(...envelope.warnings);
  }
  const explicit = ir.techniques.filter(isExplicitVibratoTechnique);
  if (explicit.length > 0) {
    const suppressed = compileExplicitVibratoSuppression({
      input,
      loaded,
      techniques: explicit,
      baseline: requireBaseline(baselines, "vibratoEnv"),
      gate: vibratoGate,
    });
    curves.push(...suppressed.curves);
  }
  const totalPoints = curves.reduce((total, curve) => total + decodeDense(curve.points).length, 0);
  if (totalPoints > input.constraints.maxTotalPoints) {
    throw codedError("PITCH_DELTA_POINT_BUDGET_EXCEEDED", "compiled points exceed constraints.maxTotalPoints", {
      maximum: input.constraints.maxTotalPoints,
      actual: totalPoints,
    });
  }
  return {
    curves,
    warnings,
    pointCount: totalPoints,
    detail: pitchDetail,
  };
}

function compilePitchDeltaCurves({ input, loaded, ir, baseline }: {
  input: PlanInput;
  loaded: PlannerLoaded;
  ir: PlannerIr;
  baseline: CapturedAutomationBaseline;
}): { curves: ReplaceCurve[]; warnings: Warning[]; detail: PlannerDetail } {
  const descriptors = buildPitchDescriptors(ir, loaded, input);
  const mandatory = buildPitchMandatoryAnchors({ descriptors, ir, baseline, loaded, input });
  const grid = buildTechniqueGrid({
    techniques: ir.techniques,
    mandatoryTimes: mandatory.map((anchor) => anchor.timeSeconds),
    baseline,
    loaded,
    maxPoints: input.constraints.maxTotalPoints,
    vibratoRateHz: maximumVibratoRate(ir.techniques),
  });
  const baselineCents = grid.seconds.map((seconds, index) => (
    grid.finiteMask[index] ? evaluateBaselineAtSeconds(baseline, seconds, loaded) : null
  ));
  const techniqueValues = ir.techniques.map((technique) => ({
    canonicalKey: technique.canonicalKey,
    values: grid.seconds.map((seconds, index) => (
      grid.finiteMask[index]
        ? requireDescriptor(descriptors, technique.canonicalKey).evaluate(seconds)
        : null
    )),
  }));
  const composition = composeTechniqueContributions({
    ir,
    seconds: grid.seconds,
    finiteMask: grid.finiteMask,
    techniqueValues,
    baselineCents,
  });
  const evidence: Record<string, unknown> = deepFreeze({
    notes: loaded.notes.map((note) => ({
      indexInGroup: note.indexInGroup,
      onsetBlick: note.onsetBlick,
      durationBlick: note.durationBlick,
      pitchSemitone: note.pitchSemitone,
    })),
    occurrenceTimeOffsetBlick: loaded.timeOffsetBlick,
    tempoMarks: loaded.tempoMarks,
    quarterBlick: loaded.quarterBlick,
    baselineCents,
    mandatoryAnchors: mandatory,
  });
  const plan = compilePitchDeltaMutationPlan({
    ir,
    composition,
    evidence,
    maxPoints: input.constraints.maxTotalPoints,
  });
  const curves = attachHostInterpolation({
    curves: plan.mutation.curves.map(requireReplaceCurve),
    baseline,
    mandatoryAnchors: mandatory,
    maxFitErrorCent: input.constraints.maxFitErrorCent,
    loaded,
    descriptors,
  });
  return {
    curves,
    warnings: composition.warnings,
    detail: { ir, composition, evidence, compiler: plan },
  };
}

function compileEnvelopeScaleCurves({ input, loaded, techniques, baseline }: {
  input: PlanInput;
  loaded: PlannerLoaded;
  techniques: EnvelopeVibratoTechnique[];
  baseline: CapturedAutomationBaseline;
}): { curves: ReplaceCurve[]; warnings: Warning[] } {
  const grid = buildTechniqueGrid({
    techniques,
    mandatoryTimes: techniques.flatMap((technique) => [technique.span.fromSeconds, technique.span.toSeconds]),
    baseline,
    loaded,
    maxPoints: input.constraints.maxTotalPoints,
    vibratoRateHz: 0,
  });
  const runs = splitGridRuns(grid);
  const curves: ReplaceCurve[] = [];
  for (const run of runs) {
    const points = run.map(({ seconds }) => {
      const blick = localBlickAtSeconds(seconds, loaded);
      const factor = techniques.reduce((product, technique) => (
        seconds >= technique.span.fromSeconds && seconds <= technique.span.toSeconds
          ? product * technique.model.envelopeScale
          : product
      ), 1);
      return { blick, value: quantize(evaluateCapturedAutomation(baseline, blick) * factor) };
    });
    const normalized = normalizePlannedPoints(points, "vibratoEnv");
    if (normalized.every((point) => sameValue(point.value, evaluateCapturedAutomation(baseline, point.blick)))) {
      continue;
    }
    const mandatory = normalized.filter((point) => (
      techniques.some((technique) => (
        point.blick === localBlickAtSeconds(technique.span.fromSeconds, loaded)
        || point.blick === localBlickAtSeconds(technique.span.toSeconds, loaded)
      ))
    ));
    curves.push(attachOneHostInterpolation({
      curve: encodeReplaceCurve("vibratoEnv", normalized),
      baseline,
      mandatoryPoints: mandatory,
      maxFitErrorCent: input.constraints.maxFitErrorCent,
    }));
  }
  return { curves, warnings: [] };
}

function compileExplicitVibratoSuppression({ input, loaded, techniques, baseline, gate }: {
  input: PlanInput;
  loaded: PlannerLoaded;
  techniques: ExplicitVibratoTechnique[];
  baseline: CapturedAutomationBaseline;
  gate: VibratoGate | null;
}): { curves: ReplaceCurve[] } {
  if (!gate?.suppression) {
    throw codedError("HOST_SEMANTIC_UNCONFIRMED", "explicit pitchDelta vibrato has no confirmed safe vibratoEnv suppression", {
      semantic: "vibrato.hostEnvelopeWithExplicitPitchDelta",
    });
  }
  const value = gate.suppression.value;
  const grid = buildTechniqueGrid({
    techniques,
    mandatoryTimes: techniques.flatMap((technique) => [technique.span.fromSeconds, technique.span.toSeconds]),
    baseline,
    loaded,
    maxPoints: input.constraints.maxTotalPoints,
    vibratoRateHz: 0,
  });
  const curves: ReplaceCurve[] = [];
  for (const run of splitGridRuns(grid)) {
    const points = normalizePlannedPoints(
      run.map(({ seconds }) => ({ blick: localBlickAtSeconds(seconds, loaded), value })),
      "vibratoEnv",
    );
    curves.push(attachOneHostInterpolation({
      curve: encodeReplaceCurve("vibratoEnv", points),
      baseline,
      mandatoryPoints: [firstPoint(points), lastPoint(points)],
      maxFitErrorCent: input.constraints.maxFitErrorCent,
    }));
  }
  return { curves };
}

function buildPitchDescriptors(
  ir: PlannerIr,
  loaded: PlannerLoaded,
  input: PlanInput
): DescriptorMap {
  const descriptors: DescriptorMap = new Map();
  for (const technique of ir.techniques) {
    if (technique.kind === "portamento") {
      const from = noteWithSeconds(requireLoadedNote(loaded, technique.anchors.fromNote), loaded);
      const to = noteWithSeconds(requireLoadedNote(loaded, technique.anchors.toNote), loaded);
      const compiled = compilePitchDeltaTransition({
        fromNote: from,
        toNote: to,
        widthSeconds: technique.span.toSeconds - technique.span.fromSeconds,
        curve: technique.model.family === "linear"
          ? { family: "linear" }
          : {
              family: "richards",
              inflectionRatio: technique.model.inflectionRatio,
              sharpness: technique.model.sharpness,
              asymmetryLogB: technique.model.asymmetryLogB,
            },
        maxAbsPitchDeltaCent: input.constraints.maxAbsPeakSemitone * 100,
      });
      descriptors.set(technique.canonicalKey, {
        technique,
        compiled,
        evaluate: (seconds: number, side: TransitionSide = "auto") => evaluateTransitionContribution({
          technique,
          compiled,
          seconds,
          side,
        }),
      });
      continue;
    }
    if (technique.kind === "transient") {
      const compiled = compileFirstPeakTransient({
        peakSemitone: technique.model.peakSemitone,
        peakTimeSeconds: technique.model.peakTimeSeconds,
        dampingRatio: technique.model.dampingRatio,
        onsetSeconds: technique.model.onsetSeconds,
        spanSeconds: technique.model.spanSeconds,
        tailPolicy: technique.model.tailPolicy,
        maxFitErrorCent: technique.model.maxFitErrorCent,
        sampleIntervalSeconds: technique.model.sampleIntervalSeconds,
      });
      descriptors.set(technique.canonicalKey, {
        technique,
        compiled,
        evaluate: (seconds: number) => compiled.valueAt(seconds) * 100,
      });
      continue;
    }
    if (!isExplicitVibratoTechnique(technique)) {
      throw new Error("pitch-only TechniqueIR contains a host-envelope technique");
    }
    const model = technique.model;
    descriptors.set(technique.canonicalKey, {
      technique,
      evaluate: (seconds: number) => timeVaryingVibrato(seconds, {
        startSeconds: model.startSeconds,
        endSeconds: model.endSeconds,
        rateStartHz: model.rateHz,
        rateEndHz: model.endRateHz,
        depthStartSemitone: model.depthSemitone,
        depthEndSemitone: model.endDepthSemitone,
        centerStartSemitone: 0,
        centerEndSemitone: model.centerDriftSemitone,
        phaseRad: model.phaseRad,
        fadeInSeconds: model.fadeInSeconds,
        fadeOutSeconds: model.fadeOutSeconds,
      }) * 100,
    });
  }
  return descriptors;
}

function evaluateTransitionContribution({ technique, compiled, seconds, side }: {
  technique: PortamentoTechnique;
  compiled: CompiledTransition;
  seconds: number;
  side: TransitionSide;
}): number {
  if (
    seconds < technique.span.fromSeconds - TECHNIQUE_SECOND_QUANTUM
    || seconds > technique.span.toSeconds + TECHNIQUE_SECOND_QUANTUM
  ) {
    return 0;
  }
  const boundedSeconds = Math.max(
    compiled.fromSeconds,
    Math.min(compiled.toSeconds, seconds),
  );
  return compiled.contributionCentAt(boundedSeconds, side);
}

function buildPitchMandatoryAnchors({ descriptors, ir, baseline, loaded, input }: {
  descriptors: DescriptorMap;
  ir: PlannerIr;
  baseline: CapturedAutomationBaseline;
  loaded: PlannerLoaded;
  input: PlanInput;
}): MandatoryAnchor[] {
  const anchors: MandatoryAnchor[] = [];
  const totalAt = (
    seconds: number,
    current: string | null = null,
    side: TransitionSide = "auto"
  ) => quantize(
    Math.max(
      -ir.composition.maxAbsCents,
      Math.min(
        ir.composition.maxAbsCents,
        [...descriptors.values()].reduce(
          (total, descriptor) => total + descriptor.evaluate(
            seconds,
            descriptor.technique.canonicalKey === current ? side : "auto",
          ),
          0,
        ),
      ),
    ),
  );
  const push = (
    descriptor: PitchDescriptor,
    role: string,
    seconds: number,
    side: TransitionSide = "auto",
    localBlick: number | null = null
  ) => {
    const blick = localBlick ?? localBlickAtSeconds(seconds, loaded);
    anchors.push({
      canonicalKey: descriptor.technique.canonicalKey,
      role,
      timeSeconds: seconds,
      contributionCents: totalAt(seconds, descriptor.technique.canonicalKey, side),
      baselineCents: evaluateCapturedAutomation(baseline, blick),
    });
  };
  for (const descriptor of descriptors.values()) {
    const { technique } = descriptor;
    if (isTransitionDescriptor(descriptor)) {
      const transitionTechnique = descriptor.technique;
      const boundaryLocalBlick = requireLoadedNote(
        loaded,
        transitionTechnique.anchors.toNote
      ).onsetBlick;
      push(
        descriptor,
        "start",
        transitionTechnique.span.fromSeconds,
        "auto",
        localBlickAtSeconds(descriptor.compiled.fromSeconds, loaded),
      );
      push(descriptor, "boundary_before", descriptor.compiled.boundarySeconds, "before", boundaryLocalBlick - 1);
      push(descriptor, "boundary_at", descriptor.compiled.boundarySeconds, "at", boundaryLocalBlick);
      push(
        descriptor,
        "end",
        transitionTechnique.span.toSeconds,
        "auto",
        localBlickAtSeconds(descriptor.compiled.toSeconds, loaded),
      );
      if (transitionTechnique.model.family === "richards_segment_normalized") {
        push(
          descriptor,
          "inflection",
          transitionTechnique.span.fromSeconds
            + (transitionTechnique.span.toSeconds - transitionTechnique.span.fromSeconds)
              * transitionTechnique.model.inflectionRatio,
        );
      }
      continue;
    }
    push(descriptor, "start", technique.span.fromSeconds);
    if (isTransientDescriptor(descriptor)) {
      const transientTechnique = descriptor.technique;
      push(
        descriptor,
        "peak",
        transientTechnique.model.onsetSeconds + transientTechnique.model.peakTimeSeconds
);
      if (transientTechnique.model.tailPolicy === "continuous_taper") {
        push(
          descriptor,
          "taper_start",
          transientTechnique.model.onsetSeconds
            + transientTechnique.model.spanSeconds * (1 - TRANSIENT_TAPER_RATIO),
        );
      }
    } else {
      if (!isVibratoDescriptor(descriptor)) {
        throw new Error("unknown pitch descriptor kind");
      }
      const vibratoTechnique = descriptor.technique;
      const duration = vibratoTechnique.span.toSeconds - vibratoTechnique.span.fromSeconds;
      push(
        descriptor,
        "fade_in_end",
        Math.min(
          vibratoTechnique.span.toSeconds,
          vibratoTechnique.span.fromSeconds + vibratoTechnique.model.fadeInSeconds
        )
);
      push(
        descriptor,
        "fade_out_start",
        Math.max(
          vibratoTechnique.span.fromSeconds,
          vibratoTechnique.span.toSeconds - vibratoTechnique.model.fadeOutSeconds
        )
);
      const extrema = vibratoExtrema(descriptor, duration, input.constraints.maxTotalPoints);
      extrema.forEach((seconds, index) => push(descriptor, `extremum_${alphabeticOrdinal(index)}`, seconds));
    }
    push(descriptor, "end", technique.span.toSeconds);
  }
  return anchors.sort((left, right) => (
    left.timeSeconds - right.timeSeconds
    || left.canonicalKey.localeCompare(right.canonicalKey)
    || left.role.localeCompare(right.role)
  ));
}

function vibratoExtrema(
  descriptor: VibratoDescriptor,
  duration: number,
  pointBudget: number
): number[] {
  const rate = Math.max(descriptor.technique.model.rateHz, descriptor.technique.model.endRateHz);
  const samples = Math.min(pointBudget, Math.max(8, Math.ceil(duration * rate * 24)));
  const result = [];
  let previous = descriptor.evaluate(descriptor.technique.span.fromSeconds);
  let current = descriptor.evaluate(descriptor.technique.span.fromSeconds + duration / samples);
  for (let index = 1; index < samples; index += 1) {
    const seconds = descriptor.technique.span.fromSeconds + (duration * index) / samples;
    const next = descriptor.evaluate(descriptor.technique.span.fromSeconds + (duration * (index + 1)) / samples);
    if ((current >= previous && current > next) || (current <= previous && current < next)) result.push(seconds);
    previous = current;
    current = next;
  }
  return result;
}

function alphabeticOrdinal(index: number): string {
  let remaining = index;
  let output = "";
  do {
    output = String.fromCharCode(97 + (remaining % 26)) + output;
    remaining = Math.floor(remaining / 26) - 1;
  } while (remaining >= 0);
  return output;
}

function buildTechniqueGrid({ techniques, mandatoryTimes, baseline, loaded, maxPoints, vibratoRateHz }: {
  techniques: PlannerTechnique[];
  mandatoryTimes: number[];
  baseline: CapturedAutomationBaseline;
  loaded: PlannerLoaded;
  maxPoints: number;
  vibratoRateHz: number;
}): TechniqueGrid {
  const spans = mergeSpans(techniques.map((technique) => technique.span));
  const step = vibratoRateHz > 0
    ? Math.min(BASE_SAMPLE_INTERVAL_SECONDS, 1 / (vibratoRateHz * 24))
    : BASE_SAMPLE_INTERVAL_SECONDS;
  const samples: GridSample[] = [];
  for (const span of spans) {
    const steps = Math.max(1, Math.ceil((span.toSeconds - span.fromSeconds) / step));
    for (let index = 0; index <= steps; index += 1) {
      samples.push({ seconds: span.fromSeconds + ((span.toSeconds - span.fromSeconds) * index) / steps, finite: true });
    }
    for (const seconds of mandatoryTimes) {
      if (seconds >= span.fromSeconds && seconds <= span.toSeconds) samples.push({ seconds, finite: true });
    }
    for (const point of baseline.points) {
      const seconds = secondsAtBlick(
        loaded.tempoMarks,
        loaded.quarterBlick,
        point.blick + loaded.timeOffsetBlick,
      );
      if (
        typeof seconds === "number"
        && Number.isFinite(seconds)
        && seconds >= span.fromSeconds
        && seconds <= span.toSeconds
      ) {
        samples.push({ seconds, finite: true });
      }
    }
  }
  for (let index = 1; index < spans.length; index += 1) {
    samples.push({
      seconds: (spans[index - 1].toSeconds + spans[index].fromSeconds) / 2,
      finite: false,
    });
  }
  const deduped = new Map<number, boolean>();
  for (const sample of samples) {
    const seconds = quantizeSeconds(sample.seconds);
    const existing = deduped.get(seconds);
    if (existing === undefined || sample.finite) deduped.set(seconds, sample.finite);
  }
  const ordered = [...deduped.entries()].sort((left, right) => left[0] - right[0]);
  const finiteCount = ordered.filter(([, finite]) => finite).length;
  if (finiteCount > maxPoints) {
    throw codedError("PITCH_DELTA_POINT_BUDGET_EXCEEDED", "technique sampling exceeds constraints.maxTotalPoints", {
      maximum: maxPoints,
      actual: finiteCount,
    });
  }
  return {
    seconds: ordered.map(([seconds]) => seconds),
    finiteMask: ordered.map(([, finite]) => finite),
  };
}

function splitGridRuns(grid: TechniqueGrid): Array<Array<{ seconds: number }>> {
  const runs = [];
  let active = [];
  for (let index = 0; index < grid.seconds.length; index += 1) {
    if (!grid.finiteMask[index]) {
      if (active.length > 0) runs.push(active);
      active = [];
      continue;
    }
    active.push({ seconds: grid.seconds[index] });
  }
  if (active.length > 0) runs.push(active);
  return runs;
}

function attachHostInterpolation({
  curves,
  baseline,
  mandatoryAnchors,
  maxFitErrorCent,
  loaded,
  descriptors,
}: {
  curves: ReplaceCurve[];
  baseline: CapturedAutomationBaseline;
  mandatoryAnchors: MandatoryAnchor[];
  maxFitErrorCent: number;
  loaded: PlannerLoaded;
  descriptors: DescriptorMap;
}): ReplaceCurve[] {
  return curves.map((curve) => {
    const points = decodeAutomationPoints(curve.points);
    const mandatoryPoints = mandatoryAnchors
      .flatMap((anchor) => {
        const blick = anchorLocalBlick(anchor, loaded, descriptors);
        if (blick < curve.range.fromBlick || blick > curve.range.toBlick) return [];
        return [{ blick, value: pointValueAt(points, blick) }];
      });
    return attachOneHostInterpolation({ curve, baseline, mandatoryPoints, maxFitErrorCent });
  });
}

function attachOneHostInterpolation({ curve, baseline, mandatoryPoints, maxFitErrorCent }: {
  curve: ReplaceCurve;
  baseline: CapturedAutomationBaseline;
  mandatoryPoints: AutomationPoint[];
  maxFitErrorCent: number;
}): ReplaceCurve {
  const points = decodeAutomationPoints(curve.points);
  const range = curve.range;
  const finalSupport = replaceAutomationPoints(baseline, range, points);
  const mandatory = dedupePointSamples([
    ...mandatoryPoints,
    firstPoint(points),
    lastPoint(points),
  ], "mandatory");
  const baselineBlicks = dedupeIntegers([
    firstPoint(points).blick,
    lastPoint(points).blick,
    ...baseline.points
      .filter((point) => point.blick >= range.fromBlick && point.blick <= range.toBlick)
      .map((point) => point.blick),
  ]).slice(0, HOST_INTERPOLATION_MAX_MANDATORY_SAMPLES);
  const baselineSamples = baselineBlicks.map((blick) => ({
    blick,
    value: evaluateCapturedAutomation(baseline, blick),
  }));
  const adaptiveMidpoints = buildHostInterpolationAdaptiveMidpoints({
    points,
    evaluationPoints: finalSupport,
    interpolationMethod: baseline.method,
    defaultValue: baseline.defaultValue,
    excludedBlicks: mandatory.map((sample) => sample.blick),
  });
  return {
    ...curve,
    hostInterpolation: buildHostInterpolationPostcondition({
      interpolationEvidence: baseline.interpolationEvidence,
      baselineSamples,
      mandatorySamples: mandatory,
      adaptiveMidpoints,
      maxFitErrorCent,
    }),
  };
}

function encodeReplaceCurve(parameter: string, points: AutomationPoint[]): ReplaceCurve {
  const normalized = normalizePlannedPoints(points, parameter);
  return {
    parameter,
    mode: "replace",
    range: {
      fromBlick: firstPoint(normalized).blick,
      toBlick: lastPoint(normalized).blick,
      coordinate: "local",
    },
    points: encodeDense(normalized, DENSE_POINT_PROFILE),
  };
}

function normalizePlannedPoints(
  points: AutomationPoint[],
  parameter: string
): AutomationPoint[] {
  const byBlick = new Map<number, number>();
  for (const point of points) {
    if (!Number.isSafeInteger(point.blick) || !Number.isFinite(point.value)) {
      throw codedError("TIME_AXIS_MAPPING_UNAVAILABLE", `cannot map ${parameter} plan to local BLICK`);
    }
    const previous = byBlick.get(point.blick);
    if (previous !== undefined && !sameValue(previous, point.value)) {
      throw codedError("PITCH_DELTA_TIME_RESOLUTION_TOO_COARSE", "different values collapse to one BLICK", {
        parameter,
        blick: point.blick,
      });
    }
    byBlick.set(point.blick, quantize(point.value));
  }
  const normalized = [...byBlick.entries()]
    .map(([blick, value]) => ({ blick, value }))
    .sort((left, right) => left.blick - right.blick);
  if (
    normalized.length < 2
    || lastPoint(normalized).blick <= firstPoint(normalized).blick
  ) {
    throw codedError("PITCH_DELTA_RUN_TOO_SHORT", `${parameter} needs two distinct local BLICK points`);
  }
  if (normalized.length > 2000) {
    throw codedError("PITCH_DELTA_CURVE_POINT_BUDGET_EXCEEDED", `${parameter} exceeds 2000 points`);
  }
  return normalized;
}

function sealPlanResponse({ input, loaded, ir, compiled, warnings, artifactStore, sessionId }: SealResponseOptions) {
  if (!artifactStore || !sessionId) throw planSealError();
  const expectedNotes = selectedExpectedNotes(ir, loaded);
  const planId = `plan_${canonicalHashHex({
    contextId: input.contextId,
    occurrence: input.occurrence,
    ir,
    curves: compiled.curves,
  }).slice(0, 16)}`;
  const mutationRequest = {
    target: {
      contextId: input.contextId,
      occurrence: input.occurrence,
      ...(loaded.occurrence.targetGroupUuid
        ? { expectedGroupUuid: loaded.occurrence.targetGroupUuid }
        : {}),
      expectedTimeOffsetBlick: loaded.timeOffsetBlick,
      ...(expectedNotes.length > 0 ? { expectedNotes } : {}),
    },
    curves: compiled.curves,
    action: "dry_run",
    atomic: true,
    undoLabel: `sv_plan_pitch_gesture ${planId}`,
  };
  let correctionTarget = null;
  if (input.retainCorrectionTarget) {
    if (ir.techniques.some((technique) => technique.kind === "vibrato")) {
      throw codedError(
        "CORRECTION_TARGET_UNAVAILABLE",
        "retainCorrectionTarget is unavailable for plans that touch vibratoEnv",
      );
    }
    correctionTarget = buildCorrectionTarget(compiled.detail, loaded);
  }
  let artifact;
  try {
    const sealed = buildPlanArtifact({
      targetTool: "sv_patch_parameter_curves",
      mutationRequest,
      targetGroupUuid: loaded.occurrence.targetGroupUuid ?? undefined,
      occurrence: input.occurrence,
      expectedTimeOffsetBlick: loaded.timeOffsetBlick,
      fingerprints: { expectedNotes },
      capsule: {
        stored: loaded.stored,
        occurrence: loaded.occurrence,
        noteIndexes: expectedNotes.map((note) => note.indexInGroup),
      },
    });
    Object.assign(sealed.payload, {
      pitchTechniques: {
        schemaVersion: 1,
        planId,
        provenance: PROVENANCE,
        ir,
        compiler: compiled.detail?.compiler
          ? {
              planHash: compiled.detail.compiler.planHash,
              summary: compiled.detail.compiler.summary,
            }
          : null,
        ...(correctionTarget ? { correctionTarget } : {}),
      },
    });
    artifact = artifactStore.seal({
      kind: "plan",
      schemaVersion: "1",
      sessionId,
      sourceEpoch: loaded.stored.epoch,
      payload: sealed.payload,
    });
  } catch (error) {
    throw planSealError(error);
  }
  const apply = sealApplyEnvelope(
    buildApplyEnvelope([
      { tool: "sv_patch_parameter_curves", arguments: mutationRequest },
    ], {
      sharedTargetConfirmationRequired: (loaded.occurrence.sharedTargetOccurrences ?? []).length > 1,
    }),
    planReference(artifact),
    artifact.expiresAt,
  );
  const requiresSharedTargetConfirmation = (loaded.occurrence.sharedTargetOccurrences ?? []).length > 1;
  const checklist = [
    "Review the selected note anchors and technique parameters before applying the sealed Automation replacement.",
    "The transaction replaces only its bounded ranges after validating the captured Automation baseline and host interpolation.",
    "Submit apply.arguments with action dry_run before committing the identical arguments.",
    "Musical quality is human_only: audition the result after the verified write.",
  ];
  if (requiresSharedTargetConfirmation) {
    checklist.push(
      "The target NoteGroup is shared by multiple occurrences; commit requires confirmations.allowSharedTargetMutation:true and affects every occurrence.",
    );
  }
  return {
    ok: true,
    status: "planned",
    effects: "none",
    planId,
    data: {
      techniques: ir.techniques.length,
      curves: compiled.curves.length,
      points: compiled.pointCount,
      composition: "baseline_plus_contribution",
      correctionTargetRetained: correctionTarget !== null,
      requiresHumanAudition: true,
    },
    apply,
    review: {
      requiresHumanAudition: true,
      requiresSharedTargetConfirmation,
      replacesCapturedAutomationBaseline: true,
      checklist,
    },
    ...(warnings.length > 0 ? { warnings } : {}),
  };
}

function buildCorrectionTarget(detail: PlannerDetail | null, loaded: PlannerLoaded) {
  const captured = loaded.stored.context.computedPitchByOccurrence?.[loaded.scope.occurrenceOrdinal];
  if (!captured) {
    throw codedError(
      "CORRECTION_TARGET_UNAVAILABLE",
      "retainCorrectionTarget needs captured computedPitch sampling",
      { remediation: correctionTargetCaptureRemediation() }
    );
  }
  const inspection = isPlainRecord(captured?.evidence)
    ? inspectComputedPitchSeries(captured)
    : { status: "incomplete" };
  if (inspection.status === "incomplete") {
    throw codedError("CORRECTION_TARGET_UNAVAILABLE", "retainCorrectionTarget needs captured computedPitch sampling", {
      remediation: correctionTargetCaptureRemediation(),
    });
  }
  if (inspection.status === "mismatch") {
    throw codedError("CORRECTION_TARGET_UNAVAILABLE", "captured computedPitch provenance disagrees", {
      remediation: correctionTargetCaptureRemediation(),
    });
  }
  const composition = detail?.composition;
  if (!composition) {
    throw codedError("CORRECTION_TARGET_UNAVAILABLE", "the plan has no additive pitchDelta composition");
  }
  const grid = buildUniformSecondsGrid({
    startBlick: captured.startBlick,
    intervalBlick: captured.intervalBlick,
    values: captured.values,
    tempoMarks: loaded.tempoMarks,
    quarterBlick: loaded.quarterBlick,
  });
  if (grid.status !== "ready") {
    throw codedError(
      "CORRECTION_TARGET_UNAVAILABLE",
      "captured computedPitch cannot form a uniform-seconds correction target",
      { reason: grid.reason },
    );
  }
  if (grid.frames > CORRECTION_TARGET_PROFILE.maxRows) {
    throw codedError(
      "CORRECTION_TARGET_UNAVAILABLE",
      "captured computedPitch exceeds the retained correction-target frame budget",
      {
        frames: grid.frames,
        maximumFrames: CORRECTION_TARGET_PROFILE.maxRows,
        remediation: { computedPitchSampling: { frames: CORRECTION_TARGET_PROFILE.maxRows } },
      },
    );
  }
  const rows = [];
  for (let index = 0; index < grid.frames; index += 1) {
    const midi = grid.values[index];
    if (typeof midi !== "number" || !Number.isFinite(midi)) continue;
    const contribution = interpolateComposition(composition, grid.timeSeconds[index]);
    if (typeof contribution !== "number" || !Number.isFinite(contribution)) continue;
    const targetCent = midi * 100 + contribution;
    if (!Number.isFinite(targetCent)) continue;
    rows.push({ frame: index, targetCent: quantize(targetCent) });
  }
  if (rows.length === 0) {
    throw codedError("CORRECTION_TARGET_UNAVAILABLE", "captured computedPitch has no finite frames in the planned range");
  }
  return {
    schemaVersion: 2,
    encoding: "dense-table-v1",
    points: encodeDense(rows, CORRECTION_TARGET_PROFILE),
    finiteFrames: rows.length,
    grid: {
      timeGrid: "uniform_seconds",
      startSeconds: grid.timeSeconds[0],
      sampleIntervalSeconds: grid.sampleIntervalSeconds,
      frames: grid.frames,
    },
  };
}

function interpolateComposition(
  composition: InterpolationComposition,
  seconds: number
): number | null {
  const index = composition.seconds.findIndex((entry) => entry >= seconds);
  if (index === -1 || composition.finiteMask[index] !== true) return null;
  if (composition.seconds[index] === seconds) {
    const exact = composition.contributionCents[index];
    return typeof exact === "number" ? exact : null;
  }
  if (index === 0 || composition.finiteMask[index - 1] !== true) return null;
  const leftSeconds = composition.seconds[index - 1];
  const rightSeconds = composition.seconds[index];
  const leftValue = composition.contributionCents[index - 1];
  const rightValue = composition.contributionCents[index];
  if (
    typeof leftSeconds !== "number"
    || typeof rightSeconds !== "number"
    || typeof leftValue !== "number"
    || typeof rightValue !== "number"
  ) {
    return null;
  }
  const ratio = (seconds - leftSeconds) / (rightSeconds - leftSeconds);
  return (1 - ratio) * leftValue + ratio * rightValue;
}

function noChangeResponse(
  input: PlanInput,
  warnings: Warning[],
  { techniques = 0 }: { techniques?: number } = {}
) {
  return {
    ok: true,
    status: "no_change",
    effects: "none",
    data: {
      techniques,
      curves: 0,
      points: 0,
      composition: "baseline_plus_contribution",
      correctionTargetRetained: false,
      requiresHumanAudition: true,
    },
    apply: null,
    ...(warnings.length > 0 ? { warnings } : {}),
  };
}

function selectedExpectedNotes(
  ir: PlannerIr,
  loaded: PlannerLoaded
): NoteFingerprintRecord[] {
  const indexes = new Set<number>();
  for (const technique of ir.techniques) {
    if (technique.kind === "portamento") {
      indexes.add(technique.anchors.fromNote);
      indexes.add(technique.anchors.toNote);
    } else {
      indexes.add(technique.anchors.note);
    }
  }
  return [...indexes]
    .map((index) => requireLoadedNote(loaded, index).fingerprint)
    .map((fingerprint) => projectNoteFingerprint(fingerprint))
    .sort((left, right) => left.indexInGroup - right.indexInGroup);
}

function requireVibratoGate(
  hostProfile: HostProfile | null,
  selected: SelectedGesture[]
): VibratoGate {
  const rawFact = hostProfile?.semantics?.["vibrato.hostEnvelopeWithExplicitPitchDelta"];
  const fact = isPlainRecord(rawFact) ? rawFact : null;
  if (fact?.status !== "confirmed") {
    throw codedError(
      "HOST_SEMANTIC_UNCONFIRMED",
      "Vibrato planning requires confirmed interaction semantics between vibratoEnv and explicit pitchDelta.",
      {
        semantic: "vibrato.hostEnvelopeWithExplicitPitchDelta",
        status: fact?.status ?? "missing",
        evidenceIds: ["H2"],
      },
    );
  }
  const value = fact.value;
  const valueRecord = isPlainRecord(value) ? value : null;
  const explicitPitchDelta = isPlainRecord(valueRecord?.explicitPitchDelta)
    ? valueRecord.explicitPitchDelta
    : null;
  const hostEnvelopeAllowed = value === "baseline_scale"
    || valueRecord?.hostEnvelope === "baseline_scale";
  const suppression = explicitPitchDelta?.vibratoEnv;
  const needsHostEnvelope = selected.some(
    ({ gesture }) => gesture.type === "vibrato" && gesture.source === "host_envelope"
  );
  const needsExplicit = selected.some(
    ({ gesture }) => gesture.type === "vibrato" && gesture.source === "explicit_pitch_delta"
  );
  if (needsHostEnvelope && !hostEnvelopeAllowed) {
    throw codedError("HOST_SEMANTIC_UNCONFIRMED", "Host-envelope vibrato requires confirmed baseline-scale semantics for vibratoEnv.", {
      semantic: "vibrato.hostEnvelopeWithExplicitPitchDelta",
      evidenceIds: ["H2"],
    });
  }
  if (!needsExplicit) return { suppression: null };
  if (
    !isPlainRecord(suppression)
    || suppression.mode !== "replace"
    || typeof suppression.value !== "number"
    || !Number.isFinite(suppression.value)
  ) {
    throw codedError(
      "HOST_SEMANTIC_UNCONFIRMED",
      "Explicit pitchDelta vibrato requires a confirmed safe vibratoEnv suppression value.",
      {
        semantic: "vibrato.hostEnvelopeWithExplicitPitchDelta",
        evidenceIds: ["H2"],
      }
    );
  }
  return { suppression: { value: suppression.value } };
}

function pitchOnlyTarget(target: TechniqueIrTarget): TechniqueIrTarget {
  return {
    surface: "pitchDelta",
    compositionMode: "baseline_plus_contribution",
    mutationMode: "replace",
    referenceFrame: "pitch_delta_contribution_cents",
    // 显式 vibrato 的 pitchDelta 编译仍依赖同一计划里的 vibratoEnv 抑制证据。
    requiredInclude: target.requiredInclude,
    baselineGuard: target.baselineGuard,
    interpolationEvidence: target.interpolationEvidence,
    hostProfileHash: target.hostProfileHash,
  };
}

function noteWithSeconds(note: LoadedNote, loaded: PlannerLoaded): TimedLoadedNote {
  const onsetSeconds = secondsAtBlick(
    loaded.tempoMarks,
    loaded.quarterBlick,
    loaded.timeOffsetBlick + note.onsetBlick,
  );
  const endSeconds = secondsAtBlick(
    loaded.tempoMarks,
    loaded.quarterBlick,
    loaded.timeOffsetBlick + note.endBlick,
  );
  if (
    typeof onsetSeconds !== "number"
    || typeof endSeconds !== "number"
    || !Number.isFinite(onsetSeconds)
    || !Number.isFinite(endSeconds)
    || endSeconds <= onsetSeconds
  ) {
    throw codedError("TIME_AXIS_MAPPING_UNAVAILABLE", "note anchors cannot map to a strictly increasing seconds span");
  }
  return { ...note, onsetSeconds, endSeconds };
}

function assertProjectSeconds(
  fromSeconds: number,
  toSeconds: number,
  loaded: PlannerLoaded,
  label: string
): void {
  if (!Number.isFinite(fromSeconds) || !Number.isFinite(toSeconds) || toSeconds <= fromSeconds) {
    throw codedError("INVALID_ARGUMENTS", `${label} must have a strictly increasing seconds span`);
  }
  const fromBlick = blickAtSeconds(loaded.tempoMarks, loaded.quarterBlick, fromSeconds);
  const toBlick = blickAtSeconds(loaded.tempoMarks, loaded.quarterBlick, toSeconds);
  if (
    typeof fromBlick !== "number"
    || typeof toBlick !== "number"
    || !Number.isFinite(fromBlick)
    || !Number.isFinite(toBlick)
    || fromBlick < 0
    || toBlick < 0
  ) {
    throw codedError("TIME_AXIS_MAPPING_UNAVAILABLE", `${label} cannot map into project BLICK coordinates`);
  }
}

function evaluateBaselineAtSeconds(
  baseline: CapturedAutomationBaseline,
  seconds: number,
  loaded: PlannerLoaded
): number {
  return evaluateCapturedAutomation(baseline, localBlickAtSeconds(seconds, loaded));
}

function localBlickAtSeconds(seconds: number, loaded: PlannerLoaded): number {
  const absolute = blickAtSeconds(loaded.tempoMarks, loaded.quarterBlick, seconds);
  if (typeof absolute !== "number" || !Number.isFinite(absolute)) {
    throw codedError("TIME_AXIS_MAPPING_UNAVAILABLE", "seconds cannot map to local BLICK", { seconds });
  }
  const rounded = Math.round(absolute);
  const local = rounded - loaded.timeOffsetBlick;
  if (!Number.isSafeInteger(local)) {
    throw codedError("TIME_AXIS_MAPPING_UNAVAILABLE", "seconds cannot map to local BLICK", { seconds });
  }
  return local;
}

function anchorLocalBlick(
  anchor: MandatoryAnchor,
  loaded: PlannerLoaded,
  descriptors: DescriptorMap
): number {
  const descriptor = descriptors.get(anchor.canonicalKey);
  if (descriptor && isTransitionDescriptor(descriptor)) {
    if (anchor.role === "start") {
      return localBlickAtSeconds(descriptor.compiled.fromSeconds, loaded);
    }
    if (anchor.role === "end") {
      return localBlickAtSeconds(descriptor.compiled.toSeconds, loaded);
    }
    if (anchor.role === "boundary_before" || anchor.role === "boundary_at") {
      const boundary = requireLoadedNote(
        loaded,
        descriptor.technique.anchors.toNote,
      ).onsetBlick;
      return boundary + (anchor.role === "boundary_before" ? -1 : 0);
    }
  }
  return localBlickAtSeconds(anchor.timeSeconds, loaded);
}

function maximumVibratoRate(techniques: PlannerTechnique[]): number {
  return techniques.reduce((maximum, technique) => (
    isExplicitVibratoTechnique(technique)
      ? Math.max(maximum, technique.model.rateHz, technique.model.endRateHz)
      : maximum
  ), 0);
}

function mergeSpans(spans: TimeSpan[]): TimeSpan[] {
  const sorted = spans
    .map(({ fromSeconds, toSeconds }) => ({ fromSeconds, toSeconds }))
    .sort((left, right) => left.fromSeconds - right.fromSeconds || left.toSeconds - right.toSeconds);
  const merged: TimeSpan[] = [];
  for (const span of sorted) {
    const previous = merged.at(-1);
    if (!previous || span.fromSeconds > previous.toSeconds + TECHNIQUE_SECOND_QUANTUM) {
      merged.push({ ...span });
      continue;
    }
    previous.toSeconds = Math.max(previous.toSeconds, span.toSeconds);
  }
  return merged;
}

function dedupePointSamples(
  points: AutomationPoint[],
  label: string
): AutomationPoint[] {
  const byBlick = new Map<number, number>();
  for (const point of points) {
    const previous = byBlick.get(point.blick);
    if (previous !== undefined && !sameValue(previous, point.value)) {
      throw codedError("MANDATORY_ANCHOR_BLICK_COLLISION", `${label} samples disagree at one BLICK`, {
        blick: point.blick,
      });
    }
    byBlick.set(point.blick, point.value);
  }
  const output = [...byBlick.entries()]
    .map(([blick, value]) => ({ blick, value }))
    .sort((left, right) => left.blick - right.blick);
  if (output.length > HOST_INTERPOLATION_MAX_MANDATORY_SAMPLES) {
    throw codedError("PLAN_VERIFICATION_SAMPLE_BUDGET_EXCEEDED", "mandatory interpolation samples exceed the verifier budget", {
      maximum: HOST_INTERPOLATION_MAX_MANDATORY_SAMPLES,
      actual: output.length,
    });
  }
  return output;
}

function dedupeIntegers(values: number[]): number[] {
  return [...new Set(values)].sort((left, right) => left - right);
}

function pointValueAt(points: AutomationPoint[], blick: number): number {
  const point = points.find((entry) => entry.blick === blick);
  if (!point) {
    throw codedError("INTERPOLATION_EXPECTED_VALUE_MISMATCH", "mandatory anchor is absent from the compiled curve", { blick });
  }
  return point.value;
}

function requireLoadedNote(loaded: PlannerLoaded, index: number): LoadedNote {
  const note = loaded.noteByIndex.get(index);
  if (!note) throw codedError("INTERNAL_ERROR", "TechniqueIR anchor is absent from loaded notes", { index });
  return note;
}

function profileHash(profile: HostProfile | null): string {
  if (typeof profile?.profileHash === "string" && profile.profileHash.length > 0) return profile.profileHash;
  if (typeof profile?.evidenceSha256 === "string" && profile.evidenceSha256.length > 0) {
    return contentHash({ profileId: profile.profileId ?? null, evidenceSha256: profile.evidenceSha256 });
  }
  return contentHash({ kind: "unbound-host-profile", modelVersion: "pitch-techniques-v1" });
}

function assertKnownKeys(
  value: Record<string, unknown>,
  allowed: readonly string[],
  path: string
): void {
  const unknown = Object.keys(value).filter((key) => !allowed.includes(key));
  if (unknown.length > 0) {
    throw codedError("INVALID_ARGUMENTS", `${path} contains unknown field: ${unknown.join(", ")}`, { path, unknown });
  }
}

function requireNoteIndex(value: unknown, path: string): asserts value is number {
  if (typeof value !== "number" || !Number.isSafeInteger(value) || value < 0) {
    throw codedError("INVALID_ARGUMENTS", `${path} must be a non-negative safe integer`);
  }
}

function normalizePriority(value: unknown, path: string): number {
  const policy = PITCH_GESTURE_REQUEST_POLICY.priority;
  if (value === undefined) return policy.default;
  if (
    typeof value !== "number"
    || !Number.isSafeInteger(value)
    || value < policy.minimum
    || value > policy.maximum
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `${path} must be an integer between ${policy.minimum} and ${policy.maximum}`
    );
  }
  return value;
}

function optionalNumber(
  value: unknown,
  policy: NumericPolicy,
  path: string,
  fallback = policy.default
): number {
  if (value === undefined) {
    if (typeof fallback !== "number") {
      throw new Error(`numeric policy for ${path} is missing a default`);
    }
    return fallback;
  }
  requireNumber(value, policy, path);
  return value;
}

function optionalInteger(value: unknown, policy: NumericPolicy, path: string): number {
  if (value === undefined) {
    if (typeof policy.default !== "number") {
      throw new Error(`integer policy for ${path} is missing a default`);
    }
    return policy.default;
  }
  if (
    typeof value !== "number"
    || !Number.isSafeInteger(value)
    || value < policy.minimum
    || value > policy.maximum
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `${path} must be an integer between ${policy.minimum} and ${policy.maximum}`
    );
  }
  return value;
}

function requireNumber(
  value: unknown,
  policy: NumericPolicy,
  path: string
): asserts value is number {
  if (
    typeof value !== "number"
    || !Number.isFinite(value)
    || value < policy.minimum
    || value > policy.maximum
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `${path} must be a number between ${policy.minimum} and ${policy.maximum}`
    );
  }
}

function assertStrictOrder(
  left: number,
  right: number,
  leftName: string,
  rightName: string,
  path: string
): void {
  if (left < right) return;
  throw codedError("INVALID_ARGUMENTS", `${path}.${leftName} must be less than ${rightName}`);
}

function quantize(value: number): number {
  const output = Math.round(value / TECHNIQUE_CENT_QUANTUM) * TECHNIQUE_CENT_QUANTUM;
  return Object.is(output, -0) ? 0 : output;
}

function quantizeSeconds(value: number): number {
  const output = Math.round(value / TECHNIQUE_SECOND_QUANTUM) * TECHNIQUE_SECOND_QUANTUM;
  return Object.is(output, -0) ? 0 : output;
}

function isAllowedValue<T extends string>(
  value: unknown,
  allowed: readonly T[]
): value is T {
  return typeof value === "string" && allowed.some((candidate) => candidate === value);
}

function assertPlannerStored(value: SnapshotEntry): asserts value is PlannerStored {
  const context = value.context;
  if (
    !isPlainRecord(context)
    || context.kind !== "range"
    || !Array.isArray(context.occurrences)
  ) {
    throw codedError("INVALID_CONTEXT", "range context is incomplete");
  }
}

function assertPlannerOccurrence(
  value: RangeOccurrence
): asserts value is PlannerOccurrence {
  if (typeof value.timeOffsetBlick !== "number" || !Number.isSafeInteger(value.timeOffsetBlick)) {
    throw codedError("INVALID_CONTEXT", "occurrence is missing timeOffsetBlick");
  }
  if (value.noteFingerprints !== undefined) {
    for (const fingerprint of value.noteFingerprints) assertNoteFingerprintRecord(fingerprint);
  }
}

function assertNoteFingerprintRecord(
  value: Record<string, unknown>
): asserts value is NoteFingerprintRecord {
  if (
    typeof value.indexInGroup !== "number"
    || typeof value.onsetBlick !== "number"
    || typeof value.durationBlick !== "number"
    || typeof value.pitch !== "number"
    || typeof value.detuneCents !== "number"
    || (typeof value.lyrics !== "string" && value.lyrics !== null)
    || (typeof value.phonemesOverride !== "string" && value.phonemesOverride !== null)
    || (typeof value.languageOverride !== "string" && value.languageOverride !== null)
  ) {
    throw codedError("INVALID_CONTEXT", "captured note fingerprint is incomplete");
  }
}

function requireEventNoteIndex(event: VocalEvent): number {
  const index = event.note.indexInGroup;
  if (typeof index !== "number" || !Number.isSafeInteger(index)) {
    throw new Error("vocal event is missing its normalized note index");
  }
  return index;
}

function isPitchTechnique(
  technique: PlannerTechnique
): technique is PortamentoTechnique | TransientTechnique | ExplicitVibratoTechnique {
  return technique.model.source !== "host_envelope";
}

function isEnvelopeTechnique(
  technique: PlannerTechnique
): technique is EnvelopeVibratoTechnique {
  return technique.model.source === "host_envelope";
}

function isExplicitVibratoTechnique(
  technique: PlannerTechnique
): technique is ExplicitVibratoTechnique {
  return technique.kind === "vibrato" && technique.model.source === "explicit_pitch_delta";
}

function requireBaseline(
  baselines: BaselineMap,
  parameter: PitchTechniqueAutomationParameter
): CapturedAutomationBaseline {
  const baseline = baselines.get(parameter);
  if (!baseline) throw new Error(`missing normalized ${parameter} baseline`);
  return baseline;
}

function requireDescriptor(descriptors: DescriptorMap, key: string): PitchDescriptor {
  const descriptor = descriptors.get(key);
  if (!descriptor) throw new Error(`missing compiled descriptor ${key}`);
  return descriptor;
}

function isTransitionDescriptor(
  descriptor: PitchDescriptor
): descriptor is TransitionDescriptor {
  return descriptor.technique.kind === "portamento" && "compiled" in descriptor;
}

function isTransientDescriptor(
  descriptor: PitchDescriptor
): descriptor is TransientDescriptor {
  return descriptor.technique.kind === "transient" && "compiled" in descriptor;
}

function isVibratoDescriptor(
  descriptor: PitchDescriptor
): descriptor is VibratoDescriptor {
  return isExplicitVibratoTechnique(descriptor.technique) && !("compiled" in descriptor);
}

function assertReplaceCurve(value: unknown): asserts value is ReplaceCurve {
  if (
    !isPlainRecord(value)
    || typeof value.parameter !== "string"
    || value.mode !== "replace"
    || !isPlainRecord(value.range)
    || typeof value.range.fromBlick !== "number"
    || typeof value.range.toBlick !== "number"
    || value.range.coordinate !== "local"
    || !isPlainRecord(value.points)
  ) {
    throw new Error("compiled pitchDelta curve is incomplete");
  }
}

function requireReplaceCurve(value: unknown): ReplaceCurve {
  assertReplaceCurve(value);
  return value;
}

function decodeAutomationPoints(table: DenseTable): AutomationPoint[] {
  return decodeDense(table).map((value) => {
    if (
      typeof value.blick !== "number"
      || typeof value.value !== "number"
      || !Number.isFinite(value.blick)
      || !Number.isFinite(value.value)
    ) {
      throw new Error("decoded automation point is incomplete");
    }
    return { blick: value.blick, value: value.value };
  });
}

function firstPoint(points: AutomationPoint[]): AutomationPoint {
  const point = points[0];
  if (!point) throw new Error("automation point list is empty");
  return point;
}

function lastPoint(points: AutomationPoint[]): AutomationPoint {
  const point = points.at(-1);
  if (!point) throw new Error("automation point list is empty");
  return point;
}

function correctionTargetCaptureRemediation() {
  return {
    include: [...PITCH_TECHNIQUE_CAPTURE_INCLUDE, "computedPitch"],
    automationParameters: requiredPitchTechniqueAutomationParameters(false),
  };
}
