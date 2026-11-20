// 两轨模型：track0 有 vocal + instrumental group；track 支持 clone/addTrack。
export function createVoiceModel() {
  let nextHandle = 700;
  const handle = (type) => ({ __handle__: nextHandle++, __type__: type, __epoch__: 1 });
  const h = { project: handle("Project"), sv: handle("SV") };
  const model = {
    handles: h,
    undoCount: 0,
    groupCountReads: 0,
    tracks: [],
    failOnAddTrack: false,
    addTrackHostIndexOverride: null,
  };
  const makeTrack = (name, groups) => {
    const trackHandle = handle("Track");
    const track = { handle: trackHandle, name, groups };
    model.tracks.push(track);
    return track;
  };
  const vocalRef = handle("NoteGroupReference");
  const instRef = handle("NoteGroupReference");
  // 模拟宿主 Track.clone 语义：group reference 是新对象，但仍指向同一个 NoteGroup target。
  const leadTarget = handle("NoteGroup");
  makeTrack("Lead", [
    {
      handle: vocalRef,
      instrumental: false,
      isMain: true,
      target: leadTarget,
      uuid: "lead-group",
      voice: {
        paramLoudness: 0,
        paramTension: 0.3,
        vocalModeParams: { Belt: 0.5, Airy: 0 },
      },
    },
    { handle: instRef, instrumental: true },
  ]);

  model.host = {
    epoch: () => 1,
    roots: async () => ({ project: h.project, sv: h.sv }),
    free: async () => {},
    index: async () => null,
    call: async ({ handle: target, method, args = [] }) => {
      const id = target?.__handle__;
      if (id === h.project.__handle__) {
        if (method === "getNumTracks") return model.tracks.length;
        if (method === "getTrack") return model.tracks[args[0] - 1].handle;
        if (method === "newUndoRecord") return ++model.undoCount;
        if (method === "addTrack") {
          if (model.failOnAddTrack) {
            const error = new Error("addTrack refused");
            error.code = "ARGUMENT_MISMATCH";
            throw error;
          }
          const clone = model.pendingClones.get(args[0].__handle__);
          model.tracks.push(clone);
          return model.addTrackHostIndexOverride ?? model.tracks.length;
        }
      }
      const track = model.tracks.find((item) => item.handle.__handle__ === id)
        ?? model.pendingClones?.get(id);
      if (track) {
        if (method === "getName") return track.name;
        if (method === "setName") {
          track.name = args[0];
          return null;
        }
        if (method === "getNumGroups") {
          model.groupCountReads += 1;
          return track.groups.length;
        }
        if (method === "getGroupReference") return track.groups[args[0] - 1].handle;
        if (method === "clone") {
          model.pendingClones = model.pendingClones ?? new Map();
          const cloneHandle = handle("Track");
          const clone = {
            handle: cloneHandle,
            name: track.name,
            groups: track.groups.map((group) => ({ ...group, handle: handle("NoteGroupReference") })),
          };
          model.pendingClones.set(cloneHandle.__handle__, clone);
          return cloneHandle;
        }
      }
      for (const item of model.tracks) {
        const group = item.groups.find((candidate) => candidate.handle.__handle__ === id);
        if (group) {
          if (method === "isInstrumental") return group.instrumental;
          if (method === "isMain") return group.isMain ?? false;
          if (method === "getVoice") return group.voice;
          if (method === "getTarget") return group.target;
        }
        const byTarget = item.groups.find(
          (candidate) => candidate.target?.__handle__ === id
        );
        if (byTarget && method === "getUUID") return byTarget.uuid;
      }
      throw new Error(`unsupported voice call ${id}.${method}`);
    },
  };
  return model;
}
