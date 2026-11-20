import assert from "node:assert/strict";
import { visualPhrase } from "./visual-pitch-phrase.mjs";

export async function acceptMusic(client, fixture, receipt) {
  async function call(tool, operation, args, phase, verify, status = "succeeded") {
    receipt.pending = { tool, operation, phase };
    await fixture.check();
    const reply = await client.callTool({ name: tool, arguments: { operation, arguments: args } });
    const result = reply.structuredContent;
    assert.ok(!reply.isError && result?.status === status,
      `${tool}/${operation} (${phase})：${JSON.stringify(result?.error ?? result?.status ?? reply.content)}`);
    const evidence = verify(result.data, result);
    receipt.verified.push({ ...receipt.pending, status, evidence });
    delete receipt.pending;
    return result.data;
  }
  const group = { trackIndex: 0, groupIndex: 1 };
  const noteCount = visualPhrase.notes.length;
  const selected = visualPhrase.selectedNativeIndices.map((index) => index - 1).sort((a, b) => a - b);
  const originalLyrics = visualPhrase.notes.map(() => "la");
  const expectedLyrics = ["あ", "い", "う", "え"];
  const groupRead = (phase, lyrics) => call("sv_read", "snapshot", { scope: { kind: "group", ...group }, include: ["notes"] }, phase,
    (data) => {
      assert.deepEqual(data.tracks.map((track) => [track.index, track.groups.map((item) => [item.index, item.uuid])]),
        [[group.trackIndex, [[group.groupIndex, fixture.uuid]]]]);
      assert.deepEqual(data.notes.map((note) => note.lyrics), lyrics);
      return { lyrics: data.notes.map((note) => note.lyrics) };
    });
  const rangeRead = (phase, count) => call("sv_read", "snapshot_range", {
    scope: { kind: "range", trackIndices: [group.trackIndex], from: { bar: 1 }, to: { bar: 3 } }, include: ["notes"],
  }, phase, (data) => {
    assert.equal(data.trackCount, 1);
    assert.ok(Number.isSafeInteger(data.timebase.quarterBlick) && data.timebase.quarterBlick > 0);
    assert.deepEqual(data.notes.map((note, index) => [note.trackIndex, note.groupIndex, note.groupUuid, note.indexInGroup]),
      Array.from({ length: count }, (_, index) => [group.trackIndex, group.groupIndex, fixture.uuid, index]));
    assert.ok(data.contextId);
    return { noteCount: data.notes.length, quarterBlick: data.timebase.quarterBlick };
  });
  const verified = (_data, result) => {
    assert.equal(result.effects, "verified");
    assert.equal(result.verification?.passed, true);
    return { effects: result.effects, passed: result.verification.passed };
  };
  const preview = (_data, result) => {
    assert.equal(result.effects, "none");
    return { effects: result.effects };
  };

  const selection = await call("sv_read", "snapshot", { scope: { kind: "selection" }, include: ["notes"] }, "before", (data) => {
    assert.equal(data.group.uuid, fixture.uuid);
    assert.deepEqual(data.notes.map((note) => note.indexInGroup).sort((a, b) => a - b), selected);
    return { selected };
  });
  await call("sv_edit", "set_selection", { operation: "select", contextId: selection.contextId, notes: [selected[0]] }, "replace", (data) => {
    assert.deepEqual([...data.before.indexInGroup].sort((a, b) => a - b), selected);
    assert.deepEqual(data.after.indexInGroup, [selected[0]]);
    return { before: data.before.indexInGroup, after: data.after.indexInGroup };
  });
  await call("sv_read", "snapshot", { scope: { kind: "selection" }, include: ["notes"] }, "selection_readback", (data) => {
    assert.equal(data.group.uuid, fixture.uuid);
    assert.deepEqual(data.notes.map((note) => note.indexInGroup), [selected[0]]);
    return { selected: [selected[0]] };
  });

  const range = await rangeRead("initial", noteCount);
  const plan = await call("sv_plan", "align_lyrics", { contextId: range.contextId, occurrence: 0, lyrics: expectedLyrics.join(""), language: "japanese" },
    "plan", (data, result) => {
      assert.equal(result.occurrence.targetGroupUuid, fixture.uuid);
      assert.equal(data.summary.changedCount, noteCount);
      assert.equal(data.apply.tool, "sv_patch_notes");
      assert.ok(data.apply.arguments.planRef);
      return { changedNotes: data.summary.changedCount, apply: data.apply.tool };
    }, "planned");
  const patch = { planRef: plan.apply.arguments.planRef, waitFor: "none" };
  await call("sv_edit", "patch_notes", { ...patch, action: "dry_run" }, "preview", preview, "dry_run");
  await groupRead("note_preview_readback", originalLyrics);
  await call("sv_edit", "patch_notes", { ...patch, action: "commit" }, "commit", verified);
  await groupRead("note_commit_readback", expectedLyrics);

  const quarter = range.timebase.quarterBlick;
  const curve = { parameter: "pitchDelta", range: { fromBlick: 0, toBlick: quarter, coordinate: "local" } };
  const target = { ...group, expectedGroupUuid: fixture.uuid };
  const point = { blick: quarter / 2, value: 5 };
  const curves = [{ ...curve, mode: "replace", points: [{ blick: 0, value: 0 }, point, { blick: quarter, value: 0 }] }];
  const readCurve = (phase, value) => call("sv_read", "get_parameter_curve", { target, ...curve }, phase, (data) => {
    assert.equal(data.group.uuid, fixture.uuid);
    const observed = data.points.find((entry) => entry.localBlick === point.blick)?.value ?? null;
    assert.equal(observed, value);
    return { midpointValue: observed };
  });
  await call("sv_edit", "patch_parameter_curves", { target, curves, action: "dry_run" }, "preview", preview, "dry_run");
  await readCurve("curve_preview_readback", null);
  await call("sv_edit", "patch_parameter_curves", { target, curves, action: "commit" }, "commit", verified);
  await readCurve("curve_commit_readback", point.value);

  const current = await groupRead("structure_target", expectedLyrics);
  const structure = { contextId: current.contextId, operations: [{ op: "insert", note: {
    onsetBlick: 5 * quarter, durationBlick: quarter / 4, pitch: 63, lyrics: "お",
  } }], waitFor: "none" };
  await call("sv_edit", "restructure_notes", { ...structure, action: "dry_run" }, "preview", preview, "dry_run");
  await call("sv_edit", "restructure_notes", { ...structure, action: "commit" }, "commit", verified);
  const withInsert = [...expectedLyrics, "お"];
  await groupRead("structure_commit_readback", withInsert);

  const phraseRange = await rangeRead("phrase_target", withInsert.length);
  const phrase = { target: { contextId: phraseRange.contextId, occurrence: 0, expectedGroupUuid: fixture.uuid },
    notePatches: [{ note: withInsert.length - 1, expected: { lyrics: "お" }, set: { lyrics: "か" } }], waitFor: "none" };
  await call("sv_edit", "edit_phrase", { ...phrase, action: "dry_run" }, "preview", preview, "dry_run");
  await call("sv_edit", "edit_phrase", { ...phrase, action: "commit" }, "commit", verified);
  await groupRead("phrase_commit_readback", [...expectedLyrics, "か"]);

  await call("sv_read", "get_voice_profile", group, "read", (data) => {
    assert.equal(data.trackIndex, group.trackIndex);
    assert.equal(data.groups.length, 1);
    assert.equal(data.groups[0].index, group.groupIndex);
    assert.equal(data.groups[0].instrumental, false);
    const { voice } = data.groups[0];
    assert.equal(voice.identityStatus, "unobservable");
    assert.ok(Object.hasOwn(voice, "parameters") && Array.isArray(voice.vocalModeNames));
    return { trackIndex: data.trackIndex, groupIndex: data.groups[0].index, parametersObserved: voice.parameters !== null };
  });

  const first = range.notes[0];
  const playback = { fromBlick: first.absoluteOnsetBlick, toBlick: first.absoluteEndBlick,
    soloTrackIndices: [group.trackIndex], loop: true };
  const start = (phase) => call("sv_audition", "start", playback, phase, (data) => {
    assert.ok(data.auditionId && data.recovery?.project);
    assert.equal(data.playbackStatus, "looping");
    assert.equal(data.perception, "human_only");
    return { playbackStatus: data.playbackStatus, perception: data.perception };
  });
  const restored = (data) => {
    assert.equal(data.terminal, true);
    assert.equal(data.playbackStopped, true);
    assert.equal(data.playheadRestored, true);
    assert.deepEqual(data.restoration.map((item) => [item.trackIndex, item.restored]), [[group.trackIndex, true]]);
    return { playbackStatus: data.playbackStatus, playheadRestored: data.playheadRestored, soloRestored: true };
  };
  const firstAudition = await start("start_for_stop");
  await call("sv_audition", "get", { auditionId: firstAudition.auditionId }, "observe_loop", (data) => {
    assert.equal(data.playbackStatus, "looping");
    assert.equal(data.terminal, false);
    assert.ok(Number.isFinite(data.playheadSeconds));
    return { playbackStatus: data.playbackStatus, playheadSeconds: data.playheadSeconds };
  });
  await call("sv_audition", "stop", { auditionId: firstAudition.auditionId }, "stop_and_restore", restored);
  const secondAudition = await start("start_for_restore");
  await call("sv_audition", "restore", { recovery: secondAudition.recovery }, "restore_active", restored);
}
