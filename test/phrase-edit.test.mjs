import { SnapshotService, SnapshotStore } from "../server/dist/context/snapshot.js";
import assert from "node:assert/strict";
import test from "node:test";

import { PhraseEditService } from "../server/dist/domains/notes/phrase-edit.js";
import { NotePatchService } from "../server/dist/domains/notes/note-patch.js";
import { NoteStructureService } from "../server/dist/domains/notes/note-structure.js";
import { encodeToolResult } from "../server/dist/mcp/mcp-result-encoder.js";

const Q = 705600000;

function createPhraseModel({
  shared = false,
  quantizeVoice = false,
  failProcessing = false,
  capturedNoteCount = null,
  noteCount = 2,
} = {}) {
  let nextHandle = 1_000;
  let cloneCount = 0;
  const states = new Map();
  const make = (type, state = {}) => {
    const handle = { __handle__: nextHandle++, __type__: type, __epoch__: 1 };
    states.set(handle.__handle__, { type, ...state });
    return handle;
  };
  const h = {
    project: make("Project"),
    sv: make("SV"),
    track: make("Track"),
    reference: make("NoteGroupReference"),
    otherReference: make("NoteGroupReference"),
  };
  const definitions = {
    loudness: { typeName: "loudness", displayName: "Loudness", range: [-24, 24], defaultValue: 0 },
  };

  const createNote = (data) => make("Note", { data: { attributes: {}, ...data }, parent: null });
  const createAutomation = (parameter, points) =>
    make("Automation", { parameter, points: points.map((point) => [...point]) });
  const createGroup = (uuid, notes, automationPoints = { loudness: [[0, 0]] }) => {
    const group = make("NoteGroup", {
      uuid,
      name: "Phrase",
      notes: [],
      automations: Object.fromEntries(
        Object.entries(automationPoints).map(([parameter, points]) => [
          parameter,
          createAutomation(parameter, points),
        ])
      ),
    });
    const groupState = states.get(group.__handle__);
    groupState.notes = notes.map((data) => {
      const note = createNote(data);
      states.get(note.__handle__).parent = group;
      return note;
    });
    return group;
  };
  const initialNotes = [
    {
      onsetBlick: 0,
      durationBlick: Q,
      pitch: 60,
      lyrics: "when",
      phonemesOverride: "w eh n",
      languageOverride: "english",
      detuneCents: 0,
      attributes: { rapAccent: 0 },
    },
    {
      onsetBlick: Q,
      durationBlick: Q,
      pitch: 62,
      lyrics: "I",
      phonemesOverride: "ay",
      languageOverride: "english",
      detuneCents: 0,
      attributes: { rapAccent: 0 },
    },
  ];
  for (let index = initialNotes.length; index < noteCount; index += 1) {
    initialNotes.push({
      onsetBlick: index * Q,
      durationBlick: Q,
      pitch: 60 + (index % 12),
      lyrics: `note-${index}`,
      phonemesOverride: "",
      languageOverride: "english",
      detuneCents: 0,
      attributes: {},
    });
  }
  const originalGroup = createGroup("phrase-original", initialNotes);
  let currentTarget = originalGroup;
  let voice = {
    paramTension: 0.2,
    paramBreathiness: 0,
    vocalModeParams: { Clear: 0.1 },
  };
  let otherVoice = structuredClone(voice);
  const model = {
    h,
    states,
    originalGroup,
    undoCount: 0,
    failSetVoiceOnce: false,
    corruptCurveAfterCommit: false,
    commitStarted: false,
    setTargetCalls: 0,
    shared,
    get currentTarget() {
      return currentTarget;
    },
    get voice() {
      return voice;
    },
    get otherVoice() {
      return otherVoice;
    },
    get cloneCount() {
      return cloneCount;
    },
  };

  const cloneNote = (source) => {
    const sourceState = states.get(source.__handle__);
    return createNote(structuredClone(sourceState.data));
  };
  const cloneGroup = (source) => {
    const sourceState = states.get(source.__handle__);
    const automationPoints = Object.fromEntries(
      Object.entries(sourceState.automations).map(([parameter, automation]) => [
        parameter,
        states.get(automation.__handle__).points,
      ])
    );
    return createGroup(
      `phrase-clone-${++cloneCount}`,
      sourceState.notes.map((note) => structuredClone(states.get(note.__handle__).data)),
      automationPoints
    );
  };
  const sortGroupNotes = (groupState) => {
    groupState.notes.sort(
      (left, right) =>
        states.get(left.__handle__).data.onsetBlick - states.get(right.__handle__).data.onsetBlick
    );
  };

  model.host = {
    epoch: () => 1,
    roots: async () => ({ project: h.project, sv: h.sv }),
    index: async () => null,
    free: async () => {},
    call: async ({ handle: target, method, args = [] }) => {
      const state = states.get((target ?? h.sv).__handle__);
      if (!state) throw new Error(`unknown phrase handle ${target?.__handle__}`);
      if (state.type === "Project") {
        if (method === "getNumTracks") return 1;
        if (method === "getTrack") return h.track;
        if (method === "newUndoRecord") {
          model.commitStarted = true;
          return ++model.undoCount;
        }
      }
      if (state.type === "Track") {
        if (method === "getNumGroups") return model.shared ? 2 : 1;
        if (method === "getGroupReference") return args[0] === 2 ? h.otherReference : h.reference;
      }
      if (state.type === "NoteGroupReference") {
        if (method === "isInstrumental") return false;
        if (method === "getTarget") return currentTarget;
        if (method === "setTarget") {
          model.setTargetCalls += 1;
          throw new Error("target is immutable once assigned");
        }
        if (method === "getVoice") return structuredClone(target === h.otherReference ? otherVoice : voice);
        if (method === "setVoice") {
          if (model.failSetVoiceOnce) {
            model.failSetVoiceOnce = false;
            const error = new Error("injected setVoice failure");
            error.code = "ARGUMENT_MISMATCH";
            throw error;
          }
          const updated = structuredClone(args[0]);
          if (quantizeVoice) updated.paramTension = Math.fround(updated.paramTension);
          if (target === h.otherReference) otherVoice = updated;
          else voice = updated;
          return null;
        }
        if (method === "getTimeOffset" || method === "getOnset") return 4 * Q;
      }
      if (state.type === "SV") {
        if (method === "getPhonemesForGroup") {
          if (failProcessing) {
            const error = new Error("injected processing observation failure");
            error.code = "HOST_CALL_FAILED";
            throw error;
          }
          return ["w eh n", "ay"];
        }
        if (method === "create") return createNote({
          onsetBlick: 0,
          durationBlick: Q,
          pitch: 60,
          lyrics: "",
          phonemesOverride: "",
          languageOverride: "",
          detuneCents: 0,
          attributes: {},
        });
      }
      if (state.type === "NoteGroup") {
        if (method === "getUUID") return state.uuid;
        if (method === "getNumNotes") return state.notes.length;
        if (method === "getNote") return state.notes[args[0] - 1] ?? null;
        if (method === "clone") return cloneGroup(target);
        if (method === "getParameter") return state.automations[args[0]] ?? null;
        if (method === "addNote") {
          states.get(args[0].__handle__).parent = target;
          state.notes.push(args[0]);
          sortGroupNotes(state);
          return state.notes.indexOf(args[0]) + 1;
        }
        if (method === "removeNote") {
          const [removed] = state.notes.splice(args[0] - 1, 1);
          if (removed) states.get(removed.__handle__).parent = null;
          return Boolean(removed);
        }
      }
      if (state.type === "Note") {
        const data = state.data;
        const parentState = state.parent ? states.get(state.parent.__handle__) : null;
        if (method === "getIndexInParent") return parentState ? parentState.notes.indexOf(target) + 1 : -1;
        const getters = {
          getOnset: data.onsetBlick,
          getDuration: data.durationBlick,
          getPitch: data.pitch,
          getLyrics: data.lyrics,
          getPhonemes: data.phonemesOverride,
          getLanguageOverride: data.languageOverride,
          getDetune: data.detuneCents,
          getAttributes: structuredClone(data.attributes),
        };
        if (Object.hasOwn(getters, method)) return getters[method];
        if (method === "clone") return cloneNote(target);
        if (method === "setTimeRange") {
          data.onsetBlick = args[0];
          data.durationBlick = args[1];
          if (parentState) sortGroupNotes(parentState);
          return null;
        }
        const setters = {
          setOnset: "onsetBlick",
          setDuration: "durationBlick",
          setPitch: "pitch",
          setLyrics: "lyrics",
          setPhonemes: "phonemesOverride",
          setLanguageOverride: "languageOverride",
          setDetune: "detuneCents",
          setAttributes: "attributes",
        };
        if (setters[method]) {
          if (method === "setAttributes") {
            data.attributes = { ...data.attributes, ...structuredClone(args[0]) };
          } else {
            data[setters[method]] = structuredClone(args[0]);
          }
          if (method === "setOnset" && parentState) sortGroupNotes(parentState);
          return null;
        }
      }
      if (state.type === "Automation") {
        const definition = definitions[state.parameter];
        if (method === "getDefinition") return structuredClone(definition);
        if (method === "getType") return state.parameter;
        if (method === "getInterpolationMethod") return "Linear";
        if (method === "getAllPoints") {
          const originalAutomation = states.get(originalGroup.__handle__).automations[state.parameter];
          if (
            model.corruptCurveAfterCommit &&
            model.commitStarted &&
            target.__handle__ === originalAutomation.__handle__
          ) {
            model.corruptCurveAfterCommit = false;
            return [[0, -9]];
          }
          return state.points.map((point) => [...point]);
        }
        if (method === "get") {
          return state.points.find(([blick]) => blick === args[0])?.[1] ?? definition.defaultValue;
        }
        if (method === "remove") {
          state.points = state.points.filter(([blick]) => blick < args[0] || blick > args[1]);
          return true;
        }
        if (method === "add") {
          const existing = state.points.find(([blick]) => blick === args[0]);
          if (existing) existing[1] = args[1];
          else state.points.push([args[0], args[1]]);
          state.points.sort((left, right) => left[0] - right[0]);
          return true;
        }
        if (method === "simplify") return true;
      }
      throw new Error(`unsupported phrase call ${state.type}.${method}`);
    },
  };

  const store = new SnapshotStore({ now: () => 1000 });
  const originalState = states.get(originalGroup.__handle__);
  const fingerprints = originalState.notes.map((note, index) => {
    const data = states.get(note.__handle__).data;
    return {
      indexInGroup: index,
      ...structuredClone(data),
      attributes: undefined,
    };
  });
  for (const fingerprint of fingerprints) delete fingerprint.attributes;
  const capturedFingerprints =
    capturedNoteCount === null ? fingerprints : fingerprints.slice(0, capturedNoteCount);
  const stored = store.create({
    epoch: 1,
    context: {
      kind: "range",
      quarterBlick: Q,
      meterMarks: [{ position: 0, positionBlick: 0, numerator: 4, denominator: 4 }],
      occurrences: [
        {
          occurrence: 0,
          trackIndex: 0,
          groupIndex: 0,
          targetGroupUuid: "phrase-original",
          timeOffsetBlick: 4 * Q,
          sharedTargetOccurrences: shared ? [0, 1] : [0],
          noteFingerprints: capturedFingerprints,
        },
      ],
    },
  });
  const contextId = stored.contextId;
  const snapshotService = new SnapshotService(
    { withExclusive: (task) => task(model.host) }, { store, now: () => 1000 }
  );
  const service = new PhraseEditService(
    { withExclusive: (task) => task(model.host) },
    snapshotService,
    { now: () => 1_000 }
  );
  return { model, service, contextId, fingerprints, snapshotService };
}

function fullRequest(contextId, overrides = {}) {
  return {
    target: { contextId, occurrence: 0, expectedGroupUuid: "phrase-original" },
    notePatches: [
      {
        note: 0,
        expected: { lyrics: "when" },
        set: { lyrics: "where", pitch: 61, attributes: { rapAccent: 0.5 } },
      },
    ],
    structureOperations: [
      { op: "split", noteIndex: 1, atBlick: Q + Q / 2, secondLyrics: "-" },
    ],
    curves: [
      {
        parameter: "loudness",
        mode: "replace",
        range: { coordinate: "local", fromBlick: 0, toBlick: 2 * Q },
        points: [
          { anchor: { note: 0, position: "onset" }, value: 2 },
        ],
      },
    ],
    voicePatch: { paramTension: 0.4, vocalModeParams: { Clear: 0.5 } },
    waitFor: "none",
    action: "commit",
    ...overrides,
  };
}

test("sv_edit_phrase models a combined dry-run without project mutations", async () => {
  const { model, service, contextId } = createPhraseModel();
  const result = await service.edit(fullRequest(contextId, { action: "dry_run" }));
  assert.equal(result.ok, true);
  assert.equal(result.status, "dry_run");
  assert.equal(result.effects, "none");
  assert.equal(model.currentTarget, model.originalGroup);
  assert.equal(model.undoCount, 0);
  assert.equal(model.voice.paramTension, 0.2);
  assert.equal(result.changes.notePatches.changedNotes, 1);
  assert.equal(result.changes.structure.finalNoteCount, 3);
  assert.equal(result.changes.curves[0].verified, null);
  assert.equal(result.preflightMode, "live_structural_model");
  assert.equal(model.cloneCount, 0);
});

test("sv_edit_phrase returns no_change without creating an empty Undo", async () => {
  const { model, service, contextId } = createPhraseModel({ capturedNoteCount: 1 });
  const result = await service.edit({
    action: "commit",
    target: { contextId, occurrence: 0 },
    curves: [
      {
        parameter: "loudness",
        mode: "replace",
        range: { fromBlick: 0, toBlick: Q },
        points: [{ blick: 0, value: 0 }],
      },
    ],
  });

  assert.equal(result.ok, true);
  assert.equal(result.status, "no_change");
  assert.equal(result.effects, "none");
  assert.equal(result.undo.expectedUserUndoSteps, 0);
  assert.equal(model.undoCount, 0);
  assert.equal(result.preflightMode, "live_non_structural");
  assert.equal(result.verification.phase, "live_preflight");
  assert.equal(result.changes.structure.countScope, "target_group");
  assert.equal(result.changes.structure.initialNoteCount, 2);
  assert.equal(result.changes.structure.finalNoteCount, 2);
  assert.equal(result.changes.finalNoteCount, 2);
  assert.equal(model.cloneCount, 0);
});

test("sv_edit_phrase plans note and curve changes without cloning the full group", async () => {
  const { model, service, contextId } = createPhraseModel({ noteCount: 373 });
  const result = await service.edit({
    action: "dry_run",
    target: { contextId, occurrence: 0, expectedGroupUuid: "phrase-original" },
    notePatches: [{ note: 0, expected: { lyrics: "when" }, set: { lyrics: "where" } }],
    curves: [
      {
        parameter: "loudness",
        mode: "replace",
        range: { fromBlick: 0, toBlick: Q },
        points: [{ blick: 0, value: 2 }],
      },
    ],
  });

  assert.equal(result.ok, true, JSON.stringify(result));
  assert.equal(result.status, "dry_run");
  assert.equal(result.preflightMode, "live_non_structural");
  assert.equal(result.changes.notePatches.changedNotes, 1);
  assert.equal(result.changes.curves.length, 1);
  assert.equal(model.cloneCount, 0);
  const original = model.states.get(model.originalGroup.__handle__).notes[0];
  assert.equal(model.states.get(original.__handle__).data.lyrics, "when");
  assert.equal(model.undoCount, 0);
});

test("sv_edit_phrase models all structural dry-run operations without cloning a fully captured group", async () => {
  const fast = createPhraseModel({ noteCount: 373 });
  const structureOperations = [
    {
      op: "insert",
      note: {
        onsetBlick: 50 * Q + Q / 2,
        durationBlick: Q / 4,
        pitch: 67,
        lyrics: "new",
      },
    },
    { op: "delete", noteIndex: 372 },
    { op: "split", noteIndex: 100, atBlick: 100 * Q + Q / 2, secondLyrics: "-" },
    { op: "merge", notes: [200, 201], lyricsJoin: "concat" },
  ];
  const result = await fast.service.edit({
    action: "dry_run",
    target: { contextId: fast.contextId, occurrence: 0 },
    structureOperations,
  });

  assert.equal(result.ok, true, JSON.stringify(result));
  assert.equal(result.status, "dry_run");
  assert.equal(result.preflightMode, "live_structural_model");
  assert.equal(result.verification.phase, "live_preflight");
  assert.equal(result.changes.structure.initialNoteCount, 373);
  assert.equal(result.changes.structure.finalNoteCount, 373);
  assert.deepEqual(
    result.changes.structure.operations.map((operation) => operation.op),
    ["insert", "delete", "split", "merge"]
  );
  assert.equal(fast.model.cloneCount, 0);
  assert.equal(fast.model.states.get(fast.model.originalGroup.__handle__).notes.length, 373);
  assert.equal(fast.model.undoCount, 0);

  const detached = createPhraseModel({ noteCount: 373 });
  const detachedResult = await detached.service.edit({
    action: "dry_run",
    target: { contextId: detached.contextId, occurrence: 0 },
    structureOperations,
    curves: [
      {
        parameter: "loudness",
        mode: "replace",
        range: { fromBlick: 0, toBlick: Q },
        points: [{ blick: 0, value: 0 }],
        simplifyThreshold: 0.1,
      },
    ],
  });
  assert.equal(detachedResult.ok, true, JSON.stringify(detachedResult));
  assert.equal(detachedResult.preflightMode, "detached_note_group");
  assert.equal(detached.model.cloneCount, 2);
  assert.deepEqual(result.changes.structure, detachedResult.changes.structure);
});

test("sv_edit_phrase keeps partial structural captures on the detached host preflight", async () => {
  const fixture = createPhraseModel({ noteCount: 373, capturedNoteCount: 12 });
  const result = await fixture.service.edit({
    action: "dry_run",
    target: { contextId: fixture.contextId, occurrence: 0 },
    structureOperations: [
      { op: "split", noteIndex: 1, atBlick: Q + Q / 2, secondLyrics: "-" },
    ],
  });

  assert.equal(result.ok, true, JSON.stringify(result));
  assert.equal(result.preflightMode, "detached_note_group");
  assert.equal(fixture.model.cloneCount, 2);
  assert.equal(fixture.model.undoCount, 0);
});

test("sv_edit_phrase keeps simplify on detached preflight because its effect is host-defined", async () => {
  const { model, service, contextId } = createPhraseModel();
  const result = await service.edit({
    action: "commit",
    target: { contextId, occurrence: 0 },
    curves: [
      {
        parameter: "loudness",
        mode: "replace",
        range: { fromBlick: 0, toBlick: Q },
        points: [{ blick: 0, value: 0 }],
        simplifyThreshold: 0.1,
      },
    ],
  });

  assert.equal(result.ok, true, JSON.stringify(result));
  assert.equal(result.status, "no_change");
  assert.equal(result.preflightMode, "detached_note_group");
  assert.equal(model.cloneCount, 2);
  assert.equal(model.undoCount, 0);
});

test("sv_edit_phrase commits note, structure, curve, and voice changes in one Undo", async () => {
  const { model, service, contextId, snapshotService } = createPhraseModel({ shared: true });
  const result = await service.edit(
    fullRequest(contextId, {
      target: { contextId, occurrence: 0, allowSharedTargetMutation: true },
    })
  );
  assert.equal(result.ok, true);
  assert.equal(result.status, "succeeded");
  assert.equal(result.undo.expectedUserUndoSteps, 1);
  assert.equal(model.undoCount, 2);
  assert.equal(model.currentTarget, model.originalGroup);
  assert.equal(model.setTargetCalls, 0);
  const targetState = model.states.get(model.currentTarget.__handle__);
  assert.equal(targetState.notes.length, 3);
  assert.equal(model.states.get(targetState.notes[0].__handle__).data.lyrics, "where");
  assert.equal(model.states.get(targetState.notes[0].__handle__).data.attributes.rapAccent, 0.5);
  const curve = model.states.get(targetState.automations.loudness.__handle__);
  assert.deepEqual(curve.points, [[0, 2]]);
  assert.equal(model.voice.paramTension, 0.4);
  assert.equal(model.voice.vocalModeParams.Clear, 0.5);
  assert.equal(result.target.targetSemantics, "shared_target_mutated_with_confirmation");
  assert.equal(result.preflightMode, "detached_note_group");
  assert.equal(model.cloneCount, 2);
  assert.equal(snapshotService.store.reasonFor(contextId), "invalidated_by_mutation");
});

test("sv_edit_phrase keeps note bindings stable when an onset patch reorders notes", async () => {
  const { model, service, contextId } = createPhraseModel();
  const result = await service.edit({
    action: "commit",
    target: { contextId, occurrence: 0, expectedGroupUuid: "phrase-original" },
    notePatches: [
      {
        note: 0,
        expected: { lyrics: "when" },
        set: { onsetBlick: 2 * Q },
      },
    ],
    structureOperations: [{ op: "delete", noteIndex: 1 }],
  });

  assert.equal(result.ok, true, JSON.stringify(result));
  const group = model.states.get(model.currentTarget.__handle__);
  assert.equal(group.notes.length, 1);
  const remaining = model.states.get(group.notes[0].__handle__).data;
  assert.equal(remaining.lyrics, "when");
  assert.equal(remaining.onsetBlick, 2 * Q);
});

test("sv_edit_phrase validates merge adjacency after earlier structure operations", async () => {
  const { model, service, contextId } = createPhraseModel();
  const request = {
    target: { contextId, occurrence: 0 },
    structureOperations: [
      {
        op: "insert",
        note: { onsetBlick: Q / 2, durationBlick: Q / 4, pitch: 61, lyrics: "new" },
      },
      {
        op: "merge",
        notes: [0, 1],
        lyricsJoin: "concat",
      },
    ],
  };

  const preview = await service.edit({ ...request, action: "dry_run" });
  assert.equal(preview.ok, false);
  assert.equal(preview.error.code, "INVALID_ARGUMENTS");
  assert.equal(preview.effects, "none");
  assert.equal(model.cloneCount, 0);
  assert.equal(model.undoCount, 0);

  const result = await service.edit({ ...request, action: "commit" });

  assert.equal(result.ok, false);
  assert.equal(result.error.code, "INVALID_ARGUMENTS");
  assert.equal(result.effects, "none");
  assert.equal(model.undoCount, 0);
});

test("sv_edit_phrase rejects an unknown lyricsJoin before touching the host", async () => {
  const { model, service, contextId } = createPhraseModel();
  const result = await service.edit({
    action: "dry_run",
    target: { contextId, occurrence: 0 },
    structureOperations: [{ op: "merge", notes: [0, 1], lyricsJoin: "typo" }],
  });

  assert.equal(result.ok, false);
  assert.equal(result.status, "failed");
  assert.equal(result.effects, "none");
  assert.equal(result.error.code, "INVALID_ARGUMENTS");
  assert.equal(
    result.error.message,
    'structureOperations[0].lyricsJoin must be "first" or "concat"'
  );
  assert.equal(model.cloneCount, 0);
  assert.equal(model.undoCount, 0);
});

test("sv_edit_phrase accepts float32 voice read-back and rejects scalar type mismatches", async () => {
  const quantized = createPhraseModel({ quantizeVoice: true });
  const succeeded = await quantized.service.edit({
    action: "commit",
    target: { contextId: quantized.contextId, occurrence: 0 },
    voicePatch: { paramTension: 0.3 },
  });
  assert.equal(succeeded.ok, true, JSON.stringify(succeeded));
  assert.equal(succeeded.verification.evidence.voicePassed, true);
  assert.equal(succeeded.verification.phase, "commit_readback");
  assert.equal(succeeded.verification.evidence.expectedNoteCount, 2);
  assert.equal(succeeded.verification.evidence.observedNoteCount, 2);
  assert.equal(succeeded.preflightMode, "live_non_structural");
  assert.equal(succeeded.target.targetSemantics, "occurrence_voice_mutated");
  assert.equal(quantized.model.cloneCount, 0);

  const invalid = createPhraseModel();
  const rejected = await invalid.service.edit({
    action: "commit",
    target: { contextId: invalid.contextId, occurrence: 0 },
    voicePatch: { paramTension: "high" },
  });
  assert.equal(rejected.ok, false);
  assert.equal(rejected.error.code, "INVALID_ARGUMENTS");
  assert.equal(invalid.model.undoCount, 0);
});

test("sv_edit_phrase voice-only commit skips shared-target scanning and detached clones", async () => {
  const shared = createPhraseModel({ shared: true });
  const otherReference = shared.snapshotService.store.create({ epoch: 1, context: {
    kind: "range", occurrences: [{ targetGroupUuid: "phrase-original", trackIndex: 0, groupIndex: 1 }],
  } });
  const result = await shared.service.edit({
    action: "commit",
    target: { contextId: shared.contextId, occurrence: 0 },
    voicePatch: { paramTension: 0.4 },
  });

  assert.equal(result.ok, true, JSON.stringify(result));
  assert.equal(result.target.targetSemantics, "occurrence_voice_mutated");
  assert.equal(result.target.knownTargetOccurrenceCount, 2);
  assert.deepEqual(result.target.projectTargetOccurrences, []);
  assert.equal(shared.model.cloneCount, 0);
  assert.equal(shared.model.undoCount, 2);
  assert.equal(shared.snapshotService.store.reasonFor(shared.contextId), "invalidated_by_mutation");
  assert.ok(shared.snapshotService.store.get(otherReference.contextId));
});

test("sv_edit_phrase fast curve and voice path rolls journals back without a clone", async () => {
  const fixture = createPhraseModel();
  fixture.model.failSetVoiceOnce = true;
  const result = await fixture.service.edit({
    action: "commit",
    target: { contextId: fixture.contextId, occurrence: 0 },
    curves: [
      {
        parameter: "loudness",
        mode: "replace",
        range: { fromBlick: 0, toBlick: Q },
        points: [{ blick: 0, value: 2 }],
      },
    ],
    voicePatch: { paramTension: 0.4 },
  });

  assert.equal(result.ok, false);
  assert.equal(result.status, "rolled_back");
  assert.equal(result.rollback.verified, true);
  assert.equal(fixture.model.cloneCount, 0);
  assert.equal(fixture.model.voice.paramTension, 0.2);
  const group = fixture.model.states.get(fixture.model.originalGroup.__handle__);
  assert.deepEqual(fixture.model.states.get(group.automations.loudness.__handle__).points, [[0, 0]]);
});

test("sv_edit_phrase does not roll back a verified commit when processing observation fails", async () => {
  const { model, service, contextId } = createPhraseModel({ failProcessing: true });
  const result = await service.edit({
    action: "commit",
    target: { contextId, occurrence: 0 },
    notePatches: [{ note: 0, set: { lyrics: "where" } }],
    waitFor: "phonemes",
  });

  assert.equal(result.ok, true);
  assert.equal(result.status, "succeeded");
  assert.equal(result.effects, "verified");
  assert.equal(result.processing.status, "observation_failed");
  assert.equal(result.processing.error.code, "HOST_CALL_FAILED");
  assert.equal(model.undoCount, 2);
  const target = model.states.get(model.currentTarget.__handle__);
  assert.equal(model.states.get(target.notes[0].__handle__).data.lyrics, "where");
});

test("sv_edit_phrase requires confirmation before mutating a shared project target", async () => {
  const { model, service, contextId } = createPhraseModel({ shared: true });
  const preview = await service.edit(
    fullRequest(contextId, { action: "dry_run" })
  );
  assert.equal(preview.ok, true);
  assert.ok(preview.warnings.some((warning) => warning.code === "SHARED_TARGET_DRY_RUN"));
  assert.equal(model.undoCount, 0);

  const result = await service.edit(fullRequest(contextId));
  assert.equal(result.ok, false);
  assert.equal(result.error.code, "SHARED_TARGET_REQUIRES_CONFIRMATION");
  assert.equal(result.effects, "none");
  assert.equal(model.undoCount, 0);
  assert.equal(model.setTargetCalls, 0);
});

test("sv_edit_phrase restores original target and voice when commit fails", async () => {
  const { model, service, contextId } = createPhraseModel();
  model.failSetVoiceOnce = true;
  const result = await service.edit(fullRequest(contextId));
  assert.equal(result.ok, false);
  assert.equal(result.status, "rolled_back");
  assert.equal(result.effects, "reverted");
  assert.equal(result.rollback.verified, true);
  assert.equal(model.currentTarget, model.originalGroup);
  assert.equal(model.voice.paramTension, 0.2);
  assert.equal(model.undoCount, 2);
});

test("sv_edit_phrase reports atomicity none and leaves partial effects when atomic is false", async () => {
  const { model, service, contextId } = createPhraseModel();
  model.failSetVoiceOnce = true;
  const result = await service.edit(
    fullRequest(contextId, { atomic: false })
  );

  assert.equal(result.ok, false);
  assert.equal(result.status, "partial");
  assert.equal(result.atomicity, "none");
  assert.equal(result.rollback.attempted, false);
  const target = model.states.get(model.currentTarget.__handle__);
  assert.equal(model.states.get(target.notes[0].__handle__).data.lyrics, "where");
});

test("sv_edit_phrase rolls back when committed curve read-back differs from the detached plan", async () => {
  const { model, service, contextId } = createPhraseModel();
  model.corruptCurveAfterCommit = true;
  const result = await service.edit(fullRequest(contextId));
  assert.equal(result.ok, false);
  assert.equal(result.error.code, "POSTCONDITION_FAILED");
  assert.equal(result.status, "rolled_back");
  assert.equal(result.rollback.verified, true);
  assert.equal(model.currentTarget, model.originalGroup);
});

test("sv_edit_phrase rejects overlapping or duplicate note edits before host access", async () => {
  const { model, service, contextId } = createPhraseModel();
  const note = 0;
  const overlapping = await service.edit({
    action: "commit",
    target: { contextId, occurrence: 0 },
    notePatches: [{ note, set: { lyrics: "where" } }],
    structureOperations: [{ op: "delete", noteIndex: note }],
  });
  assert.equal(overlapping.error.code, "OVERLAPPING_NOTE_EDIT");
  assert.equal(model.undoCount, 0);

  const duplicate = await service.edit({
    action: "commit",
    target: { contextId, occurrence: 0 },
    notePatches: [
      { note, set: { lyrics: "where" } },
      { note, set: { pitch: 61 } },
    ],
  });
  assert.equal(duplicate.error.code, "DUPLICATE_NOTE_INDEX");
  assert.equal(model.undoCount, 0);
});

test("sv_edit_phrase rejects stale range fingerprints before Undo or live mutation", async () => {
  const { model, service, contextId } = createPhraseModel();
  const originalState = model.states.get(model.originalGroup.__handle__);
  model.states.get(originalState.notes[0].__handle__).data.pitch = 65;
  const result = await service.edit(fullRequest(contextId));
  assert.equal(result.ok, false);
  assert.equal(result.error.code, "STALE_CONTEXT");
  assert.equal(result.effects, "none");
  assert.equal(model.currentTarget, model.originalGroup);
  assert.equal(model.undoCount, 0);
});

test("sv_edit_phrase rejects unobservable voice fields without project effects", async () => {
  const { model, service, contextId } = createPhraseModel();
  const result = await service.edit({
    action: "commit",
    target: { contextId, occurrence: 0 },
    voicePatch: { singerName: "Not Observable" },
  });
  assert.equal(result.ok, false);
  assert.equal(result.error.code, "UNKNOWN_VOICE_PARAMETER");
  assert.equal(model.currentTarget, model.originalGroup);
  assert.equal(model.undoCount, 0);
});

test("sv_edit_phrase plans attributes without replaying typed sentinels through a dry-run setter", async () => {
  const { model, service, contextId } = createPhraseModel();
  const originalState = model.states.get(model.originalGroup.__handle__);
  model.states.get(originalState.notes[0].__handle__).data.attributes.tF0Offset = {
    $sv: "number",
    value: "nan",
  };
  const writes = [];
  const originalCall = model.host.call;
  model.host.call = async (request) => {
    if (request.method === "setAttributes") writes.push(structuredClone(request.args[0]));
    return originalCall(request);
  };

  const result = await service.edit({
    target: { contextId, occurrence: 0, expectedGroupUuid: "phrase-original" },
    notePatches: [
      {
        note: 0,
        set: { attributes: { rapAccent: 0.5 } },
      },
    ],
    structureOperations: [],
    curves: [],
    waitFor: "none",
    action: "dry_run",
  });

  assert.equal(result.ok, true, JSON.stringify(result));
  assert.deepEqual(writes, []);
  assert.equal(result.changes.notePatches.changedNotes, 1);
});

function groupNoteData(model) {
  return model.states.get(model.originalGroup.__handle__).notes.map(
    (note) => structuredClone(model.states.get(note.__handle__).data)
  );
}

function directNoteService(fixture, Service) {
  return new Service({ withExclusive: (task) => task(fixture.model.host) }, fixture.snapshotService);
}

test("direct and mixed note edits share all field semantics without changing reference voice scope", async () => {
  const direct = createPhraseModel({ shared: true });
  const mixed = createPhraseModel({ shared: true });
  const voiceOnly = createPhraseModel({ shared: true });
  const patches = [{ note: 0, set: {
    lyrics: "new", phonemesOverride: "", languageOverride: "japanese", pitch: 67,
    onsetBlick: 2 * Q, durationBlick: Q / 2, detuneCents: 3.25, attributes: { rapAccent: 0.6 },
  } }];
  const voicePatch = { paramTension: 0.4, vocalModeParams: { Clear: 0.5 } };
  for (const fixture of [direct, mixed]) {
    const note = fixture.model.states.get(fixture.model.originalGroup.__handle__).notes[0];
    fixture.model.states.get(note.__handle__).data.attributes.tF0Offset = { $sv: "number", value: "nan" };
  }
  const directResult = await directNoteService(direct, NotePatchService).patchNotes({
    contextId: direct.contextId, occurrence: 0, action: "commit", waitFor: "none",
    allowSharedTargetMutation: true, patches,
  });
  const mixedResult = await mixed.service.edit({
    target: { contextId: mixed.contextId, occurrence: 0, allowSharedTargetMutation: true },
    action: "commit", notePatches: patches, voicePatch,
  });
  const voiceResult = await voiceOnly.service.edit({
    target: { contextId: voiceOnly.contextId, occurrence: 0 }, action: "commit", voicePatch,
  });
  for (const result of [directResult, mixedResult, voiceResult]) {
    assert.equal(result.status, "succeeded", JSON.stringify(result));
    assert.equal(result.verification.passed, true);
    assert.equal(result.undo.expectedUserUndoSteps, 1);
  }
  assert.deepEqual(groupNoteData(mixed.model), groupNoteData(direct.model));
  assert.equal(groupNoteData(mixed.model)[1].lyrics, "new");
  assert.deepEqual(groupNoteData(mixed.model)[1].attributes, {
    rapAccent: 0.6, tF0Offset: { $sv: "number", value: "nan" },
  });
  assert.deepEqual(mixed.model.voice, voiceOnly.model.voice);
  assert.deepEqual(mixed.model.otherVoice, direct.model.otherVoice);
  assert.deepEqual(voiceOnly.model.otherVoice, direct.model.otherVoice);
  assert.equal(direct.model.voice.paramTension, 0.2);
  assert.equal(mixed.model.setTargetCalls, 0);
});

for (const optionalFields of [{}, { lyrics: "new", phonemesOverride: "n uw", languageOverride: "english" }]) {
  test(`direct and mixed structure preserve insert defaults, split cloning, deletion and merge (${Object.keys(optionalFields).length} optional fields)`, async () => {
    const direct = createPhraseModel({ noteCount: 6 });
    const mixed = createPhraseModel({ noteCount: 6 });
    const operations = [
      { op: "insert", note: { onsetBlick: Q / 2, durationBlick: Q / 4, pitch: 67, ...optionalFields } },
      { op: "delete", noteIndex: 5 },
      { op: "split", noteIndex: 1, atBlick: Q + Q / 2 },
      { op: "merge", notes: [3, 2], lyricsJoin: "concat" },
    ];
    const directResult = await directNoteService(direct, NoteStructureService).restructureNotes({
      contextId: direct.contextId, occurrence: 0, action: "commit", waitFor: "none", operations,
    });
    const mixedResult = await mixed.service.edit({
      target: { contextId: mixed.contextId, occurrence: 0 }, action: "commit",
      structureOperations: operations, voicePatch: { paramTension: 0.4 },
    });
    for (const result of [directResult, mixedResult]) {
      assert.equal(result.status, "succeeded", JSON.stringify(result));
      assert.equal(result.verification.passed, true);
      assert.equal(result.undo.expectedUserUndoSteps, 1);
    }
    assert.deepEqual(groupNoteData(mixed.model), groupNoteData(direct.model));
    const notes = groupNoteData(mixed.model);
    assert.equal(notes.length, 6);
    assert.equal(notes[3].lyrics, "-");
    assert.equal(notes[3].phonemesOverride, "ay");
    assert.deepEqual(notes[3].attributes, { rapAccent: 0 });
    assert.equal(notes[4].lyrics, "note-2note-3");
    assert.equal(notes[4].durationBlick, 2 * Q);
    assert.equal(mixed.model.voice.paramTension, 0.4);
    assert.equal(direct.model.voice.paramTension, 0.2);
  });
}

test("mixed insert retains phrase-only detune and attributes fields", async () => {
  const fixture = createPhraseModel();
  const result = await fixture.service.edit({
    target: { contextId: fixture.contextId, occurrence: 0 }, action: "commit",
    structureOperations: [{ op: "insert", note: {
      onsetBlick: 2 * Q, durationBlick: Q, pitch: 65, detuneCents: 2.5, attributes: { rapAccent: 0.7 },
    } }],
  });
  assert.equal(result.status, "succeeded", JSON.stringify(result));
  assert.equal(result.undo.expectedUserUndoSteps, 1);
  assert.equal(groupNoteData(fixture.model)[2].detuneCents, 2.5);
  assert.deepEqual(groupNoteData(fixture.model)[2].attributes, { rapAccent: 0.7 });
});

test("direct and mixed field validators reject invalid values before host access", async () => {
  const invalidSets = [
    { lyrics: null }, { phonemesOverride: false }, { languageOverride: 2 },
    { pitch: 128 }, { pitch: 60.5 }, { onsetBlick: -1 }, { durationBlick: 0 },
    { detuneCents: Infinity }, { attributes: {} }, { unsupported: 1 },
  ];
  for (const set of invalidSets) {
    const direct = createPhraseModel();
    const mixed = createPhraseModel();
    let calls = 0;
    for (const fixture of [direct, mixed]) {
      fixture.model.host.call = async () => { calls += 1; throw new Error("validation must precede host access"); };
    }
    const code = Object.hasOwn(set, "unsupported") ? "UNKNOWN_FIELD" : "INVALID_ARGUMENTS";
    await assert.rejects(directNoteService(direct, NotePatchService).patchNotes({
      contextId: direct.contextId, action: "commit", patches: [{ note: 0, set }],
    }), { code });
    const result = await mixed.service.edit({
      target: { contextId: mixed.contextId, occurrence: 0 }, action: "commit", notePatches: [{ note: 0, set }],
    });
    assert.equal(result.error.code, code);
    assert.equal(result.effects, "none");
    assert.equal(calls, 0);
  }
});

test("direct and mixed edits preserve their distinct attribute expected matching", async () => {
  const direct = createPhraseModel();
  const mixed = createPhraseModel();
  const patches = [{ note: 0, expected: { attributes: {} }, set: { lyrics: "new" } }];
  const directResult = await directNoteService(direct, NotePatchService).patchNotes({
    contextId: direct.contextId, occurrence: 0, action: "dry_run", patches,
  });
  const mixedResult = await mixed.service.edit({
    target: { contextId: mixed.contextId, occurrence: 0 }, action: "dry_run", notePatches: patches,
  });
  assert.equal(directResult.status, "dry_run");
  assert.equal(mixedResult.error.code, "EXPECTED_MISMATCH");
  assert.equal(direct.model.undoCount, 0);
  assert.equal(mixed.model.undoCount, 0);
});

for (const failureCode of ["ARGUMENT_MISMATCH", "HOST_TIMEOUT"]) {
  test(`direct and mixed split preserve rollback and unknown outcomes after addNote (${failureCode})`, async () => {
    for (const mode of ["direct", "mixed"]) {
      const fixture = createPhraseModel();
      const before = groupNoteData(fixture.model);
      const sibling = fixture.snapshotService.store.create({ epoch: 1, context: {
        kind: "range", occurrences: [{ targetGroupUuid: "phrase-original", trackIndex: 0, groupIndex: 1 }],
      } });
      const originalCall = fixture.model.host.call;
      let adds = 0;
      fixture.model.host.call = async (request) => {
        if (request.method === "addNote" && request.handle === fixture.model.originalGroup) {
          adds += 1;
          if (adds === 1) {
            assert.equal(fixture.snapshotService.store.reasonFor(sibling.contextId), "invalidated_by_mutation");
            if (failureCode === "HOST_TIMEOUT") await originalCall(request);
            throw Object.assign(new Error("injected add failure"), { code: failureCode });
          }
        }
        return originalCall(request);
      };
      const operations = [{ op: "split", noteIndex: 1, atBlick: Q + Q / 2 }];
      const result = mode === "direct"
        ? await directNoteService(fixture, NoteStructureService).restructureNotes({
          contextId: fixture.contextId, occurrence: 0, action: "commit", waitFor: "none", operations,
        })
        : await fixture.service.edit({
          target: { contextId: fixture.contextId, occurrence: 0 }, action: "commit", structureOperations: operations,
        });
      assert.equal(result.status, failureCode === "HOST_TIMEOUT" ? "outcome_unknown" : "rolled_back", JSON.stringify(result));
      assert.equal(result.effects, failureCode === "HOST_TIMEOUT" ? "unknown" : "reverted");
      assert.equal(result.rollback.attempted, failureCode !== "HOST_TIMEOUT");
      assert.equal(result.undo.expectedUserUndoSteps, 1);
      assert.equal(fixture.snapshotService.store.reasonFor(fixture.contextId), "invalidated_by_mutation");
      assert.equal(fixture.snapshotService.store.reasonFor(sibling.contextId), "invalidated_by_mutation");
      if (failureCode === "HOST_TIMEOUT") {
        assert.equal(adds, 1);
        assert.equal(groupNoteData(fixture.model).length, 3);
        const encoded = encodeToolResult(result).structuredContent;
        assert.notEqual(encoded.retryable, true);
        assert.notEqual(encoded.error.retryable, true);
      } else {
        assert.equal(result.rollback.verified, true);
        assert.deepEqual(groupNoteData(fixture.model), before);
      }
    }
  });
}

test("detached insert failure never attaches an incompletely configured note", async () => {
  for (const mode of ["direct", "mixed"]) {
    const fixture = createPhraseModel();
    const before = groupNoteData(fixture.model);
    const originalCall = fixture.model.host.call;
    let adds = 0;
    fixture.model.host.call = async (request) => {
      if (request.method === "addNote") adds += 1;
      if (request.method === "setPitch") throw Object.assign(new Error("detached setter failed"), { code: "ARGUMENT_MISMATCH" });
      return originalCall(request);
    };
    const operations = [{ op: "insert", note: { onsetBlick: 2 * Q, durationBlick: Q, pitch: 65 } }];
    const result = mode === "direct"
      ? await directNoteService(fixture, NoteStructureService).restructureNotes({
        contextId: fixture.contextId, occurrence: 0, action: "commit", waitFor: "none", operations,
      })
      : await fixture.service.edit({
        target: { contextId: fixture.contextId, occurrence: 0 }, action: "commit", structureOperations: operations,
      });
    assert.equal(result.ok, false);
    assert.equal(result.status, mode === "direct" ? "rolled_back" : "failed");
    assert.equal(fixture.model.undoCount, mode === "direct" ? 2 : 0);
    assert.equal(adds, 0);
    assert.deepEqual(groupNoteData(fixture.model), before);
  }
});
