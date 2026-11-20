const Q = 705600;

// playback + mixer + timeAxis 模型：120 BPM 下 1 拍 = 0.5 秒。
export function createAuditionModel() {
  let nextHandle = 600;
  const handle = (type) => ({ __handle__: nextHandle++, __type__: type, __epoch__: 1 });
  const h = {
    project: handle("Project"),
    sv: handle("SV"),
    playback: handle("PlaybackControl"),
    timeAxis: handle("TimeAxis"),
    tracks: [handle("Track"), handle("Track"), handle("Track")],
    mixers: [handle("TrackMixer"), handle("TrackMixer"), handle("TrackMixer")],
  };
  const model = {
    handles: h,
    playhead: 12.5,
    status: "stopped",
    playbackCalls: [],
    solo: [false, true, false],
    muted: [false, false, false],
    failures: [],
    ignoreSetSolo: false,
    ignoreSeek: false,
    ignorePlaybackStart: false,
    ignoreStop: false,
    playStatus: "playing",
    advancePlayheadOnReadSeconds: 0,
    epoch: 1,
  };
  model.host = {
    epoch: () => model.epoch,
    roots: async () => ({ project: h.project, sv: h.sv, playback: h.playback }),
    free: async () => {},
    index: async () => null,
    call: async ({ handle: target, method, args = [] }) => {
      const failure = model.failures.find(
        (item) => item.method === method && item.remainingSkips-- <= 0
      );
      if (failure) {
        model.failures.splice(model.failures.indexOf(failure), 1);
        const error = new Error(failure.message ?? `injected failure for ${method}`);
        if (failure.code) error.code = failure.code;
        throw error;
      }
      const id = target?.__handle__;
      if (id === h.project.__handle__) {
        if (method === "getTimeAxis") return h.timeAxis;
        if (method === "getNumTracks") return 3;
        if (method === "getTrack") return h.tracks[args[0] - 1];
      }
      if (id === h.timeAxis.__handle__ && method === "getSecondsFromBlick") {
        return (args[0] / Q) * 0.5;
      }
      const trackIndex = h.tracks.findIndex((track) => track.__handle__ === id);
      if (trackIndex >= 0 && method === "getMixer") return h.mixers[trackIndex];
      const mixerIndex = h.mixers.findIndex((mixer) => mixer.__handle__ === id);
      if (mixerIndex >= 0) {
        if (method === "isSolo") return model.solo[mixerIndex];
        if (method === "setSolo") {
          if (!model.ignoreSetSolo) model.solo[mixerIndex] = args[0];
          return null;
        }
        if (method === "isMuted") return model.muted[mixerIndex];
      }
      if (id === h.playback.__handle__) {
        model.playbackCalls.push([method, ...args]);
        if (method === "getPlayhead") {
          if (model.status !== "stopped") {
            model.playhead += model.advancePlayheadOnReadSeconds;
          }
          return model.playhead;
        }
        if (method === "getStatus") return model.status;
        if (method === "seek") {
          if (!model.ignoreSeek) model.playhead = args[0];
          return null;
        }
        if (method === "play") {
          if (!model.ignorePlaybackStart) model.status = model.playStatus;
          return null;
        }
        if (method === "loop") {
          if (!model.ignorePlaybackStart) model.status = "looping";
          return null;
        }
        if (method === "stop") {
          if (!model.ignoreStop) model.status = "stopped";
          return null;
        }
      }
      throw new Error(`unsupported audition call ${id}.${method}`);
    },
  };
  return model;
}
