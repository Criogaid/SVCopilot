type DynamicBoundaryValue = ReturnType<typeof JSON.parse>;

import { contentHash } from "../../../foundation/canonical-json.js";
import { codedError } from "../../../foundation/coded-error.js";
import { deepFreezeJsonValue as deepFreeze } from "../../../foundation/deep-freeze.js";
import { isPlainRecord } from "../../../contracts/value-shape.js";
import { AUTOMATION_INTERPOLATION_METHODS } from "./automation-interpolation.js";

const INTERPOLATION_METHODS = new Set(AUTOMATION_INTERPOLATION_METHODS);
const TIME_EPSILON = 1e-9;

export const PITCH_TECHNIQUE_CAPTURE_INCLUDE = Object.freeze(["notes", "automation"]);
export const PITCH_TECHNIQUE_AUTOMATION_PARAMETERS = Object.freeze([
  "pitchDelta",
  "vibratoEnv",
]);

export function requiredPitchTechniqueAutomationParameters(requiresVibratoEnvelope: DynamicBoundaryValue) {
  return requiresVibratoEnvelope
    ? [...PITCH_TECHNIQUE_AUTOMATION_PARAMETERS]
    : [PITCH_TECHNIQUE_AUTOMATION_PARAMETERS[0]];
}

export function createCapturedAutomationBaseline({ curve, contextId, parameter }: DynamicBoundaryValue) {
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
  const interpolationEvidence = Object.freeze({
    method,
    source: "host_getInterpolationMethod",
    capturedAtContextId: contextId,
    resolvedParameter: parameter,
  });
  const baseline: DynamicBoundaryValue = {
    parameter,
    method,
    defaultValue: definition.defaultValue,
    definition,
    points,
    interpolationEvidence,
    fingerprint: contentHash({
      parameter,
      method,
      definition,
      points,
    }),
  };
  return deepFreeze(baseline);
}

export function evaluateCapturedAutomation(baseline: DynamicBoundaryValue, blick: DynamicBoundaryValue) {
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

export function evaluateAutomationPoints({ method, defaultValue, points, blick }: DynamicBoundaryValue) {
  const normalizedMethod = normalizeInterpolationMethod(method);
  if (!Number.isFinite(defaultValue)) {
    throw codedError("HOST_DATA_INVALID", "Automation definition.defaultValue must be finite");
  }
  if (!Number.isSafeInteger(blick)) {
    throw codedError("INVALID_ARGUMENTS", "Automation sample BLICK must be a safe integer");
  }
  const normalizedPoints = normalizePoints(points);
  if (normalizedPoints.length === 0) return defaultValue;
  const exact = normalizedPoints.find((point: DynamicBoundaryValue) => point.blick === blick);
  if (exact) return exact.value;
  const rightIndex = normalizedPoints.findIndex((point: DynamicBoundaryValue) => point.blick > blick);
  if (rightIndex === 0) return normalizedPoints[0].value;
  if (rightIndex === -1) return (normalizedPoints as DynamicBoundaryValue).at(-1).value;
  const left = normalizedPoints[rightIndex - 1];
  const right = normalizedPoints[rightIndex];
  const ratio = (blick - left.blick) / (right.blick - left.blick);
  if (normalizedMethod === "linear") return lerp(left.value, right.value, ratio);
  if (normalizedMethod === "cosine") {
    return lerp(left.value, right.value, (1 - Math.cos(Math.PI * ratio)) / 2);
  }
  return cubicCatmullRom(normalizedPoints, rightIndex, ratio);
}

export function replaceAutomationPoints(baseline: DynamicBoundaryValue, range: DynamicBoundaryValue, replacementPoints: DynamicBoundaryValue) {
  if (
    !isPlainRecord(range)
    || typeof range.fromBlick !== "number"
    || !Number.isSafeInteger(range.fromBlick)
    || typeof range.toBlick !== "number"
    || !Number.isSafeInteger(range.toBlick)
  ) {
    throw codedError("INVALID_ARGUMENTS", "replacement range must use safe-integer BLICK bounds");
  }
  if (range.toBlick <= range.fromBlick) {
    throw codedError("INVALID_ARGUMENTS", "replacement range must contain at least two BLICK values");
  }
  const fromBlick = range.fromBlick;
  const toBlick = range.toBlick;
  const replacement = normalizePoints(replacementPoints);
  return normalizePoints([
    ...baseline.points.filter(
      (point: DynamicBoundaryValue) => point.blick < fromBlick || point.blick > toBlick,
    ),
    ...replacement,
  ]);
}

export function captureRemediation(automationParameters: DynamicBoundaryValue) {
  return {
    include: [...PITCH_TECHNIQUE_CAPTURE_INCLUDE],
    automationParameters: [...automationParameters],
  };
}

export function pitchTechniqueCaptureEvidenceRequired(automationParameters: DynamicBoundaryValue, missing: DynamicBoundaryValue) {
  const remediation = captureRemediation(automationParameters);
  return codedError(
    "CAPTURE_EVIDENCE_REQUIRED",
    `Capture a range snapshot with sv_snapshot_range arguments ${JSON.stringify(remediation)}.`,
    { remediation, missing: [...new Set(missing)] },
  );
}

export function normalizeInterpolationMethod(value: DynamicBoundaryValue) {
  const method = typeof value === "string" ? value.toLowerCase() : null;
  if (!INTERPOLATION_METHODS.has((method as DynamicBoundaryValue))) {
    throw codedError(
      "UNSUPPORTED_INTERPOLATION",
      "Automation interpolation method must be linear, cosine, or cubic",
      { interpolationMethod: value ?? null },
    );
  }
  return method;
}

function normalizeDefinition(value: DynamicBoundaryValue, parameter: DynamicBoundaryValue) {
  if (!isPlainRecord(value) || !Number.isFinite(value.defaultValue)) {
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

function normalizePoints(value: DynamicBoundaryValue) {
  if (!Array.isArray(value)) {
    throw codedError("INVALID_ARGUMENTS", "Automation points must be an array");
  }
  const byBlick = new Map();
  for (const [index, point] of value.entries()) {
    const blick = isPlainRecord(point) ? point.localBlick ?? point.blick : undefined;
    const pointValue = isPlainRecord(point) ? point.value : undefined;
    if (
      !isPlainRecord(point)
      || typeof blick !== "number"
      || !Number.isSafeInteger(blick)
      || typeof pointValue !== "number"
      || !Number.isFinite(pointValue)
    ) {
      throw codedError("HOST_DATA_INVALID", "captured Automation points must have finite values and local BLICK", {
        index,
      });
    }
    const previous = byBlick.get(blick);
    if (previous !== undefined && Math.abs(previous - pointValue) > TIME_EPSILON) {
      throw codedError("HOST_DATA_INVALID", "captured Automation repeats one BLICK with different values", {
        blick,
      });
    }
    byBlick.set(blick, pointValue);
  }
  return [...byBlick.entries()]
    .map(([blick, valueAtBlick]: DynamicBoundaryValue) => ({ blick, value: valueAtBlick }))
    .sort((left: DynamicBoundaryValue, right: DynamicBoundaryValue) => left.blick - right.blick);
}

function cubicCatmullRom(points: DynamicBoundaryValue, rightIndex: DynamicBoundaryValue, ratio: DynamicBoundaryValue) {
  const left = points[rightIndex - 1];
  const right = points[rightIndex];
  // Cubic 的相邻点必须随 snapshot 一并保留；端点退化仅覆盖真实曲线边缘，提交仍由 T12 以宿主 get() 裁定。
  const before = points[rightIndex - 2] ?? left;
  const after = points[rightIndex + 1] ?? right;
  const t = ratio;
  const t2 = t * t;
  const t3 = t2 * t;
  return 0.5 * (
    (2 * left.value)
    + (-before.value + right.value) * t
    + (2 * before.value - 5 * left.value + 4 * right.value - after.value) * t2
    + (-before.value + 3 * left.value - 3 * right.value + after.value) * t3
  );
}

function lerp(left: DynamicBoundaryValue, right: DynamicBoundaryValue, ratio: DynamicBoundaryValue) {
  return (1 - ratio) * left + ratio * right;
}
