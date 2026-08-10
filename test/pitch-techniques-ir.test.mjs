import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { fileURLToPath } from "node:url";

import { canonicalize, contentHash } from "../server/dist/foundation/canonical-json.js";
import { encodeToolError } from "../server/dist/mcp/mcp-result-encoder.js";
import { AUTOMATION_INTERPOLATION_METHODS } from "../server/dist/domains/pitch/techniques/automation-interpolation.js";
import {
  captureRemediation,
  PITCH_TECHNIQUE_AUTOMATION_PARAMETERS,
  PITCH_TECHNIQUE_CAPTURE_INCLUDE,
  pitchTechniqueCaptureEvidenceRequired,
  requiredPitchTechniqueAutomationParameters,
} from "../server/dist/domains/pitch/techniques/automation-baseline.js";
import {
  sameTechniqueCents,
  sameTechniqueSeconds,
  TECHNIQUE_CENT_QUANTUM,
  TECHNIQUE_SECOND_QUANTUM,
} from "../server/dist/domains/pitch/techniques/numeric-policy.js";
import {
  canonicalizeTechniques as referenceCanonicalizeTechniques,
  SEMANTIC_NUMERIC_QUANTA as referenceSemanticNumericQuanta,
  TECHNIQUE_IR_NUMERIC_FIELD_SCHEMA as referenceTechniqueIrNumericFieldSchema,
} from "../server/dist/domains/pitch/techniques/model.js";
import {
  assertNormalizedTechniqueIr,
  canonicalizeTechniques,
  normalizeTechniqueIr,
  PITCH_DELTA_REFERENCE_FRAME,
  SEMANTIC_NUMERIC_QUANTA,
  TECHNIQUE_IR_MAX_TECHNIQUES,
  TECHNIQUE_IR_NUMERIC_FIELD_SCHEMA,
  TECHNIQUE_IR_MODEL_VERSION,
  TECHNIQUE_IR_SCHEMA_VERSION,
  TECHNIQUE_IR_TIME_DOMAIN,
} from "../server/dist/domains/pitch/techniques/ir.js";

function portamento(overrides = {}) {
  return {
    id: "caller-portamento",
    requestIndex: 3,
    kind: "portamento",
    anchors: { fromNote: 4, toNote: 5 },
    priority: 0,
    model: {
      family: "richards_segment_normalized",
      inflectionRatio: 0.5800000000002,
      sharpness: 8,
      asymmetryLogB: 0.3000000000002,
    },
    span: { fromSeconds: 2, toSeconds: 2.24 },
    ...overrides,
  };
}

function vibrato(overrides = {}) {
  return {
    id: "caller-vibrato",
    requestIndex: 4,
    kind: "vibrato",
    anchors: { note: 5 },
    priority: 0,
    model: {
      family: "time_varying_vibrato",
      startRatio: 0,
      endRatio: 1,
      rateHz: 5.5,
      endRateHz: 5.5,
      depthSemitone: 0.3,
      endDepthSemitone: 0.3,
      centerDriftSemitone: 0,
      phaseRad: 0,
      fadeInSeconds: 0.3,
      fadeOutSeconds: 0.2,
    },
    span: { fromSeconds: 2, toSeconds: 3 },
    ...overrides,
  };
}

test("automation interpolation methods have one ordered vocabulary", async () => {
  assert.deepEqual([...AUTOMATION_INTERPOLATION_METHODS], ["linear", "cosine", "cubic"]);

  const { readFile, readdir } = await import("node:fs/promises");
  const path = await import("node:path");
  const { fileURLToPath } = await import("node:url");
  const srcDir = fileURLToPath(new URL("../server/src/", import.meta.url));
  const owner = path.join(srcDir, "domains/pitch/techniques/automation-interpolation.ts");
  const duplicate = /(?:new\s+Set\(|enum\s*:)\s*\[\s*"linear",\s*"cosine",\s*"cubic"\s*\]/;
  const offenders = [];

  const walk = async (dir) => {
    for (const entry of await readdir(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) {
        await walk(full);
        continue;
      }
      if (!entry.name.endsWith(".js") || full === owner) continue;
      if (duplicate.test(await readFile(full, "utf8"))) {
        offenders.push(path.relative(srcDir, full).replace(/\\/g, "/"));
      }
    }
  };
  await walk(srcDir);

  assert.deepEqual(offenders, []);
});

test("TechniqueIR unknown fields preserve the structured path contract", () => {
  assert.throws(
    () => normalizeTechniqueIr({ zeta: true, alpha: true }),
    (error) => {
      assert.equal(error.code, "INVALID_ARGUMENTS");
      assert.equal(error.message, "unknown field: zeta, alpha");
      assert.deepEqual(error.details, {
        path: "$",
        rule: "one of schemaVersion, modelVersion, scope, timeDomain, referenceFrame, techniques, composition, target",
      });
      return true;
    },
  );
});

function target({ vibratoRequired = false } = {}) {
  const automationParameters = vibratoRequired ? ["pitchDelta", "vibratoEnv"] : ["pitchDelta"];
  const baselineGuard = {};
  const interpolationEvidence = {};
  for (const parameter of automationParameters) {
    baselineGuard[`${parameter}Fingerprint`] = `sha256:${parameter}`;
    interpolationEvidence[parameter] = {
      method: parameter === "pitchDelta" ? "CUBIC" : "linear",
      source: "host_getInterpolationMethod",
      capturedAtContextId: "ctx_pitch_1",
      resolvedParameter: parameter,
    };
  }
  return {
    surface: "pitchDelta",
    compositionMode: "baseline_plus_contribution",
    mutationMode: "replace",
    referenceFrame: "pitch_delta_contribution_cents",
    requiredInclude: {
      include: ["notes", "automation"],
      automationParameters,
    },
    baselineGuard,
    interpolationEvidence,
    hostProfileHash: "sha256:profile",
  };
}

function techniqueIr(techniques = [portamento()]) {
  const vibratoRequired = techniques.some((technique) => technique.kind === "vibrato");
  return {
    schemaVersion: 1,
    modelVersion: "pitch-techniques-v1",
    scope: {
      contextId: "ctx_pitch_1",
      occurrence: 0,
      expectedTargetGroupUuid: "group_pitch_1",
    },
    timeDomain: "seconds",
    referenceFrame: "pitch_delta_contribution_cents",
    techniques,
    composition: {
      rule: "sum_then_clamp",
      maxAbsCents: 200.0000000001,
      overlapPolicy: "explicit_priority_then_canonical_key",
    },
    target: target({ vibratoRequired }),
  };
}

test("TechniqueIR production module stays pure and reuses the concentrated numeric registry", () => {
  const sourcePath = fileURLToPath(
    new URL("../server/src/domains/pitch/techniques/ir.ts", import.meta.url),
  );
  const source = readFileSync(sourcePath, "utf8");
  // 集中模型现在与 planner 同包（docs/ 不进 npm 包），因此这里断言的是包内相对路径。
  assert.match(source, /from "\.\/model\.js"/);
  assert.doesNotMatch(source, /\.\.\/\.\.\/\.\.\/docs\//);
  assert.doesNotMatch(source, /artifact-store|host-|mcp|process\.env|session|store/i);
  assert.strictEqual(TECHNIQUE_IR_NUMERIC_FIELD_SCHEMA, referenceTechniqueIrNumericFieldSchema);
  assert.strictEqual(SEMANTIC_NUMERIC_QUANTA, referenceSemanticNumericQuanta);
  assert.equal(TECHNIQUE_IR_SCHEMA_VERSION, 1);
  assert.equal(TECHNIQUE_IR_MODEL_VERSION, "pitch-techniques-v1");
  assert.equal(TECHNIQUE_IR_TIME_DOMAIN, "seconds");
  assert.equal(PITCH_DELTA_REFERENCE_FRAME, "pitch_delta_contribution_cents");
  assert.equal(TECHNIQUE_IR_MAX_TECHNIQUES, 32);
});

test("pitch-technique second and cent fields retain their numeric precision", () => {
  const secondFields = ["fromSeconds", "toSeconds", "sampleIntervalSeconds"];
  const centFields = ["depthCents", "maxAbsCents", "pitchDelta"];

  assert.deepEqual(
    secondFields.map((field) => TECHNIQUE_IR_NUMERIC_FIELD_SCHEMA[field].quantum),
    [1e-9, 1e-9, 1e-9],
  );
  assert.deepEqual(
    centFields.map((field) => TECHNIQUE_IR_NUMERIC_FIELD_SCHEMA[field].quantum),
    [1e-6, 1e-6, 1e-6],
  );
  assert.equal(TECHNIQUE_SECOND_QUANTUM, 1e-9);
  assert.equal(TECHNIQUE_CENT_QUANTUM, 1e-6);
  assert.equal(sameTechniqueCents(0, TECHNIQUE_CENT_QUANTUM), true);
  assert.equal(sameTechniqueCents(0, TECHNIQUE_CENT_QUANTUM + Number.EPSILON), false);
  assert.equal(sameTechniqueSeconds(0, TECHNIQUE_SECOND_QUANTUM), true);
  assert.equal(
    sameTechniqueSeconds(0, TECHNIQUE_SECOND_QUANTUM + Number.EPSILON),
    false,
  );
});

test("pitch-technique numeric policy has no local shadow constants", () => {
  const files = [
    "domains/pitch/pitch-correction-plan.ts",
    "domains/pitch/pitch-gesture-plan.ts",
    "domains/pitch/pitch-technique-analysis.ts",
    "domains/pitch/techniques/model.ts",
    "domains/pitch/techniques/pitch-delta-compiler.ts",
    "domains/pitch/techniques/time-grid.ts",
  ];
  const shadowDeclaration = /const\s+(?:CENT_QUANTUM|SECOND_QUANTUM|TIME_(?:EPSILON|TOLERANCE)_SECONDS)\s*=/;
  const offenders = [];
  const missingImports = [];

  for (const file of files) {
    const source = readFileSync(
      fileURLToPath(new URL(`../server/src/${file}`, import.meta.url)),
      "utf8",
    );
    if (shadowDeclaration.test(source)) offenders.push(file);
    if (!source.includes("numeric-policy.js")) missingImports.push(file);
  }

  assert.deepEqual(offenders, [], `local numeric-policy copies: ${offenders.join(", ")}`);
  assert.deepEqual(missingImports, [], `missing numeric-policy imports: ${missingImports.join(", ")}`);
});

test("pitch-technique second equality has one numeric-policy owner", () => {
  const files = [
    "domains/pitch/pitch-correction-plan.ts",
    "domains/pitch/techniques/pitch-delta-compiler.ts",
    "domains/pitch/techniques/time-grid.ts",
  ];
  const localDefinitions = [];
  const missingImports = [];
  for (const file of files) {
    const source = readFileSync(
      fileURLToPath(new URL(`../server/src/${file}`, import.meta.url)),
      "utf8",
    );
    if (/(?:function\s+sameSeconds\s*\(|const\s+sameSeconds\s*=)/.test(source)) {
      localDefinitions.push(file);
    }
    if (!source.includes("sameTechniqueSeconds")) missingImports.push(file);
  }

  assert.deepEqual(localDefinitions, []);
  assert.deepEqual(missingImports, []);
});

test("pitch-technique cent equality has one numeric-policy owner", () => {
  const files = [
    ["domains/pitch/pitch-gesture-plan.ts", "sameValue"],
    ["domains/pitch/techniques/pitch-delta-compiler.ts", "sameCents"],
  ];
  const localDefinitions = [];
  const missingImports = [];
  for (const [file, localName] of files) {
    const source = readFileSync(
      fileURLToPath(new URL(`../server/src/${file}`, import.meta.url)),
      "utf8",
    );
    if (new RegExp(`function\\s+${localName}\\s*\\(`).test(source)) localDefinitions.push(file);
    if (!source.includes("sameTechniqueCents")) missingImports.push(file);
  }

  assert.deepEqual(localDefinitions, []);
  assert.deepEqual(missingImports, []);
});

test("computed-pitch provenance has one derivation and validation owner", () => {
  const consumers = [
    "domains/pitch/pitch-correction-plan.ts",
    "domains/pitch/pitch-gesture-plan.ts",
    "domains/pitch/pitch-technique-analysis.ts",
  ];
  const localDefinitions = [];
  const missingImports = [];
  for (const file of consumers) {
    const source = readFileSync(
      fileURLToPath(new URL(`../server/src/${file}`, import.meta.url)),
      "utf8",
    );
    if (/(?:function\s+sameIntegerArray\s*\(|const\s+sameIntegerArray\s*=)/.test(source)) {
      localDefinitions.push(file);
    }
    if (!source.includes("computed-pitch-provenance.js")) missingImports.push(file);
  }

  const producer = readFileSync(
    fileURLToPath(new URL("../server/src/context/musical-range.ts", import.meta.url)),
    "utf8",
  );
  assert.deepEqual(localDefinitions, []);
  assert.deepEqual(missingImports, []);
  assert.match(producer, /createComputedPitchProvenanceEvidence/);
  assert.match(producer, /from "[^"]*computed-pitch-provenance\.js"/);
});

test("TechniqueIR materializes canonical values and returns a deeply frozen sealed IR", () => {
  const input = techniqueIr();
  const normalized = normalizeTechniqueIr(input);
  assert.equal(normalized.composition.maxAbsCents, 200);
  assert.deepEqual(normalized.techniques[0], {
    id: "tech_0",
    priority: 0,
    canonicalKey: normalized.techniques[0].canonicalKey,
    anchors: { fromNote: 4, toNote: 5 },
    exclusive: false,
    kind: "portamento",
    model: {
      asymmetryLogB: 0.3,
      family: "richards_segment_normalized",
      inflectionRatio: 0.58,
      sharpness: 8,
    },
    span: { fromSeconds: 2, toSeconds: 2.24 },
  });
  assert.match(normalized.techniques[0].canonicalKey, /^sha256_[0-9a-f]{64}$/);
  assert.equal(normalized.target.interpolationEvidence.pitchDelta.method, "cubic");
  assert.equal(input.target.interpolationEvidence.pitchDelta.method, "CUBIC");
  assert.equal(Object.isFrozen(normalized), true);
  assert.equal(Object.isFrozen(normalized.techniques), true);
  assert.equal(Object.isFrozen(normalized.techniques[0].model), true);
  assert.strictEqual(assertNormalizedTechniqueIr(normalized), normalized);
  assert.throws(
    () => assertNormalizedTechniqueIr(Object.freeze({})),
    (error) => error.code === "UNNORMALIZED_TECHNIQUE_IR",
  );
  assert.throws(() => {
    normalized.techniques[0].model.sharpness = 9;
  }, TypeError);
});

test("same kind and span with distinct parameters is stable across every input permutation", () => {
  const techniques = [
    portamento({ id: "a", requestIndex: 0, model: {
      family: "richards_segment_normalized",
      inflectionRatio: 0.5,
      sharpness: 4,
      asymmetryLogB: 0,
    } }),
    portamento({ id: "b", requestIndex: 1, model: {
      family: "richards_segment_normalized",
      inflectionRatio: 0.5,
      sharpness: 7,
      asymmetryLogB: 0,
    } }),
    portamento({ id: "c", requestIndex: 2, model: {
      family: "richards_segment_normalized",
      inflectionRatio: 0.5,
      sharpness: 10,
      asymmetryLogB: 0,
    } }),
  ];
  const orders = [
    [0, 1, 2], [0, 2, 1], [1, 0, 2],
    [1, 2, 0], [2, 0, 1], [2, 1, 0],
  ];
  const expected = normalizeTechniqueIr(techniqueIr(techniques));
  const expectedCanonical = canonicalize(expected);
  const expectedHash = contentHash(expected);
  for (const order of orders) {
    const actual = normalizeTechniqueIr(techniqueIr(order.map((index) => techniques[index])));
    assert.equal(canonicalize(actual), expectedCanonical);
    assert.equal(contentHash(actual), expectedHash);
  }
});

test("canonicalizer preserves quantization, collision, and machine-readable error evidence", () => {
  assert.deepEqual(
    canonicalizeTechniques([portamento()]),
    referenceCanonicalizeTechniques([portamento()]),
  );
  let caught;
  try {
    normalizeTechniqueIr(techniqueIr([
      portamento({ model: { family: "richards_segment_normalized", unknownNumeric: 0.1 + 0.2 } }),
    ]));
  } catch (error) {
    caught = error;
  }
  assert.equal(caught.code, "UNQUANTIZED_SEMANTIC_FIELD");
  assert.deepEqual(caught.details, {
    field: "unknownNumeric",
    path: "$/model/unknownNumeric",
    value: 0.1 + 0.2,
  });
  const encoded = encodeToolError(caught.code, caught.message, caught.details);
  assert.equal(encoded.isError, true);
  assert.equal(encoded.structuredContent.error.code, "UNQUANTIZED_SEMANTIC_FIELD");
  assert.equal(encoded.structuredContent.error.field, "unknownNumeric");
  assert.equal(encoded.structuredContent.error.path, "$/model/unknownNumeric");
  assert.equal(encoded.structuredContent.error.value, 0.1 + 0.2);

  assert.throws(
    () => normalizeTechniqueIr(techniqueIr([
      portamento({ anchors: { fromNote: 4.5, toNote: 5 } }),
    ])),
    (error) => error.code === "INVALID_INTEGER_SEMANTIC_FIELD"
      && error.details.field === "fromNote"
      && error.details.path === "$/anchors/fromNote",
  );

  const invalidOccurrence = techniqueIr();
  invalidOccurrence.scope.occurrence = 0.5;
  assert.throws(
    () => normalizeTechniqueIr(invalidOccurrence),
    (error) => error.code === "INVALID_INTEGER_SEMANTIC_FIELD"
      && error.details.field === "occurrence"
      && error.details.path === "$/scope/occurrence",
  );
});

test("TechniqueIR keeps the P2 target mapping sealed and rejects unknown fields", () => {
  const wrongFrame = techniqueIr();
  wrongFrame.target.referenceFrame = "absolute_group_pitch_semitone";
  assert.throws(
    () => normalizeTechniqueIr(wrongFrame),
    (error) => error.code === "REFERENCE_FRAME_SURFACE_MISMATCH"
      && error.details.actual.surface === "pitchDelta"
      && error.details.expected.referenceFrame === "pitch_delta_contribution_cents",
  );

  const unknownRoot = techniqueIr();
  unknownRoot.unexpected = true;
  assert.throws(
    () => normalizeTechniqueIr(unknownRoot),
    (error) => error.code === "INVALID_ARGUMENTS" && error.details.path === "$",
  );

  const alias = techniqueIr([{
    ...portamento(),
    type: "transition",
  }]);
  assert.throws(
    () => normalizeTechniqueIr(alias),
    (error) => error.code === "INVALID_ARGUMENTS" && error.details.path === "$/techniques/0",
  );
});

test("missing captured automation evidence gives a direct snapshot remediation", () => {
  const missingEvidence = techniqueIr();
  delete missingEvidence.target.requiredInclude;
  delete missingEvidence.target.baselineGuard;
  delete missingEvidence.target.interpolationEvidence;
  delete missingEvidence.target.hostProfileHash;
  assert.throws(
    () => normalizeTechniqueIr(missingEvidence),
    (error) => error.code === "CAPTURE_EVIDENCE_REQUIRED"
      && error.message.includes("sv_snapshot_range")
      && error.details.remediation.include.join(",") === "notes,automation"
      && error.details.remediation.automationParameters.join(",") === "pitchDelta"
      && error.details.missing.includes("interpolationEvidence"),
  );
});

test("pitch-technique capture requirements have one owner", () => {
  assert.deepEqual(PITCH_TECHNIQUE_CAPTURE_INCLUDE, ["notes", "automation"]);
  assert.deepEqual(PITCH_TECHNIQUE_AUTOMATION_PARAMETERS, ["pitchDelta", "vibratoEnv"]);

  const pitchOnly = requiredPitchTechniqueAutomationParameters(false);
  const withVibrato = requiredPitchTechniqueAutomationParameters(true);
  assert.deepEqual(pitchOnly, ["pitchDelta"]);
  assert.deepEqual(withVibrato, PITCH_TECHNIQUE_AUTOMATION_PARAMETERS);
  assert.notEqual(withVibrato, PITCH_TECHNIQUE_AUTOMATION_PARAMETERS);
  assert.deepEqual(captureRemediation(pitchOnly), {
    include: ["notes", "automation"],
    automationParameters: ["pitchDelta"],
  });
  const captureError = pitchTechniqueCaptureEvidenceRequired(
    pitchOnly,
    ["automation", "pitchDelta", "automation"]
  );
  assert.equal(captureError.code, "CAPTURE_EVIDENCE_REQUIRED");
  assert.equal(
    captureError.message,
    'Capture a range snapshot with sv_snapshot_range arguments {"include":["notes","automation"],"automationParameters":["pitchDelta"]}.'
  );
  assert.deepEqual(captureError.details, {
    remediation: {
      include: ["notes", "automation"],
      automationParameters: ["pitchDelta"],
    },
    missing: ["automation", "pitchDelta"],
  });

  const sourceFiles = [
    "domains/pitch/pitch-gesture-plan.ts",
    "domains/pitch/techniques/ir.ts",
    "domains/pitch/techniques/host-interpolation.ts",
    "mcp/workflow-guide.ts",
  ];
  for (const file of sourceFiles) {
    const source = readFileSync(
      fileURLToPath(new URL(`../server/src/${file}`, import.meta.url)),
      "utf8"
    );
    assert.doesNotMatch(source, /\["pitchDelta", "vibratoEnv"\]/, file);
  }

  const ownerSource = readFileSync(
    fileURLToPath(
      new URL("../server/src/domains/pitch/techniques/automation-baseline.ts", import.meta.url)
    ),
    "utf8"
  );
  assert.equal(ownerSource.match(/\["notes", "automation"\]/g)?.length, 1);
  assert.equal(ownerSource.match(/"pitchDelta",\s*"vibratoEnv"/g)?.length, 1);

  const irSource = readFileSync(
    fileURLToPath(new URL("../server/src/domains/pitch/techniques/ir.ts", import.meta.url)),
    "utf8"
  );
  assert.match(irSource, /requiredPitchTechniqueAutomationParameters\(/);
  assert.match(irSource, /captureRemediation\(automationParameters\)/);
  assert.doesNotMatch(irSource, /function captureEvidenceRequired\(/);

  const plannerSource = readFileSync(
    fileURLToPath(new URL("../server/src/domains/pitch/pitch-gesture-plan.ts", import.meta.url)),
    "utf8"
  );
  assert.doesNotMatch(plannerSource, /function captureEvidenceRequired\(/);

  const hostSource = readFileSync(
    fileURLToPath(
      new URL("../server/src/domains/pitch/techniques/host-interpolation.ts", import.meta.url)
    ),
    "utf8"
  );
  assert.match(
    hostSource,
    /new Set(?:<unknown>)?\(PITCH_TECHNIQUE_AUTOMATION_PARAMETERS\)/,
  );
});

test("vibrato TechniqueIR requires and normalizes both automation evidence records", () => {
  const missingVibratoEvidence = techniqueIr([portamento(), vibrato()]);
  missingVibratoEvidence.target = target();
  assert.throws(
    () => normalizeTechniqueIr(missingVibratoEvidence),
    (error) => error.code === "CAPTURE_EVIDENCE_REQUIRED"
      && error.details.remediation.automationParameters.join(",") === "pitchDelta,vibratoEnv",
  );

  const input = techniqueIr([portamento(), vibrato()]);
  input.target = target({ vibratoRequired: true });
  const normalized = normalizeTechniqueIr(input);
  assert.deepEqual(
    normalized.target.requiredInclude.automationParameters,
    ["pitchDelta", "vibratoEnv"],
  );
  assert.deepEqual(normalized.target.baselineGuard, {
    pitchDeltaFingerprint: "sha256:pitchDelta",
    vibratoEnvFingerprint: "sha256:vibratoEnv",
  });
  assert.equal(normalized.target.interpolationEvidence.vibratoEnv.method, "linear");
});

test("TechniqueIR rejects over-budget technique lists before canonicalization", () => {
  const techniques = Array.from(
    { length: TECHNIQUE_IR_MAX_TECHNIQUES + 1 },
    (_, index) => portamento({ id: `p${index}`, requestIndex: index }),
  );
  assert.throws(
    () => normalizeTechniqueIr(techniqueIr(techniques)),
    (error) => error.code === "INVALID_ARGUMENTS"
      && error.details.path === "$/techniques"
      && error.details.maximum === TECHNIQUE_IR_MAX_TECHNIQUES,
  );
});
