import "./helpers/pipe-namespace.mjs";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import path from "node:path";
import { fileURLToPath } from "node:url";

import { Client } from "../server/node_modules/@modelcontextprotocol/sdk/dist/esm/client/index.js";
import { StdioClientTransport } from "../server/node_modules/@modelcontextprotocol/sdk/dist/esm/client/stdio.js";
import AjvModule from "../server/node_modules/ajv/dist/ajv.js";

import { API_SEARCH_LIMIT_POLICY } from "../server/dist/host/protocol/api-catalog.js";
import { ArtifactStore } from "../server/dist/artifacts/artifact-store.js";
import {
  AUDITION_PLAYBACK_STATUSES,
  AUDITION_START_REQUEST_POLICY,
} from "../server/dist/domains/audition/audition.js";
import {
  AUDITION_COMPARE_REQUEST_POLICY,
  AUDITION_COMPARE_VARIANT_LABELS,
} from "../server/dist/domains/audition/audition-compare.js";
import {
  BAKE_COMPUTED_PITCH_REQUEST_POLICY,
  BAKE_PITCH_DELTA_HANDLINGS,
  BAKE_STRATEGIES,
} from "../server/dist/domains/notes/bake-computed-pitch.js";
import {
  DESCRIBE_OPERATION_TOOL,
  MAX_DESCRIBE_OPERATIONS,
} from "../server/dist/mcp/compact-facade.js";
import { operationNameForTool } from "../server/dist/mcp/operation-catalog.js";
import {
  DENSE_CODEC_LIMITS,
  DENSE_COLUMN_TYPES,
  DENSE_ENCODINGS,
  encodeDense,
} from "../server/dist/foundation/dense-codec.js";
import {
  COMPARE_ANALYSIS_DEFAULTS,
  COMPUTED_PITCH_COMPARE_MODES,
  COMPUTED_PITCH_COMPARE_REQUEST_POLICY,
} from "../server/dist/domains/pitch/computed-pitch-compare.js";
import {
  EXPRESSION_PLAN_REQUEST_POLICY,
  ExpressionPlanService,
} from "../server/dist/domains/expression/expression-plan.js";
import {
  HAIRPIN_AMOUNT_POLICY,
  HAIRPIN_PEAK_POLICY,
} from "../server/dist/domains/expression/expression-gestures.js";
import {
  MAX_EXPECTED_NOTES_PER_TRANSACTION,
  normalizeExpectedNotes,
} from "../server/dist/domains/notes/expected-note-fingerprint.js";
import {
  HARMONY_KEY_MODES,
  HARMONY_REQUEST_POLICY,
  HarmonyPlanService,
} from "../server/dist/domains/harmony/harmony-plan.js";
import {
  COMPUTED_PITCH_SAMPLING_FIELDS,
  COMPUTED_PITCH_SAMPLING_POLICY,
  RANGE_INCLUDE_KINDS,
  RANGE_PAGE_LIMITS,
  RANGE_REQUEST_LIMITS,
} from "../server/dist/context/musical-range.js";
import {
  MAX_LYRIC_TEXT_LENGTH,
  LyricAlignService,
} from "../server/dist/domains/lyrics/lyric-align.js";
import { NOTE_INDEX_SCHEMA } from "../server/dist/domains/notes/note-index.js";
import { NOTE_FINGERPRINT_FIELDS } from "../server/dist/domains/notes/note-fingerprint-reader.js";
import { MAX_PATCHES } from "../server/dist/domains/notes/note-patch.js";
import {
  MAX_OPERATIONS,
  NOTE_LYRICS_JOIN_POLICIES,
  NOTE_STRUCTURE_OPERATION_TYPES,
} from "../server/dist/domains/notes/note-structure.js";
import { MUTATION_ACTIONS } from "../server/dist/execution/mutation-action.js";
import { buildApplyEnvelope, sealApplyEnvelope } from "../server/dist/execution/plan-envelope.js";
import { PHRASE_EDIT_REQUEST_LIMITS } from "../server/dist/domains/notes/phrase-edit.js";
import {
  normalizePhraseGapQuarter,
  PHRASE_GAP_QUARTER_POLICY,
} from "../server/dist/domains/analysis/phrase-segmentation.js";
import {
  HARMONIC_WINDOW_SIZES,
  PHRASE_ANALYSIS_OPTION_POLICY,
} from "../server/dist/domains/analysis/phrase-analysis.js";
import { PITCH_CORRECTION_REQUEST_POLICY } from "../server/dist/domains/pitch/pitch-correction-plan.js";
import {
  PITCH_GESTURE_REQUEST_POLICY,
  PitchGesturePlanService,
  TRANSIENT_INTENTS,
  TRANSIENT_TAIL_POLICIES,
} from "../server/dist/domains/pitch/pitch-gesture-plan.js";
import { PITCH_TECHNIQUE_ANALYSIS_DEFAULTS } from "../server/dist/domains/pitch/pitch-technique-analysis.js";
import {
  HOST_INTERPOLATION_MAX_ADAPTIVE_MIDPOINTS,
  HOST_INTERPOLATION_MAX_MANDATORY_SAMPLES,
} from "../server/dist/domains/pitch/techniques/host-interpolation.js";
import { TECHNIQUE_IR_MAX_TECHNIQUES } from "../server/dist/domains/pitch/techniques/ir.js";
import { CANONICAL_PHASE_LIMIT_RAD } from "../server/dist/domains/pitch/techniques/model.js";
import {
  CURVE_COORDINATES,
  CURVE_EDIT_MODES,
  CURVE_OFFSET_UNITS,
  CURVE_RANGE_BOUNDARIES,
  MAX_CURVE_OPERATIONS_PER_TRANSACTION,
  NOTE_ANCHOR_POSITIONS,
  NOTE_GAP_POSITIONS,
  PARAMETER_CURVE_READ_POLICY,
  PARAMETER_CURVE_WRITE_POLICY,
} from "../server/dist/domains/pitch/parameter-curve.js";
import { SHARED_TARGET_CONFIRMATION_POLICY } from "../server/dist/context/shared-target.js";
import { PITCH_CONTROL_LIMITS } from "../server/dist/domains/pitch/pitch-control.js";
import { PITCH_CONTROL_WAIT_KINDS } from "../server/dist/domains/pitch/pitch-control-patch.js";
import { planExecutionOptionsFor } from "../server/dist/execution/plan-execution-policy.js";
import {
  COMPUTED_PITCH_WAIT_KINDS,
  MUTATION_PROCESSING_WAIT_KINDS,
  PROCESSING_KINDS,
  PROCESSING_WAIT_KINDS,
} from "../server/dist/execution/processing.js";
import {
  QuantizePlanService,
  QUANTIZE_OPTION_POLICY,
} from "../server/dist/domains/notes/quantize-plan.js";
import { MAX_SELECTION_NOTE_IDS } from "../server/dist/context/selection.js";
import {
  EDITABLE_GROUP_CONTEXT_KINDS,
  isEditableGroupSnapshotContext,
  SNAPSHOT_INCLUDE_KINDS,
  SNAPSHOT_PAGE_SIZE_POLICY,
  SNAPSHOT_SCOPE_KINDS,
} from "../server/dist/context/snapshot.js";
import { SnapshotStore } from "../server/dist/context/snapshot.js";
import {
  MAX_STYLE_PROFILE_TARGETS,
  STYLE_PROFILE_LABEL_POLICY,
} from "../server/dist/domains/analysis/style-profile.js";
import { VOCAL_CONTEXT_BUDGET_POLICY } from "../server/dist/context/vocal-context.js";
import {
  MAX_WORKFLOW_STEPS,
  WORKFLOW_EXPECTATION_OPERATORS,
  WORKFLOW_MODES,
  WORKFLOW_RESULT_FORMATS,
  WORKFLOW_STEP_OPERATIONS,
  WORKFLOW_TIMEOUT_POLICY,
  WORKFLOW_UNDO_BOUNDARIES,
} from "../server/dist/execution/workflow.js";

// 跨层契约回归：规划器产出的 planRef 请求和 Artifact 内封存的 mutationRequest
// 都必须能通过真实 MCP 服务器对下游工具公布的 inputSchema——
// 规划器新增字段（如 target.expectedNotes）而 tool-registry.ts schema 未同步时，客户端会在
// 提交阶段收到 schema 拒绝，这个测试让该漂移在 npm test 就失败。
// 服务器不带 Lua bridge 启动：sv_describe 不需要宿主连接。

const Ajv = AjvModule.default ?? AjvModule;
const Q = 705600000;
const testDir = path.dirname(fileURLToPath(import.meta.url));
const serverScript = path.resolve(testDir, "..", "server", "dist", "index.js");
const toolRegistrySource = path.resolve(testDir, "..", "server", "src", "mcp", "tool-registry.ts");
const resourceRegistrySource = path.resolve(testDir, "..", "server", "src", "mcp", "resources.ts");

function createStoredContext(store, notes) {
  const stored = store.create({
    epoch: 1,
    scope: { kind: "range" },
    observedAt: new Date(1000).toISOString(),
    context: { kind: "range", occurrences: [] },
  });
  stored.context.occurrences.push({
    occurrence: 0,
    trackIndex: 0,
    groupIndex: 0,
    targetGroupUuid: "uuid-schema-test",
    timeOffsetBlick: 0,
    pitchOffsetSemitone: 0,
    groupNoteCount: notes.length,
    sharedTargetOccurrences: [0],
    noteFingerprints: notes.map((note, index) => ({
      indexInGroup: index,
      onsetBlick: note.onsetBlick,
      durationBlick: note.durationBlick,
      pitch: note.pitch ?? 60,
      lyrics: note.lyrics ?? "",
      phonemesOverride: "",
      languageOverride: "",
      detuneCents: 0,
    })),
  });
  stored.context.quarterBlick = Q;
  stored.context.meterMarks = [{ position: 0, positionBlick: 0, numerator: 4, denominator: 4 }];
  stored.context.tempoMarks = [{ positionBlick: 0, positionSeconds: 0, bpm: 120 }];
  stored.snapshotToken = `snap_${stored.contextId}`;
  return { stored };
}

function captureAutomation(stored, parameters = ["pitchDelta"]) {
  stored.context.automationCaptured = true;
  stored.context.automationByOccurrence = {
    0: parameters.map((parameter) => ({
      requestedParameter: parameter,
      resolvedParameter: parameter,
      definition: parameter === "vibratoEnv"
        ? { typeName: "vibratoEnv", range: [0, 2], defaultValue: 1 }
        : { typeName: "pitchDelta", range: [-1200, 1200], defaultValue: 0 },
      interpolationMethod: "linear",
      supportPoints: [],
      points: [],
    })),
  };
}

let plannerFixtureSequence = 0;

function createPlannerFixture(Service, store, label) {
  plannerFixtureSequence += 1;
  const artifactStore = new ArtifactStore({ now: () => 2000 });
  const sessionId = `sess_${label}_${plannerFixtureSequence}`;
  return {
    service: new Service({ store, now: () => 2000, artifactStore, sessionId }),
    artifactStore,
    sessionId,
  };
}

function planApplyCalls(plan) {
  if (!plan.apply?.arguments) return [];
  return [plan.apply, ...(plan.apply.additionalCalls ?? [])];
}

function resolvePlanCall(plan, fixture, callIndex = 0) {
  const call = planApplyCalls(plan)[callIndex];
  assert.ok(call, `missing apply call ${callIndex}`);
  const artifact = fixture.artifactStore.resolve({
    artifactId: call.arguments.planRef,
    expectedKind: "plan",
    sessionId: fixture.sessionId,
  });
  return {
    tool: artifact.payload.targetTool,
    arguments: artifact.payload.mutationRequest,
  };
}

function assertPlanRefOnly(plan, label) {
  assert.ok(plan.apply, `${label} must return an apply envelope`);
  assert.ok(plan.apply.expiresAt, `${label} must expose the plan lease`);
  for (const call of planApplyCalls(plan)) {
    assert.deepEqual(
      Object.keys(call.arguments).sort(),
      ["action", "planRef"],
      `${label} must hand off only planRef + action`
    );
    assert.equal(call.arguments.action, "dry_run");
    assert.match(call.arguments.planRef, /^a_[A-Za-z0-9_-]+$/);
  }
  assert.doesNotMatch(
    JSON.stringify(plan),
    /"(?:applyRequests|patchRequest|patchRequests|restructureRequest)"\s*:/,
    `${label} must not expose a legacy inline alias`
  );
}

// facade 是唯一 surface，direct tool 的 schema 不在 tools/list 里；
// 取 schema 的唯一途径就是模型自己会走的那条——sv_describe。
async function fetchServedOperations(toolNames) {
  const transport = new StdioClientTransport({
    command: process.execPath,
    args: [serverScript],
    env: process.env,
    cwd: path.dirname(serverScript),
    stderr: "pipe",
  });
  const client = new Client({ name: "plan-apply-schema-test", version: "1.0.0" });
  try {
    await client.connect(transport);
    const served = {};
    // 每次最多请求 MAX_DESCRIBE_OPERATIONS 个，按批取完。响应还有字节预算：两份大
    // schema 会让第二个被 deferred，此时按它给出的 remedy 单独再取一次。
    const pending = [...toolNames];
    while (pending.length > 0) {
      const batch = pending.splice(0, MAX_DESCRIBE_OPERATIONS);
      const response = await client.callTool({
        name: DESCRIBE_OPERATION_TOOL,
        arguments: { operations: batch.map(operationNameForTool) },
      });
      assert.notEqual(response.isError, true, `sv_describe failed for ${batch.join(", ")}`);
      // 业务载荷在 data 里（§10.2.1）。
      const { operations, deferred } = response.structuredContent.data;
      for (const name of batch) {
        const entry = operations.find((item) => item.operation === operationNameForTool(name));
        if (!entry) {
          // 被推迟的必须如实出现在 deferred 里，而不是静默消失。
          assert.ok(
            deferred?.operations.some((item) => item.operation === operationNameForTool(name)),
            `server must expose ${name} or report it as deferred`
          );
          pending.push(name);
          continue;
        }
        served[name] = entry;
      }
    }
    return served;
  } finally {
    await client.close().catch(() => {});
  }
}

async function fetchServedSchemas(toolNames) {
  const served = await fetchServedOperations(toolNames);
  return Object.fromEntries(
    Object.entries(served).map(([toolName, operation]) => [toolName, operation.inputSchema])
  );
}

function compile(schema) {
  // 与 index.js 相同的 Ajv 配置，确保这里的判定与服务器端一致。
  const ajv = new Ajv({ allErrors: true, strict: false, discriminator: true });
  return ajv.compile(schema);
}

function resolveLocalSchemaRef(root, value) {
  if (typeof value?.$ref !== "string" || !value.$ref.startsWith("#/")) return value;
  return value.$ref
    .slice(2)
    .split("/")
    .reduce((current, key) => current?.[key.replaceAll("~1", "/").replaceAll("~0", "~")], root);
}

function schemaAt(root, pathParts) {
  let current = root;
  for (const key of pathParts) {
    current = resolveLocalSchemaRef(root, current)?.[key];
  }
  return resolveLocalSchemaRef(root, current);
}

function assertValid(validate, payload, label) {
  const valid = validate(payload);
  assert.ok(
    valid,
    `${label} must pass the served inputSchema; errors: ${JSON.stringify(validate.errors)}`
  );
}

test("served sv_patch_notes schema exposes diagnostics and scoped note references", async () => {
  const schemas = await fetchServedSchemas(["sv_patch_notes", "sv_compare_computed_pitch"]);
  const patchSchema = schemas.sv_patch_notes;
  assert.deepEqual(patchSchema.properties.diagnostics, {
    type: "boolean",
    default: false,
    description:
      "Add phase timings and aggregate host method counts. Does not log arguments or musical values and does not change write/Undo behavior.",
  });
  assert.equal(
    Object.hasOwn(schemas.sv_compare_computed_pitch.properties, "diagnostics"),
    false
  );
  const maxTransitions =
    schemas.sv_compare_computed_pitch.properties.metrics.properties.maxTransitions;
  assert.equal(maxTransitions.type, "integer");
  assert.equal(maxTransitions.minimum, 1);
  assert.equal(maxTransitions.maximum, 2000);
  assert.equal(maxTransitions.default, 20);

  const validate = compile(patchSchema);
  assert.equal(
    validate({
      contextId: "ctx_test",
      occurrence: 0,
      patches: [{ note: 0, set: { lyrics: "test" } }],
      action: "dry_run",
      diagnostics: true,
    }),
    true,
    JSON.stringify(validate.errors)
  );
});

test("served sv_edit_phrase schema accepts an insert operation with its note payload", async () => {
  const schemas = await fetchServedSchemas(["sv_edit_phrase"]);
  const validate = compile(schemas.sv_edit_phrase);
  assertValid(
    validate,
    {
      target: { contextId: "ctx_insert", occurrence: 0 },
      structureOperations: [
        {
          op: "insert",
          note: { onsetBlick: 0, durationBlick: Q, pitch: 60, lyrics: "la" },
        },
      ],
      action: "dry_run",
    },
    "sv_edit_phrase insert"
  );
});

test("served processing schema exposes opt-in computed-pitch values", async () => {
  const schemas = await fetchServedSchemas(["sv_wait_for_processing"]);
  assert.equal(schemas.sv_wait_for_processing.properties.includeValues.type, "boolean");
  assert.match(
    schemas.sv_wait_for_processing.properties.includeValues.description,
    /computed pitch/i
  );
});

test("historical contract: computed-pitch compare presentation defaults stay exact", async () => {
  const schemas = await fetchServedSchemas(["sv_compare_computed_pitch"]);
  const properties = schemas.sv_compare_computed_pitch.properties;
  const metrics = properties.metrics.properties;

  for (const name of ["perNote", "vibrato", "transitions", "anomalySegments"]) {
    assert.deepEqual(
      { type: metrics[name].type, default: metrics[name].default },
      { type: "boolean", default: true },
      name
    );
  }
  assert.deepEqual(
    { enum: properties.anomalySortBy.enum, default: properties.anomalySortBy.default },
    { enum: ["startBlick", "severity"], default: "startBlick" }
  );
});

test("computed-pitch compare request policy owns runtime bounds and served schema", async () => {
  assert.deepEqual(COMPUTED_PITCH_COMPARE_MODES, ["compare_to_target", "compare_contexts"]);
  const expectedPolicy = {
    metrics: {
      perNote: { default: true },
      vibrato: { default: true },
      transitions: { default: true },
      maxTransitions: { minimum: 1, maximum: 2000, default: 20 },
      anomalySegments: { default: true },
    },
    anomalySortBy: { default: "startBlick" },
    analysis: {
      minValidFramesPerNote: { minimum: 1, maximum: 2000 },
      edgeExclusionRatio: { minimum: 0, maximum: 0.4 },
      centerMinFrames: { minimum: 1, maximum: 2000 },
      lowCoverageWarnRatio: { minimum: 0, maximum: 1 },
      anomalyThresholdCent: { minimum: 1, maximum: 1200 },
      vibrato: {
        minWindowFrames: { minimum: 4, maximum: 2000 },
        hzRange: { length: 2, minimum: 0.5, maximum: 20 },
        minPeakCorrelation: { minimum: 0, maximum: 1 },
      },
      transition: {
        arrivalBandCent: { minimum: 1, maximum: 1200 },
        settleBandCent: { minimum: 1, maximum: 1200 },
        holdFrames: { minimum: 1, maximum: 50 },
        windowMs: { minimum: 20, maximum: 5000 },
      },
    },
  };
  assert.deepEqual(COMPUTED_PITCH_COMPARE_REQUEST_POLICY, expectedPolicy);

  const schemas = await fetchServedSchemas(["sv_compare_computed_pitch"]);
  const properties = schemas.sv_compare_computed_pitch.properties;
  assert.deepEqual(properties.mode.enum, COMPUTED_PITCH_COMPARE_MODES);
  for (const name of ["perNote", "vibrato", "transitions", "anomalySegments"]) {
    assert.equal(properties.metrics.properties[name].default, expectedPolicy.metrics[name].default);
  }
  assert.deepEqual(properties.metrics.properties.maxTransitions, {
    type: "integer",
    ...expectedPolicy.metrics.maxTransitions,
    description:
      "Maximum transition detail items returned by compare_to_target; count always reports the full population.",
  });
  assert.equal(properties.anomalySortBy.default, expectedPolicy.anomalySortBy.default);

  const analysis = properties.analysis.properties;
  for (const [name, type] of [
    ["minValidFramesPerNote", "integer"],
    ["edgeExclusionRatio", "number"],
    ["centerMinFrames", "integer"],
    ["anomalyThresholdCent", "number"],
  ]) {
    assert.deepEqual(analysis[name], { type, ...expectedPolicy.analysis[name] });
    assert.equal(Object.hasOwn(analysis[name], "default"), false);
  }
  assert.equal(analysis.lowCoverageWarnRatio.default, COMPARE_ANALYSIS_DEFAULTS.lowCoverageWarnRatio);
  assert.equal(Object.hasOwn(analysis.vibrato.properties.minWindowFrames, "default"), false);
  assert.equal(Object.hasOwn(analysis.transition.properties.windowMs, "default"), false);
  assert.deepEqual(analysis.vibrato.properties.hzRange, {
    type: "array",
    minItems: expectedPolicy.analysis.vibrato.hzRange.length,
    maxItems: expectedPolicy.analysis.vibrato.hzRange.length,
    items: {
      type: "number",
      minimum: expectedPolicy.analysis.vibrato.hzRange.minimum,
      maximum: expectedPolicy.analysis.vibrato.hzRange.maximum,
    },
    description: "Ascending [min, max] Hz search band for autocorrelation lags.",
  });

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  const serviceSource = readFileSync(
    path.resolve(testDir, "..", "server", "src", "domains/pitch/computed-pitch-compare.ts"),
    "utf8"
  );
  const toolSource = registrySource.slice(
    registrySource.indexOf('name: "sv_compare_computed_pitch"'),
    registrySource.indexOf('name: "sv_analyze_pitch_techniques"')
  );
  assert.match(
    toolSource,
    /\.\.\.COMPUTED_PITCH_COMPARE_REQUEST_POLICY\.metrics\.maxTransitions/
  );
  for (const name of ["perNote", "vibrato", "transitions", "anomalySegments"]) {
    assert.match(
      toolSource,
      new RegExp(`\\.\\.\\.COMPUTED_PITCH_COMPARE_REQUEST_POLICY\\.metrics\\.${name}`)
    );
  }
  assert.match(
    toolSource,
    /\.\.\.COMPUTED_PITCH_COMPARE_REQUEST_POLICY\.anomalySortBy/
  );
  assert.match(toolSource, /mode: \{ enum: COMPUTED_PITCH_COMPARE_MODES \}/);
  assert.match(
    toolSource,
    /\.\.\.COMPUTED_PITCH_COMPARE_REQUEST_POLICY\.analysis\.transition\.windowMs/
  );
  const metricsNormalizerSource = serviceSource.slice(
    serviceSource.indexOf("function normalizeMetrics"),
    serviceSource.indexOf("function normalizeAnalysisParams")
  );
  assert.match(metricsNormalizerSource, /const policy = COMPUTED_PITCH_COMPARE_REQUEST_POLICY\.metrics/);
  for (const name of ["perNote", "vibrato", "transitions", "anomalySegments"]) {
    assert.match(metricsNormalizerSource, new RegExp(`${name}: policy\\.${name}\\.default`));
  }
  for (const property of ["minimum", "maximum", "default"]) {
    assert.match(metricsNormalizerSource, new RegExp(`policy\\.maxTransitions\\.${property}`));
  }
  assert.match(
    serviceSource,
    /request\.anomalySortBy \?\? COMPUTED_PITCH_COMPARE_REQUEST_POLICY\.anomalySortBy\.default/
  );

  const analysisNormalizerSource = serviceSource.slice(
    serviceSource.indexOf("function normalizeAnalysisParams"),
    serviceSource.indexOf("function cloneAnalysisDefaults")
  );
  assert.match(
    analysisNormalizerSource,
    /const policy = COMPUTED_PITCH_COMPARE_REQUEST_POLICY\.analysis/
  );
  assert.match(serviceSource, /COMPUTED_PITCH_COMPARE_MODES\.(?:includes|some)\(/);
  for (const pathSuffix of [
    "minValidFramesPerNote",
    "edgeExclusionRatio",
    "centerMinFrames",
    "lowCoverageWarnRatio",
    "anomalyThresholdCent",
    "vibrato.minWindowFrames",
    "vibrato.minPeakCorrelation",
    "transition.arrivalBandCent",
    "transition.settleBandCent",
    "transition.holdFrames",
    "transition.windowMs",
  ]) {
    const escapedPath = pathSuffix.replaceAll(".", "\\.");
    assert.match(analysisNormalizerSource, new RegExp(`policy\\.${escapedPath}\\.minimum`));
    assert.match(analysisNormalizerSource, new RegExp(`policy\\.${escapedPath}\\.maximum`));
  }
  for (const property of ["length", "minimum", "maximum"]) {
    assert.match(
      analysisNormalizerSource,
      new RegExp(`policy\\.vibrato\\.hzRange\\.${property}`)
    );
  }
  assert.doesNotMatch(serviceSource, /\b(?:DEFAULT_TRANSITION_ITEMS|MAX_TRANSITION_ITEMS)\b/);
});

test("bake-computed-pitch request policy owns runtime bounds and served schema", async () => {
  const expectedPolicy = {
    strategyDefault: "preserve_existing",
    coverageThreshold: { minimum: 0.01, maximum: 1, default: 0.8 },
    toleranceSemitone: { minimum: 0.001, maximum: 2, default: 0.05 },
    maxPoints: { minimum: 8, maximum: 400, default: 400 },
    pitchDeltaHandlingDefault: "preserve",
  };
  assert.deepEqual(BAKE_COMPUTED_PITCH_REQUEST_POLICY, expectedPolicy);
  assert.deepEqual(BAKE_STRATEGIES, ["preserve_existing", "replace_owned", "replace_explicit"]);
  assert.deepEqual(BAKE_PITCH_DELTA_HANDLINGS, ["preserve"]);

  const schemas = await fetchServedSchemas(["sv_bake_computed_pitch"]);
  const properties = schemas.sv_bake_computed_pitch.properties;
  assert.deepEqual(properties.strategy, {
    enum: BAKE_STRATEGIES,
    default: expectedPolicy.strategyDefault,
  });
  assert.deepEqual(properties.coverageThreshold, {
    type: "number",
    ...expectedPolicy.coverageThreshold,
  });
  assert.deepEqual(properties.toleranceSemitone, {
    type: "number",
    ...expectedPolicy.toleranceSemitone,
  });
  assert.deepEqual(properties.maxPoints, {
    type: "integer",
    minimum: expectedPolicy.maxPoints.minimum,
    maximum: expectedPolicy.maxPoints.maximum,
  });
  assert.equal(Object.hasOwn(properties.maxPoints, "default"), false);
  assert.deepEqual(properties.pitchDeltaHandling.enum, BAKE_PITCH_DELTA_HANDLINGS);
  assert.equal(
    properties.pitchDeltaHandling.default,
    expectedPolicy.pitchDeltaHandlingDefault
  );

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  const serviceSource = readFileSync(
    path.resolve(testDir, "..", "server", "src", "domains/notes/bake-computed-pitch.ts"),
    "utf8"
  );
  const toolSource = registrySource.slice(
    registrySource.indexOf('name: "sv_bake_computed_pitch"'),
    registrySource.indexOf('name: "sv_start_audition"')
  );
  for (const property of ["coverageThreshold", "toleranceSemitone"]) {
    assert.match(
      toolSource,
      new RegExp(`\\.\\.\\.BAKE_COMPUTED_PITCH_REQUEST_POLICY\\.${property}`)
    );
  }
  assert.match(toolSource, /enum: BAKE_PITCH_DELTA_HANDLINGS/);

  const normalizerSource = serviceSource.slice(
    serviceSource.indexOf("function normalizeBakeRequest"),
    serviceSource.indexOf("function checkedNumber")
  );
  for (const property of ["coverageThreshold", "toleranceSemitone", "maxPoints"]) {
    for (const policyField of ["minimum", "maximum", "default"]) {
      assert.match(
        normalizerSource,
        new RegExp(`BAKE_COMPUTED_PITCH_REQUEST_POLICY\\.${property}\\.${policyField}`)
      );
    }
  }
  assert.match(normalizerSource, /BAKE_PITCH_DELTA_HANDLINGS\.(?:includes|some)\(/);
  assert.doesNotMatch(
    serviceSource,
    /\b(?:DEFAULT_COVERAGE_THRESHOLD|DEFAULT_TOLERANCE_SEMITONE|MAX_BAKE_POINTS)\b/
  );
});

test("pitch-technique candidate limits have one runtime and schema owner", async () => {
  assert.equal(PITCH_TECHNIQUE_ANALYSIS_DEFAULTS.minimumCandidates, 1);
  assert.equal(PITCH_TECHNIQUE_ANALYSIS_DEFAULTS.maxCandidates, 12);
  assert.equal(PITCH_TECHNIQUE_ANALYSIS_DEFAULTS.maximumCandidates, 32);

  const schemas = await fetchServedSchemas(["sv_analyze_pitch_techniques"]);
  assert.deepEqual(schemas.sv_analyze_pitch_techniques.properties.maxCandidates, {
    type: "integer",
    minimum: 1,
    maximum: 32,
    default: 12,
    description:
      "Maximum compact candidate items. Response projection only: it never changes how much of the phrase is analyzed. The full candidate set, dense reconstruction, rejected fits, and solver traces always remain in the Artifact.",
  });

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  const serviceSource = readFileSync(
    path.resolve(testDir, "..", "server", "src", "domains/pitch/pitch-technique-analysis.ts"),
    "utf8"
  );
  const toolSource = registrySource.slice(
    registrySource.indexOf('name: "sv_analyze_pitch_techniques"'),
    registrySource.indexOf('name: "sv_plan_expression"')
  );
  for (const property of ["minimumCandidates", "maximumCandidates", "maxCandidates"]) {
    assert.match(toolSource, new RegExp(`PITCH_TECHNIQUE_ANALYSIS_DEFAULTS\\.${property}`));
  }
  const normalizerSource = serviceSource.slice(
    serviceSource.indexOf("function normalizeRequest"),
    serviceSource.indexOf("function resolveAnalysisSource")
  );
  for (const property of ["minimumCandidates", "maximumCandidates", "maxCandidates"]) {
    assert.match(
      normalizerSource,
      new RegExp(`PITCH_TECHNIQUE_ANALYSIS_DEFAULTS\\.${property}`)
    );
  }
});

test("audition-compare request policy owns runtime bounds and served schema", async () => {
  const expectedPolicy = {
    variantCount: 2,
    maxVariantTracks: 32,
    order: { minimumItems: 2, maximumItems: 8 },
    repeats: { minimum: 1, maximum: 4, default: 1 },
    gapMs: { minimum: 0, maximum: 5000, default: 400 },
    estimatedDurationMs: { minimum: 100, maximum: 600000, default: 8000 },
    autoRestore: { const: true, default: true },
    stopToleranceMs: { minimum: 0, maximum: 2000, default: 100 },
  };
  assert.deepEqual(AUDITION_COMPARE_REQUEST_POLICY, expectedPolicy);
  assert.equal(
    AUDITION_COMPARE_REQUEST_POLICY.stopToleranceMs,
    AUDITION_START_REQUEST_POLICY.stopToleranceMs
  );
  assert.deepEqual(AUDITION_COMPARE_VARIANT_LABELS, ["a", "b"]);

  const schemas = await fetchServedSchemas(["sv_audition_compare"]);
  const properties = schemas.sv_audition_compare.properties;
  assert.equal(properties.variants.minItems, expectedPolicy.variantCount);
  assert.equal(properties.variants.maxItems, expectedPolicy.variantCount);
  assert.deepEqual(properties.variants.items.properties.label.enum, ["a", "b"]);
  assert.equal(
    properties.variants.items.properties.soloTrackIndices.maxItems,
    expectedPolicy.maxVariantTracks
  );
  assert.equal(properties.order.minItems, expectedPolicy.order.minimumItems);
  assert.equal(properties.order.maxItems, expectedPolicy.order.maximumItems);
  assert.deepEqual(properties.order.items.enum, ["a", "b"]);
  for (const [name, policy] of Object.entries({
    repeats: expectedPolicy.repeats,
    gapMs: expectedPolicy.gapMs,
    estimatedDurationMs: expectedPolicy.estimatedDurationMs,
    stopToleranceMs: expectedPolicy.stopToleranceMs,
  })) {
    assert.deepEqual(properties[name], {
      type: "integer",
      ...policy,
      description: properties[name].description,
    });
  }
  assert.deepEqual(
    { const: properties.autoRestore.const, default: properties.autoRestore.default },
    expectedPolicy.autoRestore
  );

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  const serviceSource = readFileSync(
    path.resolve(testDir, "..", "server", "src", "domains/audition/audition-compare.ts"),
    "utf8"
  );
  const toolSource = registrySource.slice(
    registrySource.indexOf('name: "sv_audition_compare"'),
    registrySource.indexOf('name: "sv_get_audition_compare"')
  );
  for (const property of ["repeats", "gapMs", "estimatedDurationMs", "autoRestore", "stopToleranceMs"]) {
    assert.match(
      toolSource,
      new RegExp(`\\.\\.\\.AUDITION_COMPARE_REQUEST_POLICY\\.${property}`)
    );
  }
  assert.match(toolSource, /enum: AUDITION_COMPARE_VARIANT_LABELS/);

  const normalizerSource = serviceSource.slice(
    serviceSource.indexOf("function normalizeCompareRequest"),
    serviceSource.indexOf("function failureResult")
  );
  for (const property of [
    "variantCount",
    "order",
    "repeats",
    "gapMs",
    "estimatedDurationMs",
    "autoRestore",
    "stopToleranceMs",
  ]) {
    assert.match(
      normalizerSource,
      new RegExp(`AUDITION_COMPARE_REQUEST_POLICY\\.${property}`)
    );
  }
  assert.equal(
    normalizerSource.match(/AUDITION_COMPARE_REQUEST_POLICY\.maxVariantTracks/g)?.length,
    2
  );
  assert.match(
    serviceSource,
    /stopToleranceMs: AUDITION_START_REQUEST_POLICY\.stopToleranceMs/
  );
  assert.match(normalizerSource, /AUDITION_COMPARE_VARIANT_LABELS\.includes/);
  assert.doesNotMatch(serviceSource, /\b(?:MAX_VARIANT_TRACKS|DEFAULT_GAP_MS)\b/);
});

test("lyric alignment text length has one runtime and schema owner", async () => {
  assert.equal(MAX_LYRIC_TEXT_LENGTH, 2000);
  const schemas = await fetchServedSchemas(["sv_align_lyrics"]);
  assert.equal(schemas.sv_align_lyrics.properties.lyrics.maxLength, 2000);

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  const serviceSource = readFileSync(
    path.resolve(testDir, "..", "server", "src", "domains/lyrics/lyric-align.ts"),
    "utf8"
  );
  const toolSource = registrySource.slice(
    registrySource.indexOf('name: "sv_align_lyrics"'),
    registrySource.indexOf('name: "sv_analyze_phrase"')
  );
  assert.match(toolSource, /maxLength: MAX_LYRIC_TEXT_LENGTH/);
  assert.match(serviceSource, /request\.lyrics\.length > MAX_LYRIC_TEXT_LENGTH/);
});

test("snapshot page-size policy owns runtime bounds and served schema", async () => {
  assert.deepEqual(SNAPSHOT_PAGE_SIZE_POLICY, {
    minimum: 1,
    maximum: 200,
    default: 100,
  });
  const schemas = await fetchServedSchemas(["sv_snapshot"]);
  assert.deepEqual(schemas.sv_snapshot.properties.pageSize, {
    type: "integer",
    minimum: 1,
    maximum: 200,
    description:
      "Maximum returned items. Project traversal is additionally capped at 16 host-backed items per page to bound latency.",
  });
  assert.equal(Object.hasOwn(schemas.sv_snapshot.properties.pageSize, "default"), false);

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  const serviceSource = readFileSync(
    path.resolve(testDir, "..", "server", "src", "context/snapshot.ts"),
    "utf8"
  );
  const toolSource = registrySource.slice(
    registrySource.indexOf('name: "sv_snapshot"'),
    registrySource.indexOf('name: "sv_wait_for_processing"')
  );
  assert.match(toolSource, /minimum: SNAPSHOT_PAGE_SIZE_POLICY\.minimum/);
  assert.match(toolSource, /maximum: SNAPSHOT_PAGE_SIZE_POLICY\.maximum/);
  const normalizerSource = serviceSource.slice(
    serviceSource.indexOf("function normalizePageSize"),
    serviceSource.indexOf("function toExternalIndex")
  );
  for (const property of ["minimum", "maximum", "default"]) {
    assert.match(normalizerSource, new RegExp(`SNAPSHOT_PAGE_SIZE_POLICY\\.${property}`));
  }
  assert.doesNotMatch(serviceSource, /\b(?:DEFAULT_PAGE_SIZE|MAX_PAGE_SIZE)\b/);
});

test("dense codec vocabularies and limits own runtime validation and served schema", async () => {
  assert.deepEqual(DENSE_COLUMN_TYPES, ["integer", "number", "string", "boolean"]);
  assert.deepEqual(DENSE_ENCODINGS, ["delta", "qint", "identity", "dictionary"]);
  assert.deepEqual(DENSE_CODEC_LIMITS, { columns: 64, rows: 100000, cells: 2000000 });

  const schemas = await fetchServedSchemas(["sv_patch_parameter_curves"]);
  const dense = schemaAt(schemas.sv_patch_parameter_curves, [
    "properties",
    "curves",
    "items",
    "properties",
    "points",
    "anyOf",
    1,
  ]);
  assert.equal(dense.properties.columns.maxItems, 64);
  assert.deepEqual(dense.properties.columns.items.properties.type.enum, DENSE_COLUMN_TYPES);
  assert.deepEqual(dense.properties.columns.items.properties.encoding.enum, DENSE_ENCODINGS);

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  const serviceSource = readFileSync(
    path.resolve(testDir, "..", "server", "src", "foundation/dense-codec.ts"),
    "utf8"
  );
  const schemaSource = registrySource.slice(
    registrySource.indexOf("const DENSE_TABLE_SCHEMA"),
    registrySource.indexOf("const CURVE_POINTS_INPUT_SCHEMA")
  );
  assert.match(schemaSource, /maxItems: DENSE_CODEC_LIMITS\.columns/);
  assert.match(schemaSource, /type: \{ enum: DENSE_COLUMN_TYPES \}/);
  assert.match(schemaSource, /encoding: \{ enum: DENSE_ENCODINGS \}/);
  assert.match(serviceSource, /const ALLOWED_TYPES = new Set\(DENSE_COLUMN_TYPES\)/);
  assert.match(serviceSource, /const ALLOWED_ENCODINGS = new Set\(DENSE_ENCODINGS\)/);
  for (const property of ["columns", "rows", "cells"]) {
    assert.match(serviceSource, new RegExp(`DENSE_CODEC_LIMITS\\.${property}`));
  }
  assert.doesNotMatch(serviceSource, /\b(?:MAX_COLUMNS|MAX_ROWS|MAX_CELLS)\b/);
});

test("served optional context IDs distinguish processing targets from legacy lyric fallback", async () => {
  const schemas = await fetchServedSchemas([
    "sv_wait_for_processing",
    "sv_set_lyrics",
  ]);
  assert.deepEqual(schemas.sv_wait_for_processing.properties.contextId, {
    type: "string",
    minLength: 1,
  });
  assert.deepEqual(schemas.sv_set_lyrics.properties.contextId, { type: "string" });

  const validateWait = compile(schemas.sv_wait_for_processing);
  assert.equal(validateWait({ contextId: "" }), false);
  assert.equal(validateWait({ contextId: "ctx_test" }), true, JSON.stringify(validateWait.errors));
  assert.equal(
    validateWait({ group: { __handle__: 1, __type__: "NoteGroupReference" } }),
    true,
    JSON.stringify(validateWait.errors)
  );
  const validateLyrics = compile(schemas.sv_set_lyrics);
  assert.equal(
    validateLyrics({ contextId: "", lyrics: ["la"] }),
    true,
    JSON.stringify(validateLyrics.errors)
  );
});

test("served occurrence ordinals enforce non-negative safe-integer bounds", async () => {
  const schemas = await fetchServedSchemas([
    "sv_wait_for_processing",
    "sv_patch_notes",
    "sv_compare_computed_pitch",
    "sv_analyze_pitch_techniques",
    "sv_plan_expression",
    "sv_align_lyrics",
    "sv_analyze_phrase",
    "sv_style_profile",
    "sv_validate_lyrics_prosody",
    "sv_quantize_notes",
    "sv_analyze_vocal_context",
    "sv_get_parameter_curve",
    "sv_patch_parameter_curves",
    "sv_patch_pitch_controls",
    "sv_plan_pitch_gesture",
    "sv_bake_computed_pitch",
    "sv_edit_phrase",
    "sv_restructure_notes",
    "sv_set_selection",
  ]);
  const occurrenceSchemas = [];
  const visit = (value, pathParts, root) => {
    if (!value || typeof value !== "object") return;
    for (const [key, child] of Object.entries(value)) {
      const childPath = [...pathParts, key];
      const resolved = resolveLocalSchemaRef(root, child);
      if (key === "occurrence" && resolved?.type === "integer") {
        occurrenceSchemas.push({ path: childPath.join("."), schema: resolved });
      }
      visit(child, childPath, root);
    }
  };
  for (const [tool, schema] of Object.entries(schemas)) visit(schema, [tool], schema);

  assert.equal(occurrenceSchemas.length, 21);
  for (const { schema } of occurrenceSchemas) {
    assert.equal(schema.type, "integer");
    assert.equal(schema.minimum, 0);
    assert.equal(schema.maximum, Number.MAX_SAFE_INTEGER);
    const validate = compile(schema);
    assert.equal(validate(Number.MAX_SAFE_INTEGER), true);
    assert.equal(validate(Number.MAX_SAFE_INTEGER + 1), false);
  }
  assert.equal(
    occurrenceSchemas.filter(({ schema }) => schema.maximum === Number.MAX_SAFE_INTEGER).length,
    21
  );
});

test("served note indexes enforce non-negative safe-integer bounds", async () => {
  const schemas = await fetchServedSchemas([
    "sv_patch_parameter_curves",
    "sv_patch_pitch_controls",
    "sv_patch_notes",
    "sv_align_lyrics",
    "sv_plan_expression",
    "sv_quantize_notes",
    "sv_generate_harmony",
    "sv_plan_pitch_gesture",
    "sv_edit_phrase",
    "sv_restructure_notes",
    "sv_set_selection",
  ]);
  const paths = [
    [
      "sv_patch_parameter_curves",
      "properties.curves.items.properties.range.properties.from.properties.anchor.properties.note",
    ],
    [
      "sv_patch_parameter_curves",
      "properties.curves.items.properties.range.properties.from.properties.gap.properties.afterNote",
    ],
    [
      "sv_patch_parameter_curves",
      "properties.curves.items.properties.range.properties.from.properties.gap.properties.beforeNote",
    ],
    [
      "sv_patch_parameter_curves",
      "properties.target.properties.expectedNotes.items.properties.indexInGroup",
    ],
    [
      "sv_patch_pitch_controls",
      "properties.target.properties.expectedNotes.items.properties.indexInGroup",
    ],
    ["sv_patch_notes", "properties.patches.items.properties.note"],
    ["sv_align_lyrics", "properties.startNote"],
    ["sv_plan_expression", "properties.gestures.items.properties.from"],
    ["sv_plan_expression", "properties.gestures.items.properties.to"],
    ["sv_quantize_notes", "properties.notes.items"],
    ["sv_generate_harmony", "properties.notes.items"],
    ["sv_plan_pitch_gesture", "$defs.noteIndex"],
    ["sv_edit_phrase", "properties.notePatches.items.properties.note"],
    [
      "sv_edit_phrase",
      "properties.structureOperations.items.oneOf.1.properties.noteIndex",
    ],
    [
      "sv_edit_phrase",
      "properties.structureOperations.items.oneOf.2.properties.noteIndex",
    ],
    [
      "sv_edit_phrase",
      "properties.structureOperations.items.oneOf.3.properties.notes.items",
    ],
    ["sv_restructure_notes", "properties.operations.items.properties.noteIndex"],
    ["sv_restructure_notes", "properties.operations.items.properties.notes.items"],
    ["sv_set_selection", "properties.notes.items"],
    ["sv_set_selection", "properties.indexInGroup.items"],
  ];
  const noteIndexSchemas = paths.map(([tool, schemaPath]) =>
    schemaAt(schemas[tool], schemaPath.split("."))
  );

  assert.equal(noteIndexSchemas.length, 20);
  for (const schema of noteIndexSchemas) {
    assert.equal(schema.type, "integer");
    assert.equal(schema.minimum, 0);
    assert.equal(schema.maximum, Number.MAX_SAFE_INTEGER);
    const validate = compile(schema);
    assert.equal(validate(Number.MAX_SAFE_INTEGER), true);
    assert.equal(validate(Number.MAX_SAFE_INTEGER + 1), false);
  }
  assert.deepEqual(NOTE_INDEX_SCHEMA, {
    type: "integer",
    minimum: 0,
    maximum: Number.MAX_SAFE_INTEGER,
  });
});

test("public note-index schemas have one source owner", () => {
  const registrySource = readFileSync(toolRegistrySource, "utf8");
  const fingerprintSource = readFileSync(
    path.resolve(testDir, "..", "server", "src", "domains/notes/expected-note-fingerprint.ts"),
    "utf8"
  );

  assert.equal(registrySource.match(/\bNOTE_INDEX_SCHEMA\b/g)?.length, 19);
  assert.equal(fingerprintSource.match(/\bNOTE_INDEX_SCHEMA\b/g)?.length, 2);
  assert.doesNotMatch(registrySource, /maximum:\s*9007199254740991/);
});

test("occurrence ordinal schemas have one source owner", () => {
  const registrySource = readFileSync(toolRegistrySource, "utf8");
  assert.equal(registrySource.match(/\.\.\.OCCURRENCE_ORDINAL_SCHEMA/g)?.length, 19);
  assert.doesNotMatch(
    registrySource,
    /occurrence:\s*\{\s*type:\s*"integer",\s*minimum:\s*0/
  );
});

test("served curve schema exposes the single-transaction operation budget", async () => {
  const schemas = await fetchServedSchemas(["sv_patch_parameter_curves"]);
  const curves = schemas.sv_patch_parameter_curves.properties.curves;
  assert.equal(
    curves.maxItems,
    MAX_CURVE_OPERATIONS_PER_TRANSACTION
  );
  assert.deepEqual(
    curves.items.properties.hostInterpolation.properties.interpolationEvidence.properties.method.enum,
    ["linear", "cosine", "cubic"]
  );
});

test("historical contract: curve read schema keeps exact point bounds without a default", async () => {
  const schemas = await fetchServedSchemas(["sv_get_parameter_curve"]);
  const maxPoints = schemas.sv_get_parameter_curve.properties.maxPoints;
  assert.deepEqual(maxPoints, { type: "integer", minimum: 1, maximum: 2000 });
  assert.equal(Object.hasOwn(maxPoints, "default"), false);
});

test("curve read point limits have one runtime and schema owner", () => {
  assert.deepEqual(PARAMETER_CURVE_READ_POLICY, {
    maxPoints: { minimum: 1, maximum: 2000, default: 200 },
  });

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  const serviceSource = readFileSync(path.join(sourceDir, "domains/pitch/parameter-curve.ts"), "utf8");
  assert.match(serviceSource, /PARAMETER_CURVE_READ_POLICY\.maxPoints/);
  assert.match(serviceSource, /maxPointsPolicy\.default/);

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  assert.match(registrySource, /minimum: PARAMETER_CURVE_READ_POLICY\.maxPoints\.minimum/);
  assert.match(registrySource, /maximum: PARAMETER_CURVE_READ_POLICY\.maxPoints\.maximum/);
  assert.doesNotMatch(registrySource, /\.\.\.PARAMETER_CURVE_READ_POLICY\.maxPoints/);
});

test("served pitch-control schemas use the runtime operation and point budgets", async () => {
  const schemas = await fetchServedSchemas(["sv_patch_pitch_controls"]);
  const schema = schemas.sv_patch_pitch_controls;
  const addCurve = schema.properties.operations.items.oneOf[0]
    .properties.control.oneOf[1].properties.points;
  const updatePoints = schema.properties.operations.items.oneOf[1]
    .properties.set.properties.points;

  assert.equal(schema.properties.operations.maxItems, PITCH_CONTROL_LIMITS.operationsPerRequest);
  assert.equal(addCurve.maxItems, PITCH_CONTROL_LIMITS.curvePointsPerControl);
  assert.equal(updatePoints.maxItems, PITCH_CONTROL_LIMITS.curvePointsPerControl);
  assert.equal(PITCH_CONTROL_LIMITS.operationsPerRequest, 32);
  assert.equal(PITCH_CONTROL_LIMITS.curvePointsPerControl, 2000);
});

test("pitch-control public budgets use the canonical owner in schemas and capabilities", () => {
  const registrySource = readFileSync(toolRegistrySource, "utf8");
  const resourcesSource = readFileSync(resourceRegistrySource, "utf8");
  assert.equal(registrySource.match(/\bPITCH_CONTROL_LIMITS\b/g)?.length, 4);
  assert.equal(resourcesSource.match(/\bPITCH_CONTROL_LIMITS\b/g)?.length, 2);
});

test("pitch-gesture planner and schema use the canonical technique limits", async () => {
  const schemas = await fetchServedSchemas(["sv_plan_pitch_gesture"]);
  const schema = schemas.sv_plan_pitch_gesture;
  const vibrato = schema.$defs.explicitVibrato.properties;

  assert.equal(TECHNIQUE_IR_MAX_TECHNIQUES, 32);
  assert.equal(HOST_INTERPOLATION_MAX_MANDATORY_SAMPLES, 256);
  assert.equal(HOST_INTERPOLATION_MAX_ADAPTIVE_MIDPOINTS, 128);
  assert.equal(CANONICAL_PHASE_LIMIT_RAD, 6.283185307179);
  assert.equal(schema.properties.gestures.maxItems, 32);
  assert.equal(vibrato.phaseRad.minimum, -6.283185307179);
  assert.equal(vibrato.phaseRad.maximum, 6.283185307179);

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  const plannerSource = readFileSync(
    path.resolve(testDir, "..", "server", "src", "domains/pitch/pitch-gesture-plan.ts"),
    "utf8"
  );
  const hostInterpolationSource = readFileSync(
    path.resolve(
      testDir,
      "..",
      "server",
      "src",
      "domains/pitch/techniques/host-interpolation.ts"
    ),
    "utf8"
  );
  assert.match(
    registrySource,
    /name: "sv_plan_pitch_gesture"[\s\S]*?gestures:\s*\{[\s\S]*?maxItems: TECHNIQUE_IR_MAX_TECHNIQUES/
  );
  assert.match(
    registrySource,
    /\.\.\.PITCH_GESTURE_REQUEST_POLICY\.vibrato\.phaseRad/
  );
  assert.match(
    plannerSource,
    /request\.gestures\.length > TECHNIQUE_IR_MAX_TECHNIQUES/
  );
  assert.match(
    plannerSource,
    /\.slice\(0, HOST_INTERPOLATION_MAX_MANDATORY_SAMPLES\)/
  );
  assert.match(
    hostInterpolationSource,
    /\.slice\(0, HOST_INTERPOLATION_MAX_ADAPTIVE_MIDPOINTS\)/
  );
  assert.match(plannerSource, /minimum: -CANONICAL_PHASE_LIMIT_RAD/);
  assert.match(plannerSource, /maximum: CANONICAL_PHASE_LIMIT_RAD/);
  assert.doesNotMatch(plannerSource, /const MAX_(?:GESTURES|VERIFICATION_)/);
  assert.doesNotMatch(plannerSource, /const PHASE_LIMIT_RAD/);
});

test("historical contract: pitch gesture option schemas keep exact bounds and defaults", async () => {
  const schemas = await fetchServedSchemas(["sv_plan_pitch_gesture"]);
  const schema = schemas.sv_plan_pitch_gesture;
  const defs = schema.$defs;

  assert.deepEqual(schema.properties.retainCorrectionTarget, { type: "boolean", default: false });
  assert.deepEqual(schema.properties.constraints.properties, {
    maxAbsPeakSemitone: { type: "number", minimum: 0.000001, maximum: 1.5, default: 1.5 },
    maxTotalPoints: { type: "integer", minimum: 2, maximum: 4000, default: 1200 },
    maxFitErrorCent: { type: "number", minimum: 0.000001, maximum: 20, default: 1 },
  });
  assert.deepEqual(defs.priority, { type: "integer", minimum: -100, maximum: 100, default: 0 });
  assert.deepEqual(defs.width.properties.seconds, {
    type: "number",
    minimum: 0.000000001,
    maximum: 2,
  });
  assert.deepEqual(defs.richardsCurve.properties, {
    family: { const: "richards" },
    inflectionRatio: { type: "number", minimum: 0.05, maximum: 0.95, default: 0.5 },
    sharpness: { type: "number", minimum: 1, maximum: 40, default: 6 },
    asymmetryLogB: { type: "number", minimum: -3, maximum: 3, default: 0 },
  });

  const transient = defs.transient.properties;
  assert.deepEqual({
    peakSemitone: transient.peakSemitone,
    peakTimeSeconds: transient.peakTimeSeconds,
    dampingRatio: transient.dampingRatio,
    onsetSeconds: transient.onsetSeconds,
    spanSeconds: transient.spanSeconds,
    tailPolicy: transient.tailPolicy,
  }, {
    peakSemitone: { type: "number", minimum: -1.5, maximum: 1.5 },
    peakTimeSeconds: { type: "number", minimum: 0.005, maximum: 0.5 },
    dampingRatio: { type: "number", minimum: 0, maximum: 1 },
    onsetSeconds: { type: "number", minimum: -0.5, maximum: 0.5, default: 0 },
    spanSeconds: { type: "number", minimum: 0.000000001, maximum: 2 },
    tailPolicy: { enum: ["reject", "continuous_taper"], default: "reject" },
  });
  assert.equal(defs.transient.allOf[0].then.properties.dampingRatio.default, 0.5422);
  assert.equal(defs.transient.allOf[1].then.properties.dampingRatio.default, 0.6681);

  const explicit = defs.explicitVibrato.properties;
  assert.deepEqual({
    startRatio: explicit.startRatio,
    endRatio: explicit.endRatio,
    rateHz: explicit.rateHz,
    endRateHz: explicit.endRateHz,
    depthSemitone: explicit.depthSemitone,
    endDepthSemitone: explicit.endDepthSemitone,
    centerDriftSemitone: explicit.centerDriftSemitone,
    phaseRad: explicit.phaseRad,
    fadeInSeconds: explicit.fadeInSeconds,
    fadeOutSeconds: explicit.fadeOutSeconds,
  }, {
    startRatio: { type: "number", minimum: 0, maximum: 1, default: 0 },
    endRatio: { type: "number", minimum: 0, maximum: 1, default: 1 },
    rateHz: { type: "number", minimum: 0.5, maximum: 12, default: 5.5 },
    endRateHz: { type: "number", minimum: 0.5, maximum: 12 },
    depthSemitone: { type: "number", minimum: 0.01, maximum: 2, default: 0.3 },
    endDepthSemitone: { type: "number", minimum: 0.01, maximum: 2 },
    centerDriftSemitone: { type: "number", minimum: -1, maximum: 1, default: 0 },
    phaseRad: {
      type: "number",
      minimum: -CANONICAL_PHASE_LIMIT_RAD,
      maximum: CANONICAL_PHASE_LIMIT_RAD,
      default: 0,
    },
    fadeInSeconds: { type: "number", minimum: 0.000000001, maximum: 1, default: 0.3 },
    fadeOutSeconds: { type: "number", minimum: 0.000000001, maximum: 1, default: 0.2 },
  });

  const host = defs.hostVibrato.properties;
  assert.deepEqual({
    startRatio: host.startRatio,
    endRatio: host.endRatio,
    envelopeScale: host.envelopeScale,
  }, {
    startRatio: { type: "number", minimum: 0, maximum: 1, default: 0 },
    endRatio: { type: "number", minimum: 0, maximum: 1, default: 1 },
    envelopeScale: { type: "number", minimum: 0, maximum: 2, default: 1 },
  });
});

test("pitch gesture request policy owns runtime validation, defaults, and served schema", () => {
  assert.deepEqual(PITCH_GESTURE_REQUEST_POLICY, {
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

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  const plannerSource = readFileSync(path.join(sourceDir, "domains/pitch/pitch-gesture-plan.ts"), "utf8");
  for (const pattern of [
    /PITCH_GESTURE_REQUEST_POLICY\.retainCorrectionTarget\.default/,
    /PITCH_GESTURE_REQUEST_POLICY\.constraints/,
    /PITCH_GESTURE_REQUEST_POLICY\.priority/,
    /PITCH_GESTURE_REQUEST_POLICY\.transition\.widthSeconds/,
    /PITCH_GESTURE_REQUEST_POLICY\.transient/,
    /PITCH_GESTURE_REQUEST_POLICY\.vibrato/,
    /function optionalNumber\(\s*value(?:\s*:\s*unknown)?,\s*policy/,
  ]) {
    assert.match(plannerSource, pattern);
  }
  assert.doesNotMatch(plannerSource, /PITCH_GESTURE_DEFAULTS/);

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  assert.equal(registrySource.match(/PITCH_GESTURE_REQUEST_POLICY/g)?.length, 34);
  assert.doesNotMatch(registrySource, /CANONICAL_PHASE_LIMIT_RAD/);
});

test("served request cardinalities use their service runtime owners", async () => {
  const schemas = await fetchServedSchemas([
    "sv_run",
    "sv_patch_notes",
    "sv_restructure_notes",
    "sv_style_profile",
    "sv_set_selection",
  ]);

  assert.equal(MAX_WORKFLOW_STEPS, 128);
  assert.equal(MAX_PATCHES, 200);
  assert.equal(MAX_OPERATIONS, 64);
  assert.equal(MAX_STYLE_PROFILE_TARGETS, 8);
  assert.equal(MAX_SELECTION_NOTE_IDS, 200);
  assert.equal(schemas.sv_run.properties.steps.maxItems, 128);
  assert.equal(schemas.sv_patch_notes.properties.patches.maxItems, 200);
  assert.equal(schemas.sv_restructure_notes.properties.operations.maxItems, 64);
  assert.equal(schemas.sv_style_profile.properties.targets.maxItems, 8);
  assert.equal(schemas.sv_set_selection.properties.notes.maxItems, 200);
  assert.equal(schemas.sv_set_selection.properties.indexInGroup.maxItems, 200);

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  for (const pattern of [
    /steps:\s*\{\s*type: "array",\s*minItems: 1,\s*maxItems: MAX_WORKFLOW_STEPS/,
    /patches:\s*\{\s*type: "array",\s*minItems: 1,\s*maxItems: MAX_PATCHES/,
    /targets:\s*\{\s*type: "array",\s*minItems: 1,\s*maxItems: MAX_STYLE_PROFILE_TARGETS/,
    /operations:\s*\{\s*type: "array",\s*minItems: 1,\s*maxItems: MAX_OPERATIONS/,
    /notes:\s*\{\s*type: "array",\s*minItems: 1,\s*maxItems: MAX_SELECTION_NOTE_IDS/,
    /indexInGroup:\s*\{\s*type: "array",\s*minItems: 1,\s*maxItems: MAX_SELECTION_NOTE_IDS/,
  ]) {
    assert.match(registrySource, pattern);
  }

  const runtimeOwners = [
    ["execution/workflow.ts", /request\.steps\.length > MAX_WORKFLOW_STEPS/],
    ["domains/notes/note-patch.ts", /request\.patches\.length > MAX_PATCHES/],
    ["domains/notes/note-structure.ts", /request\.operations\.length > MAX_OPERATIONS/],
    ["domains/analysis/style-profile.ts", /request\.targets\.length > MAX_STYLE_PROFILE_TARGETS/],
    ["context/selection.ts", /value\.length > MAX_SELECTION_NOTE_IDS/],
  ];
  for (const [file, pattern] of runtimeOwners) {
    const source = readFileSync(
      path.resolve(testDir, "..", "server", "src", file),
      "utf8"
    );
    assert.match(source, pattern, file);
  }
});

test("historical contract: style labels keep their exact schema length", async () => {
  const schemas = await fetchServedSchemas(["sv_style_profile"]);
  const label = schemas.sv_style_profile.properties.targets.items.properties.label;
  assert.deepEqual(label, {
    type: "string",
    minLength: 1,
    maxLength: 64,
    description:
      "Caller-provided section label (e.g. verse/chorus) used for aggregate grouping; never inferred by the service.",
  });
});

test("style label length has one runtime and schema owner", () => {
  assert.deepEqual(STYLE_PROFILE_LABEL_POLICY, { minLength: 1, maxLength: 64 });

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  const serviceSource = readFileSync(path.join(sourceDir, "domains/analysis/style-profile.ts"), "utf8");
  assert.match(
    serviceSource,
    /(?:target\.label|targetLabel)\.length < STYLE_PROFILE_LABEL_POLICY\.minLength/,
  );
  assert.match(
    serviceSource,
    /(?:target\.label|targetLabel)\.length > STYLE_PROFILE_LABEL_POLICY\.maxLength/,
  );

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  assert.equal(registrySource.match(/\.\.\.STYLE_PROFILE_LABEL_POLICY/g)?.length, 1);
});

test("phrase-edit request cardinalities have one transaction owner", async () => {
  const schemas = await fetchServedSchemas(["sv_edit_phrase"]);
  const properties = schemas.sv_edit_phrase.properties;

  assert.deepEqual(PHRASE_EDIT_REQUEST_LIMITS, {
    curves: 16,
    notePatches: 200,
    structureOperations: 100,
  });
  assert.equal(properties.notePatches.maxItems, 200);
  assert.equal(properties.structureOperations.maxItems, 100);
  assert.equal(properties.curves.maxItems, 16);

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  const serviceSource = readFileSync(
    path.resolve(testDir, "..", "server", "src", "domains/notes/phrase-edit.ts"),
    "utf8"
  );
  assert.match(registrySource, /maxItems: PHRASE_EDIT_REQUEST_LIMITS\.notePatches/);
  assert.match(registrySource, /maxItems: PHRASE_EDIT_REQUEST_LIMITS\.structureOperations/);
  assert.match(registrySource, /maxItems: PHRASE_EDIT_REQUEST_LIMITS\.curves/);
  assert.match(serviceSource, /value\.length > PHRASE_EDIT_REQUEST_LIMITS\.notePatches/);
  assert.match(
    serviceSource,
    /value\.length > PHRASE_EDIT_REQUEST_LIMITS\.structureOperations/
  );
  assert.match(serviceSource, /value\.length > PHRASE_EDIT_REQUEST_LIMITS\.curves/);
  assert.doesNotMatch(serviceSource, /const MAX_(?:CURVES|NOTE_PATCHES|STRUCTURE_OPERATIONS)/);
});

test("historical contract: quantize option schemas keep exact bounds and defaults", async () => {
  const schemas = await fetchServedSchemas(["sv_quantize_notes"]);
  const properties = schemas.sv_quantize_notes.properties;
  assert.deepEqual(properties.strength, {
    type: "number",
    exclusiveMinimum: 0,
    maximum: 1,
    default: 1,
    description: properties.strength.description,
  });
  assert.deepEqual(properties.swing, {
    type: "number",
    minimum: 0,
    maximum: 1,
    default: 0,
    description: properties.swing.description,
  });
  assert.deepEqual(properties.quantizeDurations, {
    type: "boolean",
    default: false,
    description: properties.quantizeDurations.description,
  });
});

test("quantize options have one runtime and schema owner", () => {
  assert.deepEqual(QUANTIZE_OPTION_POLICY, {
    strength: { exclusiveMinimum: 0, maximum: 1, default: 1 },
    swing: { minimum: 0, maximum: 1, default: 0 },
    quantizeDurations: { default: false },
  });

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  const serviceSource = readFileSync(path.join(sourceDir, "domains/notes/quantize-plan.ts"), "utf8");
  assert.match(serviceSource, /strengthPolicy\.exclusiveMinimum/);
  assert.match(serviceSource, /swingPolicy\.minimum/);
  assert.match(
    serviceSource,
    /QUANTIZE_OPTION_POLICY\.quantizeDurations\.default/
  );

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  assert.equal(registrySource.match(/\.\.\.QUANTIZE_OPTION_POLICY\./g)?.length, 3);
});

test("expression request policy owns runtime validation and served schema", async () => {
  const expectedPolicy = {
    gestures: { maxItems: 32 },
    constraints: {
      maxAbsLoudnessDeltaDb: { minimum: 0.5, maximum: 24, default: 6 },
      maxAbsTensionDelta: { minimum: 0.05, maximum: 1, default: 0.5 },
      maxAbsBreathinessDelta: { minimum: 0.05, maximum: 1, default: 0.5 },
      maxTotalPoints: { minimum: 16, maximum: 2000, default: 400 },
    },
    sampling: {
      pointsPerQuarter: { minimum: 2, maximum: 32, default: 8 },
    },
    maxPointsPerCurve: 2000,
  };
  assert.deepEqual(EXPRESSION_PLAN_REQUEST_POLICY, expectedPolicy);

  const schemas = await fetchServedSchemas(["sv_plan_expression"]);
  const properties = schemas.sv_plan_expression.properties;
  assert.equal(properties.gestures.maxItems, expectedPolicy.gestures.maxItems);
  for (const [name, policy] of Object.entries(expectedPolicy.constraints)) {
    assert.deepEqual(properties.constraints.properties[name], {
      type: name === "maxTotalPoints" ? "integer" : "number",
      ...policy,
    });
  }
  assert.deepEqual(properties.sampling.properties.pointsPerQuarter, {
    type: "integer",
    ...expectedPolicy.sampling.pointsPerQuarter,
  });

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  const serviceSource = readFileSync(
    path.resolve(testDir, "..", "server", "src", "domains/expression/expression-plan.ts"),
    "utf8"
  );
  assert.match(
    registrySource,
    /maxItems: EXPRESSION_PLAN_REQUEST_POLICY\.gestures\.maxItems/
  );
  assert.equal(
    registrySource.match(/\.\.\.EXPRESSION_PLAN_REQUEST_POLICY\.(?:constraints|sampling)\./g)?.length,
    5
  );
  assert.match(
    serviceSource,
    /gestures\.length > EXPRESSION_PLAN_REQUEST_POLICY\.gestures\.maxItems/
  );
  assert.match(
    serviceSource,
    /points\.length > EXPRESSION_PLAN_REQUEST_POLICY\.maxPointsPerCurve/
  );
  assert.match(
    serviceSource,
    /EXPRESSION_PLAN_REQUEST_POLICY\.constraints\.maxTotalPoints\.maximum/
  );
  assert.doesNotMatch(serviceSource, /const MAX_(?:GESTURES|POINTS_PER_CURVE)/);
});

test("historical contract: hairpin schemas keep exact value policy", async () => {
  const schemas = await fetchServedSchemas(["sv_plan_expression"]);
  const hairpin = schemas.sv_plan_expression.properties.gestures.items.properties;
  assert.deepEqual(hairpin.peak, {
    type: "number",
    minimum: 0.05,
    maximum: 0.95,
    default: 0.6,
  });
  assert.deepEqual(hairpin.amounts.properties, {
    loudness: { type: "number", minimum: -24, maximum: 24 },
    tension: { type: "number", minimum: -1, maximum: 1 },
    breathiness: { type: "number", minimum: -1, maximum: 1 },
    voicing: { type: "number", minimum: -1, maximum: 1 },
    gender: { type: "number", minimum: -1, maximum: 1 },
  });
});

test("hairpin values have one validator, compiler, and schema owner", () => {
  assert.deepEqual(HAIRPIN_PEAK_POLICY, { minimum: 0.05, maximum: 0.95, default: 0.6 });
  assert.deepEqual(HAIRPIN_AMOUNT_POLICY, {
    loudness: { minimum: -24, maximum: 24 },
    tension: { minimum: -1, maximum: 1 },
    breathiness: { minimum: -1, maximum: 1 },
    voicing: { minimum: -1, maximum: 1 },
    gender: { minimum: -1, maximum: 1 },
  });

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  const validatorSource = readFileSync(path.join(sourceDir, "domains/expression/expression-gestures.ts"), "utf8");
  const compilerSource = readFileSync(path.join(sourceDir, "domains/expression/expression-plan.ts"), "utf8");
  assert.match(validatorSource, /HAIRPIN_PEAK_POLICY\.minimum/);
  assert.match(validatorSource, /HAIRPIN_AMOUNT_POLICY\[parameter\]/);
  assert.match(compilerSource, /HAIRPIN_PEAK_POLICY\.default/);

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  assert.equal(registrySource.match(/\.\.\.HAIRPIN_AMOUNT_POLICY\./g)?.length, 5);
  assert.equal(registrySource.match(/\.\.\.HAIRPIN_PEAK_POLICY/g)?.length, 1);
});

test("vocal-context budget policy owns defaults, bounds, and served schema", async () => {
  const expectedPolicy = {
    issues: { minimum: 1, maximum: 500, default: 50 },
    perNote: { minimum: 1, maximum: 2000, default: 100 },
    anomalySegments: { minimum: 1, maximum: 200, default: 20 },
    bytes: { minimum: 8192, maximum: 200000, default: 60000 },
  };
  assert.deepEqual(VOCAL_CONTEXT_BUDGET_POLICY, expectedPolicy);

  const schemas = await fetchServedSchemas(["sv_analyze_vocal_context"]);
  const budgets = schemas.sv_analyze_vocal_context.properties.budgets.properties;
  for (const [name, policy] of Object.entries(expectedPolicy)) {
    assert.deepEqual(budgets[name], { type: "integer", ...policy });
  }

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  const serviceSource = readFileSync(
    path.resolve(testDir, "..", "server", "src", "context/vocal-context.ts"),
    "utf8"
  );
  assert.equal(
    registrySource.match(/\.\.\.VOCAL_CONTEXT_BUDGET_POLICY\./g)?.length,
    4
  );
  assert.equal(
    serviceSource.match(/VOCAL_CONTEXT_BUDGET_POLICY\.(?:issues|perNote|anomalySegments|bytes)\.default/g)?.length,
    4
  );
  assert.match(
    serviceSource,
    /for \(const key of Object\.keys\(VOCAL_CONTEXT_BUDGET_POLICY\)/
  );
  assert.doesNotMatch(serviceSource, /\b(?:DEFAULT_BUDGETS|BUDGET_LIMITS)\b/);
});

test("pitch-correction request policy owns runtime validation and served schema", async () => {
  const expectedPolicy = {
    evidence: {
      minimumCoverage: { minimum: 0, maximum: 1, default: 0.8 },
      minimumRunFrames: { minimum: 1, maximum: 1000, default: 3 },
    },
    regularization: {
      smoothnessLambda: { minimum: 0, maximum: 100, default: 0.4 },
      magnitudeMu: { minimum: 0.000001, maximum: 100, default: 0.01 },
      maxAbsCorrectionCent: { minimum: 0.000001, maximum: 1200, default: 50 },
    },
  };
  assert.deepEqual(PITCH_CORRECTION_REQUEST_POLICY, expectedPolicy);

  const schemas = await fetchServedSchemas(["sv_plan_pitch_correction"]);
  const properties = schemas.sv_plan_pitch_correction.properties;
  for (const [name, policy] of Object.entries(expectedPolicy.evidence)) {
    assert.deepEqual(properties.evidence.properties[name], {
      type: name === "minimumRunFrames" ? "integer" : "number",
      ...policy,
    });
  }
  for (const [name, policy] of Object.entries(expectedPolicy.regularization)) {
    assert.deepEqual(properties.regularization.properties[name], {
      type: "number",
      ...policy,
    });
  }

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  const serviceSource = readFileSync(
    path.resolve(testDir, "..", "server", "src", "domains/pitch/pitch-correction-plan.ts"),
    "utf8"
  );
  assert.equal(
    registrySource.match(/\.\.\.PITCH_CORRECTION_REQUEST_POLICY\.(?:evidence|regularization)\./g)?.length,
    5
  );
  assert.match(
    serviceSource,
    /PITCH_CORRECTION_REQUEST_POLICY\.evidence\.minimumCoverage\.minimum/
  );
  assert.match(
    serviceSource,
    /PITCH_CORRECTION_REQUEST_POLICY\.regularization\.maxAbsCorrectionCent\.maximum/
  );
  assert.match(
    serviceSource,
    /maximum: PITCH_DELTA_LIMIT_CENT/
  );
});

test("both anchored-note mutation tools publish one expectedNotes contract", async () => {
  const schemas = await fetchServedSchemas([
    "sv_patch_parameter_curves",
    "sv_patch_pitch_controls",
  ]);
  const curveExpectedNotes = schemas.sv_patch_parameter_curves.properties.target.properties.expectedNotes;
  const pitchExpectedNotes = schemas.sv_patch_pitch_controls.properties.target.properties.expectedNotes;

  assert.deepEqual(pitchExpectedNotes, curveExpectedNotes);
  assert.equal(curveExpectedNotes.maxItems, 256);
  assert.equal(curveExpectedNotes.items.properties.note, undefined);
  assert.equal(curveExpectedNotes.items.additionalProperties, false);
  assert.deepEqual(curveExpectedNotes.items.required, [...NOTE_FINGERPRINT_FIELDS]);
});

test("expectedNotes normalization rejects incomplete, duplicate, and oversized guards", () => {
  const fingerprint = (indexInGroup = 0) => ({
    indexInGroup,
    onsetBlick: indexInGroup * 100,
    durationBlick: 100,
    pitch: 60,
    lyrics: "la",
    phonemesOverride: "",
    languageOverride: "",
    detuneCents: 0,
  });

  assert.deepEqual(normalizeExpectedNotes([fingerprint()]), [fingerprint()]);
  assert.throws(
    () => normalizeExpectedNotes([{ ...fingerprint(), note: 0 }]),
    (error) => error.code === "INVALID_ARGUMENTS" && /contains unknown field: note/.test(error.message)
  );
  assert.throws(
    () => normalizeExpectedNotes([{ indexInGroup: 0, onsetBlick: 0 }]),
    (error) => error.code === "INVALID_ARGUMENTS" && /full snapshot fingerprint/.test(error.message)
  );
  assert.throws(
    () => normalizeExpectedNotes([fingerprint(), fingerprint()]),
    (error) => error.code === "INVALID_ARGUMENTS" && /duplicate.*indexInGroup/i.test(error.message)
  );
  assert.throws(
    () => normalizeExpectedNotes(
      Array.from({ length: MAX_EXPECTED_NOTES_PER_TRANSACTION + 1 }, (_, index) => fingerprint(index))
    ),
    (error) => error.code === "INVALID_ARGUMENTS" && /at most 256 items/.test(error.message)
  );
});

test("expectedNotes fingerprint semantics have one runtime owner", () => {
  for (const file of ["domains/pitch/parameter-curve.ts", "domains/pitch/pitch-control-patch.ts"]) {
    const source = readFileSync(path.resolve(testDir, "..", "server", "src", file), "utf8");
    assert.match(source, /import \{ normalizeExpectedNotes \} from "[^"]*expected-note-fingerprint\.js";/);
    assert.doesNotMatch(source, /function\s+normalizeExpectedNotes\s*\(/);
  }
});

test("served processing wait timings retain one public range", async () => {
  const schemas = await fetchServedSchemas([
    "sv_wait_for_processing",
    "sv_set_lyrics",
    "sv_patch_notes",
    "sv_patch_pitch_controls",
    "sv_edit_phrase",
    "sv_restructure_notes",
  ]);
  const timingProperties = [
    ...Object.values(schemas).map((schema) => schema.properties),
    schemas.sv_patch_notes.properties.executionOptions.properties,
  ];

  for (const properties of timingProperties) {
    assert.deepEqual(properties.timeoutMs, {
      type: "integer",
      minimum: 0,
      maximum: 30_000,
    });
    assert.deepEqual(properties.pollIntervalMs, {
      type: "integer",
      minimum: 20,
      maximum: 2_000,
    });
  }
});

test("processing wait timing has one runtime and schema owner", () => {
  const consumerFiles = [
    "domains/lyrics/lyrics.ts",
    "domains/notes/note-patch.ts",
    "domains/notes/note-structure.ts",
    "domains/notes/phrase-edit.ts",
    "domains/pitch/pitch-control-patch.ts",
  ];
  const offenders = [];
  for (const file of consumerFiles) {
    const source = readFileSync(path.resolve(testDir, "..", "server", "src", file), "utf8");
    if (!source.includes("normalizeProcessingWaitTiming")) offenders.push(`${file}:missing-import`);
    if (/function\s+clampInteger\s*\(/.test(source)) offenders.push(`${file}:local-clamp`);
  }

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  const timeoutLiteral = /timeoutMs:\s*\{\s*type:\s*"integer",\s*minimum:\s*0,\s*maximum:\s*30000\s*\}/;
  const pollLiteral = /pollIntervalMs:\s*\{\s*type:\s*"integer",\s*minimum:\s*20,\s*maximum:\s*2000\s*\}/;
  assert.deepEqual(offenders, []);
  assert.doesNotMatch(registrySource, timeoutLiteral);
  assert.doesNotMatch(registrySource, pollLiteral);
  assert.equal(registrySource.match(/\.\.\.PROCESSING_WAIT_TIMING_SCHEMA_PROPERTIES/g)?.length, 6);
});

test("processing wait kinds have one runtime and schema owner", async () => {
  assert.deepEqual(PROCESSING_KINDS, ["phonemes", "computedAttributes", "computedPitch"]);
  assert.deepEqual(PROCESSING_WAIT_KINDS, [
    "none",
    "phonemes",
    "computedAttributes",
    "computedPitch",
  ]);
  assert.deepEqual(MUTATION_PROCESSING_WAIT_KINDS, [
    "none",
    "phonemes",
    "computedAttributes",
  ]);
  assert.deepEqual(COMPUTED_PITCH_WAIT_KINDS, ["none", "computedPitch"]);
  assert.deepEqual(PITCH_CONTROL_WAIT_KINDS, ["none", "computedPitch"]);

  const schemas = await fetchServedSchemas([
    "sv_wait_for_processing",
    "sv_set_lyrics",
    "sv_patch_notes",
    "sv_patch_pitch_controls",
    "sv_edit_phrase",
    "sv_restructure_notes",
  ]);
  assert.deepEqual(schemas.sv_wait_for_processing.properties.kind.enum, PROCESSING_KINDS);
  for (const name of ["sv_set_lyrics", "sv_patch_notes", "sv_edit_phrase", "sv_restructure_notes"]) {
    assert.deepEqual(schemas[name].properties.waitFor.enum, MUTATION_PROCESSING_WAIT_KINDS, name);
  }
  assert.deepEqual(
    schemas.sv_patch_notes.properties.executionOptions.properties.waitFor.enum,
    MUTATION_PROCESSING_WAIT_KINDS
  );
  assert.deepEqual(
    schemas.sv_patch_pitch_controls.properties.waitFor.enum,
    PITCH_CONTROL_WAIT_KINDS
  );
  assert.deepEqual(
    schemas.sv_patch_pitch_controls.properties.executionOptions.properties.waitFor.enum,
    PITCH_CONTROL_WAIT_KINDS
  );

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  for (const file of ["domains/lyrics/lyrics.ts", "domains/notes/note-patch.ts", "domains/notes/note-structure.ts", "domains/notes/phrase-edit.ts"]) {
    const source = readFileSync(path.join(sourceDir, file), "utf8");
    assert.match(source, /MUTATION_PROCESSING_WAIT_KINDS\.(?:includes|some)\(/, file);
    assert.doesNotMatch(source, /\["none", "phonemes", "computedAttributes"\]/, file);
  }
  const processingSource = readFileSync(path.join(sourceDir, "execution/processing.ts"), "utf8");
  const processingPolicySource = readFileSync(
    path.join(sourceDir, "contracts/processing-policy.ts"),
    "utf8"
  );
  const planExecutionPolicySource = readFileSync(
    path.join(sourceDir, "execution/plan-execution-policy.ts"),
    "utf8"
  );
  assert.match(
    processingSource,
    /PROCESSING_KINDS\.(?:includes\(kind\)|some\(\(candidate\) => candidate === rawKind\))/
  );
  assert.match(processingSource, /from "[^"]*contracts\/processing-policy\.js"/);
  assert.doesNotMatch(processingPolicySource, /^import /m);
  assert.match(planExecutionPolicySource, /from "[^"]*contracts\/processing-policy\.js"/);
  assert.doesNotMatch(planExecutionPolicySource, /from "\.\/processing\.js"/);
  const pitchControlSource = readFileSync(
    path.join(sourceDir, "domains/pitch/pitch-control-patch.ts"),
    "utf8"
  );
  assert.match(pitchControlSource, /PITCH_CONTROL_WAIT_KINDS\.(?:includes|some)\(/);
  assert.equal(pitchControlSource.match(/\["none", "computedPitch"\]/g)?.length ?? 0, 0);
  assert.equal(processingPolicySource.match(/\["none", "computedPitch"\]/g)?.length, 1);

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  assert.equal(registrySource.match(/enum: PROCESSING_KINDS/g)?.length, 1);
  assert.equal(registrySource.match(/enum: PROCESSING_WAIT_KINDS/g)?.length ?? 0, 0);
  assert.equal(registrySource.match(/enum: MUTATION_PROCESSING_WAIT_KINDS/g)?.length, 4);
  assert.equal(registrySource.match(/enum: PITCH_CONTROL_WAIT_KINDS/g)?.length, 1);
  assert.doesNotMatch(registrySource, /\["none", "phonemes", "computedAttributes"(?:, "computedPitch")?\]/);
  assert.doesNotMatch(registrySource, /\["none", "computedPitch"\]/);
});

test("computed-pitch sampling fields and minimums have one runtime and schema owner", async () => {
  assert.deepEqual(COMPUTED_PITCH_SAMPLING_FIELDS, [
    "startBlick",
    "intervalBlick",
    "frames",
  ]);
  assert.deepEqual(COMPUTED_PITCH_SAMPLING_POLICY, {
    startBlick: { minimum: 0 },
    intervalBlick: { minimum: 1 },
    frames: { minimum: 1, maximum: 2_000, default: 160 },
  });

  const schemas = await fetchServedSchemas([
    "sv_wait_for_processing",
    "sv_snapshot_range",
    "sv_bake_computed_pitch",
  ]);
  const samplingProperties = [
    schemas.sv_wait_for_processing.properties,
    schemas.sv_snapshot_range.properties.computedPitchSampling.properties,
    schemas.sv_bake_computed_pitch.properties.sampling.properties,
  ];
  for (const properties of samplingProperties) {
    for (const field of COMPUTED_PITCH_SAMPLING_FIELDS) {
      assert.equal(properties[field].minimum, COMPUTED_PITCH_SAMPLING_POLICY[field].minimum, field);
    }
  }
  const rangeProperties = schemas.sv_snapshot_range.properties;
  assert.equal(
    rangeProperties.automationParameters.maxItems,
    RANGE_REQUEST_LIMITS.automationParameters
  );
  assert.equal(
    rangeProperties.computedPitchSampling.properties.frames.maximum,
    COMPUTED_PITCH_SAMPLING_POLICY.frames.maximum
  );
  assert.equal(
    rangeProperties.computedPitchSampling.properties.frames.default,
    COMPUTED_PITCH_SAMPLING_POLICY.frames.default
  );
  for (const [field, minimum] of Object.entries(RANGE_PAGE_LIMITS.minimums)) {
    assert.equal(rangeProperties.budgets.properties[field].minimum, minimum, field);
  }
  assert.deepEqual(
    schemas.sv_bake_computed_pitch.properties.sampling.required,
    COMPUTED_PITCH_SAMPLING_FIELDS
  );

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  const rangeSource = readFileSync(path.join(sourceDir, "context/musical-range.ts"), "utf8");
  assert.match(rangeSource, /assertKnownKeys\(\s*request\.computedPitchSampling,\s*COMPUTED_PITCH_SAMPLING_FIELDS/);
  assert.match(
    rangeSource,
    /RANGE_REQUEST_LIMITS\.automationParameters/
  );
  assert.match(
    rangeSource,
    /COMPUTED_PITCH_SAMPLING_POLICY\.frames\.default/
  );
  for (const field of Object.keys(RANGE_PAGE_LIMITS.minimums)) {
    assert.match(rangeSource, new RegExp(`RANGE_PAGE_LIMITS\\.minimums\\.${field}`), field);
  }
  for (const field of COMPUTED_PITCH_SAMPLING_FIELDS) {
    assert.match(
      rangeSource,
      new RegExp(`COMPUTED_PITCH_SAMPLING_POLICY\\.${field}\\.minimum`),
      field
    );
  }

  const bakeSource = readFileSync(path.join(sourceDir, "domains/notes/bake-computed-pitch.ts"), "utf8");
  assert.match(bakeSource, /assertKnownKeys\(request\.sampling, COMPUTED_PITCH_SAMPLING_FIELDS/);
  const processingSource = readFileSync(path.join(sourceDir, "execution/processing.ts"), "utf8");
  assert.match(processingSource, /for \(const name of COMPUTED_PITCH_SAMPLING_FIELDS\)/);
  assert.match(
    processingSource,
    /Object\.entries\(COMPUTED_PITCH_SAMPLING_POLICY\)/
  );

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  for (const field of COMPUTED_PITCH_SAMPLING_FIELDS) {
    assert.equal(
      registrySource.match(new RegExp(`COMPUTED_PITCH_SAMPLING_POLICY\\.${field}\\.minimum`, "g"))
        ?.length,
      3,
      field
    );
  }
  assert.equal(registrySource.match(/required: COMPUTED_PITCH_SAMPLING_FIELDS/g)?.length, 1);
  assert.equal(registrySource.match(/RANGE_REQUEST_LIMITS\.automationParameters/g)?.length, 1);
  assert.equal(registrySource.match(/COMPUTED_PITCH_SAMPLING_POLICY\.frames\.default/g)?.length, 1);
  for (const field of Object.keys(RANGE_PAGE_LIMITS.minimums)) {
    assert.equal(
      registrySource.match(new RegExp(`RANGE_PAGE_LIMITS\\.minimums\\.${field}`, "g"))?.length,
      1,
      field
    );
  }
  const waitToolSource = registrySource.slice(
    registrySource.indexOf('name: "sv_wait_for_processing"'),
    registrySource.indexOf('name: "sv_set_lyrics"')
  );
  assert.match(waitToolSource, /expectedNotes:\s*{\s*type: "integer",\s*minimum: 0,/);
  assert.match(
    waitToolSource,
    /startBlick:\s*{\s*type: "integer",\s*minimum: COMPUTED_PITCH_SAMPLING_POLICY\.startBlick\.minimum,/
  );
  for (const source of [rangeSource, bakeSource, processingSource]) {
    assert.doesNotMatch(source, /\["startBlick", "intervalBlick", "frames"\]/);
  }
});

test("served audition descriptions expose the terminal polling contract", async () => {
  const served = await fetchServedOperations([
    "sv_start_audition",
    "sv_get_audition",
    "sv_stop_audition",
    "sv_restore_audition",
    "sv_audition_compare",
    "sv_get_audition_compare",
    "sv_stop_audition_compare",
  ]);
  for (const [toolName, operation] of Object.entries(served)) {
    assert.match(
      operation.description,
      /data\.terminal/i,
      `${toolName} must tell an MCP-only client how to recognize lifecycle completion`
    );
  }
  assert.match(served.sv_get_audition.description, /stop polling/i);
  assert.match(served.sv_get_audition_compare.description, /stop polling/i);
});

test("all nine occurrence-facing tools expose ordinal-only public schemas", async () => {
  const schemas = await fetchServedSchemas([
    "sv_wait_for_processing",
    "sv_align_lyrics",
    "sv_quantize_notes",
    "sv_generate_harmony",
    "sv_get_parameter_curve",
    "sv_patch_parameter_curves",
    "sv_plan_pitch_gesture",
    "sv_bake_computed_pitch",
    "sv_set_selection",
  ]);
  const assertOrdinal = (schema, label) => {
    assert.deepEqual(
      { type: schema.type, minimum: schema.minimum },
      { type: "integer", minimum: 0 },
      label
    );
  };

  for (const name of [
    "sv_wait_for_processing",
    "sv_align_lyrics",
    "sv_quantize_notes",
    "sv_plan_pitch_gesture",
    "sv_bake_computed_pitch",
    "sv_set_selection",
  ]) {
    assertOrdinal(schemas[name].properties.occurrence, `${name}.occurrence`);
    assert.equal(schemas[name].properties.occurrenceId, undefined, name);
  }
  for (const name of ["sv_get_parameter_curve", "sv_patch_parameter_curves"]) {
    const target = schemas[name].properties.target;
    assertOrdinal(target.properties.occurrence, `${name}.target.occurrence`);
    assert.equal(target.properties.occurrenceId, undefined, name);
  }
  const harmony = schemas.sv_generate_harmony;
  assertOrdinal(harmony.properties.sourceOccurrence, "sv_generate_harmony.sourceOccurrence");
  assertOrdinal(harmony.properties.targetOccurrence, "sv_generate_harmony.targetOccurrence");
  assert.ok(harmony.required.includes("targetOccurrence"));
  for (const removed of ["occurrenceId", "sourceOccurrenceId", "targetOccurrenceId"]) {
    assert.equal(harmony.properties[removed], undefined, removed);
  }
});

test("planner outputs validate against the schemas the real server serves", async () => {
  const schemas = await fetchServedSchemas(["sv_patch_parameter_curves", "sv_patch_notes"]);
  const validateCurves = compile(schemas.sv_patch_parameter_curves);
  const validatePatches = compile(schemas.sv_patch_notes);

  // sv_plan_expression → sv_patch_parameter_curves（含 F1 的 target.expectedNotes 漂移守卫）。
  const planStore = new SnapshotStore({ now: () => 1000 });
  const planContext = createStoredContext(planStore, [
    { onsetBlick: 0, durationBlick: Q, pitch: 60, lyrics: "when" },
    { onsetBlick: Q, durationBlick: 3 * Q, pitch: 66, lyrics: "see" },
    { onsetBlick: 6 * Q, durationBlick: Q, pitch: 62, lyrics: "あ" },
  ]);
  const expressionFixture = createPlannerFixture(
    ExpressionPlanService,
    planStore,
    "schema_expression"
  );
  const plan = await expressionFixture.service.plan({
    contextId: planContext.stored.contextId,
    intent: { technique: ["controlled_belt"], emotion: "cool_anger", section: "chorus" },
  });
  assertPlanRefOnly(plan, "sv_plan_expression");
  const expressionCalls = planApplyCalls(plan).map((_, index) =>
    resolvePlanCall(plan, expressionFixture, index)
  );
  assert.ok(expressionCalls.length >= 1);
  for (const request of expressionCalls) {
    assert.equal(request.tool, "sv_patch_parameter_curves");
    assert.ok(Array.isArray(request.arguments.target.expectedNotes));
    assertValid(validateCurves, request.arguments, "sv_plan_expression sealed mutation");
  }

  // sv_align_lyrics → sv_patch_notes（F2：>200 时单可提交批 + continuation，绝不预烤死批次）。
  const lyricStore = new SnapshotStore({ now: () => 1000 });
  const count = 201;
  const lyricContext = createStoredContext(
    lyricStore,
    Array.from({ length: count }, (_, index) => ({
      onsetBlick: index * Q,
      durationBlick: Q,
    }))
  );
  const pool = "我你他她们的一二三四五六七八九十日月山川风花雪";
  const lyricFixture = createPlannerFixture(LyricAlignService, lyricStore, "schema_lyrics");
  const aligned = await lyricFixture.service.align({
    contextId: lyricContext.stored.contextId,
    lyrics: Array.from({ length: count }, (_, index) => pool[index % pool.length]).join(""),
    language: "mandarin",
  });
  assertPlanRefOnly(aligned, "sv_align_lyrics");
  const lyricCall = resolvePlanCall(aligned, lyricFixture);
  assert.equal(lyricCall.tool, "sv_patch_notes");
  assert.equal(lyricCall.arguments.patches.length, 200);
  assert.equal(aligned.continuation.remainingChangedCount, 1);
  assertValid(validatePatches, lyricCall.arguments, "sv_align_lyrics sealed mutation");
});

test("served mutation schemas accept only an explicit planRef execution action", async () => {
  assert.deepEqual(MUTATION_ACTIONS, ["dry_run", "commit"]);
  const schemas = await fetchServedSchemas([
    "sv_patch_notes",
    "sv_patch_parameter_curves",
    "sv_patch_pitch_controls",
    "sv_restructure_notes",
  ]);
  // planRef 是裸 artifactId 字符串（§4.3）。
  const reference = "a_schemaExample";

  for (const [toolName, schema] of Object.entries(schemas)) {
    assert.deepEqual(schema.properties.action.enum, MUTATION_ACTIONS, toolName);
    const validate = compile(schema);
    assertValid(
      validate,
      { planRef: reference, action: "dry_run" },
      `${toolName} planRef dry_run`
    );
    assertValid(
      validate,
      { planRef: reference, action: "commit" },
      `${toolName} planRef commit`
    );
    assert.equal(
      validate({ planRef: reference }),
      false,
      `${toolName} must reject an implicit execution action`
    );
    assert.equal(
      validate({ planRef: reference, action: "dry_run", bogus: true }),
      false,
      `${toolName} must reject unknown planRef wrapper fields`
    );
    // 旧的对象形状必须被拒绝，否则"裸字符串"只是文档说法。
    assert.equal(
      validate({ planRef: { artifactId: reference }, action: "dry_run" }),
      false,
      `${toolName} must reject the legacy planRef object`
    );
  }

  const planReferenceSource = readFileSync(
    path.resolve(testDir, "..", "server", "src", "execution/plan-reference.ts"),
    "utf8"
  );
  assert.match(
    planReferenceSource,
    /MUTATION_ACTIONS\.(?:includes\(action\)|some\(\(candidate\) => candidate === action\))/
  );
  assert.doesNotMatch(planReferenceSource, /\["dry_run", "commit"\]/);
});

test("PlanRef execution schemas expose only each target's supported options", async () => {
  const schemas = await fetchServedSchemas([
    "sv_patch_notes",
    "sv_patch_parameter_curves",
    "sv_patch_pitch_controls",
    "sv_restructure_notes",
  ]);
  const timedMutationOptions = {
    atomic: { type: "boolean" },
    waitFor: { enum: MUTATION_PROCESSING_WAIT_KINDS },
    timeoutMs: { type: "integer", minimum: 0, maximum: 30_000 },
    pollIntervalMs: { type: "integer", minimum: 20, maximum: 2_000 },
  };
  const expectedByTool = {
    sv_patch_notes: timedMutationOptions,
    sv_patch_parameter_curves: {
      atomic: { type: "boolean" },
      undoLabel: { type: "string", maxLength: 200 },
    },
    sv_patch_pitch_controls: {
      atomic: { const: true },
      waitFor: { enum: PITCH_CONTROL_WAIT_KINDS },
      timeoutMs: { type: "integer", minimum: 0, maximum: 30_000 },
      pollIntervalMs: { type: "integer", minimum: 20, maximum: 2_000 },
    },
    sv_restructure_notes: timedMutationOptions,
  };

  for (const [toolName, expected] of Object.entries(expectedByTool)) {
    const schema = schemas[toolName];
    const executionOptions = schema.properties.executionOptions;
    assert.deepEqual(planExecutionOptionsFor(toolName), expected, `${toolName} policy`);
    assert.deepEqual(executionOptions.properties, expected, `${toolName} schema`);
    const validate = compile(schema);
    for (const [key, propertySchema] of Object.entries(expected)) {
      const value =
        key === "atomic"
          ? true
          : key === "undoLabel"
            ? "Plan apply"
            : key === "waitFor"
              ? propertySchema.enum.at(-1)
              : propertySchema.minimum;
      assert.equal(
        validate({
          planRef: "a_schemaExample",
          action: "dry_run",
          executionOptions: { [key]: value },
        }),
        true,
        `${toolName}.${key}: ${JSON.stringify(validate.errors)}`
      );
    }
    assert.equal(
      validate({
        planRef: "a_schemaExample",
        action: "dry_run",
        executionOptions: { unsupported: true },
      }),
      false,
      `${toolName} must reject unsupported execution options`
    );
  }

  const notes = compile(schemas.sv_patch_notes);
  const restructure = compile(schemas.sv_restructure_notes);
  const pitchControls = compile(schemas.sv_patch_pitch_controls);
  for (const validate of [notes, restructure]) {
    assert.equal(
      validate({
        planRef: "a_schemaExample",
        action: "dry_run",
        executionOptions: { waitFor: "computedPitch" },
      }),
      false
    );
  }
  assert.equal(
    pitchControls({
      planRef: "a_schemaExample",
      action: "dry_run",
      executionOptions: { waitFor: "phonemes" },
    }),
    false
  );
  assert.equal(
    pitchControls({
      planRef: "a_schemaExample",
      action: "dry_run",
      executionOptions: { atomic: false },
    }),
    false
  );
});

test("served curve schemas accept dense-table-v1 points on batch and phrase writes", async () => {
  const schemas = await fetchServedSchemas(["sv_patch_parameter_curves", "sv_edit_phrase"]);
  const points = encodeDense(
    [
      { blick: 0, value: 0.2 },
      { blick: Q, value: 0.8 },
    ],
    {
      schemaVersion: "1",
      columns: [
        { name: "blick", type: "integer", encoding: "delta" },
        { name: "value", type: "number" },
      ],
    }
  );
  const target = { contextId: "ctx_dense", occurrence: 0 };
  const curve = {
    parameter: "tension",
    mode: "replace",
    range: { fromBlick: 0, toBlick: Q },
    points,
  };
  assertValid(
    compile(schemas.sv_patch_parameter_curves),
    { target, curves: [curve], action: "dry_run" },
    "batch curve dense points"
  );
  assertValid(
    compile(schemas.sv_edit_phrase),
    { target, curves: [curve], action: "dry_run" },
    "phrase curve dense points"
  );
});

test("served curve schemas keep the historical coordinate and point limits", async () => {
  const schemas = await fetchServedSchemas(["sv_patch_parameter_curves", "sv_edit_phrase"]);

  for (const name of ["sv_patch_parameter_curves", "sv_edit_phrase"]) {
    const curve = schemaAt(schemas[name], ["properties", "curves", "items"]);
    assert.deepEqual(curve.properties.range.properties.coordinate, {
      enum: ["local", "absolute"],
      default: "local",
    });

    const [objectPoints, densePoints] = curve.properties.points.anyOf;
    assert.equal(objectPoints.maxItems, 2000, `${name}.points`);
    assert.equal(densePoints.properties.points.maxItems, 2000, `${name}.dense.points`);
    assert.equal(densePoints.properties.points.items.maxItems, 64, `${name}.dense.tuple`);
  }
});

test("historical contract: shared-target confirmation defaults fail closed", async () => {
  const schemas = await fetchServedSchemas([
    "sv_patch_notes",
    "sv_patch_parameter_curves",
    "sv_patch_pitch_controls",
    "sv_bake_computed_pitch",
    "sv_edit_phrase",
    "sv_restructure_notes",
  ]);
  const confirmationFields = [
    [
      "sv_patch_notes.confirmations",
      schemas.sv_patch_notes.properties.confirmations.properties.allowSharedTargetMutation,
    ],
    ["sv_patch_notes", schemas.sv_patch_notes.properties.allowSharedTargetMutation],
    [
      "sv_patch_parameter_curves",
      schemas.sv_patch_parameter_curves.properties.target.properties.allowSharedTargetMutation,
    ],
    [
      "sv_patch_pitch_controls",
      schemas.sv_patch_pitch_controls.properties.target.properties.allowSharedTargetMutation,
    ],
    [
      "sv_bake_computed_pitch",
      schemas.sv_bake_computed_pitch.properties.allowSharedTargetMutation,
    ],
    [
      "sv_edit_phrase",
      schemas.sv_edit_phrase.properties.target.properties.allowSharedTargetMutation,
    ],
    ["sv_restructure_notes", schemas.sv_restructure_notes.properties.allowSharedTargetMutation],
  ];

  assert.equal(confirmationFields.length, 7);
  for (const [label, field] of confirmationFields) {
    assert.equal(field.type, "boolean", `${label}.type`);
    assert.equal(field.default, false, `${label}.default`);
  }
});

test("shared-target scanning and confirmation default have one owner", () => {
  assert.deepEqual(SHARED_TARGET_CONFIRMATION_POLICY, { default: false });

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  const registrySource = readFileSync(toolRegistrySource, "utf8");
  const sharedTargetSource = readFileSync(path.join(sourceDir, "context/shared-target.ts"), "utf8");
  const parameterCurveSource = readFileSync(path.join(sourceDir, "domains/pitch/parameter-curve.ts"), "utf8");
  assert.equal(registrySource.match(/\bSHARED_TARGET_CONFIRMATION_POLICY\b/g)?.length, 8);
  assert.equal(sharedTargetSource.match(/function scanTargetOccurrences/g)?.length, 1);
  assert.doesNotMatch(parameterCurveSource, /function scanTargetOccurrences/);
  assert.doesNotMatch(
    registrySource,
    /allowSharedTargetMutation:\s*\{\s*type:\s*"boolean",\s*default:\s*false/
  );

  for (const [file, expectedPolicyReferences] of [
    ["domains/notes/note-patch.ts", 2],
    ["domains/notes/note-structure.ts", 2],
    ["domains/pitch/parameter-curve.ts", 3],
    ["domains/notes/phrase-edit.ts", 2],
    ["domains/pitch/pitch-control-patch.ts", 2],
  ]) {
    const source = readFileSync(path.join(sourceDir, file), "utf8");
    assert.equal(
      source.match(/\bSHARED_TARGET_CONFIRMATION_POLICY\b/g)?.length,
      expectedPolicyReferences,
      file
    );
  }

  for (const file of [
    "context/context-target.ts",
    "domains/pitch/parameter-curve.ts",
    "domains/notes/phrase-edit.ts",
    "domains/pitch/pitch-control-patch.ts",
  ]) {
    const source = readFileSync(path.join(sourceDir, file), "utf8");
    assert.match(source, /from "[^"]*shared-target\.js";/, file);
  }
});

// P0-D 统一信封：通用消费者只读 apply.tool + apply.arguments 就能提交，不需要知道
// 自己在跟哪个规划器说话。这里对四个规划器跑同一段泛型代码。
function harmonyContext(store) {
  const stored = store.create({
    epoch: 1,
    scope: { kind: "range" },
    observedAt: new Date(1000).toISOString(),
    context: { kind: "range", occurrences: [] },
  });
  const fingerprint = (note, index) => ({
    indexInGroup: index,
    onsetBlick: note.onsetBlick,
    durationBlick: note.durationBlick,
    pitch: note.pitch,
    lyrics: note.lyrics,
    phonemesOverride: "",
    languageOverride: "",
    detuneCents: 0,
  });
  const sourceNotes = [
    { onsetBlick: 0, durationBlick: Q, pitch: 69, lyrics: "a" },
    { onsetBlick: Q, durationBlick: Q, pitch: 71, lyrics: "b" },
    { onsetBlick: 2 * Q, durationBlick: Q, pitch: 72, lyrics: "c" },
    { onsetBlick: 3 * Q, durationBlick: Q, pitch: 74, lyrics: "d" },
  ];
  for (const [ordinal, trackIndex, uuid, notes] of [
    [0, 0, "uuid-melody", sourceNotes],
    [1, 1, "uuid-harmony", []],
  ]) {
    stored.context.occurrences.push({
      occurrence: ordinal,
      trackIndex,
      groupIndex: 0,
      targetGroupUuid: uuid,
      timeOffsetBlick: 0,
      pitchOffsetSemitone: 0,
      sharedTargetOccurrences: [ordinal],
      noteFingerprints: notes.map((note, index) => fingerprint(note, index)),
    });
  }
  stored.context.quarterBlick = Q;
  stored.context.meterMarks = [{ position: 0, positionBlick: 0, numerator: 4, denominator: 4 }];
  stored.context.tempoMarks = [{ positionBlick: 0, positionSeconds: 0, bpm: 120 }];
  return { stored };
}

async function buildPlans() {
  const plans = [];

  const expressionStore = new SnapshotStore({ now: () => 1000 });
  const expressionContext = createStoredContext(expressionStore, [
    { onsetBlick: 0, durationBlick: Q, pitch: 60, lyrics: "when" },
    { onsetBlick: Q, durationBlick: 3 * Q, pitch: 66, lyrics: "see" },
    { onsetBlick: 6 * Q, durationBlick: Q, pitch: 62, lyrics: "go" },
  ]);
  const expressionFixture = createPlannerFixture(
    ExpressionPlanService,
    expressionStore,
    "envelope_expression"
  );
  plans.push({
    planner: "sv_plan_expression",
    plan: await expressionFixture.service.plan({
      contextId: expressionContext.stored.contextId,
      intent: { technique: ["controlled_belt"], emotion: "cool_anger", section: "chorus" },
    }),
    fixture: expressionFixture,
  });

  const lyricStore = new SnapshotStore({ now: () => 1000 });
  const lyricContext = createStoredContext(lyricStore, [
    { onsetBlick: 0, durationBlick: Q },
    { onsetBlick: Q, durationBlick: Q },
  ]);
  const lyricFixture = createPlannerFixture(LyricAlignService, lyricStore, "envelope_lyrics");
  plans.push({
    planner: "sv_align_lyrics",
    plan: await lyricFixture.service.align({
      contextId: lyricContext.stored.contextId,
      lyrics: "ひかり",
      language: "japanese",
    }),
    fixture: lyricFixture,
  });

  const quantizeStore = new SnapshotStore({ now: () => 1000 });
  const quantizeContext = createStoredContext(quantizeStore, [
    { onsetBlick: 1234, durationBlick: Q, pitch: 60, lyrics: "a" },
    { onsetBlick: Q + 4321, durationBlick: Q, pitch: 62, lyrics: "b" },
  ]);
  const quantizeFixture = createPlannerFixture(
    QuantizePlanService,
    quantizeStore,
    "envelope_quantize"
  );
  plans.push({
    planner: "sv_quantize_notes",
    plan: await quantizeFixture.service.plan({
      contextId: quantizeContext.stored.contextId,
      grid: { division: "1/16" },
    }),
    fixture: quantizeFixture,
  });

  const harmonyStore = new SnapshotStore({ now: () => 1000 });
  const harmonyCtx = harmonyContext(harmonyStore);
  const harmonyFixture = createPlannerFixture(
    HarmonyPlanService,
    harmonyStore,
    "envelope_harmony"
  );
  plans.push({
    planner: "sv_generate_harmony",
    plan: await harmonyFixture.service.plan({
      contextId: harmonyCtx.stored.contextId,
      sourceOccurrence: 0,
      targetOccurrence: 1,
      harmony: { interval: "third_below", key: { tonic: "C", mode: "major" } },
    }),
    fixture: harmonyFixture,
  });

  const gestureStore = new SnapshotStore({ now: () => 1000 });
  const gestureCtx = createStoredContext(gestureStore, [
    { onsetBlick: 0, durationBlick: Q, pitch: 60, lyrics: "a" },
    { onsetBlick: Q, durationBlick: Q, pitch: 62, lyrics: "i" },
    { onsetBlick: 2 * Q, durationBlick: 4 * Q, pitch: 64, lyrics: "u" },
  ]);
  captureAutomation(gestureCtx.stored);
  const gestureFixture = createPlannerFixture(
    PitchGesturePlanService,
    gestureStore,
    "envelope_pitch_gesture"
  );
  plans.push({
    planner: "sv_plan_pitch_gesture",
    plan: await gestureFixture.service.plan({
      contextId: gestureCtx.stored.contextId,
      occurrence: 0,
      gestures: [
        {
          type: "transition",
          from: 0,
          to: 1,
          width: { seconds: 0.2 },
          curve: { family: "linear" },
        },
      ],
    }),
    fixture: gestureFixture,
  });

  return plans;
}

test("all five planners share one apply envelope a generic consumer can submit", async () => {
  const plans = await buildPlans();
  assert.equal(plans.length, 5);

  const toolNames = [
    ...new Set(
      plans.flatMap(({ plan }) => [
        plan.apply.tool,
        ...(plan.apply.additionalCalls ?? []).map((call) => call.tool),
      ])
    ),
  ];
  const schemas = await fetchServedSchemas(toolNames);
  const validators = new Map(
    toolNames.map((name) => [name, compile(schemas[name])])
  );

  for (const { planner, plan, fixture } of plans) {
    // 1) 顶层结构统一：不需要按规划器分支。
    assert.ok(plan.planId, `${planner} must return a planId`);
    assertPlanRefOnly(plan, planner);
    assert.ok(plan.review, `${planner} must return review`);
    assert.equal(plan.apply.atomicity, "verified_compensation");
    assert.ok(
      Number.isInteger(plan.apply.expectedUserUndoSteps) && plan.apply.expectedUserUndoSteps >= 1,
      `${planner} must report how many Undo steps the user will see`
    );
    assert.ok(Array.isArray(plan.apply.preconditions));
    assert.match(plan.apply.planIsNotAPreflightToken, /does not authorize skipping live preflight/);

    // 2) 泛型提交路径：PlanRef 请求和其封存的直接 mutation 都必须通过目标 schema。
    const validate = validators.get(plan.apply.tool);
    assert.ok(validate, `${planner} named an unserved tool ${plan.apply.tool}`);
    assertValid(validate, plan.apply.arguments, `${planner} apply.arguments`);
    const resolvedFirst = resolvePlanCall(plan, fixture);
    assert.equal(resolvedFirst.tool, plan.apply.tool);
    assertValid(validate, resolvedFirst.arguments, `${planner} sealed mutation`);

    // 多次调用（expression 的非相邻表现手法簇）同样逐条可校验。
    for (const [index, call] of (plan.apply.additionalCalls ?? []).entries()) {
      assertValid(
        validators.get(call.tool),
        call.arguments,
        `${planner} additionalCalls[${call.callIndex}].arguments`
      );
      const resolved = resolvePlanCall(plan, fixture, index + 1);
      assert.equal(resolved.tool, call.tool);
      assertValid(
        validators.get(call.tool),
        resolved.arguments,
        `${planner} sealed additional mutation ${index + 1}`
      );
    }
    const callCount = 1 + (plan.apply.additionalCalls?.length ?? 0);
    assert.equal(
      plan.apply.expectedUserUndoSteps,
      callCount,
      `${planner} must not under-report Undo steps`
    );

  }
});

test("lyric and harmony planners default to complete plan references without inline duplicates", async () => {
  const sessionId = "sess_remaining_planners";
  const artifactStore = new ArtifactStore({ now: () => 2000 });

  const lyricStore = new SnapshotStore({ now: () => 1000 });
  const lyricContext = createStoredContext(lyricStore, [
    { onsetBlick: 0, durationBlick: Q, lyrics: "" },
    { onsetBlick: Q, durationBlick: Q, lyrics: "" },
  ]);
  const lyric = await new LyricAlignService({
    store: lyricStore,
    now: () => 2000,
    artifactStore,
    sessionId,
  }).align({
    contextId: lyricContext.stored.contextId,
    lyrics: "ひかり",
    language: "japanese",
  });

  const harmonyStore = new SnapshotStore({ now: () => 1000 });
  const harmonyCtx = harmonyContext(harmonyStore);
  const harmony = await new HarmonyPlanService({
    store: harmonyStore,
    now: () => 2000,
    artifactStore,
    sessionId,
  }).plan({
    contextId: harmonyCtx.stored.contextId,
    sourceOccurrence: 0,
    targetOccurrence: 1,
    harmony: { interval: "third_below", key: { tonic: "C", mode: "major" } },
  });

  for (const [label, plan] of [
    ["lyrics", lyric],
    ["harmony", harmony],
  ]) {
    assertPlanRefOnly(plan, label);
    const reference = plan.apply.arguments.planRef;
    assert.equal(plan.apply.arguments.action, "dry_run");
    // 裸 artifactId 字符串：没有 kind / contentHash / resourceUri / firstPageUri。
    assert.equal(typeof reference, "string");
    assert.match(reference, /^a_[A-Za-z0-9_-]+$/);
    // 租期是调用方唯一需要知道的时间事实，因此由 apply 信封自己携带（§4.3）。
    assert.ok(plan.apply.expiresAt);
    assert.equal(plan.patchRequest, undefined, `${label} must not duplicate an inline patch request`);
    assert.equal(
      plan.restructureRequest,
      undefined,
      `${label} must not duplicate an inline restructure request`
    );
    assert.doesNotMatch(
      JSON.stringify(plan.apply.preconditions),
      /TTL expiry invalidates|Inline apply/,
      `${label} preconditions must describe plan leases accurately`
    );
  }
});

test("oversized lyric alignment lists are capped and backed by a detail artifact", async () => {
  const sessionId = "sess_compact_lyrics";
  const artifactStore = new ArtifactStore({ now: () => 2000 });
  const store = new SnapshotStore({ now: () => 1000 });
  const context = createStoredContext(
    store,
    Array.from({ length: 373 }, (_, index) => ({
      onsetBlick: index * Q,
      durationBlick: Q,
      lyrics: "",
    }))
  );
  const plan = await new LyricAlignService({
    store,
    now: () => 2000,
    artifactStore,
    sessionId,
  }).align({
    contextId: context.stored.contextId,
    lyrics: "我你他她天地人",
    language: "mandarin",
  });

  // 单一形状（§10.6 规则 14）：计数与首末项恒定返回，逐项列表定量截断，
  // 完整明细走 detailRef。调用方不再需要先选一档才知道能读到什么。
  assert.equal(plan.alignment.unfilledCount, 366);
  assert.deepEqual(plan.alignment.unfilledNotes, []);
  assert.equal(plan.alignment.unfilledTruncated, true);
  assert.equal(plan.alignment.detailsOmitted, true);
  assert.equal(plan.alignment.firstUnfilledNote.note, 7);
  assert.equal(plan.alignment.lastUnfilledNote.note, 372);
  assert.ok(plan.alignment.detailRef);
  // 截断后的信封仍远小于 16 KiB compact 预算，且 366 项完整明细可从 artifact 取回。
  const responseBytes = Buffer.byteLength(JSON.stringify(plan), "utf8");
  assert.ok(responseBytes < 8 * 1024, `alignment response must stay below 8 KiB, got ${responseBytes}`);

  const planArtifact = artifactStore.resolve({
    artifactId: plan.apply.arguments.planRef,
    expectedKind: "plan",
    sessionId,
  });
  assert.equal(
    planArtifact.payload.capsule.context.occurrences[0].noteFingerprints.length,
    7
  );
  assert.ok(planArtifact.totalBytes < 10_000);

  const detailArtifact = artifactStore.resolve({
    artifactId: plan.alignment.detailRef.artifactId,
    expectedKind: "planner-detail",
    sessionId,
  });
  assert.equal(detailArtifact.payload.alignment.unfilledNotes.length, 366);
});

test("disjoint expression ranges share one plan and one transaction", async () => {
  const store = new SnapshotStore({ now: () => 1000 });
  const context = createStoredContext(store, [
    { onsetBlick: 0, durationBlick: Q, pitch: 60, lyrics: "a" },
    { onsetBlick: Q, durationBlick: Q, pitch: 62, lyrics: "b" },
    { onsetBlick: 20 * Q, durationBlick: Q, pitch: 64, lyrics: "c" },
    { onsetBlick: 21 * Q, durationBlick: Q, pitch: 65, lyrics: "d" },
  ]);
  const fixture = createPlannerFixture(ExpressionPlanService, store, "multi_call");
  // 同一参数的两个互不相邻表现手法簇由曲线事务核统一提交。
  const plan = await fixture.service.plan({
    contextId: context.stored.contextId,
    gestures: [
      {
        type: "hairpin",
        from: 0,
        to: 1,
        amounts: { loudness: 3 },
      },
      {
        type: "hairpin",
        from: 2,
        to: 3,
        amounts: { loudness: 3 },
      },
    ],
  });

  assertPlanRefOnly(plan, "single-transaction expression plan");
  assert.equal(plan.summary.applyCallCount, 1);
  assert.equal(plan.apply.callIndex, undefined);
  assert.equal(plan.apply.expectedUserUndoSteps, 1);
  assert.equal(plan.apply.additionalCalls, undefined);
  const request = resolvePlanCall(plan, fixture, 0);
  assert.equal(request.tool, "sv_patch_parameter_curves");
  assert.equal(request.arguments.curves.length, 2);
  assert.equal(new Set(request.arguments.curves.map((curve) => curve.parameter)).size, 1);
});

test("one expression transaction consumes one plan artifact", async () => {
  const store = new SnapshotStore({ now: () => 1000 });
  const context = createStoredContext(store, [
    { onsetBlick: 0, durationBlick: Q, pitch: 60, lyrics: "a" },
    { onsetBlick: Q, durationBlick: Q, pitch: 62, lyrics: "b" },
    { onsetBlick: 20 * Q, durationBlick: Q, pitch: 64, lyrics: "c" },
    { onsetBlick: 21 * Q, durationBlick: Q, pitch: 65, lyrics: "d" },
  ]);
  const artifactStore = new ArtifactStore({
    now: () => 2000,
    quotas: { maxEntries: 1 },
  });
  const sealCalls = [];
  const seal = artifactStore.seal.bind(artifactStore);
  artifactStore.seal = (options) => {
    sealCalls.push(options);
    return seal(options);
  };
  const service = new ExpressionPlanService({
    store,
    now: () => 2000,
    artifactStore,
    sessionId: "sess_partial_seal",
  });
  const plan = await service.plan({
    contextId: context.stored.contextId,
    gestures: [
      { type: "hairpin", from: 0, to: 1, amounts: { loudness: 3 } },
      { type: "hairpin", from: 2, to: 3, amounts: { loudness: 3 } },
    ],
  });
  assert.equal(plan.summary.applyCallCount, 1);
  assert.equal(artifactStore.entries.size, 1);
  assert.deepEqual(
    sealCalls.map(({ kind, schemaVersion, sessionId, sourceEpoch, payload }) => ({
      kind,
      schemaVersion,
      sessionId,
      sourceEpoch,
      targetTool: payload.targetTool,
    })),
    [{
      kind: "plan",
      schemaVersion: "1",
      sessionId: "sess_partial_seal",
      sourceEpoch: 1,
      targetTool: "sv_patch_parameter_curves",
    }]
  );
  const artifact = artifactStore.resolve({
    artifactId: plan.apply.arguments.planRef,
    expectedKind: "plan",
    sessionId: "sess_partial_seal",
  });
  assert.equal(artifact.payload.mutationRequest.curves.length, 2);
});

test("an actionable plan without an ArtifactStore fails instead of returning inline mutation data", async () => {
  const store = new SnapshotStore({ now: () => 1000 });
  const context = createStoredContext(store, [
    { onsetBlick: Q / 8, durationBlick: Q, pitch: 60, lyrics: "a" },
  ]);

  await assert.rejects(
    new QuantizePlanService({ store, now: () => 2000 }).plan({
      contextId: context.stored.contextId,
      grid: { division: "1/16" },
    }),
    (error) => {
      assert.equal(error.code, "PLAN_SEAL_FAILED");
      return true;
    }
  );
});

test("a no-op plan returns apply:null instead of an empty request", async () => {
  const store = new SnapshotStore({ now: () => 1000 });
  // 已经落在 1/16 网格上的音符：无事可做。
  const context = createStoredContext(store, [
    { onsetBlick: 0, durationBlick: Q, pitch: 60, lyrics: "a" },
    { onsetBlick: Q, durationBlick: Q, pitch: 62, lyrics: "b" },
  ]);
  const plan = await new QuantizePlanService({ store, now: () => 2000 }).plan({
    contextId: context.stored.contextId,
    grid: { division: "1/16" },
  });
  assert.equal(plan.status, "no_change");
  assert.equal(plan.apply, null);
  assert.equal(Object.hasOwn(plan, "patchRequest"), false);
});

test("the shared seal boundary rejects missing, extra, duplicate, or incomplete PlanRefs", () => {
  const envelope = buildApplyEnvelope([
    { tool: "sv_patch_notes", arguments: { action: "dry_run" } },
    { tool: "sv_patch_notes", arguments: { action: "dry_run" } },
  ]);
  const expiresAt = "2026-08-02T12:00:00.000Z";
  const assertSealFailure = (refs, lease = expiresAt) => {
    assert.throws(
      () => sealApplyEnvelope(envelope, refs, lease),
      (error) => error.code === "PLAN_SEAL_FAILED"
    );
  };

  assertSealFailure(["a_first"]);
  assertSealFailure(["a_first", "a_second", "a_extra"]);
  assertSealFailure(["a_same", "a_same"]);
  assertSealFailure(["a_first", ""]);
  assertSealFailure(["a_first", "a_second"], null);
  assert.equal(sealApplyEnvelope(null, null, null), null);

  const sealed = sealApplyEnvelope(envelope, ["a_first", "a_second"], expiresAt);
  assert.deepEqual(sealed.arguments, { planRef: "a_first", action: "dry_run" });
  assert.deepEqual(sealed.additionalCalls[0].arguments, {
    planRef: "a_second",
    action: "dry_run",
  });
});

test("generalized harmony input validates against the served sv_generate_harmony schema", async () => {
  const schemas = await fetchServedSchemas(["sv_generate_harmony"]);
  const validate = compile(schemas.sv_generate_harmony);
  // 广义 interval 对象 + 显式 scale 必须通过服务端 inputSchema。
  assertValid(validate, {
    contextId: "ctx_SCHEMA",
    sourceOccurrence: 0,
    targetOccurrence: 1,
    harmony: {
      interval: { degree: 3, direction: "above", octaveOffset: 1 },
      key: { tonic: "D", mode: "minor", scale: "dorian" },
    },
  }, "generalized interval + explicit scale");
  assertValid(validate, {
    contextId: "ctx_SCHEMA",
    targetOccurrence: 1,
    harmony: { interval: { degree: 1, direction: "below" } },
  }, "unison below without key");
  // 字符串 interval 与广义对象 interval 都属于当前业务契约。
  assertValid(validate, {
    contextId: "ctx_SCHEMA",
    targetOccurrence: 1,
    harmony: { interval: "third_below", key: { tonic: "C", mode: "major" } },
  }, "legacy string interval");
});

test("served harmony schema preserves every ordered music-theory catalog", async () => {
  const schemas = await fetchServedSchemas(["sv_generate_harmony"]);
  const harmony = schemas.sv_generate_harmony.properties.harmony.properties;
  const interval = harmony.interval.anyOf;
  const key = harmony.key.properties;

  assert.deepEqual(interval[0].enum, [
    "third_below",
    "third_above",
    "sixth_below",
    "sixth_above",
  ]);
  assert.deepEqual(interval[1].properties.degree.enum, [1, 2, 3, 4, 5, 6, 7]);
  assert.deepEqual(interval[1].properties.direction.enum, ["above", "below"]);
  assert.deepEqual(key.tonic.enum, [
    "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B",
  ]);
  assert.deepEqual(key.scale.enum, [
    "ionian",
    "dorian",
    "phrygian",
    "lydian",
    "mixolydian",
    "aeolian",
    "locrian",
    "harmonic_minor",
    "melodic_minor",
    "major_pentatonic",
    "minor_pentatonic",
    "blues",
    "whole_tone",
    "chromatic",
  ]);
});

test("historical contract: harmony option schemas keep exact bounds and defaults", async () => {
  const schemas = await fetchServedSchemas(["sv_generate_harmony"]);
  const properties = schemas.sv_generate_harmony.properties;
  const interval = properties.harmony.properties.interval.anyOf[1].properties;

  assert.deepEqual(interval.octaveOffset, {
    type: "integer",
    minimum: -3,
    maximum: 3,
    default: 0,
  });
  assert.deepEqual(properties.register.properties.minPitch, {
    type: "integer",
    minimum: 0,
    maximum: 127,
  });
  assert.deepEqual(properties.register.properties.maxPitch, {
    type: "integer",
    minimum: 0,
    maximum: 127,
  });
  assert.deepEqual(properties.lyricsMode, {
    enum: ["copy", "sustain"],
    default: "copy",
  });
  assert.deepEqual(properties.notes, {
    type: "array",
    minItems: 1,
    maxItems: 2000,
    uniqueItems: true,
    items: NOTE_INDEX_SCHEMA,
    description: "Optional source-note subset, as 0-based indexes within the source NoteGroup.",
  });
});

test("harmony request policy owns runtime bounds, defaults, and served schema", () => {
  assert.deepEqual(HARMONY_REQUEST_POLICY, {
    interval: { octaveOffset: { minimum: -3, maximum: 3, default: 0 } },
    register: { pitch: { minimum: 0, maximum: 127 } },
    lyricsMode: { default: "copy" },
    notes: { minItems: 1, maxItems: 2000 },
  });

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  const serviceSource = readFileSync(path.join(sourceDir, "domains/harmony/harmony-plan.ts"), "utf8");
  assert.match(serviceSource, /octaveOffset < octaveOffsetPolicy\.minimum/);
  assert.match(serviceSource, /minPitch < pitchPolicy\.minimum/);
  assert.match(serviceSource, /request\.notes\.length < notesPolicy\.minItems/);
  assert.match(serviceSource, /HARMONY_REQUEST_POLICY\.lyricsMode\.default/);

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  assert.equal(registrySource.match(/\.\.\.HARMONY_REQUEST_POLICY\./g)?.length, 5);
});

test("served schemas preserve every ordered domain vocabulary", async () => {
  const schemas = await fetchServedSchemas([
    "sv_compare_computed_pitch",
    "sv_plan_expression",
    "sv_align_lyrics",
    "sv_analyze_phrase",
    "sv_style_profile",
    "sv_validate_lyrics_prosody",
    "sv_analyze_vocal_context",
    "sv_bake_computed_pitch",
    "sv_set_selection",
  ]);

  assert.deepEqual(
    schemas.sv_compare_computed_pitch.properties.anomalySortBy.enum,
    ["startBlick", "severity"]
  );
  const intent = schemas.sv_plan_expression.properties.intent.properties;
  assert.deepEqual(intent.preset.enum, [
    "jpop_cool",
    "jpop_belt",
    "controlled_anger",
    "intimate_whisper",
    "spoken_rap_transition",
  ]);
  assert.deepEqual(intent.genre.enum, ["jpop"]);
  assert.deepEqual(intent.section.enum, ["verse", "prechorus", "chorus", "bridge"]);
  assert.deepEqual(intent.emotion.enum, ["cool_anger", "tender"]);
  assert.deepEqual(intent.technique.items.enum, [
    "controlled_belt",
    "soft_airy",
    "light_rasp",
  ]);
  assert.deepEqual(schemas.sv_align_lyrics.properties.language.enum, [
    "auto",
    "japanese",
    "english",
    "mandarin",
    "cantonese",
  ]);
  assert.deepEqual(schemas.sv_analyze_phrase.properties.include.items.enum, [
    "key",
    "scaleDegrees",
    "phrases",
    "statistics",
    "metricalRoles",
    "chordCandidates",
    "cadence",
    "tensionResolution",
  ]);
  assert.deepEqual(schemas.sv_style_profile.properties.include.items.enum, [
    "register",
    "intervals",
    "rhythm",
    "phrases",
    "parameters",
    "vocalModes",
    "languages",
    "breaths",
  ]);
  assert.deepEqual(schemas.sv_validate_lyrics_prosody.properties.checks.items.enum, [
    "breath",
    "specialLyricChains",
    "japaneseMora",
    "englishSyllables",
    "languageConsistency",
    "stressAlignment",
    "mandarinReading",
    "phonemeCoverage",
  ]);
  assert.deepEqual(schemas.sv_analyze_vocal_context.properties.include.items.enum, [
    "phrase",
    "prosody",
    "style",
    "computedPitch",
  ]);
  assert.deepEqual(schemas.sv_bake_computed_pitch.properties.strategy.enum, [
    "preserve_existing",
    "replace_owned",
    "replace_explicit",
  ]);
  assert.deepEqual(schemas.sv_set_selection.properties.operation.enum, [
    "clear",
    "select",
    "add",
    "remove",
  ]);
});

test("served domain vocabularies have one runtime owner", () => {
  const registrySource = readFileSync(toolRegistrySource, "utf8");
  for (const owner of [
    "ANOMALY_SORT_MODES",
    "INTENT_GENRES",
    "INTENT_SECTIONS",
    "INTENT_EMOTIONS",
    "INTENT_TECHNIQUES",
    "ALIGN_LANGUAGES",
    "PHRASE_ANALYSIS_INCLUDES",
    "STYLE_PROFILE_INCLUDES",
    "PROSODY_CHECKS",
    "VOCAL_CONTEXT_SECTIONS",
    "BAKE_STRATEGIES",
    "SELECTION_OPERATIONS",
  ]) {
    assert.match(registrySource, new RegExp(`enum: ${owner}\\b`), owner);
  }
  assert.match(registrySource, /enum: Object\.keys\(INTENT_PRESETS\)/);
});

test("harmonic window sizes have one runtime and schema owner", async () => {
  assert.deepEqual(HARMONIC_WINDOW_SIZES, ["bar", "half_bar"]);

  const schemas = await fetchServedSchemas(["sv_analyze_phrase"]);
  assert.deepEqual(
    schemas.sv_analyze_phrase.properties.harmonicWindow.enum,
    HARMONIC_WINDOW_SIZES
  );

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  const serviceSource = readFileSync(path.join(sourceDir, "domains/analysis/phrase-analysis.ts"), "utf8");
  assert.match(serviceSource, /HARMONIC_WINDOW_SIZES\.(?:includes|some)\(/);
  assert.equal(serviceSource.match(/\["bar", "half_bar"\]/g)?.length, 1);

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  assert.equal(registrySource.match(/enum: HARMONIC_WINDOW_SIZES/g)?.length, 1);
  assert.doesNotMatch(registrySource, /\["bar", "half_bar"\]/);
});

test("historical contract: phrase analysis option schemas keep exact defaults and bounds", async () => {
  const schemas = await fetchServedSchemas(["sv_analyze_phrase"]);
  const properties = schemas.sv_analyze_phrase.properties;
  assert.deepEqual(properties.harmonicWindow, {
    enum: ["bar", "half_bar"],
    default: "bar",
    description: properties.harmonicWindow.description,
  });
  assert.deepEqual(properties.ambiguityThreshold, {
    type: "number",
    minimum: 0,
    maximum: 1,
    default: 0.08,
    description: properties.ambiguityThreshold.description,
  });
  assert.deepEqual(properties.maxChordCandidates, {
    type: "integer",
    minimum: 2,
    maximum: 12,
    default: 4,
    description: properties.maxChordCandidates.description,
  });
  assert.deepEqual(properties.maxCadenceCandidates, {
    type: "integer",
    minimum: 2,
    maximum: 8,
    default: 3,
    description: properties.maxCadenceCandidates.description,
  });
  assert.deepEqual(properties.suspensionMinQuarter, {
    type: "number",
    minimum: 0.25,
    maximum: 8,
    default: 1,
    description: properties.suspensionMinQuarter.description,
  });
});

test("phrase analysis options have one runtime and schema owner", () => {
  assert.deepEqual(PHRASE_ANALYSIS_OPTION_POLICY, {
    harmonicWindow: { default: "bar" },
    ambiguityThreshold: { minimum: 0, maximum: 1, default: 0.08 },
    maxChordCandidates: { minimum: 2, maximum: 12, default: 4 },
    maxCadenceCandidates: { minimum: 2, maximum: 8, default: 3 },
    suspensionMinQuarter: { minimum: 0.25, maximum: 8, default: 1 },
  });

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  const serviceSource = readFileSync(path.join(sourceDir, "domains/analysis/phrase-analysis.ts"), "utf8");
  for (const property of Object.keys(PHRASE_ANALYSIS_OPTION_POLICY)) {
    assert.match(
      serviceSource,
      new RegExp(`PHRASE_ANALYSIS_OPTION_POLICY\\.${property}`),
      property
    );
  }

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  assert.equal(
    registrySource.match(/\.\.\.PHRASE_ANALYSIS_OPTION_POLICY\./g)?.length,
    5
  );
});

test("phrase segmentation and gap policy have one domain owner", async () => {
  assert.deepEqual(PHRASE_GAP_QUARTER_POLICY, {
    minimum: 0.25,
    maximum: 8,
    default: 1,
  });
  assert.equal(normalizePhraseGapQuarter(undefined), 1);
  assert.equal(normalizePhraseGapQuarter(0.25), 0.25);
  assert.equal(normalizePhraseGapQuarter(8), 8);

  const schemas = await fetchServedSchemas([
    "sv_analyze_phrase",
    "sv_style_profile",
    "sv_analyze_vocal_context",
  ]);
  for (const schema of Object.values(schemas)) {
    assert.deepEqual(schema.properties.phraseGapQuarter, {
      type: "number",
      ...PHRASE_GAP_QUARTER_POLICY,
      description: schema.properties.phraseGapQuarter.description,
    });
  }

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  const segmentationSource = readFileSync(
    path.join(sourceDir, "domains/analysis/phrase-segmentation.ts"),
    "utf8"
  );
  assert.match(segmentationSource, /export function segmentPhrases/);
  assert.match(segmentationSource, /export function normalizePhraseGapQuarter/);
  for (const filename of ["domains/analysis/phrase-analysis.ts", "domains/analysis/style-profile.ts", "context/vocal-context.ts"]) {
    const source = readFileSync(path.join(sourceDir, filename), "utf8");
    assert.match(source, /normalizePhraseGapQuarter\(request\.phraseGapQuarter\)/, filename);
  }
  for (const filename of [
    "domains/expression/expression-plan.ts",
    "domains/harmony/harmonic-context.ts",
    "domains/analysis/phrase-analysis.ts",
    "domains/analysis/style-profile.ts",
  ]) {
    const source = readFileSync(path.join(sourceDir, filename), "utf8");
    assert.match(source, /from "[^"]*phrase-segmentation\.js"/, filename);
  }
  const expressionSource = readFileSync(path.join(sourceDir, "domains/expression/expression-plan.ts"), "utf8");
  assert.doesNotMatch(expressionSource, /export function segmentPhrases/);

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  assert.equal(registrySource.match(/\.\.\.PHRASE_GAP_QUARTER_POLICY/g)?.length, 3);
});

test("API search result limits have one runtime and schema owner", async () => {
  assert.deepEqual(API_SEARCH_LIMIT_POLICY, {
    minimum: 1,
    maximum: 50,
    default: 25,
  });

  const schemas = await fetchServedSchemas(["sv_search_api"]);
  assert.deepEqual(schemas.sv_search_api.properties.limit, {
    type: "integer",
    minimum: API_SEARCH_LIMIT_POLICY.minimum,
    maximum: API_SEARCH_LIMIT_POLICY.maximum,
  });

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  const catalogSource = readFileSync(path.join(sourceDir, "host/protocol/api-catalog.ts"), "utf8");
  for (const property of ["minimum", "maximum", "default"]) {
    assert.match(catalogSource, new RegExp(`API_SEARCH_LIMIT_POLICY\\.${property}`));
  }

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  assert.equal(registrySource.match(/API_SEARCH_LIMIT_POLICY\.minimum/g)?.length, 1);
  assert.equal(registrySource.match(/API_SEARCH_LIMIT_POLICY\.maximum/g)?.length, 1);
});

test("workflow modes and Undo boundaries have one runtime and schema owner", async () => {
  assert.deepEqual(WORKFLOW_MODES, ["read", "write"]);
  assert.deepEqual(WORKFLOW_STEP_OPERATIONS, ["call", "index"]);
  assert.deepEqual(WORKFLOW_RESULT_FORMATS, ["legacy", "typed-v2"]);
  assert.deepEqual(WORKFLOW_TIMEOUT_POLICY, {
    minimum: 100,
    maximum: 60_000,
    default: 30_000,
  });
  assert.deepEqual(WORKFLOW_EXPECTATION_OPERATORS, [
    "equals",
    "notEquals",
    "exists",
    "nonEmpty",
    "lengthEquals",
    "everyNonEmptyString",
    "coverageAtLeast",
  ]);
  assert.deepEqual(WORKFLOW_UNDO_BOUNDARIES, ["none", "before", "before-and-after"]);

  const schemas = await fetchServedSchemas(["sv_run"]);
  assert.deepEqual(schemas.sv_run.properties.mode.enum, WORKFLOW_MODES);
  const stepSchema = schemas.sv_run.properties.steps.items;
  assert.deepEqual(stepSchema.properties.op.enum, WORKFLOW_STEP_OPERATIONS);
  assert.deepEqual(stepSchema.properties.resultFormat.enum, WORKFLOW_RESULT_FORMATS);
  assert.deepEqual(schemas.sv_run.properties.timeoutMs, {
    type: "integer",
    minimum: WORKFLOW_TIMEOUT_POLICY.minimum,
    maximum: WORKFLOW_TIMEOUT_POLICY.maximum,
  });
  assert.deepEqual(
    stepSchema.properties.expect.properties.operator.enum,
    WORKFLOW_EXPECTATION_OPERATORS
  );
  assert.deepEqual(
    schemas.sv_run.properties.undoBoundary.enum,
    WORKFLOW_UNDO_BOUNDARIES
  );

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  const serviceSource = readFileSync(path.join(sourceDir, "execution/workflow.ts"), "utf8");
  assert.match(
    serviceSource,
    /WORKFLOW_MODES\.some\(\(candidate\) => candidate === rawMode\)/
  );
  assert.match(
    serviceSource,
    /WORKFLOW_STEP_OPERATIONS\.some\(\(candidate\) => candidate === rawStep\.op\)/
  );
  assert.match(
    serviceSource,
    /WORKFLOW_RESULT_FORMATS\.some\(\s*\(candidate\) => candidate === rawStep\.resultFormat/
  );
  assert.match(serviceSource, /WORKFLOW_TIMEOUT_POLICY\.minimum/);
  assert.match(serviceSource, /WORKFLOW_TIMEOUT_POLICY\.maximum/);
  assert.match(serviceSource, /WORKFLOW_TIMEOUT_POLICY\.default/);
  assert.match(
    serviceSource,
    /WORKFLOW_EXPECTATION_OPERATORS\.some\(\(candidate\) => candidate === expectation\.operator\)/
  );
  assert.match(
    serviceSource,
    /WORKFLOW_UNDO_BOUNDARIES\.some\(\(candidate\) => candidate === request\.undoBoundary\)/
  );
  assert.equal(serviceSource.match(/\["read", "write"\]/g)?.length, 1);
  assert.equal(serviceSource.match(/"none",\s*"before",\s*"before-and-after"/g)?.length, 1);

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  assert.equal(registrySource.match(/enum: WORKFLOW_MODES/g)?.length, 1);
  assert.equal(registrySource.match(/enum: WORKFLOW_STEP_OPERATIONS/g)?.length, 1);
  assert.equal(registrySource.match(/enum: WORKFLOW_RESULT_FORMATS/g)?.length, 1);
  assert.equal(registrySource.match(/WORKFLOW_TIMEOUT_POLICY\.minimum/g)?.length, 1);
  assert.equal(registrySource.match(/WORKFLOW_TIMEOUT_POLICY\.maximum/g)?.length, 1);
  assert.equal(registrySource.match(/enum: WORKFLOW_EXPECTATION_OPERATORS/g)?.length, 1);
  assert.equal(registrySource.match(/enum: WORKFLOW_UNDO_BOUNDARIES/g)?.length, 1);
  assert.doesNotMatch(registrySource, /\["read", "write"\]/);
  assert.doesNotMatch(registrySource, /\["none", "before", "before-and-after"\]/);
});

test("transient intent and tail policy vocabularies have one runtime and schema owner", async () => {
  assert.deepEqual(TRANSIENT_INTENTS, ["overshoot", "preparation"]);
  assert.deepEqual(TRANSIENT_TAIL_POLICIES, ["reject", "continuous_taper"]);

  const schemas = await fetchServedSchemas(["sv_plan_pitch_gesture"]);
  const transient = schemaAt(schemas.sv_plan_pitch_gesture, [
    "properties",
    "gestures",
    "items",
    "oneOf",
    1,
  ]);
  assert.equal(transient.properties.type.const, "transient");
  assert.deepEqual(transient.properties.intent.enum, TRANSIENT_INTENTS);
  assert.deepEqual(transient.properties.tailPolicy.enum, TRANSIENT_TAIL_POLICIES);

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  const serviceSource = readFileSync(path.join(sourceDir, "domains/pitch/pitch-gesture-plan.ts"), "utf8");
  assert.match(
    serviceSource,
    /(?:TRANSIENT_INTENTS\.(?:includes|some)\(|isAllowedValue\(value\.intent, TRANSIENT_INTENTS\))/
  );
  assert.match(
    serviceSource,
    /(?:TRANSIENT_TAIL_POLICIES\.(?:includes|some)\(|isAllowedValue\(tailPolicy, TRANSIENT_TAIL_POLICIES\))/
  );
  assert.equal(serviceSource.match(/\["overshoot", "preparation"\]/g)?.length, 1);
  assert.equal(serviceSource.match(/\["reject", "continuous_taper"\]/g)?.length, 1);

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  assert.equal(registrySource.match(/enum: TRANSIENT_INTENTS/g)?.length, 1);
  assert.equal(registrySource.match(/enum: TRANSIENT_TAIL_POLICIES/g)?.length, 1);
  assert.doesNotMatch(registrySource, /\["overshoot", "preparation"\]/);
  assert.doesNotMatch(registrySource, /\["reject", "continuous_taper"\]/);
});

test("note structure operation vocabularies have one executor and schema owner", async () => {
  assert.deepEqual(NOTE_STRUCTURE_OPERATION_TYPES, ["insert", "delete", "split", "merge"]);
  assert.deepEqual(NOTE_LYRICS_JOIN_POLICIES, ["first", "concat"]);

  const schemas = await fetchServedSchemas(["sv_edit_phrase", "sv_restructure_notes"]);
  const phraseOperationPath = ["properties", "structureOperations", "items"];
  const phraseOperationItems = schemaAt(schemas.sv_edit_phrase, phraseOperationPath);
  const phraseOperationTypes = phraseOperationItems.oneOf.map((_, index) =>
    schemaAt(schemas.sv_edit_phrase, [...phraseOperationPath, "oneOf", index])
      .properties.op.const
  );
  assert.deepEqual(phraseOperationTypes, NOTE_STRUCTURE_OPERATION_TYPES);
  assert.deepEqual(
    schemaAt(schemas.sv_edit_phrase, [...phraseOperationPath, "oneOf", 3])
      .properties.lyricsJoin.enum,
    NOTE_LYRICS_JOIN_POLICIES
  );
  const restructureOperation = schemaAt(schemas.sv_restructure_notes, [
    "properties",
    "operations",
    "items",
  ]);
  assert.deepEqual(restructureOperation.properties.op.enum, NOTE_STRUCTURE_OPERATION_TYPES);
  assert.deepEqual(
    restructureOperation.properties.lyricsJoin.enum,
    NOTE_LYRICS_JOIN_POLICIES
  );

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  const executorSource = readFileSync(path.join(sourceDir, "domains/notes/note-structure.ts"), "utf8");
  assert.match(executorSource, /NOTE_STRUCTURE_OPERATION_TYPES\.(?:includes|some)\(/);
  assert.match(executorSource, /export function normalizeNoteLyricsJoin/);
  assert.match(executorSource, /normalizeNoteLyricsJoin\(op\.lyricsJoin/);
  assert.equal(executorSource.match(/\["first", "concat"\]/g)?.length, 1);
  const phraseSource = readFileSync(path.join(sourceDir, "domains/notes/phrase-edit.ts"), "utf8");
  assert.match(phraseSource, /NOTE_STRUCTURE_OPERATION_TYPES\.(?:includes|some)\(/);
  assert.match(phraseSource, /normalizeNoteLyricsJoin\(/);
  assert.doesNotMatch(phraseSource, /lyricsJoin:\s*operation\.lyricsJoin ===/);
  assert.doesNotMatch(phraseSource, /\["insert", "delete", "split", "merge"\]/);

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  assert.equal(registrySource.match(/enum: NOTE_STRUCTURE_OPERATION_TYPES/g)?.length, 1);
  assert.equal(registrySource.match(/enum: NOTE_LYRICS_JOIN_POLICIES/g)?.length, 2);
  assert.doesNotMatch(registrySource, /\["insert", "delete", "split", "merge"\]/);
  assert.doesNotMatch(registrySource, /\["first", "concat"\]/);
});

test("snapshot scope kinds and editable-group compatibility have one owner", async () => {
  assert.deepEqual(SNAPSHOT_SCOPE_KINDS, ["selection", "project", "group"]);
  assert.deepEqual(SNAPSHOT_INCLUDE_KINDS, [
    "structure",
    "notes",
    "voiceParameters",
    "processing",
  ]);
  assert.deepEqual(EDITABLE_GROUP_CONTEXT_KINDS, ["selection", "group"]);
  assert.equal(isEditableGroupSnapshotContext({ kind: "selection" }), true);
  assert.equal(isEditableGroupSnapshotContext({ kind: "group" }), true);
  assert.equal(isEditableGroupSnapshotContext({ kind: "project" }), false);
  assert.equal(isEditableGroupSnapshotContext({ kind: "range" }), false);
  assert.equal(isEditableGroupSnapshotContext(null), false);

  const schemas = await fetchServedSchemas(["sv_snapshot"]);
  assert.deepEqual(schemas.sv_snapshot.properties.scope.properties.kind.enum, SNAPSHOT_SCOPE_KINDS);
  assert.deepEqual(schemas.sv_snapshot.properties.include.items.enum, SNAPSHOT_INCLUDE_KINDS);

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  const snapshotSource = readFileSync(path.join(sourceDir, "context/snapshot.ts"), "utf8");
  assert.match(snapshotSource, /SNAPSHOT_SCOPE_KINDS\.includes\((?:scope|record)\.kind/);
  assert.match(snapshotSource, /SNAPSHOT_DEFAULT_INCLUDES\.selection/);
  assert.match(
    snapshotSource,
    /EDITABLE_GROUP_CONTEXT_KINDS\.includes\([\s\S]{0,100}\.kind/
  );
  assert.equal(snapshotSource.match(/\["selection", "project", "group"\]/g)?.length, 1);

  for (const file of ["context/context-target.ts", "execution/processing.ts"]) {
    const source = readFileSync(path.join(sourceDir, file), "utf8");
    assert.match(source, /isEditableGroupSnapshotContext\(stored(?:\?\.|\.)context\)/, file);
    assert.doesNotMatch(source, /\["selection", "group"\]/, file);
  }

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  assert.equal(registrySource.match(/enum: SNAPSHOT_SCOPE_KINDS/g)?.length, 1);
  assert.equal(registrySource.match(/enum: SNAPSHOT_INCLUDE_KINDS/g)?.length, 1);
  assert.doesNotMatch(registrySource, /\["selection", "project", "group"\]/);
});

test("parameter-curve vocabularies have one runtime and schema owner", async () => {
  assert.deepEqual(CURVE_COORDINATES, ["local", "absolute"]);
  assert.deepEqual(CURVE_EDIT_MODES, ["replace", "add", "scale"]);
  assert.deepEqual(CURVE_OFFSET_UNITS, ["blick", "quarter", "beat"]);
  assert.deepEqual(CURVE_RANGE_BOUNDARIES, ["start", "end"]);
  assert.deepEqual(NOTE_ANCHOR_POSITIONS, ["onset", "center", "end", "ratio"]);
  assert.deepEqual(NOTE_GAP_POSITIONS, ["start", "center", "end", "ratio"]);

  const schemas = await fetchServedSchemas([
    "sv_patch_parameter_curves",
    "sv_edit_phrase",
  ]);
  for (const name of ["sv_patch_parameter_curves", "sv_edit_phrase"]) {
    const schema = schemas[name];
    const curve = schemaAt(schema, ["properties", "curves", "items"]);
    assert.deepEqual(curve.properties.range.properties.coordinate.enum, CURVE_COORDINATES, name);
    assert.deepEqual(curve.properties.mode.enum, CURVE_EDIT_MODES, `${name}.mode`);
    assert.deepEqual(
      schemaAt(schema, [
        "properties",
        "curves",
        "items",
        "properties",
        "points",
        "anyOf",
        0,
        "items",
        "properties",
        "anchor",
        "properties",
        "position",
        "enum",
      ]),
      NOTE_ANCHOR_POSITIONS,
      `${name}.anchor.position`
    );
    assert.deepEqual(
      schemaAt(schema, [
        "properties",
        "curves",
        "items",
        "properties",
        "points",
        "anyOf",
        0,
        "items",
        "properties",
        "gap",
        "properties",
        "position",
        "enum",
      ]),
      NOTE_GAP_POSITIONS,
      `${name}.gap.position`
    );
    assert.deepEqual(
      schemaAt(schema, [
        "properties",
        "curves",
        "items",
        "properties",
        "points",
        "anyOf",
        0,
        "items",
        "properties",
        "rangeBoundary",
        "enum",
      ]),
      CURVE_RANGE_BOUNDARIES,
      `${name}.rangeBoundary`
    );
    assert.deepEqual(
      schemaAt(schema, [
        "properties",
        "curves",
        "items",
        "properties",
        "points",
        "anyOf",
        0,
        "items",
        "properties",
        "anchor",
        "properties",
        "offset",
        "properties",
        "unit",
        "enum",
      ]),
      CURVE_OFFSET_UNITS,
      `${name}.anchor.offset.unit`
    );
    assert.deepEqual(
      schemaAt(schema, [
        "properties",
        "curves",
        "items",
        "properties",
        "points",
        "anyOf",
        0,
        "items",
        "properties",
        "gap",
        "properties",
        "offset",
        "properties",
        "unit",
        "enum",
      ]),
      CURVE_OFFSET_UNITS,
      `${name}.gap.offset.unit`
    );
  }

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  const serviceSource = readFileSync(path.join(sourceDir, "domains/pitch/parameter-curve.ts"), "utf8");
  assert.match(serviceSource, /CURVE_COORDINATES\.(?:includes|some)\(/);
  assert.match(serviceSource, /CURVE_EDIT_MODES\.(?:includes|some)\(/);
  assert.match(serviceSource, /CURVE_OFFSET_UNITS\.(?:includes|some)\(/);
  assert.match(serviceSource, /CURVE_RANGE_BOUNDARIES\.(?:includes|some)\(/);
  assert.match(serviceSource, /NOTE_ANCHOR_FIXED_POSITIONS/);
  assert.match(serviceSource, /NOTE_GAP_FIXED_POSITIONS/);

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  assert.equal(registrySource.match(/enum: CURVE_COORDINATES/g)?.length, 1);
  assert.equal(registrySource.match(/enum: CURVE_EDIT_MODES/g)?.length, 2);
  assert.equal(registrySource.match(/enum: CURVE_OFFSET_UNITS/g)?.length, 2);
  assert.equal(registrySource.match(/enum: CURVE_RANGE_BOUNDARIES/g)?.length, 1);
  assert.equal(registrySource.match(/enum: NOTE_ANCHOR_POSITIONS/g)?.length, 1);
  assert.equal(registrySource.match(/enum: NOTE_GAP_POSITIONS/g)?.length, 1);
  assert.doesNotMatch(registrySource, /\["local", "absolute"\]/);
  assert.doesNotMatch(registrySource, /\["replace", "add", "scale"\]/);
  assert.doesNotMatch(registrySource, /\["blick", "quarter", "beat"\]/);
  assert.doesNotMatch(registrySource, /\["start", "end"\]/);
  assert.doesNotMatch(registrySource, /\["onset", "center", "end", "ratio"\]/);
  assert.doesNotMatch(registrySource, /\["start", "center", "end", "ratio"\]/);
});

test("parameter-curve write policy has one runtime and schema owner", async () => {
  assert.deepEqual(PARAMETER_CURVE_WRITE_POLICY, {
    coordinate: { default: "local" },
    points: { maxItems: 2000 },
  });

  const schemas = await fetchServedSchemas([
    "sv_patch_parameter_curves",
    "sv_edit_phrase",
  ]);
  for (const name of ["sv_patch_parameter_curves", "sv_edit_phrase"]) {
    const curve = schemaAt(schemas[name], ["properties", "curves", "items"]);
    assert.equal(
      curve.properties.range.properties.coordinate.default,
      PARAMETER_CURVE_WRITE_POLICY.coordinate.default,
      `${name}.coordinate.default`
    );
    assert.equal(
      curve.properties.points.anyOf[0].maxItems,
      PARAMETER_CURVE_WRITE_POLICY.points.maxItems,
      `${name}.points.maxItems`
    );
    assert.equal(
      curve.properties.points.anyOf[1].properties.points.maxItems,
      PARAMETER_CURVE_WRITE_POLICY.points.maxItems,
      `${name}.dense.points.maxItems`
    );
  }

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  const serviceSource = readFileSync(path.join(sourceDir, "domains/pitch/parameter-curve.ts"), "utf8");
  const registrySource = readFileSync(toolRegistrySource, "utf8");
  assert.equal(serviceSource.match(/\bPARAMETER_CURVE_WRITE_POLICY\b/g)?.length, 4);
  assert.equal(registrySource.match(/\bPARAMETER_CURVE_WRITE_POLICY\b/g)?.length, 4);
  assert.doesNotMatch(serviceSource, /decodedPoints\.length > 2000/);
  assert.doesNotMatch(serviceSource, /coordinate \?\? "local"/);
  assert.doesNotMatch(registrySource, /maxItems: 2000/);
  assert.doesNotMatch(registrySource, /default: "local"/);
});

test("range snapshot include kinds have one runtime and schema owner", async () => {
  assert.deepEqual(RANGE_INCLUDE_KINDS, [
    "notes",
    "tempoMap",
    "meterMap",
    "mixer",
    "voiceParameters",
    "automation",
    "computedPitch",
    "pitchControls",
    "attributes",
    "processing",
    "retakes",
  ]);

  const schemas = await fetchServedSchemas(["sv_snapshot_range"]);
  assert.deepEqual(
    schemas.sv_snapshot_range.properties.include.items.enum,
    RANGE_INCLUDE_KINDS
  );

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  const serviceSource = readFileSync(path.join(sourceDir, "context/musical-range.ts"), "utf8");
  assert.match(serviceSource, /RANGE_INCLUDE_KINDS\.filter\(/);
  const registrySource = readFileSync(toolRegistrySource, "utf8");
  assert.equal(registrySource.match(/enum: RANGE_INCLUDE_KINDS/g)?.length, 1);
  assert.doesNotMatch(registrySource, /"retakes",\s*\]/);
});

test("historical contract: audition start options keep exact defaults", async () => {
  const schemas = await fetchServedSchemas(["sv_start_audition"]);
  const properties = schemas.sv_start_audition.properties;
  assert.deepEqual(
    Object.fromEntries(
      ["loop", "autoStop", "restore", "stopToleranceMs"].map((name) => [
        name,
        properties[name].default,
      ])
    ),
    {
      loop: false,
      autoStop: false,
      restore: true,
      stopToleranceMs: 100,
    }
  );
});

test("audition playback statuses and start options have one runtime and schema owner", async () => {
  assert.deepEqual(AUDITION_PLAYBACK_STATUSES, ["stopped", "playing", "looping"]);
  assert.deepEqual(AUDITION_START_REQUEST_POLICY, {
    loop: { default: false },
    autoStop: { default: false },
    restore: { default: true },
    stopToleranceMs: { minimum: 0, maximum: 2_000, default: 100 },
  });

  const schemas = await fetchServedSchemas(["sv_start_audition", "sv_restore_audition"]);
  assert.deepEqual(
    schemas.sv_restore_audition.properties.recovery.properties.savedStatus.enum,
    AUDITION_PLAYBACK_STATUSES
  );
  const startProperties = schemas.sv_start_audition.properties;
  for (const [name, policy] of Object.entries(AUDITION_START_REQUEST_POLICY)) {
    assert.deepEqual(startProperties[name], {
      type: name === "stopToleranceMs" ? "integer" : "boolean",
      ...policy,
      ...(startProperties[name].description
        ? { description: startProperties[name].description }
        : {}),
    });
  }

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  const serviceSource = readFileSync(path.join(sourceDir, "domains/audition/audition.ts"), "utf8");
  assert.match(serviceSource, /new Set\(AUDITION_PLAYBACK_STATUSES\)/);
  assert.match(serviceSource, /PLAYBACK_STATUS_SET\.has\((?:recovery|value)\.savedStatus\)/);
  const normalizerSource = serviceSource.slice(
    serviceSource.indexOf("function normalizeStartRequest"),
    serviceSource.indexOf("function autoStopTiming")
  );
  for (const name of Object.keys(AUDITION_START_REQUEST_POLICY)) {
    assert.match(normalizerSource, new RegExp(`AUDITION_START_REQUEST_POLICY\\.${name}`));
  }

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  assert.equal(registrySource.match(/enum: AUDITION_PLAYBACK_STATUSES/g)?.length, 1);
  assert.equal(registrySource.match(/\.\.\.AUDITION_START_REQUEST_POLICY\./g)?.length, 4);
  assert.doesNotMatch(registrySource, /AUDITION_STOP_TOLERANCE_POLICY/);
  assert.doesNotMatch(registrySource, /\["stopped", "playing", "looping"\]/);
});

test("harmony key modes derive from the mode-to-scale runtime owner", async () => {
  assert.deepEqual(HARMONY_KEY_MODES, ["major", "minor"]);

  const schemas = await fetchServedSchemas(["sv_generate_harmony"]);
  assert.deepEqual(
    schemas.sv_generate_harmony.properties.harmony.properties.key.properties.mode.enum,
    HARMONY_KEY_MODES
  );

  const sourceDir = path.resolve(testDir, "..", "server", "src");
  const serviceSource = readFileSync(path.join(sourceDir, "domains/harmony/harmony-plan.ts"), "utf8");
  assert.match(serviceSource, /HARMONY_KEY_MODES = Object\.freeze\(Object\.keys\(MODE_TO_SCALE\)\)/);
  assert.match(serviceSource, /HARMONY_KEY_MODES\.(?:includes|some)\(/);

  const registrySource = readFileSync(toolRegistrySource, "utf8");
  assert.equal(registrySource.match(/enum: HARMONY_KEY_MODES/g)?.length, 1);
  assert.doesNotMatch(registrySource, /\["major", "minor"\]/);
});
