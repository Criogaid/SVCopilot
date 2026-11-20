import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync } from "node:fs";
import test from "node:test";
import { fileURLToPath } from "node:url";
import { SelectionService } from "../dist/context/selection.js";
import { AuditionService } from "../dist/domains/audition/audition.js";
import { VoiceProfileService } from "../dist/domains/voice/voice-profile.js";
import { DirectHostSession } from "../dist/host/direct/direct-session.js";
import { encodeLuaLiteral } from "../dist/host/direct/lua-literal.js";
import { listenFakeDirectHost } from "./helpers/fake-direct-host.mjs";

const lua = process.env.LUA_BIN || "lua";
const harness = fileURLToPath(new URL("./direct-lua-harness.lua", import.meta.url));
const fixture = readFileSync(new URL("./direct-ui-music-fixture.lua", import.meta.url), "utf8");
const luaAvailable = spawnSync(lua, ["-v"]).status === 0;
const options = { skip: luaAvailable ? false : "Lua 5.4 unavailable; set LUA_BIN" };

async function setup(t) {
  const ids = [];
  const trace = [];
  let state = {
    tracks: [{ uuid: "group-1", name: "Lead", solo: false }, { uuid: "group-2", name: "Backing", solo: true }],
    status: "stopped", playhead: 6, currentTrack: 1, selection: [1, 3], fileName: "fixture.svp", blicksPerSecond: 100,
  };
  let pid = 100;
  let changeBeforeCommit;
  let loseNextCommit = false;

  const offline = await listenFakeDirectHost(({ json }) => {
    switch (json.method) {
      case "initialize": return { result: { protocolVersion: "2025-06-18", capabilities: { tools: {} }, serverInfo: { name: "sv-mcp" } } };
      case "tools/list": return { result: { tools: [{ name: "sv_host_info" }, { name: "sv_eval" }] } };
      case "tools/call": break;
      default: assert.fail(`unexpected direct method ${json.method}`);
    }
    if (json.params.name === "sv_host_info") {
      return { result: { content: [{ type: "text", text: JSON.stringify({ pid, imageBase: "0x1000", productVersion: "2.3.0.0" }) }],
        isError: false, _meta: { "sv-mcp/luaExecuted": false } } };
    }
    assert.equal(json.params.name, "sv_eval");
    const { source } = json.params.arguments;
    if (source.includes("return uiWriteResult(")) {
      changeBeforeCommit?.(state);
      changeBeforeCommit = undefined;
    }
    const fixtureSource = `local state = ${encodeLuaLiteral(state)}\nstate.trace = {}\n`
      + `if state.selection["$sv"] == "array" then state.selection = {} end\n${fixture}`;
    const run = spawnSync(lua, [harness], {
      input: Buffer.concat([Buffer.from(`${Buffer.byteLength(source)}\n`), Buffer.from(source), Buffer.from(fixtureSource)]),
      encoding: "utf8",
    });
    assert.equal(run.status, 0, run.error?.message ?? run.stderr);
    const { result, state: next } = JSON.parse(run.stdout);
    trace.push(...next.trace);
    delete next.trace;
    state = next;
    ids.push(result.program);
    if (result.kind === "write" && loseNextCommit) {
      loseNextCommit = false;
      return { drop: true };
    }
    return { result: { content: [{ type: "text", text: JSON.stringify(result) }], isError: false, _meta: { "sv-mcp/luaExecuted": true } } };
  });
  const session = new DirectHostSession({ testEndpoint: offline.endpoint });
  t.after(async () => { await session.close(); await offline.close(); });
  return {
    session, ids, trace,
    state: () => state,
    reconnect: () => { pid++; },
    changeBeforeCommit: (change) => { changeBeforeCommit = change; },
    dropCommitReply: () => { loseNextCommit = true; },
  };
}

function audition(fixtureHost) {
  let timer;
  const service = new AuditionService(fixtureHost.session, {
    now: () => 1000,
    setTimeoutFn: (callback) => { timer = callback; return 1; },
    clearTimeoutFn: () => { timer = undefined; },
  });
  return { service, timer: () => timer };
}
const range = { fromBlick: 100, toBlick: 400, soloTrackIndices: [0] };

test("editor selection reads actual state after false and respects context and bounds", options, async (t) => {
  const host = await setup(t);
  const context = { epoch: 1, notes: [{ indexInGroup: 0 }], baseData: { group: { uuid: "group-1" } } };
  const snapshotService = { store: new Map([["fixture", context]]) };
  const service = new SelectionService(host.session, { snapshotService });
  const removed = await service.setSelection({ operation: "remove", contextId: "fixture", notes: [0] });
  assert.equal(removed.changed, true);
  assert.equal(removed.data.hostResults[0].hostReturn, false);
  assert.equal(removed.data.notes[0].lyrics, "啦");
  assert.deepEqual(host.ids, ["hostIdentityV1", "applySelectionV1"]);
  assert.deepEqual(removed.data.before.indexInGroup, [0, 2]);
  assert.deepEqual(removed.data.after.indexInGroup, [2]);
  assert.equal(removed.undo.recordCreated, false);
  assert.equal(removed.warnings[0].code, "HOST_RETURN_DISAGREES_WITH_READBACK");
  await assert.rejects(service.setSelection({ operation: "select", indexInGroup: [0, 3] }), { code: "NOTE_INDEX_OUT_OF_RANGE" });
  assert.deepEqual(host.state().selection, [3]);
  host.state().currentTrack = 2;
  await assert.rejects(service.setSelection({ operation: "add", contextId: "fixture", notes: [0] }), {
    code: "CURRENT_GROUP_MISMATCH", details: { expectedGroupUuid: "group-1", observedGroupUuid: "group-2" },
  });
  const callsBeforeClear = host.ids.length;
  const cleared = await service.setSelection({ operation: "clear" });
  assert.deepEqual(host.ids.slice(callsBeforeClear), ["hostIdentityV1", "applySelectionV1"]);
  assert.deepEqual(cleared.data.after.indexInGroup, []);
  assert.equal(cleared.data.hostResults[0].hostReturn, null);
  host.reconnect();
  await assert.rejects(service.setSelection({ operation: "add", contextId: "fixture", notes: [0] }), { code: "STALE_CONTEXT" });
  assert.deepEqual(host.trace, []);
});

test("voice profile preserves typed modes and clone verifies shared targets and undo boundaries", options, async (t) => {
  const host = await setup(t);
  const voice = new VoiceProfileService(host.session);
  host.state().tracks[1].instrumental = true;
  const profile = await voice.getProfile({ trackIndex: 0, groupIndex: 0 });
  assert.deepEqual(profile.data.groups[0].voice.vocalModeNames, ["Soft"]);
  assert.equal(profile.data.groups[0].voice.parameters.vocalModeParams.Soft, 0.3);
  assert.equal((await voice.getProfile({ trackIndex: 1 })).data.groups[0].voice, null);
  await assert.rejects(voice.getProfile({ trackIndex: 0, groupIndex: 1 }), { code: "GROUP_INDEX_OUT_OF_RANGE" });
  host.changeBeforeCommit((state) => { state.tracks[0].name = "Renamed"; });
  assert.equal((await voice.cloneTrackFromTemplate({ templateTrackIndex: 0 })).error.code, "STALE_CONTEXT");
  assert.deepEqual(host.trace, []);
  const callsBeforeClone = host.ids.length;
  const clone = await voice.cloneTrackFromTemplate({ templateTrackIndex: 0, name: "副本" });
  assert.deepEqual(host.ids.slice(callsBeforeClone), ["readVoiceV1", "commitCloneTrackV1"]);
  assert.equal(clone.ok, true);
  assert.equal(clone.data.name, "副本");
  assert.equal(clone.data.newTrackIndex, 2);
  assert.equal(clone.data.sharedTargetGroups[0].projectOccurrenceCount, 2);
  assert.equal(clone.data.isIsolatedEditableTarget, false);
  assert.deepEqual(host.trace, ["undo", "addTrack", "undo"]);
});

test("audition runs real fixed programs for loop, get, stop, and portable restore with user mixer drift", options, async (t) => {
  const host = await setup(t);
  const { service } = audition(host);
  const started = await service.start({ ...range, loop: true });
  assert.equal(started.data.perception, "human_only");
  assert.deepEqual(host.ids, ["hostIdentityV1", "readAuditionV1", "commitAuditionV1"]);
  assert.equal(started.data.playbackStatus, "looping");
  assert.equal(host.state().playhead, 1);
  assert.equal(host.state().loopEnd, 4);
  const { auditionId, recovery } = started.data;
  assert.equal((await service.get({ auditionId })).data.playbackStatus, "looping");
  host.state().tracks[0].solo = false;
  const stopped = await service.stop({ auditionId });
  assert.equal(stopped.status, "partially_restored");
  assert.equal(stopped.data.restoration[0].reason, "user_modified");
  assert.equal(host.state().playhead, 6);
  assert.deepEqual(host.trace, ["solo", "seek", "loop", "stop", "seek"]);

  host.reconnect();
  host.state().tracks[0].solo = true;
  const restored = await audition(host).service.restore({ recovery: JSON.parse(JSON.stringify(recovery)) });
  assert.equal(restored.ok, true);
  assert.equal(host.state().tracks[0].solo, false);
  assert.equal(host.state().status, "stopped");
  assert.equal(host.state().tracks[1].solo, true);
});

test("audition shares timer and stop write and honors stopped playback", options, async (t) => {
  const host = await setup(t);
  host.state().status = "playing";
  const { service, timer } = audition(host);
  const { data: { auditionId } } = await service.start({ ...range, autoStop: true });
  host.state().status = "stopped";
  const auto = timer()();
  const [ended, explicit] = await Promise.all([auto, service.stop({ auditionId })]);
  assert.equal(explicit.status, "stopped_by_user");
  assert.equal(ended.data.userStopPreserved, true);
  assert.equal(host.ids.filter((id) => id === "restoreAuditionV1").length, 1);
  assert.equal(host.state().status, "stopped");
});

test("audition guards target identity and epoch before mutations", options, async (t) => {
  const host = await setup(t);
  const { service, timer } = audition(host);
  const started = await service.start({ ...range, autoStop: true });
  const writes = host.trace.length;
  host.state().tracks.reverse();
  const ended = await timer()();
  assert.equal(ended.ok, false);
  assert.equal(host.trace.length, writes);
  const replay = await audition(host).service.restore({ recovery: started.data.recovery });
  assert.equal(replay.ok, false);
  assert.equal(host.trace.length, writes);
  host.state().tracks[0].uuid = host.state().tracks[1].uuid;
  await assert.rejects(audition(host).service.start(range), { code: "STALE_CONTEXT" });
  assert.equal(host.trace.length, writes);

  const other = await setup(t);
  const active = audition(other);
  await active.service.start({ ...range, autoStop: true });
  other.reconnect();
  assert.equal((await active.timer()()).ok, false);
  assert.equal(other.ids.includes("restoreAuditionV1"), false);
});

test("audition compensates in Lua on confirmed failure and never writes again after a lost start reply", options, async (t) => {
  const host = await setup(t);
  const { service, timer } = audition(host);
  host.state().fault = "solo-error";
  const failed = await service.start({ ...range, autoStop: true });
  assert.equal(failed.status, "rolled_back");
  assert.deepEqual(host.trace, ["solo", "solo", "stop", "seek"]);
  assert.equal(host.state().tracks[0].solo, false);
  assert.equal(timer(), undefined);
  delete host.state().fault;
  host.dropCommitReply();
  const unknown = await service.start({ ...range, autoStop: true });
  assert.equal(unknown.status, "outcome_unknown");
  assert.equal(timer(), undefined);
  assert.equal(host.ids.includes("restoreAuditionV1"), false);
  assert.equal(host.state().status, "playing");
});

test("failed stop keeps its recovery and does not seek or restore solo while playback is running", options, async (t) => {
  const host = await setup(t);
  const { service, timer } = audition(host);
  const started = await service.start({ ...range, autoStop: true });
  host.state().fault = "stop-noop";
  const before = host.trace.length;
  const result = await timer()();
  assert.equal(result.status, "restore_failed");
  assert.deepEqual(result.data.recovery, started.data.recovery);
  assert.deepEqual(host.trace.slice(before), ["stop"]);
  assert.equal((await service.get({ auditionId: started.data.auditionId })).status, "restore_failed");
  assert.deepEqual(host.trace.slice(before), ["stop"]);
});

test("direct recovery without a project witness never dispatches a write", options, async (t) => {
  const host = await setup(t);
  const { service } = audition(host);
  const outcome = await service.restore({
    recovery: { version: 1, savedPlayheadSeconds: 6, savedStatus: "stopped", mixerChanges: [] },
  });
  assert.equal(outcome.ok, false);
  assert.equal(outcome.error.code, "INVALID_ARGUMENTS");
  assert.deepEqual(host.ids, []);
});
