import { SnapshotService, SnapshotStore } from "../../server/dist/context/snapshot.js";
import { PhraseEditService } from "../../server/dist/domains/notes/phrase-edit.js";

const Q = 705600000;

export function createPhraseModel({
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
        if (method === "getVoice") return structuredClone(target.__handle__ === h.otherReference.__handle__ ? otherVoice : voice);
        if (method === "setVoice") {
          if (model.failSetVoiceOnce) {
            model.failSetVoiceOnce = false;
            const error = new Error("injected setVoice failure");
            error.code = "ARGUMENT_MISMATCH";
            throw error;
          }
          const updated = structuredClone(args[0]);
          if (quantizeVoice) updated.paramTension = Math.fround(updated.paramTension);
          if (target.__handle__ === h.otherReference.__handle__) otherVoice = updated;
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
        if (method === "getIndexInParent") return parentState ? parentState.notes.findIndex((note) => note.__handle__ === target.__handle__) + 1 : -1;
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

export function fullRequest(contextId, overrides = {}) {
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
