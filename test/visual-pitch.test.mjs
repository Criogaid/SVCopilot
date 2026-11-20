import assert from "node:assert/strict";
import test from "node:test";
import { editSelectedPitch } from "../server/dist/visual-pitch/edit.js";
import { openVisualPitchHost } from "./helpers/visual-pitch-host.mjs";

const near = (actual, expected) => assert.ok(Math.abs(actual - expected) < 1e-5, `${actual} ≈ ${expected}`);

test("a tail uses the last selected note in musical time and applies both reference offsets once", async (t) => {
  const f = await openVisualPitchHost();
  t.after(() => f.close());
  f.state.selectedNoteIndices = [3, 1];
  const existing = structuredClone(f.state.controls);
  const result = await editSelectedPitch(f.session, { gesture: "tail_fall", depthCents: 32, noteFraction: 0.5 }, "offline");
  assert.equal(result.target.indexInGroup, 2);
  assert.deepEqual(result.chart.notes.map((n) => n.indexInGroup), [0, 2]);
  assert.equal(result.target.midi, 64.15);
  assert.equal(result.current.fromBeat, 4);
  assert.equal(result.current.toBeat, 4.5);
  near(result.current.endCents, -32);
  const added = f.state.controls.find((c) => c.scriptData["svcopilot.controlId"] === result.controlId);
  assert.equal(added.position, 2.5 * f.state.quarter);
  near(added.pitch, 62.15);
  assert.deepEqual(f.state.controls.filter((c) => c !== added), existing);
});

test("successive relative edits measure the live tail and keep the unspecified dimension", async (t) => {
  const f = await openVisualPitchHost();
  t.after(() => f.close());
  const edit = (args) => editSelectedPitch(f.session, { gesture: "tail_fall", ...args }, "offline");
  const original = await edit({});
  const tail = f.state.controls.find((c) => c.scriptData["svcopilot.controlId"] === original.controlId);
  // 模拟两轮对话之间在钢琴卷帘中手动改变控件的跨度与深度。
  tail.points = [[-f.state.quarter, 0], [0, -0.8]];
  const shallow = await edit({ depthScale: 0.5 });
  assert.equal(shallow.operation, "update");
  assert.equal(shallow.controlId, original.controlId);
  assert.equal(shallow.current.fromBeat, 6);
  near(shallow.previous.endCents, -80);
  near(shallow.current.endCents, -40);

  const later = await edit({ spanScale: 0.5 });
  assert.equal(later.controlId, original.controlId);
  assert.equal(later.current.fromBeat, 6.5);
  near(later.current.endCents, -40);
  assert.equal(f.state.controls.length, 2);
  const head = await editSelectedPitch(f.session, { gesture: "onset_scoop" }, "offline");
  assert.deepEqual(head.chart.unchanged, [...original.chart.unchanged, later.chart.after]);
  assert.equal(head.target.indexInGroup, 0);
  near(head.current.startCents, -50);
  near(head.current.endCents, 0);
});

test("a request to halve a missing tail leaves external edits alone", async (t) => {
  const f = await openVisualPitchHost();
  t.after(() => f.close());
  const before = structuredClone(f.state.controls);
  await assert.rejects(editSelectedPitch(f.session, { gesture: "tail_fall", depthScale: 0.5 }, "offline"));
  assert.deepEqual(f.state.controls, before);
});
