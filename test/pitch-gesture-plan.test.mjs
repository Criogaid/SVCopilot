import assert from "node:assert/strict";
import test from "node:test";

import { ArtifactStore } from "../server/dist/artifacts/artifact-store.js";
import { decodeDense } from "../server/dist/foundation/dense-codec.js";
import { ParameterCurveService, normalizeCurveInput } from "../server/dist/domains/pitch/parameter-curve.js";
import { PitchGesturePlanService } from "../server/dist/domains/pitch/pitch-gesture-plan.js";
import { evaluateAutomationPoints } from "../server/dist/domains/pitch/techniques/automation-baseline.js";
import { SnapshotStore } from "../server/dist/context/snapshot.js";
import { createPitchHostModel } from "./helpers/pitch-host.mjs";

const Q = 705_600_000;

const DEFAULT_NOTES = Object.freeze([
  { onset: 0, duration: Q, pitch: 60, lyrics: "a" },
  { onset: Q, duration: Q, pitch: 62, lyrics: "i" },
  { onset: 2 * Q, duration: 4 * Q, pitch: 64, lyrics: "u" },
]);

function confirmedVibratoProfile() {
  return {
    profileHash: "profile_confirmed_vibrato",
    semantics: {
      "vibrato.hostEnvelopeWithExplicitPitchDelta": {
        status: "confirmed",
        value: {
          hostEnvelope: "baseline_scale",
          explicitPitchDelta: { vibratoEnv: { mode: "replace", value: 0 } },
        },
      },
    },
  };
}

function automation(parameter, points = []) {
  const definition = parameter === "vibratoEnv"
    ? { typeName: "vibratoEnv", range: [0, 2], defaultValue: 1 }
    : { typeName: "pitchDelta", range: [-1200, 1200], defaultValue: 0 };
  return {
    requestedParameter: parameter,
    resolvedParameter: parameter,
    definition,
    interpolationMethod: "linear",
    supportPoints: [],
    points: points.map(([localBlick, value]) => ({ localBlick, value })),
  };
}

test("Automation baseline clamps outside its captured endpoint points", () => {
  const input = {
    method: "linear",
    defaultValue: 1,
    points: [
      { blick: 100, value: 0.25 },
      { blick: 200, value: 0.75 },
    ],
  };
  assert.equal(evaluateAutomationPoints({ ...input, blick: 50 }), 0.25);
  assert.equal(evaluateAutomationPoints({ ...input, blick: 250 }), 0.75);
  assert.equal(evaluateAutomationPoints({ ...input, points: [], blick: 250 }), 1);
});

function noteFingerprint(note, index) {
  return {
    indexInGroup: index,
    onsetBlick: note.onset,
    durationBlick: note.duration,
    pitch: note.pitch,
    lyrics: note.lyrics,
    phonemesOverride: "",
    languageOverride: "",
    detuneCents: 0,
  };
}

function createFixture({
  notes = DEFAULT_NOTES,
  bpm = 120,
  includeVibratoEnv = true,
  hostProfile = null,
  hostProfileProvider = null,
  pitchDeltaPoints = [],
  computedPitchValues = null,
  computedPitchStartBlick = 0,
  computedPitchIntervalBlick = Q / 4,
} = {}) {
  const model = createPitchHostModel({ notes, automationPoints: pitchDeltaPoints });
  const store = new SnapshotStore({ now: () => 1000 });
  const artifactStore = new ArtifactStore({ now: () => 1000 });
  const fingerprints = notes.map(noteFingerprint);
  const stored = store.create({
    epoch: 1,
    scope: { kind: "range" },
    observedAt: new Date(1000).toISOString(),
    context: {
      kind: "range",
      quarterBlick: Q,
      tempoMarks: [{ positionBlick: 0, positionSeconds: 0, bpm }],
      automationCaptured: true,
      automationByOccurrence: {
        0: [
          automation("pitchDelta", pitchDeltaPoints),
          ...(includeVibratoEnv ? [automation("vibratoEnv")] : []),
        ],
      },
      ...(computedPitchValues === null
        ? {}
        : {
            computedPitchByOccurrence: {
              0: {
                startBlick: computedPitchStartBlick,
                intervalBlick: computedPitchIntervalBlick,
                frames: computedPitchValues.length,
                values: computedPitchValues,
                evidence: {
                  requestedFrames: computedPitchValues.length,
                  observedFrames: computedPitchValues.filter(Number.isFinite).length,
                  nullFrameIndices: computedPitchValues.flatMap((value, index) => (
                    Number.isFinite(value) ? [] : [index]
                  )),
                },
              },
            },
          }),
      occurrences: [
        {
          occurrence: 0,
          trackIndex: 0,
          groupIndex: 0,
          targetGroupUuid: model.uuid,
          timeOffsetBlick: 0,
          sharedTargetOccurrences: [],
          groupNoteCount: fingerprints.length,
          noteFingerprints: fingerprints,
        },
      ],
    },
  });
  const sessionId = "sess_pitch_gesture";
  const planner = new PitchGesturePlanService({
    store,
    artifactStore,
    sessionId,
    now: () => 1000,
    hostProfile,
    hostProfileProvider,
  });
  const patch = new ParameterCurveService(
    { withExclusive: (task) => task(model.host) },
    { artifactStore, sessionId, now: () => 1000 },
  );
  const sealed = (plan) => artifactStore.resolve({
    artifactId: plan.apply.arguments.planRef,
    expectedKind: "plan",
    sessionId,
  }).payload;
  return { model, store, stored, planner, patch, sealed };
}

function transition(from = 0, to = 1) {
  return {
    type: "transition",
    from,
    to,
    width: { seconds: 0.2 },
    curve: { family: "linear" },
  };
}

test("transition seals a compact ParameterCurve PlanRef and commits through the verified transaction", async () => {
  const { model, stored, planner, patch, sealed } = createFixture();
  const plan = await planner.plan({
    contextId: stored.contextId,
    occurrence: 0,
    gestures: [transition()],
  });

  assert.equal(plan.status, "planned");
  assert.equal(plan.effects, "none");
  assert.match(plan.planId, /^plan_[A-Fa-f0-9]{16}$/);
  assert.equal(plan.review.requiresHumanAudition, true);
  assert.equal(plan.apply.tool, "sv_patch_parameter_curves");
  assert.deepEqual(Object.keys(plan.apply.arguments).sort(), ["action", "planRef"]);
  assert.equal(Object.hasOwn(plan, "curves"), false);

  const payload = sealed(plan);
  assert.equal(payload.targetTool, "sv_patch_parameter_curves");
  assert.equal(payload.mutationRequest.curves.length, 1);
  const curve = normalizeCurveInput(payload.mutationRequest.curves[0]);
  assert.equal(curve.parameter, "pitchDelta");
  assert.equal(curve.mode, "replace");
  assert.ok(curve.hostInterpolation);
  assert.ok(curve.points.length >= 2);

  const dryRun = await patch.patchCurves(plan.apply.arguments);
  assert.equal(dryRun.status, "dry_run");
  assert.equal(model.undoCount, 0);
  assert.equal(model.automationPoints.length, 0);

  const committed = await patch.patchCurves({ ...plan.apply.arguments, action: "commit" });
  assert.equal(committed.status, "succeeded");
  assert.equal(committed.effects, "verified");
  assert.equal(committed.undo.expectedUserUndoSteps, 1);
  assert.ok(model.automationPoints.length >= 2);
});

test("Richards transitions tolerate canonical second quantization at non-terminating tempos", async () => {
  const notes = [
    { onset: 0, duration: Q, pitch: 60, lyrics: "a" },
    { onset: Q, duration: Q, pitch: 59, lyrics: "i" },
    { onset: 2 * Q, duration: Q, pitch: 61, lyrics: "u" },
    { onset: 3 * Q, duration: Q, pitch: 62, lyrics: "e" },
  ];
  const { stored, planner, sealed } = createFixture({ notes, bpm: 130 });
  const plan = await planner.plan({
    contextId: stored.contextId,
    occurrence: 0,
    gestures: [
      {
        type: "transition",
        from: 0,
        to: 1,
        width: { seconds: 0.2 },
        curve: {
          family: "richards",
          inflectionRatio: 0.45,
          sharpness: 6,
          asymmetryLogB: 0.4,
        },
      },
      {
        type: "transition",
        from: 2,
        to: 3,
        width: { seconds: 0.2 },
        curve: {
          family: "richards",
          inflectionRatio: 0.55,
          sharpness: 6,
          asymmetryLogB: -0.4,
        },
      },
    ],
  });

  assert.equal(plan.status, "planned");
  const payload = sealed(plan);
  assert.equal(payload.pitchTechniques.ir.techniques.length, 2);
  assert.equal(payload.mutationRequest.curves.length, 2);
});

test("transition rejects the old surface and invalid same-note selection", async () => {
  const { stored, planner } = createFixture();
  await assert.rejects(
    planner.plan({
      contextId: stored.contextId,
      occurrence: 0,
      gestures: [{ type: "attack", note: 0 }],
    }),
    (error) => error.code === "INVALID_ARGUMENTS",
  );
  await assert.rejects(
    planner.plan({
      contextId: stored.contextId,
      occurrence: 0,
      gestures: [transition(0, 0)],
    }),
    (error) => error.code === "INVALID_ARGUMENTS",
  );
});

test("transient compiles its first-peak model and rejects an undamped non-taper tail", async () => {
  const { stored, planner, sealed } = createFixture();
  const plan = await planner.plan({
    contextId: stored.contextId,
    occurrence: 0,
    gestures: [
      {
        type: "transient",
        note: 1,
        intent: "overshoot",
        peakSemitone: 0.2,
        peakTimeSeconds: 0.05,
        spanSeconds: 0.24,
        tailPolicy: "continuous_taper",
      },
    ],
  });
  assert.equal(plan.status, "planned");
  assert.equal(sealed(plan).pitchTechniques.ir.techniques[0].model.family, "first_peak_transient");

  await assert.rejects(
    planner.plan({
      contextId: stored.contextId,
      occurrence: 0,
      gestures: [
        {
          type: "transient",
          note: 1,
          intent: "preparation",
          peakSemitone: -0.15,
          peakTimeSeconds: 0.05,
          spanSeconds: 0.2,
          dampingRatio: 0,
        },
      ],
    }),
    (error) => error.code === "UNDAMPED_TAIL_REQUIRES_TAPER",
  );
});

test("both vibrato discriminators compile only after confirmed H2 evidence", async () => {
  const { stored, planner: blockedPlanner } = createFixture();
  const explicit = {
    type: "vibrato",
    source: "explicit_pitch_delta",
    note: 2,
    startRatio: 0.1,
    endRatio: 0.7,
    rateHz: 5,
    depthSemitone: 0.2,
    fadeInSeconds: 0.1,
    fadeOutSeconds: 0.1,
  };
  await assert.rejects(
    blockedPlanner.plan({ contextId: stored.contextId, occurrence: 0, gestures: [explicit] }),
    (error) => {
      assert.equal(error.code, "HOST_SEMANTIC_UNCONFIRMED");
      assert.doesNotMatch(error.message, /\bH2\b/);
      assert.match(error.message, /vibratoEnv and explicit pitchDelta/);
      assert.deepEqual(error.details.evidenceIds, ["H2"]);
      return true;
    },
  );

  const fixture = createFixture({ hostProfile: confirmedVibratoProfile() });
  const explicitPlan = await fixture.planner.plan({
    contextId: fixture.stored.contextId,
    occurrence: 0,
    gestures: [explicit],
  });
  const explicitParameters = fixture.sealed(explicitPlan).mutationRequest.curves
    .map((curve) => curve.parameter)
    .sort();
  assert.deepEqual(explicitParameters, ["pitchDelta", "vibratoEnv"]);
  const irModel = fixture.sealed(explicitPlan).pitchTechniques.ir.techniques[0].model;
  assert.equal(irModel.endRateHz, 5);
  assert.equal(irModel.endDepthSemitone, 0.2);

  const hostPlan = await fixture.planner.plan({
    contextId: fixture.stored.contextId,
    occurrence: 0,
    gestures: [{ type: "vibrato", source: "host_envelope", note: 2, envelopeScale: 0.5 }],
  });
  assert.deepEqual(
    fixture.sealed(hostPlan).mutationRequest.curves.map((curve) => curve.parameter),
    ["vibratoEnv"],
  );
});

test("vibrato resolves the host profile at planning time", async () => {
  let calls = 0;
  const fixture = createFixture({
    hostProfileProvider: () => {
      calls += 1;
      return confirmedVibratoProfile();
    },
  });
  const plan = await fixture.planner.plan({
    contextId: fixture.stored.contextId,
    occurrence: 0,
    gestures: [{ type: "vibrato", source: "host_envelope", note: 2, envelopeScale: 0.5 }],
  });
  assert.equal(plan.status, "planned");
  assert.equal(calls, 1);
});

test("vibrato relationships and missing vibratoEnv capture fail before any plan exists", async () => {
  const badRatio = createFixture({ hostProfile: confirmedVibratoProfile() });
  await assert.rejects(
    badRatio.planner.plan({
      contextId: badRatio.stored.contextId,
      occurrence: 0,
      gestures: [{ type: "vibrato", source: "host_envelope", note: 2, startRatio: 0.8, endRatio: 0.8 }],
    }),
    (error) => error.code === "INVALID_ARGUMENTS",
  );

  const missingCapture = createFixture({
    hostProfile: confirmedVibratoProfile(),
    includeVibratoEnv: false,
  });
  await assert.rejects(
    missingCapture.planner.plan({
      contextId: missingCapture.stored.contextId,
      occurrence: 0,
      gestures: [{ type: "vibrato", source: "host_envelope", note: 2, envelopeScale: 0.5 }],
    }),
    (error) => {
      assert.equal(error.code, "CAPTURE_EVIDENCE_REQUIRED");
      assert.deepEqual(error.details.remediation.automationParameters, ["pitchDelta", "vibratoEnv"]);
      return true;
    },
  );
});

test("breath targets become a zero-write no_change plan", async () => {
  const fixture = createFixture({
    notes: [{ onset: 0, duration: Q, pitch: 60, lyrics: "br" }],
  });
  const plan = await fixture.planner.plan({
    contextId: fixture.stored.contextId,
    occurrence: 0,
    gestures: [{
      type: "transient",
      note: 0,
      intent: "overshoot",
      peakSemitone: 0.2,
      peakTimeSeconds: 0.04,
      spanSeconds: 0.2,
    }],
  });
  assert.equal(plan.status, "no_change");
  assert.equal(plan.apply, null);
  assert.equal(plan.data.curves, 0);
  assert.equal(plan.warnings[0].code, "NON_MELODIC_SPECIAL_EVENT_SKIPPED");
});

test("identical pitch requests produce the same sealed mutation payload", async () => {
  const fixture = createFixture();
  const request = {
    contextId: fixture.stored.contextId,
    occurrence: 0,
    gestures: [transition()],
  };
  const first = await fixture.planner.plan(request);
  const second = await fixture.planner.plan(request);
  assert.equal(
    JSON.stringify(fixture.sealed(first).mutationRequest),
    JSON.stringify(fixture.sealed(second).mutationRequest),
  );
});

test("retainCorrectionTarget seals the sampled target on the uniform-seconds axis", async () => {
  const fixture = createFixture({ computedPitchValues: [60, 60.1, null, 60.3, 60.4] });
  const plan = await fixture.planner.plan({
    contextId: fixture.stored.contextId,
    occurrence: 0,
    gestures: [transition()],
    retainCorrectionTarget: true,
  });
  assert.equal(plan.status, "planned");
  assert.equal(plan.data.correctionTargetRetained, true);
  const target = fixture.sealed(plan).pitchTechniques.correctionTarget;
  assert.equal(target.schemaVersion, 2);
  assert.equal(target.encoding, "dense-table-v1");
  assert.equal(target.grid.timeGrid, "uniform_seconds");
  assert.equal(target.grid.frames, 5);
  assert.equal(target.grid.sampleIntervalSeconds, 0.125);
  const rows = decodeDense(target.points);
  assert.ok(rows.length > 0);
  assert.ok(rows.every((row) => row.frame >= 0 && row.frame < target.grid.frames));
  assert.ok(rows.every((row) => Number.isFinite(row.targetCent)));
  assert.equal(target.finiteFrames, rows.length);
});

test("retainCorrectionTarget rejects a grid beyond the correction plan hard frame budget", async () => {
  const fixture = createFixture({
    computedPitchValues: Array(4001).fill(60),
    computedPitchIntervalBlick: Q,
  });
  await assert.rejects(
    fixture.planner.plan({
      contextId: fixture.stored.contextId,
      occurrence: 0,
      gestures: [transition()],
      retainCorrectionTarget: true,
    }),
    (error) => error.code === "CORRECTION_TARGET_UNAVAILABLE"
      && error.details.maximumFrames === 4000,
  );
});

test("retainCorrectionTarget preserves its computed-pitch provenance failure contract", async () => {
  const fixture = createFixture({ computedPitchValues: [60, null, 60] });
  fixture.stored.context.computedPitchByOccurrence[0].evidence.nullFrameIndices = [];

  await assert.rejects(
    fixture.planner.plan({
      contextId: fixture.stored.contextId,
      occurrence: 0,
      gestures: [transition()],
      retainCorrectionTarget: true,
    }),
    (error) => {
      assert.equal(error.code, "CORRECTION_TARGET_UNAVAILABLE");
      assert.equal(error.message, "captured computedPitch provenance disagrees");
      assert.deepEqual(error.details, {
        remediation: {
          include: ["notes", "automation", "computedPitch"],
          automationParameters: ["pitchDelta"],
        },
      });
      return true;
    }
  );
});

test("historical contract: pitch gesture numeric policy accepts its exact boundary values", async () => {
  const planner = new PitchGesturePlanService({
    store: new SnapshotStore({ now: () => 1000 }),
  });
  const request = (gesture, overrides = {}) => ({
    contextId: "ctx_missing",
    occurrence: 0,
    gestures: [gesture],
    ...overrides,
  });
  const richards = (values) => ({
    type: "transition",
    from: 0,
    to: 1,
    priority: values.priority,
    width: { seconds: values.widthSeconds },
    curve: {
      family: "richards",
      inflectionRatio: values.inflectionRatio,
      sharpness: values.sharpness,
      asymmetryLogB: values.asymmetryLogB,
    },
  });
  const transient = (values) => ({
    type: "transient",
    note: 0,
    intent: "overshoot",
    priority: values.priority,
    peakSemitone: values.peakSemitone,
    peakTimeSeconds: values.peakTimeSeconds,
    dampingRatio: values.dampingRatio,
    onsetSeconds: values.onsetSeconds,
    spanSeconds: values.spanSeconds,
    tailPolicy: values.tailPolicy,
  });
  const explicitVibrato = (values) => ({
    type: "vibrato",
    source: "explicit_pitch_delta",
    note: 0,
    priority: values.priority,
    startRatio: values.startRatio,
    endRatio: values.endRatio,
    rateHz: values.rateHz,
    endRateHz: values.endRateHz,
    depthSemitone: values.depthSemitone,
    endDepthSemitone: values.endDepthSemitone,
    centerDriftSemitone: values.centerDriftSemitone,
    phaseRad: values.phaseRad,
    fadeInSeconds: values.fadeInSeconds,
    fadeOutSeconds: values.fadeOutSeconds,
  });
  const hostVibrato = (values) => ({
    type: "vibrato",
    source: "host_envelope",
    note: 0,
    priority: values.priority,
    startRatio: values.startRatio,
    endRatio: values.endRatio,
    envelopeScale: values.envelopeScale,
  });

  const accepted = [
    request(transition(), {
      retainCorrectionTarget: false,
      constraints: {
        maxAbsPeakSemitone: 0.000001,
        maxTotalPoints: 2,
        maxFitErrorCent: 0.000001,
      },
    }),
    request(transition(), {
      retainCorrectionTarget: true,
      constraints: { maxAbsPeakSemitone: 1.5, maxTotalPoints: 4000, maxFitErrorCent: 20 },
    }),
    request(richards({
      priority: -100,
      widthSeconds: 1e-9,
      inflectionRatio: 0.05,
      sharpness: 1,
      asymmetryLogB: -3,
    })),
    request(richards({
      priority: 100,
      widthSeconds: 2,
      inflectionRatio: 0.95,
      sharpness: 40,
      asymmetryLogB: 3,
    })),
    request(transient({
      priority: -100,
      peakSemitone: -1.5,
      peakTimeSeconds: 0.005,
      dampingRatio: 0,
      onsetSeconds: -0.5,
      spanSeconds: 0.006,
      tailPolicy: "continuous_taper",
    })),
    request(transient({
      priority: 100,
      peakSemitone: 1.5,
      peakTimeSeconds: 0.5,
      dampingRatio: 1,
      onsetSeconds: 0.5,
      spanSeconds: 2,
      tailPolicy: "reject",
    })),
    request(explicitVibrato({
      priority: -100,
      startRatio: 0,
      endRatio: 0.1,
      rateHz: 0.5,
      endRateHz: 0.5,
      depthSemitone: 0.01,
      endDepthSemitone: 0.01,
      centerDriftSemitone: -1,
      phaseRad: -6.283185307179,
      fadeInSeconds: 1e-9,
      fadeOutSeconds: 1e-9,
    })),
    request(explicitVibrato({
      priority: 100,
      startRatio: 0.9,
      endRatio: 1,
      rateHz: 12,
      endRateHz: 12,
      depthSemitone: 2,
      endDepthSemitone: 2,
      centerDriftSemitone: 1,
      phaseRad: 6.283185307179,
      fadeInSeconds: 1,
      fadeOutSeconds: 1,
    })),
    request(hostVibrato({
      priority: -100,
      startRatio: 0,
      endRatio: 0.1,
      envelopeScale: 0,
    })),
    request(hostVibrato({
      priority: 100,
      startRatio: 0.9,
      endRatio: 1,
      envelopeScale: 2,
    })),
  ];
  for (const value of accepted) {
    await assert.rejects(planner.plan(value), { code: "UNKNOWN_CONTEXT" });
  }
});

test("historical contract: pitch gesture numeric policy rejects invalid values exactly", async () => {
  const planner = new PitchGesturePlanService({
    store: new SnapshotStore({ now: () => 1000 }),
  });
  const request = (gesture = transition(), overrides = {}) => ({
    contextId: "ctx_missing",
    occurrence: 0,
    gestures: [gesture],
    ...overrides,
  });
  const withTransition = (overrides) => ({
    ...transition(),
    ...overrides,
    width: overrides.width ?? transition().width,
    curve: overrides.curve ?? transition().curve,
  });
  const transient = (overrides = {}) => ({
    type: "transient",
    note: 0,
    intent: "overshoot",
    peakSemitone: 0.2,
    peakTimeSeconds: 0.05,
    dampingRatio: 0.5,
    onsetSeconds: 0,
    spanSeconds: 0.2,
    tailPolicy: "reject",
    ...overrides,
  });
  const explicitVibrato = (overrides = {}) => ({
    type: "vibrato",
    source: "explicit_pitch_delta",
    note: 0,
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
    ...overrides,
  });
  const hostVibrato = (overrides = {}) => ({
    type: "vibrato",
    source: "host_envelope",
    note: 0,
    startRatio: 0,
    endRatio: 1,
    envelopeScale: 1,
    ...overrides,
  });
  const richardsCurve = (overrides) => ({
    family: "richards",
    inflectionRatio: 0.5,
    sharpness: 6,
    asymmetryLogB: 0,
    ...overrides,
  });

  const rejected = [
    [request(transition(), { retainCorrectionTarget: "false" }), "retainCorrectionTarget must be a boolean"],
    [request(transition(), { constraints: { maxAbsPeakSemitone: 0 } }), "constraints.maxAbsPeakSemitone must be a number between 0.000001 and 1.5"],
    [request(transition(), { constraints: { maxTotalPoints: 2.5 } }), "constraints.maxTotalPoints must be an integer between 2 and 4000"],
    [request(transition(), { constraints: { maxFitErrorCent: 21 } }), "constraints.maxFitErrorCent must be a number between 0.000001 and 20"],
    [request(withTransition({ priority: 101 })), "gestures[0].priority must be an integer between -100 and 100"],
    [request(withTransition({ width: { seconds: 0 } })), "gestures[0].width.seconds must be a number between 1e-9 and 2"],
    [request(withTransition({ curve: richardsCurve({ inflectionRatio: 0.01 }) })), "gestures[0].curve.inflectionRatio must be a number between 0.05 and 0.95"],
    [request(withTransition({ curve: richardsCurve({ sharpness: 41 }) })), "gestures[0].curve.sharpness must be a number between 1 and 40"],
    [request(withTransition({ curve: richardsCurve({ asymmetryLogB: -4 }) })), "gestures[0].curve.asymmetryLogB must be a number between -3 and 3"],
    [request(transient({ peakSemitone: 1.6 })), "gestures[0].peakSemitone must be a number between -1.5 and 1.5"],
    [request(transient({ peakTimeSeconds: 0.001 })), "gestures[0].peakTimeSeconds must be a number between 0.005 and 0.5"],
    [request(transient({ dampingRatio: 1.1 })), "gestures[0].dampingRatio must be a number between 0 and 1"],
    [request(transient({ onsetSeconds: -0.6 })), "gestures[0].onsetSeconds must be a number between -0.5 and 0.5"],
    [request(transient({ spanSeconds: 2.1 })), "gestures[0].spanSeconds must be a number between 1e-9 and 2"],
    [request(transient({ tailPolicy: "ring" })), "gestures[0].tailPolicy must be reject or continuous_taper"],
    [request(explicitVibrato({ startRatio: -0.1 })), "gestures[0].startRatio must be a number between 0 and 1"],
    [request(explicitVibrato({ endRatio: 1.1 })), "gestures[0].endRatio must be a number between 0 and 1"],
    [request(explicitVibrato({ rateHz: 0.4 })), "gestures[0].rateHz must be a number between 0.5 and 12"],
    [request(explicitVibrato({ endRateHz: 12.1 })), "gestures[0].endRateHz must be a number between 0.5 and 12"],
    [request(explicitVibrato({ depthSemitone: 0 })), "gestures[0].depthSemitone must be a number between 0.01 and 2"],
    [request(explicitVibrato({ endDepthSemitone: 2.1 })), "gestures[0].endDepthSemitone must be a number between 0.01 and 2"],
    [request(explicitVibrato({ centerDriftSemitone: -1.1 })), "gestures[0].centerDriftSemitone must be a number between -1 and 1"],
    [request(explicitVibrato({ phaseRad: 6.3 })), "gestures[0].phaseRad must be a number between -6.283185307179 and 6.283185307179"],
    [request(explicitVibrato({ fadeInSeconds: 0 })), "gestures[0].fadeInSeconds must be a number between 1e-9 and 1"],
    [request(explicitVibrato({ fadeOutSeconds: 1.1 })), "gestures[0].fadeOutSeconds must be a number between 1e-9 and 1"],
    [request(hostVibrato({ envelopeScale: 2.1 })), "gestures[0].envelopeScale must be a number between 0 and 2"],
  ];
  for (const [value, message] of rejected) {
    await assert.rejects(planner.plan(value), { code: "INVALID_ARGUMENTS", message });
  }
});

test("historical contract: omitted pitch gesture options materialize in sealed IR", async () => {
  const fixture = createFixture({ hostProfile: confirmedVibratoProfile() });
  const plan = async (gesture) => fixture.sealed(await fixture.planner.plan({
    contextId: fixture.stored.contextId,
    occurrence: 0,
    gestures: [gesture],
  })).pitchTechniques.ir;

  const transitionIr = await plan({
    type: "transition",
    from: 0,
    to: 1,
    width: { seconds: 0.2 },
    curve: { family: "richards" },
  });
  assert.equal(transitionIr.composition.maxAbsCents, 150);
  assert.deepEqual(
    {
      priority: transitionIr.techniques[0].priority,
      ...transitionIr.techniques[0].model,
    },
    {
      priority: 0,
      family: "richards_segment_normalized",
      inflectionRatio: 0.5,
      sharpness: 6,
      asymmetryLogB: 0,
    }
  );

  const overshootIr = await plan({
    type: "transient",
    note: 0,
    intent: "overshoot",
    peakSemitone: 0.2,
    peakTimeSeconds: 0.05,
    spanSeconds: 0.5,
  });
  assert.deepEqual(
    {
      priority: overshootIr.techniques[0].priority,
      dampingRatio: overshootIr.techniques[0].model.dampingRatio,
      onsetSeconds: overshootIr.techniques[0].model.onsetSeconds,
      tailPolicy: overshootIr.techniques[0].model.tailPolicy,
    },
    { priority: 0, dampingRatio: 0.5422, onsetSeconds: 0, tailPolicy: "reject" }
  );

  const preparationIr = await plan({
    type: "transient",
    note: 1,
    intent: "preparation",
    peakSemitone: -0.2,
    peakTimeSeconds: 0.05,
    spanSeconds: 0.5,
  });
  assert.equal(preparationIr.techniques[0].model.dampingRatio, 0.6681);

  const explicitIr = await plan({
    type: "vibrato",
    source: "explicit_pitch_delta",
    note: 2,
  });
  assert.deepEqual(
    {
      priority: explicitIr.techniques[0].priority,
      startRatio: explicitIr.techniques[0].model.startRatio,
      endRatio: explicitIr.techniques[0].model.endRatio,
      rateHz: explicitIr.techniques[0].model.rateHz,
      endRateHz: explicitIr.techniques[0].model.endRateHz,
      depthSemitone: explicitIr.techniques[0].model.depthSemitone,
      endDepthSemitone: explicitIr.techniques[0].model.endDepthSemitone,
      centerDriftSemitone: explicitIr.techniques[0].model.centerDriftSemitone,
      phaseRad: explicitIr.techniques[0].model.phaseRad,
      fadeInSeconds: explicitIr.techniques[0].model.fadeInSeconds,
      fadeOutSeconds: explicitIr.techniques[0].model.fadeOutSeconds,
    },
    {
      priority: 0,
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
    }
  );

  const hostPlan = await fixture.planner.plan({
    contextId: fixture.stored.contextId,
    occurrence: 0,
    gestures: [
      { type: "vibrato", source: "host_envelope", note: 2 },
      { type: "vibrato", source: "host_envelope", note: 1, envelopeScale: 0.5 },
    ],
  });
  const hostIr = fixture.sealed(hostPlan).pitchTechniques.ir;
  const hostTechnique = hostIr.techniques.find((technique) => technique.anchors.note === 2);
  assert.deepEqual(
    {
      priority: hostTechnique.priority,
      startRatio: hostTechnique.model.startRatio,
      endRatio: hostTechnique.model.endRatio,
      envelopeScale: hostTechnique.model.envelopeScale,
    },
    { priority: 0, startRatio: 0, endRatio: 1, envelopeScale: 1 }
  );
});

test("seconds-based pitch plans reject tempo drift before dry-run or commit writes", async () => {
  const { model, stored, planner, patch, sealed } = createFixture();
  const plan = await planner.plan({ contextId: stored.contextId, occurrence: 0, gestures: [transition()] });
  assert.deepEqual(sealed(plan).capsule.context.tempoMarks, stored.context.tempoMarks);
  const before = structuredClone(model.automationPoints);
  const call = model.host.call;
  let tempoReads = 0;
  let setters = 0;
  model.host.call = async (request) => {
    if (request.method === "getAllTempoMarks") {
      tempoReads += 1;
      return [{ position: 0, positionSeconds: 0, bpm: 60 }];
    }
    if (["newUndoRecord", "add", "remove", "removeAll", "simplify"].includes(request.method)) setters += 1;
    return call(request);
  };
  for (const action of ["dry_run", "commit"]) {
    const result = await patch.patchCurves({ ...plan.apply.arguments, action });
    assert.equal(result.status, "failed");
    assert.equal(result.error.code, "STALE_CONTEXT");
    assert.equal(result.effects, "none");
  }
  assert.equal(tempoReads, 2);
  assert.equal(setters, 0);
  assert.equal(model.undoCount, 0);
  assert.deepEqual(model.automationPoints, before);
  model.host.call = call;
  assert.equal((await patch.patchCurves(plan.apply.arguments)).status, "dry_run");
});
