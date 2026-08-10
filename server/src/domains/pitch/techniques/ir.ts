import {
  canonicalizeTechniques as canonicalizeReferenceTechniques,
  PITCH_DELTA_LIMIT_CENT,
  SEMANTIC_NUMERIC_QUANTA as referenceSemanticNumericQuanta,
  TECHNIQUE_IR_NUMERIC_FIELD_SCHEMA as referenceTechniqueIrNumericFieldSchema,
} from "./model.js";
import {
  AUTOMATION_INTERPOLATION_METHODS,
  type AutomationInterpolationMethod,
} from "./automation-interpolation.js";
import {
  captureRemediation,
  PITCH_TECHNIQUE_CAPTURE_INCLUDE,
  pitchTechniqueCaptureEvidenceRequired,
  requiredPitchTechniqueAutomationParameters,
  type AutomationInterpolationEvidence,
} from "./automation-baseline.js";
import { assertKnownKeys } from "./known-keys.js";
import { codedError } from "../../../foundation/coded-error.js";
import { deepFreezeJsonValue as deepFreeze } from "../../../foundation/deep-freeze.js";
import { isPlainRecord } from "../../../contracts/value-shape.js";

export const TECHNIQUE_IR_SCHEMA_VERSION = 1;
export const TECHNIQUE_IR_MODEL_VERSION = "pitch-techniques-v1";
export const TECHNIQUE_IR_TIME_DOMAIN = "seconds";
export const PITCH_DELTA_REFERENCE_FRAME = "pitch_delta_contribution_cents";
export const TECHNIQUE_IR_MAX_TECHNIQUES = 32;
export const TECHNIQUE_IR_NUMERIC_FIELD_SCHEMA = referenceTechniqueIrNumericFieldSchema;
export const SEMANTIC_NUMERIC_QUANTA = referenceSemanticNumericQuanta;

export type TechniqueKind = "portamento" | "transient" | "vibrato";

export interface TechniqueSpan extends Record<string, unknown> {
  fromSeconds: number;
  toSeconds: number;
}

interface NormalizedTechniqueBase extends Record<string, unknown> {
  id: string;
  priority: number;
  canonicalKey: string;
  exclusive: boolean;
  span: TechniqueSpan;
  model: Record<string, unknown> & {
    family: string;
    inflectionRatio?: number;
    sharpness?: number;
    asymmetryLogB?: number;
  };
}

export interface NormalizedPortamentoTechnique extends NormalizedTechniqueBase {
  kind: "portamento";
  anchors: { fromNote: number; toNote: number };
}

export interface NormalizedSingleNoteTechnique extends NormalizedTechniqueBase {
  kind: "transient" | "vibrato";
  anchors: { note: number };
}

export type NormalizedTechnique =
  | NormalizedPortamentoTechnique
  | NormalizedSingleNoteTechnique;

export interface TechniqueIrScope {
  contextId: string;
  occurrence: number;
  expectedTargetGroupUuid: string;
}

export interface TechniqueIrComposition {
  rule: "sum_then_clamp";
  maxAbsCents: number;
  overlapPolicy: "explicit_priority_then_canonical_key";
}

export interface TechniqueIrTarget {
  surface: "pitchDelta";
  compositionMode: "baseline_plus_contribution";
  mutationMode: "replace";
  referenceFrame: "pitch_delta_contribution_cents";
  requiredInclude: { include: unknown[]; automationParameters: unknown[] };
  baselineGuard: Record<string, string>;
  interpolationEvidence: Record<string, AutomationInterpolationEvidence>;
  hostProfileHash: string;
}

export interface NormalizedTechniqueIr {
  schemaVersion: number;
  modelVersion: "pitch-techniques-v1";
  scope: TechniqueIrScope;
  timeDomain: "seconds";
  referenceFrame: "pitch_delta_contribution_cents";
  techniques: NormalizedTechnique[];
  composition: TechniqueIrComposition;
  target: TechniqueIrTarget;
}

interface TechniqueCandidate extends Record<string, unknown> {
  kind: TechniqueKind;
  anchors: Record<string, unknown>;
  exclusive?: boolean;
  model: Record<string, unknown>;
  span: Record<string, unknown>;
}

export interface CanonicalReferenceTechnique {
  id: string;
  priority: number;
  canonicalKey: string;
  semantic: Record<string, unknown>;
}

type CanonicalizeReferenceTechniques = (
  techniques: readonly Record<string, unknown>[]
) => CanonicalReferenceTechnique[];

const canonicalizeReference: CanonicalizeReferenceTechniques = canonicalizeReferenceTechniques;
const canonicalizeNormalized = canonicalizeReferenceTechniques;

const PITCH_DELTA_TARGET = Object.freeze({
  surface: "pitchDelta",
  compositionMode: "baseline_plus_contribution",
  mutationMode: "replace",
});

const CAPTURE_EVIDENCE_FIELDS = Object.freeze([
  "method",
  "source",
  "capturedAtContextId",
  "resolvedParameter",
]);
const TECHNIQUE_KINDS = new Set<string>(["portamento", "transient", "vibrato"]);
const NORMALIZED_TECHNIQUE_IRS = new WeakSet<object>();

export function canonicalizeTechniques(
  techniques: readonly Record<string, unknown>[]
): CanonicalReferenceTechnique[] {
  return canonicalizeReference(techniques);
}

export function normalizeTechniqueIr(candidate: unknown): NormalizedTechniqueIr {
  assertRecord(candidate, "$");
  assertKnownKeys(candidate, [
    "schemaVersion",
    "modelVersion",
    "scope",
    "timeDomain",
    "referenceFrame",
    "techniques",
    "composition",
    "target",
  ], "$");

  const schemaVersion = normalizeRegisteredNumber(
    "schemaVersion",
    candidate.schemaVersion,
    "$/schemaVersion",
  );
  if (schemaVersion !== TECHNIQUE_IR_SCHEMA_VERSION) {
    throw codedError("INVALID_ARGUMENTS", "schemaVersion must be 1", {
      path: "$/schemaVersion",
      value: schemaVersion,
    });
  }
  assertExactString(candidate.modelVersion, TECHNIQUE_IR_MODEL_VERSION, "$/modelVersion");
  assertExactString(candidate.timeDomain, TECHNIQUE_IR_TIME_DOMAIN, "$/timeDomain");
  assertExactString(
    candidate.referenceFrame,
    PITCH_DELTA_REFERENCE_FRAME,
    "$/referenceFrame",
    "REFERENCE_FRAME_SURFACE_MISMATCH",
  );

  const scope = normalizeScope(candidate.scope);
  const techniques = normalizeTechniques(candidate.techniques);
  const composition = normalizeComposition(candidate.composition);
  const target = normalizeTarget(candidate.target, scope, techniques);

  const normalized: NormalizedTechniqueIr = deepFreeze({
    schemaVersion,
    modelVersion: TECHNIQUE_IR_MODEL_VERSION,
    scope,
    timeDomain: TECHNIQUE_IR_TIME_DOMAIN,
    referenceFrame: PITCH_DELTA_REFERENCE_FRAME,
    techniques,
    composition,
    target,
  });
  NORMALIZED_TECHNIQUE_IRS.add(normalized);
  return normalized;
}

export function assertNormalizedTechniqueIr(value: unknown): NormalizedTechniqueIr {
  if (typeof value === "object" && value !== null && NORMALIZED_TECHNIQUE_IRS.has(value)) {
    return value as NormalizedTechniqueIr;
  }
  throw codedError("UNNORMALIZED_TECHNIQUE_IR", "TechniqueIR must come from normalizeTechniqueIr", {
    path: "$/ir",
  });
}

function normalizeScope(scope: unknown): TechniqueIrScope {
  assertRecord(scope, "$/scope");
  assertKnownKeys(scope, ["contextId", "occurrence", "expectedTargetGroupUuid"], "$/scope");
  assertNonEmptyString(scope.contextId, "$/scope/contextId");
  assertNonEmptyString(scope.expectedTargetGroupUuid, "$/scope/expectedTargetGroupUuid");
  const occurrence = normalizeRegisteredNumber(
    "occurrence",
    scope.occurrence,
    "$/scope/occurrence",
  );
  if (occurrence < 0) {
    throw canonicalRangeError("occurrence", occurrence, 0, Number.MAX_SAFE_INTEGER);
  }
  return {
    contextId: scope.contextId,
    occurrence,
    expectedTargetGroupUuid: scope.expectedTargetGroupUuid,
  };
}

function normalizeTechniques(techniques: unknown): NormalizedTechnique[] {
  if (!Array.isArray(techniques) || techniques.length === 0) {
    throw codedError("INVALID_ARGUMENTS", "techniques must be a non-empty array", {
      path: "$/techniques",
    });
  }
  if (techniques.length > TECHNIQUE_IR_MAX_TECHNIQUES) {
    throw codedError("INVALID_ARGUMENTS", `at most ${TECHNIQUE_IR_MAX_TECHNIQUES} techniques`, {
      path: "$/techniques",
      maximum: TECHNIQUE_IR_MAX_TECHNIQUES,
    });
  }
  const candidates: TechniqueCandidate[] = [];
  techniques.forEach((technique, index) => {
    assertTechniqueShape(technique, index);
    candidates.push(technique);
  });
  const canonicalInput = candidates.map((technique) => ({
    ...technique,
    exclusive: technique.exclusive ?? false,
  }));
  return canonicalizeNormalized(canonicalInput).map((technique) => {
    const normalized = Object.assign({
      id: technique.id,
      priority: technique.priority,
      canonicalKey: technique.canonicalKey,
    }, technique.semantic);
    assertCanonicalNormalizedTechnique(normalized);
    return normalized;
  });
}

function assertCanonicalNormalizedTechnique(
  value: Record<string, unknown>
): asserts value is NormalizedTechnique {
  if (
    typeof value.id !== "string"
    || typeof value.priority !== "number"
    || typeof value.canonicalKey !== "string"
    || typeof value.exclusive !== "boolean"
    || !isPlainRecord(value.span)
    || typeof value.span.fromSeconds !== "number"
    || typeof value.span.toSeconds !== "number"
    || !isPlainRecord(value.model)
    || typeof value.model.family !== "string"
    || (value.model.inflectionRatio !== undefined
      && typeof value.model.inflectionRatio !== "number")
    || (value.model.sharpness !== undefined && typeof value.model.sharpness !== "number")
    || (value.model.asymmetryLogB !== undefined
      && typeof value.model.asymmetryLogB !== "number")
    || !isPlainRecord(value.anchors)
  ) {
    throw new Error("canonical technique output is incomplete");
  }
  if (value.kind === "portamento") {
    if (
      typeof value.anchors.fromNote !== "number"
      || typeof value.anchors.toNote !== "number"
    ) {
      throw new Error("canonical portamento anchors are incomplete");
    }
    return;
  }
  if (
    (value.kind !== "transient" && value.kind !== "vibrato")
    || typeof value.anchors.note !== "number"
  ) {
    throw new Error("canonical single-note technique anchors are incomplete");
  }
}

function assertTechniqueShape(
  technique: unknown,
  index: number
): asserts technique is TechniqueCandidate {
  const path = `$/techniques/${index}`;
  assertRecord(technique, path);
  assertKnownKeys(
    technique,
    ["id", "requestIndex", "kind", "anchors", "priority", "exclusive", "model", "span"],
    path,
  );
  if (Object.hasOwn(technique, "id")) assertNonEmptyString(technique.id, `${path}/id`);
  if (Object.hasOwn(technique, "requestIndex")) {
    assertSafeInteger(technique.requestIndex, `${path}/requestIndex`, "requestIndex");
  }
  if (Object.hasOwn(technique, "exclusive") && typeof technique.exclusive !== "boolean") {
    throw codedError("INVALID_ARGUMENTS", "exclusive must be a boolean", {
      path: `${path}/exclusive`,
    });
  }
  if (typeof technique.kind !== "string" || !TECHNIQUE_KINDS.has(technique.kind)) {
    throw codedError("INVALID_ARGUMENTS", "kind must name a supported technique", {
      path: `${path}/kind`,
      rule: "portamento, transient, or vibrato",
    });
  }
  assertRecord(technique.anchors, `${path}/anchors`);
  const anchorFields = technique.kind === "portamento" ? ["fromNote", "toNote"] : ["note"];
  assertKnownKeys(technique.anchors, anchorFields, `${path}/anchors`);
  for (const field of anchorFields) {
    if (!Object.hasOwn(technique.anchors, field)) {
      throw codedError("INVALID_ARGUMENTS", "anchor is required", {
        path: `${path}/anchors/${field}`,
      });
    }
  }
  assertRecord(technique.model, `${path}/model`);
  assertNonEmptyString(technique.model.family, `${path}/model/family`);
  assertRecord(technique.span, `${path}/span`);
  assertKnownKeys(technique.span, ["fromSeconds", "toSeconds"], `${path}/span`);
  for (const field of ["fromSeconds", "toSeconds"]) {
    if (!Object.hasOwn(technique.span, field)) {
      throw codedError("INVALID_ARGUMENTS", "span endpoint is required", {
        path: `${path}/span/${field}`,
      });
    }
  }
}

function normalizeComposition(composition: unknown): TechniqueIrComposition {
  assertRecord(composition, "$/composition");
  assertKnownKeys(composition, ["rule", "maxAbsCents", "overlapPolicy"], "$/composition");
  assertExactString(composition.rule, "sum_then_clamp", "$/composition/rule");
  assertExactString(
    composition.overlapPolicy,
    "explicit_priority_then_canonical_key",
    "$/composition/overlapPolicy",
  );
  const maxAbsCents = normalizeRegisteredNumber(
    "maxAbsCents",
    composition.maxAbsCents,
    "$/composition/maxAbsCents",
  );
  if (maxAbsCents < 0 || maxAbsCents > PITCH_DELTA_LIMIT_CENT) {
    throw canonicalRangeError("maxAbsCents", maxAbsCents, 0, PITCH_DELTA_LIMIT_CENT);
  }
  return {
    rule: "sum_then_clamp",
    maxAbsCents,
    overlapPolicy: "explicit_priority_then_canonical_key",
  };
}

function normalizeTarget(
  target: unknown,
  scope: TechniqueIrScope,
  techniques: readonly NormalizedTechnique[]
): TechniqueIrTarget {
  assertRecord(target, "$/target");
  assertKnownKeys(target, [
    "surface",
    "compositionMode",
    "mutationMode",
    "referenceFrame",
    "requiredInclude",
    "baselineGuard",
    "interpolationEvidence",
    "hostProfileHash",
  ], "$/target");
  const actual = {
    surface: target.surface,
    compositionMode: target.compositionMode,
    mutationMode: target.mutationMode,
    referenceFrame: target.referenceFrame,
  };
  if (
    actual.surface !== PITCH_DELTA_TARGET.surface
    || actual.compositionMode !== PITCH_DELTA_TARGET.compositionMode
    || actual.mutationMode !== PITCH_DELTA_TARGET.mutationMode
    || actual.referenceFrame !== PITCH_DELTA_REFERENCE_FRAME
  ) {
    throw codedError(
      "REFERENCE_FRAME_SURFACE_MISMATCH",
      "TechniqueIR referenceFrame and target surface must use the pitchDelta contribution mapping",
      {
        actual,
        expected: {
          ...PITCH_DELTA_TARGET,
          referenceFrame: PITCH_DELTA_REFERENCE_FRAME,
        },
      },
    );
  }

  const automationParameters = requiredPitchTechniqueAutomationParameters(
    techniques.some((technique) => technique.kind === "vibrato")
  );
  const remediation = captureRemediation(automationParameters);
  const missing: string[] = [];
  const requiredInclude = isPlainRecord(target.requiredInclude) ? target.requiredInclude : null;
  const capturedBaselineGuard = isPlainRecord(target.baselineGuard) ? target.baselineGuard : null;
  const capturedInterpolationEvidence = isPlainRecord(target.interpolationEvidence)
    ? target.interpolationEvidence
    : null;
  const hostProfileHash = typeof target.hostProfileHash === "string"
    && target.hostProfileHash.length > 0
      ? target.hostProfileHash
      : null;
  if (requiredInclude === null) missing.push("requiredInclude");
  if (capturedBaselineGuard === null) missing.push("baselineGuard");
  if (capturedInterpolationEvidence === null) missing.push("interpolationEvidence");
  if (hostProfileHash === null) missing.push("hostProfileHash");
  if (missing.length > 0) {
    throw pitchTechniqueCaptureEvidenceRequired(automationParameters, missing);
  }
  if (
    requiredInclude === null
    || capturedBaselineGuard === null
    || capturedInterpolationEvidence === null
    || hostProfileHash === null
  ) {
    throw pitchTechniqueCaptureEvidenceRequired(automationParameters, missing);
  }

  assertKnownKeys(requiredInclude, ["include", "automationParameters"], "$/target/requiredInclude");
  assertKnownKeys(
    capturedBaselineGuard,
    automationParameters.map((parameter) => `${parameter}Fingerprint`),
    "$/target/baselineGuard",
  );
  assertKnownKeys(
    capturedInterpolationEvidence,
    automationParameters,
    "$/target/interpolationEvidence",
  );
  if (
    !hasExactStringArray(requiredInclude.include, PITCH_TECHNIQUE_CAPTURE_INCLUDE)
    || !hasExactStringArray(requiredInclude.automationParameters, automationParameters)
  ) {
    missing.push("requiredInclude");
  }

  const baselineGuard: Record<string, string> = {};
  const interpolationEvidence: Record<string, AutomationInterpolationEvidence> = {};
  for (const parameter of automationParameters) {
    const fingerprintField = `${parameter}Fingerprint`;
    const fingerprint = capturedBaselineGuard[fingerprintField];
    if (typeof fingerprint !== "string" || fingerprint.length === 0) {
      missing.push(`baselineGuard.${fingerprintField}`);
    } else {
      baselineGuard[fingerprintField] = fingerprint;
    }

    const evidence = capturedInterpolationEvidence[parameter];
    if (!isPlainRecord(evidence)) {
      missing.push(`interpolationEvidence.${parameter}`);
      continue;
    }
    assertKnownKeys(evidence, CAPTURE_EVIDENCE_FIELDS, `$/target/interpolationEvidence/${parameter}`);
    const method = typeof evidence.method === "string" ? evidence.method.toLowerCase() : null;
    if (!isAutomationInterpolationMethod(method)) {
      missing.push(`interpolationEvidence.${parameter}.method`);
    }
    if (evidence.source !== "host_getInterpolationMethod") {
      missing.push(`interpolationEvidence.${parameter}.source`);
    }
    if (evidence.capturedAtContextId !== scope.contextId) {
      missing.push(`interpolationEvidence.${parameter}.capturedAtContextId`);
    }
    if (evidence.resolvedParameter !== parameter) {
      missing.push(`interpolationEvidence.${parameter}.resolvedParameter`);
    }
    if (
      isAutomationInterpolationMethod(method)
      && evidence.source === "host_getInterpolationMethod"
      && evidence.capturedAtContextId === scope.contextId
      && evidence.resolvedParameter === parameter
    ) {
      interpolationEvidence[parameter] = {
        method,
        source: "host_getInterpolationMethod",
        capturedAtContextId: scope.contextId,
        resolvedParameter: parameter,
      };
    }
  }
  if (missing.length > 0) {
    throw pitchTechniqueCaptureEvidenceRequired(automationParameters, missing);
  }

  return {
    surface: PITCH_DELTA_TARGET.surface,
    compositionMode: PITCH_DELTA_TARGET.compositionMode,
    mutationMode: PITCH_DELTA_TARGET.mutationMode,
    referenceFrame: PITCH_DELTA_REFERENCE_FRAME,
    requiredInclude: remediation,
    baselineGuard,
    interpolationEvidence,
    hostProfileHash,
  };
}

function isAutomationInterpolationMethod(
  value: unknown
): value is AutomationInterpolationMethod {
  return AUTOMATION_INTERPOLATION_METHODS.some((candidate) => candidate === value);
}


function normalizeRegisteredNumber(field: string, value: unknown, path: string): number {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw codedError("INVALID_ARGUMENTS", "value must be a finite number", { path });
  }
  try {
    const [canonical] = canonicalizeReference([{
      kind: "technique_ir_root",
      [field]: value,
    }]);
    const canonicalValue = canonical.semantic[field];
    if (typeof canonicalValue !== "number") {
      throw codedError("INVALID_ARGUMENTS", "canonical numeric value must remain a number", { path });
    }
    return canonicalValue;
  } catch (error) {
    if (
      error instanceof Error
      && "details" in error
      && isPlainRecord(error.details)
      && error.details.field === field
      && "code" in error
      && typeof error.code === "string"
    ) {
      throw codedError(error.code, error.message, { ...error.details, path });
    }
    throw error;
  }
}

function assertSafeInteger(
  value: unknown,
  path: string,
  field: string
): asserts value is number {
  if (Number.isSafeInteger(value)) return;
  throw codedError("INVALID_INTEGER_SEMANTIC_FIELD", "value must be a safe integer", {
    field,
    path,
    value,
  });
}

function canonicalRangeError(
  field: string,
  value: number,
  minimum: number,
  maximum: number
) {
  return codedError("CANONICAL_VALUE_OUT_OF_RANGE", `${field} is outside the canonical range`, {
    field,
    value,
    minimum,
    maximum,
  });
}

function assertExactString<T extends string>(
  value: unknown,
  expected: T,
  path: string,
  code = "INVALID_ARGUMENTS"
): asserts value is T {
  if (value === expected) return;
  throw codedError(code, `value must be ${expected}`, { path, value, expected });
}

function assertNonEmptyString(value: unknown, path: string): asserts value is string {
  if (typeof value === "string" && value.length > 0) return;
  throw codedError("INVALID_ARGUMENTS", "value must be a non-empty string", { path });
}

function assertRecord(
  value: unknown,
  path: string
): asserts value is Record<string, unknown> {
  if (isPlainRecord(value)) return;
  throw codedError("INVALID_ARGUMENTS", "value must be an object", { path });
}

function hasExactStringArray(value: unknown, expected: readonly unknown[]): boolean {
  return Array.isArray(value)
    && value.length === expected.length
    && value.every((entry, index) => entry === expected[index]);
}
