import assert from "node:assert/strict";
import test from "node:test";

import { VoiceProfileService } from "../server/dist/domains/voice/voice-profile.js";

import { createVoiceModel } from "./helpers/voice-profile-host.mjs";

function createService(model) {
  return new VoiceProfileService(
    { withExclusive: (task) => task(model.host) },
    { now: () => 1000 }
  );
}

test("sv_get_voice_profile reports parameters and explicit unobservability", async () => {
  const model = createVoiceModel();
  const service = createService(model);
  const result = await service.getProfile({ trackIndex: 0 });

  assert.equal(result.ok, true);
  assert.equal(result.data.trackName, "Lead");
  assert.equal(result.data.groups.length, 2);
  const vocal = result.data.groups[0];
  assert.equal(vocal.voice.identityStatus, "unobservable");
  assert.deepEqual(vocal.voice.vocalModeNames, ["Belt", "Airy"]);
  assert.equal(vocal.voice.parameters.paramTension, 0.3);
  assert.equal(result.data.groups[1].instrumental, true);
  assert.equal(result.data.capabilities.singerIdentity, "unobservable");
  assert.equal(model.groupCountReads, 1);
});

test("sv_get_voice_profile normalizes an empty typed Lua table as no vocal modes", async () => {
  const model = createVoiceModel();
  model.tracks[0].groups[0].voice.vocalModeParams = {
    $sv: "table",
    shape: "unknown",
    entries: [],
  };

  const result = await createService(model).getProfile({ trackIndex: 0, groupIndex: 0 });
  const voice = result.data.groups[0].voice;
  assert.deepEqual(voice.parameters.vocalModeParams, {});
  assert.deepEqual(voice.vocalModeNames, []);
});

test("sv_get_voice_profile validates indices", async () => {
  const model = createVoiceModel();
  const service = createService(model);
  await assert.rejects(
    service.getProfile({ trackIndex: 5 }),
    (error) => error.code === "TRACK_INDEX_OUT_OF_RANGE"
  );
  await assert.rejects(
    service.getProfile({ trackIndex: 0, groupIndex: 9 }),
    (error) => error.code === "GROUP_INDEX_OUT_OF_RANGE"
  );
});

test("sv_clone_track_from_template clones, renames, and verifies", async () => {
  const model = createVoiceModel();
  const service = createService(model);
  const result = await service.cloneTrackFromTemplate({
    templateTrackIndex: 0,
    name: "Harmony 1",
  });

  assert.equal(result.ok, true);
  assert.equal(result.status, "succeeded");
  assert.equal(result.data.newTrackIndex, 1);
  assert.equal(result.data.trackCountAfter, 2);
  assert.equal(result.data.name, "Harmony 1");
  assert.equal(result.data.groupCount, 2);
  assert.equal(result.data.identityPreservation, "host_opaque");
  // 克隆轨的 reference 仍指向模板的同一 NoteGroup：如实报告"非隔离可编辑目标"，
  // 而不是让调用方误以为它是安全的和声/替代 take 沙箱（黑盒审计 F-03）。
  assert.equal(result.data.isIsolatedEditableTarget, false);
  assert.deepEqual(result.data.sharedTargetGroups, [
    {
      groupIndex: 0,
      targetGroupUuid: "lead-group",
      projectOccurrenceCount: 2,
      sharedOutsideClone: true,
    },
  ]);
  assert.ok(result.warnings.some((warning) => warning.code === "CLONE_SHARES_NOTE_GROUPS"));
  assert.equal(model.tracks[1].name, "Harmony 1");
  assert.equal(model.undoCount, 2);
  assert.equal(result.undo.expectedUserUndoSteps, 1);
});

test("sv_clone_track_from_template reports partial on addTrack failure", async () => {
  const model = createVoiceModel();
  model.failOnAddTrack = true;
  const service = createService(model);
  const result = await service.cloneTrackFromTemplate({ templateTrackIndex: 0 });

  assert.equal(result.ok, false);
  assert.equal(result.status, "partial");
  assert.equal(result.effects, "may_remain");
  assert.equal(result.error.code, "ARGUMENT_MISMATCH");
  assert.equal(model.tracks.length, 1);
});

test("sv_clone_track_from_template rejects an invalid addTrack index after the write", async () => {
  const model = createVoiceModel();
  model.addTrackHostIndexOverride = 0;
  const service = createService(model);
  const result = await service.cloneTrackFromTemplate({ templateTrackIndex: 0 });

  assert.equal(result.ok, false);
  assert.equal(result.status, "partial");
  assert.equal(result.effects, "may_remain");
  assert.equal(result.error.code, "HOST_CALL_FAILED");
  assert.equal(
    result.error.message,
    "Project.addTrack returned an invalid native 1-based index: 0"
  );
  assert.equal(result.data.newTrackIndex, null);
  assert.equal(model.tracks.length, 2);
  assert.equal(model.undoCount, 2);
});
