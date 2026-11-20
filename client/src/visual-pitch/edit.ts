import { isDeepStrictEqual } from "node:util";
import { extractOwnedValues, pitchDefinitionMatches } from "../domains/pitch/pitch-control.js";
import { capturePitchEdit } from "../domains/pitch/pitch-control-capture.js";
import type { DirectHostSession } from "../host/direct/direct-session.js";
import { pitchScriptMap, type PitchControlFact } from "../host/direct/pitch-control-programs.js";
import { isCaptureError } from "../host/direct/read-captures.js";
import type { PitchChart, PitchChartPoint } from "./chart.js";
import { CENTS_PER_SEMITONE, GESTURES, notePitch, planGesture, type GestureRequest } from "./gesture.js";

function describeShape(points: readonly PitchChartPoint[], noteMidi: number) {
  const first = points[0], last = points.at(-1);
  if (!first || !last) throw new Error("手势控件缺少可读回的曲线点。");
  return {
    fromBeat: first.beat, toBeat: last.beat,
    startCents: (first.midi - noteMidi) * CENTS_PER_SEMITONE,
    endCents: (last.midi - noteMidi) * CENTS_PER_SEMITONE,
  };
}

export async function editSelectedPitch(
  session: DirectHostSession, input: GestureRequest, source: PitchChart["source"], ownedGroupUuid?: string,
) {
  return session.withExclusive(async (lease) => {
    const before = await lease.read("readSelectedPitchV1", {});
    if (isCaptureError(before.data)) throw new Error(before.data.error.message);
    const { path, quarterBlick, facts } = before.data;
    if (ownedGroupUuid && facts.group.targetGroupUuid !== ownedGroupUuid) throw new Error("专用演示工程的选区已改变。");
    const plan = planGesture(facts.notes, facts.controls, input);
    const report = await lease.commit("commitPitchControlsV1", {
      ...facts, path, project: before.project, allowShared: false, writes: [plan.write],
    });
    if (report.status !== "verified") throw new Error(`${report.status} · ${report.error.message}`);

    // 重新定位并读取同批音符和整组控件，图像与数字说明都来自这次采集。
    try {
      const after = await capturePitchEdit(lease, before.epoch, {
        path, expectedUuid: facts.group.targetGroupUuid, indices: facts.notes.map((note) => note.indexInGroup),
      });
      const current = after.data;
      const matching = current.controls.filter((control) =>
        extractOwnedValues(pitchScriptMap(control.scriptData))?.controlId === plan.controlId);
      const control = matching[0];
      if (matching.length !== 1 || !control || !pitchDefinitionMatches(plan.definition, control)) {
        throw new Error("未能唯一读回刚才写入的控件。");
      }
      const unchanged = current.controls.filter((row) => row !== control);
      if (!isDeepStrictEqual(current.notes, facts.notes) || !isDeepStrictEqual(current.group, facts.group)
        || !isDeepStrictEqual(unchanged, facts.controls.filter((_, i) => i !== plan.previousIndex))) {
        throw new Error("两次读取之间，音符、引用或其他控件发生了变化。");
      }

      const beat = (blick: number) => (blick + current.group.timeOffsetBlick) / quarterBlick;
      const midi = (pitch: number) => pitch + current.group.pitchOffsetSemitone;
      const knots = (row: PitchControlFact): PitchChartPoint[] => row.kind === "point"
        ? [{ beat: beat(row.positionBlick), midi: midi(row.pitchSemitone) }]
        : row.points.map((p) => ({
          beat: beat(row.positionBlick + p.timeFromAnchorBlick),
          midi: midi(row.pitchSemitone + p.pitchFromAnchorSemitone),
        }));
      const notes = current.notes.map((n) => ({
        indexInGroup: n.indexInGroup, fromBeat: beat(n.onsetBlick), toBeat: beat(n.onsetBlick + n.durationBlick),
        midi: midi(notePitch(n)),
      })).sort((a, b) => a.fromBeat - b.fromBeat || a.indexInGroup - b.indexInGroup);
      const target = notes.find((n) => n.indexInGroup === plan.note.indexInGroup);
      if (!target) throw new Error("选区中找不到刚才的目标音符。");
      const prior = facts.controls[plan.previousIndex];
      const beforePoints = prior ? knots(prior) : [];
      const afterPoints = knots(control);
      const shape = describeShape(afterPoints, target.midi);
      const previous = prior ? describeShape(beforePoints, target.midi) : null;
      const ordinal = notes.indexOf(target) + 1;
      const fmt = (n: number) => Number(n.toFixed(4));
      const delta = (v: ReturnType<typeof describeShape>) => input.gesture === "tail_fall"
        ? `${fmt(v.fromBeat)}–${fmt(v.toBeat)} 拍，末端 ${fmt(v.endCents)} 音分`
        : `${fmt(v.fromBeat)}–${fmt(v.toBeat)} 拍，从 ${fmt(v.startCents)} 音分升至 ${fmt(v.endCents)} 音分`;
      const title = `${GESTURES[input.gesture].label} · 选区第 ${ordinal} 个音`;
      const summary = previous ? `改前 ${delta(previous)}。改后 ${delta(shape)}。` : `音符范围 ${fmt(target.fromBeat)}–${fmt(target.toBeat)} 拍。控件 ${delta(shape)}。`;
      const firstBeat = notes[0].fromBeat;
      const lastBeat = Math.max(...notes.map((n) => n.toBeat));
      const chart: PitchChart = {
        source, title, summary, notes, targetIndex: target.indexInGroup, before: beforePoints, after: afterPoints,
        unchanged: unchanged.map(knots).filter((series) =>
          series.length && series[0].beat <= lastBeat && series[series.length - 1].beat >= firstBeat),
      };
      return { gesture: input.gesture, operation: plan.write.op, controlId: plan.controlId, target, selectedOrdinal: ordinal,
        previous, current: shape, verifiedNotes: notes.length, preservedControls: unchanged.length, chart };
    } catch (error) {
      throw new Error(`写入已完成，独立读回未能生成对照图。${error instanceof Error ? error.message : String(error)}`);
    }
  });
}
