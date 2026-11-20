// 移植自 svcopilot 归档 7a2563cf887c8b54f887be1b42c6faada8eadb9a。
import { isRecord } from "../../contracts/value-shape.js";
import { isNonNegativeSafeInteger as isIndex } from "../../domains/notes/note-fields.js";
import { decodeWireValue } from "../protocol/wire-codec.js";
import { isGroupWitness, isOccurrence, isPath, type GroupPath, type GroupWitness, type TargetOccurrence } from "./note-edit-programs.js";
import type { ProjectWitness } from "./programs.js";
import { isCaptureError, isNote, type CapturedNote, type CaptureError } from "./read-captures.js";
import { decodeCommitReport, type CommitReport } from "./transactions.js";

export interface CurveDefinition extends Record<string, unknown> {
  range: [number, number];
  typeName: string;
}
export type AutomationMetadata = { definition: CurveDefinition; typeName: string; method: string };
type WindowRequest = { parameter: string; from: number; to: number; absolute: boolean; baseline: number[] };
export type AutomationReadInput = {
  path: GroupPath;
  context: boolean;
  expectedUuid?: string;
  expectedOffset?: number;
  indices: number[];
  voice: boolean;
  scan: boolean;
  edit: boolean;
  time?: { meters: boolean; tempos: boolean };
  builtinParameters: readonly string[];
  windows: WindowRequest[];
  maxPoints: number;
};
type AutomationTime = { quarter: number; meters?: unknown[]; tempos?: unknown[] };
type AutomationTargetFacts = {
  group: GroupWitness;
  onsetBlick: number;
  notes: CapturedNote[];
  occurrences: TargetOccurrence[];
  time?: AutomationTime;
};
type AutomationWindow = { points: CurvePoint[]; support: CurvePoint[]; nextFromBlick?: number };
export type AutomationObservation = { parameter: string; metadata: AutomationMetadata; window: AutomationWindow; samples: unknown[] };
export type AutomationRead = CaptureError | (AutomationTargetFacts & {
  voice: unknown;
  curves: (AutomationObservation | { parameter?: string })[];
});
export type AutomationWritePlan = {
  name: string;
  metadata: AutomationMetadata;
  from: number;
  to: number;
  journal: CurvePoint[];
  support: CurvePoint[];
  planned: CurvePoint[];
  baseline: CurvePoint[];
  final: CurvePoint[];
  fitTolerance: number;
  tolerance: number;
  simplify?: number;
};
export type AutomationCommitInput = AutomationTargetFacts & {
  path: GroupPath;
  project: ProjectWitness;
  atomic: boolean;
  allowShared: boolean;
  voice: boolean;
  maxPoints: number;
  plans: AutomationWritePlan[];
};
type CurveReadback = { method: string; points: CurvePoint[]; truncated: boolean };
type Verification = CurveReadback & { samples: unknown[]; final: unknown[] };
type Restored = CurveReadback & { index: number; support: CurvePoint[]; baseline: unknown[] };
export type AutomationCommitReport = CommitReport<Verification[], Restored[]>;

function isBlick(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value);
}
function isFiniteValue(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value);
}
function isSample(value: unknown): value is CurvePoint {
  return isRecord(value) && isBlick(value.blick) && isFiniteValue(value.value);
}
function isPoints(value: unknown): value is CurvePoint[] {
  return Array.isArray(value) && Array.from(value).every((point, index) =>
    isSample(point) && (index === 0 || value[index - 1].blick < point.blick));
}
function isSamples(value: unknown): value is CurvePoint[] {
  return Array.isArray(value) && Array.from(value).every(isSample);
}
function isSampleValues(value: unknown): value is unknown[] {
  return Array.isArray(value) && Array.from(value).every((sample) => sample === null || typeof sample === "number");
}
function isMetadata(value: unknown): value is AutomationMetadata {
  return isRecord(value) && typeof value.method === "string" && typeof value.typeName === "string"
    && isRecord(value.definition) && typeof value.definition.typeName === "string"
    && Array.isArray(value.definition.range) && value.definition.range.length === 2
    && value.definition.range.every(isFiniteValue);
}
function isTime(value: unknown): value is AutomationTime {
  return isRecord(value) && isIndex(value.quarter)
    && (value.meters === undefined || Array.isArray(value.meters))
    && (value.tempos === undefined || Array.isArray(value.tempos));
}
function isTargetFacts<T>(value: T): value is T & AutomationTargetFacts {
  return isRecord(value) && isGroupWitness(value.group) && isBlick(value.group.timeOffsetBlick)
    && isBlick(value.onsetBlick) && Array.isArray(value.notes) && value.notes.every(isNote)
    && Array.isArray(value.occurrences) && value.occurrences.every(isOccurrence)
    && (value.time === undefined || isTime(value.time));
}
export function isAutomationReadInput(value: unknown): value is AutomationReadInput {
  return isRecord(value) && isPath(value.path) && typeof value.context === "boolean"
    && (value.expectedUuid === undefined || typeof value.expectedUuid === "string")
    && (value.expectedOffset === undefined || isBlick(value.expectedOffset))
    && Array.isArray(value.indices) && value.indices.every(isIndex)
    && typeof value.voice === "boolean" && typeof value.scan === "boolean" && typeof value.edit === "boolean"
    && (value.time === undefined || (isRecord(value.time) && typeof value.time.meters === "boolean" && typeof value.time.tempos === "boolean"))
    && Array.isArray(value.builtinParameters) && value.builtinParameters.every((name) => typeof name === "string")
    && isIndex(value.maxPoints) && value.maxPoints > 0 && Array.isArray(value.windows) && value.windows.length > 0
    && value.windows.every((window: unknown) => isRecord(window) && typeof window.parameter === "string"
      && isBlick(window.from) && isBlick(window.to) && window.to >= window.from && typeof window.absolute === "boolean"
      && Array.isArray(window.baseline) && window.baseline.every(isBlick));
}
export function isAutomationObservation(value: unknown): value is AutomationObservation {
  return isRecord(value) && typeof value.parameter === "string" && isMetadata(value.metadata) && isRecord(value.window)
    && isPoints(value.window.points) && isPoints(value.window.support)
    && (value.window.nextFromBlick === undefined || isBlick(value.window.nextFromBlick)) && isSampleValues(value.samples);
}
export function decodeAutomationRead(value: unknown): AutomationRead | null {
  const facts = decodeWireValue(value);
  if (isCaptureError(facts)) return facts;
  if (!isRecord(facts) || !isTargetFacts(facts) || !Object.hasOwn(facts, "voice")
    || !Array.isArray(facts.curves)) return null;
  const curves: Exclude<AutomationRead, CaptureError>["curves"] = [];
  for (const curve of facts.curves as unknown[]) {
    if (isAutomationObservation(curve)) curves.push(curve);
    else if (isRecord(curve) && Object.keys(curve).every((key) => key === "parameter")
      && (curve.parameter === undefined || typeof curve.parameter === "string")) {
      curves.push({ parameter: curve.parameter });
    } else return null;
  }
  return { ...facts, voice: facts.voice, curves };
}
function isPlan(value: unknown): value is AutomationWritePlan {
  if (!isRecord(value) || typeof value.name !== "string" || !isMetadata(value.metadata)
    || !isBlick(value.from) || !isBlick(value.to) || value.from > value.to || !isBlick(value.to + 1)
    || !isPoints(value.journal) || !isPoints(value.support) || !isPoints(value.planned)
    || !isSamples(value.baseline) || !isSamples(value.final) || !isFiniteValue(value.tolerance) || value.tolerance < 0
    || !isFiniteValue(value.fitTolerance) || value.fitTolerance < 0
    || (value.simplify !== undefined && (!isFiniteValue(value.simplify) || value.simplify < 0))) return false;
  const { from, to } = value;
  return [...value.journal, ...value.planned].every(({ blick }) => blick >= from && blick <= to)
    && value.support.every(({ blick }) => blick < from || blick > to);
}
export function isAutomationCommitInput(value: unknown): value is AutomationCommitInput {
  return isRecord(value) && isTargetFacts(value) && isPath(value.path) && typeof value.atomic === "boolean"
    && typeof value.allowShared === "boolean" && typeof value.voice === "boolean"
    && isRecord(value.project) && typeof value.project.fileName === "string" && Array.isArray(value.project.mainGroups)
    && value.project.mainGroups.length > 0 && isIndex(value.maxPoints) && value.maxPoints > 0
    && Array.isArray(value.plans) && value.plans.length > 0 && value.plans.every(isPlan);
}
function isReadback(value: Record<string, unknown>): value is Record<string, unknown> & CurveReadback {
  return typeof value.method === "string" && typeof value.truncated === "boolean" && isPoints(value.points);
}
function isVerification(value: unknown): value is Verification {
  return isRecord(value) && isReadback(value) && isSampleValues(value.samples) && isSampleValues(value.final);
}
function isRestored(value: unknown): value is Restored {
  return isRecord(value) && isReadback(value) && isIndex(value.index) && isPoints(value.support) && isSampleValues(value.baseline);
}
export function maxSampleDeviation(expected: CurvePoint[], observed: unknown[]): number {
  if (expected.length !== observed.length) return Infinity;
  let max = 0;
  for (const [index, point] of expected.entries()) {
    const value = observed[index];
    if (!isFiniteValue(value)) return Infinity;
    max = Math.max(max, Math.abs(value - point.value));
  }
  return max;
}
function verificationMatches(row: Verification, plan: AutomationWritePlan): boolean {
  return !row.truncated && row.method === plan.metadata.method
    && (plan.simplify === undefined
      ? compareExactPoints(plan.planned, row.points, plan.tolerance).firstMismatch === null
      : compareSampledPoints(plan.planned, row.points, plan.simplify, plan.tolerance,
        maxSampleDeviation(plan.planned, row.samples)).passed)
    && maxSampleDeviation(plan.final, row.final) <= plan.fitTolerance;
}
function restoredMatches(row: Restored, plan: AutomationWritePlan): boolean {
  return !row.truncated && row.method === plan.metadata.method
    && compareExactPoints(plan.journal, row.points, plan.tolerance).firstMismatch === null
    && compareExactPoints(plan.support, row.support, plan.tolerance).firstMismatch === null
    && maxSampleDeviation(plan.baseline, row.baseline) <= plan.tolerance;
}
export function decodeAutomationCommit(value: unknown, input: AutomationCommitInput): AutomationCommitReport | null {
  const report = decodeCommitReport<Verification[], Restored[]>(decodeWireValue(value),
    (rows) => Array.isArray(rows) && rows.length === input.plans.length && rows.every(isVerification) ? rows : null,
    (rows) => Array.isArray(rows) && rows.every(isRestored) ? rows : null, input.plans.length, input.atomic);
  if (report === null || report.status === "rejected") return report;
  if (report.verification !== undefined) {
    const complete = report.verification.every((row, index) => row.samples.length ===
      (input.plans[index].simplify === undefined ? 0 : input.plans[index].planned.length)
      && row.final.length === input.plans[index].final.length);
    if (!complete || (report.status === "verified") !== report.verification.every((row, index) =>
      verificationMatches(row, input.plans[index]))) return null;
  }
  if (report.status === "reverted" || report.status === "restore_failed") {
    const restored = new Map(report.restored.map((row) => [row.index, row]));
    if (restored.size !== report.restored.length || report.restored.some((row) => row.index >= report.attempted
      || row.baseline.length !== input.plans[row.index].baseline.length)) return null;
    for (let index = 0; index < report.attempted; index += 1) {
      const row = restored.get(index);
      if (!report.unrestored.includes(index) && (!row || !restoredMatches(row, input.plans[index]))) return null;
      if (!row && report.restoreError === undefined) return null;
    }
  }
  return report;
}

export interface CurvePoint { blick: number; value: number }

export function compareExactPoints(
  planned: CurvePoint[],
  observed: CurvePoint[],
  valueTolerance: number
) {
  let firstMismatch = null;
  let maxValueDelta = 0;
  const sharedLength = Math.min(planned.length, observed.length);
  for (let index = 0; index < sharedLength; index += 1) {
    const requested = planned[index];
    const actual = observed[index];
    const signedValueDelta = actual.value - requested.value;
    const absoluteValueDelta = Math.abs(signedValueDelta);
    maxValueDelta = Math.max(maxValueDelta, absoluteValueDelta);
    if (
      firstMismatch === null &&
      (actual.blick !== requested.blick || absoluteValueDelta > valueTolerance)
    ) {
      firstMismatch = {
        index,
        reason: actual.blick !== requested.blick ? "blick" : "value",
        requested: { blick: requested.blick, value: requested.value },
        observed: { blick: actual.blick, value: actual.value },
        delta: { blick: actual.blick - requested.blick, value: signedValueDelta },
        absoluteValueDelta,
        valueTolerance,
      };
    }
  }
  if (firstMismatch === null && planned.length !== observed.length) {
    const index = sharedLength;
    const requested = planned[index] ?? null;
    const actual = observed[index] ?? null;
    firstMismatch = {
      index,
      reason: "point_count",
      requested,
      observed: actual,
      delta: null,
      valueTolerance,
    };
  }
  return { firstMismatch, maxValueDelta };
}

export function compareSampledPoints(
  plannedPoints: CurvePoint[],
  observedPoints: CurvePoint[],
  simplifyThreshold: number,
  valueTolerance: number,
  maxDeviation: number,
) {
  const plannedByBlick = new Map(plannedPoints.map((point) => [point.blick, point]));
  let maxObservedPointDeviation = 0;
  let unexpectedObservedPointCount = 0;
  for (const point of observedPoints) {
    const expected = plannedByBlick.get(point.blick);
    if (!expected) {
      unexpectedObservedPointCount += 1;
      continue;
    }
    maxObservedPointDeviation = Math.max(
      maxObservedPointDeviation,
      Math.abs(point.value - expected.value)
    );
  }
  const effectiveTolerance = simplifyThreshold + valueTolerance;
  return {
    attempted: true,
    passed:
      maxDeviation <= effectiveTolerance
      && maxObservedPointDeviation <= valueTolerance
      && unexpectedObservedPointCount === 0,
    mode: "tolerance_sampled",
    evidence: {
      observedPointCount: observedPoints.length,
      plannedPointCount: plannedPoints.length,
      maxDeviation,
      maxObservedPointDeviation,
      unexpectedObservedPointCount,
      tolerance: simplifyThreshold,
      valueTolerance,
      effectiveTolerance,
    },
  };
}
