import { contentHash } from "../../../foundation/canonical-json.js";
import { codedError } from "../../../foundation/coded-error.js";
import { deepFreezeJsonValue as deepFreeze } from "../../../foundation/deep-freeze.js";
import { isPlainRecord } from "../../../contracts/value-shape.js";
import {
  AUTOMATION_INTERPOLATION_METHODS,
  type AutomationInterpolationMethod,
} from "./automation-interpolation.js";

const TIME_EPSILON = 1e-9;

export const PITCH_TECHNIQUE_CAPTURE_INCLUDE = Object.freeze(["notes", "automation"] as const);
export const PITCH_TECHNIQUE_AUTOMATION_PARAMETERS = Object.freeze([
  "pitchDelta",
  "vibratoEnv",
] as const);

export type PitchTechniqueAutomationParameter =
  (typeof PITCH_TECHNIQUE_AUTOMATION_PARAMETERS)[number];

export interface AutomationPoint {
  blick: number;
  value: number;
}

export interface AutomationDefinition {
  typeName: string;
  range?: unknown[];
  defaultValue: number;
}

export interface AutomationInterpolationEvidence extends Record<string, unknown> {
  method: AutomationInterpolationMethod;
  source: "host_getInterpolationMethod";
  capturedAtContextId: string;
  resolvedParameter: string;
}

export interface CapturedAutomationBaseline {
  parameter: string;
  method: AutomationInterpolationMethod;
  defaultValue: number;
  definition: AutomationDefinition;
  points: AutomationPoint[];
  interpolationEvidence: AutomationInterpolationEvidence;
  fingerprint: string;
}

interface AutomationEvaluationInput {
  method: unknown;
  defaultValue: unknown;
  points: unknown;
  blick: unknown;
}

export function requiredPitchTechniqueAutomationParameters(
  requiresVibratoEnvelope: boolean
): PitchTechniqueAutomationParameter[] {
  return requiresVibratoEnvelope
    ? [...PITCH_TECHNIQUE_AUTOMATION_PARAMETERS]
    : [PITCH_TECHNIQUE_AUTOMATION_PARAMETERS[0]];
}

export function createCapturedAutomationBaseline({
  curve,
  contextId,
  parameter,
}: {
  curve: unknown;
  contextId: unknown;
  parameter: unknown;
}): CapturedAutomationBaseline {
  if (!isPlainRecord(curve)) {
    throw codedError("CAPTURE_EVIDENCE_REQUIRED", "captured Automation evidence is required", {
      remediation: captureRemediation([parameter]),
    });
  }
  if (typeof contextId !== "string" || contextId.length === 0) {
    throw codedError("INVALID_ARGUMENTS", "contextId must be a non-empty string");
  }
  if (typeof parameter !== "string" || parameter.length === 0) {
    throw codedError("INVALID_ARGUMENTS", "parameter must be a non-empty string");
  }
  if (curve.resolvedParameter !== parameter) {
    throw codedError(
      "CAPTURE_EVIDENCE_REQUIRED",
      `captured Automation does not resolve to ${parameter}`,
      { remediation: captureRemediation([parameter]) },
    );
  }
  const method = normalizeInterpolationMethod(curve.interpolationMethod);
  const definition = normalizeDefinition(curve.definition, parameter);
  const points = normalizePoints([
    ...(Array.isArray(curve.supportPoints) ? curve.supportPoints : []),
    ...(Array.isArray(curve.points) ? curve.points : []),
  ]);
  const interpolationEvidence: AutomationInterpolationEvidence = Object.freeze({
    method,
    source: "host_getInterpolationMethod",
    capturedAtContextId: contextId,
    resolvedParameter: parameter,
  });
  const baseline: CapturedAutomationBaseline = {
    parameter,
    method,
    defaultValue: definition.defaultValue,
    definition,
    points,
    interpolationEvidence,
    fingerprint: contentHash({ parameter, method, definition, points }),
  };
  return deepFreeze(baseline);
}

export function evaluateCapturedAutomation(
  baseline: CapturedAutomationBaseline,
  blick: unknown
): number {
  if (!baseline || typeof baseline !== "object") {
    throw codedError("INVALID_ARGUMENTS", "baseline must be a captured Automation baseline");
  }
  return evaluateAutomationPoints({
    method: baseline.method,
    defaultValue: baseline.defaultValue,
    points: baseline.points,
    blick,
  });
}

export function evaluateAutomationPoints({
  method,
  defaultValue,
  points,
  blick,
}: AutomationEvaluationInput): number {
  const normalizedMethod = normalizeInterpolationMethod(method);
  if (typeof defaultValue !== "number" || !Number.isFinite(defaultValue)) {
    throw codedError("HOST_DATA_INVALID", "Automation definition.defaultValue must be finite");
  }
  if (typeof blick !== "number" || !Number.isSafeInteger(blick)) {
    throw codedError("INVALID_ARGUMENTS", "Automation sample BLICK must be a safe integer");
  }
  const normalizedPoints = normalizePoints(points);
  if (normalizedPoints.length === 0) return defaultValue;
  const exact = normalizedPoints.find((point) => point.blick === blick);
  if (exact) return exact.value;
  const rightIndex = normalizedPoints.findIndex((point) => point.blick > blick);
  if (rightIndex === 0) return normalizedPoints[0].value;
  if (rightIndex === -1) return normalizedPoints.at(-1)?.value ?? defaultValue;
  const left = normalizedPoints[rightIndex - 1];
  const right = normalizedPoints[rightIndex];
  const ratio = (blick - left.blick) / (right.blick - left.blick);
  if (normalizedMethod === "linear") return lerp(left.value, right.value, ratio);
  if (normalizedMethod === "cosine") {
    return lerp(left.value, right.value, (1 - Math.cos(Math.PI * ratio)) / 2);
  }
  return cubicCatmullRom(normalizedPoints, rightIndex, ratio);
}

export function replaceAutomationPoints(
  baseline: CapturedAutomationBaseline,
  range: unknown,
  replacementPoints: unknown
): AutomationPoint[] {
  if (!isPlainRecord(range)) {
    throw codedError("INVALID_ARGUMENTS", "replacement range must use safe-integer BLICK bounds");
  }
  const fromBlick = range.fromBlick;
  const toBlick = range.toBlick;
  if (
    typeof fromBlick !== "number"
    || !Number.isSafeInteger(fromBlick)
    || typeof toBlick !== "number"
    || !Number.isSafeInteger(toBlick)
  ) {
    throw codedError("INVALID_ARGUMENTS", "replacement range must use safe-integer BLICK bounds");
  }
  if (toBlick <= fromBlick) {
    throw codedError("INVALID_ARGUMENTS", "replacement range must contain at least two BLICK values");
  }
  const replacement = normalizePoints(replacementPoints);
  return normalizePoints([
    ...baseline.points.filter((point) => point.blick < fromBlick || point.blick > toBlick),
    ...replacement,
  ]);
}

export function captureRemediation(automationParameters: readonly unknown[]) {
  return {
    include: [...PITCH_TECHNIQUE_CAPTURE_INCLUDE],
    automationParameters: [...automationParameters],
  };
}

export function pitchTechniqueCaptureEvidenceRequired(
  automationParameters: readonly string[],
  missing: readonly string[]
) {
  const remediation = captureRemediation(automationParameters);
  return codedError(
    "CAPTURE_EVIDENCE_REQUIRED",
    `Capture a range snapshot with sv_snapshot_range arguments ${JSON.stringify(remediation)}.`,
    { remediation, missing: [...new Set(missing)] },
  );
}

export function normalizeInterpolationMethod(value: unknown): AutomationInterpolationMethod {
  const method = typeof value === "string" ? value.toLowerCase() : null;
  if (!isAutomationInterpolationMethod(method)) {
    throw codedError(
      "UNSUPPORTED_INTERPOLATION",
      "Automation interpolation method must be linear, cosine, or cubic",
      { interpolationMethod: value ?? null },
    );
  }
  return method;
}

function isAutomationInterpolationMethod(
  value: unknown
): value is AutomationInterpolationMethod {
  return AUTOMATION_INTERPOLATION_METHODS.some((candidate) => candidate === value);
}

function normalizeDefinition(value: unknown, parameter: string): AutomationDefinition {
  if (!isPlainRecord(value) || typeof value.defaultValue !== "number" || !Number.isFinite(value.defaultValue)) {
    throw codedError(
      "CAPTURE_EVIDENCE_REQUIRED",
      `captured ${parameter} definition with a finite defaultValue is required`,
      { remediation: captureRemediation([parameter]) },
    );
  }
  return {
    typeName: typeof value.typeName === "string" ? value.typeName : parameter,
    ...(Array.isArray(value.range) ? { range: [...value.range] } : {}),
    defaultValue: value.defaultValue,
  };
}

function normalizePoints(value: unknown): AutomationPoint[] {
  if (!Array.isArray(value)) {
    throw codedError("INVALID_ARGUMENTS", "Automation points must be an array");
  }
  const byBlick = new Map<number, number>();
  for (const [index, point] of value.entries()) {
    if (!isPlainRecord(point)) {
      throw codedError("HOST_DATA_INVALID", "captured Automation points must have finite values and local BLICK", { index });
    }
    const blick = point.localBlick ?? point.blick;
    const pointValue = point.value;
    if (
      typeof blick !== "number"
      || !Number.isSafeInteger(blick)
      || typeof pointValue !== "number"
      || !Number.isFinite(pointValue)
    ) {
      throw codedError("HOST_DATA_INVALID", "captured Automation points must have finite values and local BLICK", { index });
    }
    const previous = byBlick.get(blick);
    if (previous !== undefined && Math.abs(previous - pointValue) > TIME_EPSILON) {
      throw codedError("HOST_DATA_INVALID", "captured Automation repeats one BLICK with different values", { blick });
    }
    byBlick.set(blick, pointValue);
  }
  return [...byBlick.entries()]
    .map(([blick, value]) => ({ blick, value }))
    .sort((left, right) => left.blick - right.blick);
}

function cubicCatmullRom(points: AutomationPoint[], rightIndex: number, ratio: number): number {
  const left = points[rightIndex - 1];
  const right = points[rightIndex];
  // Cubic 的相邻点必须随 snapshot 一并保留；端点退化仅覆盖真实曲线边缘，提交仍由 T12 以宿主 get() 裁定。
  const before = points[rightIndex - 2] ?? left;
  const after = points[rightIndex + 1] ?? right;
  const t2 = ratio * ratio;
  const t3 = t2 * ratio;
  return 0.5 * (
    (2 * left.value)
    + (-before.value + right.value) * ratio
    + (2 * before.value - 5 * left.value + 4 * right.value - after.value) * t2
    + (-before.value + 3 * left.value - 3 * right.value + after.value) * t3
  );
}

function lerp(left: number, right: number, ratio: number): number {
  return (1 - ratio) * left + ratio * right;
}
