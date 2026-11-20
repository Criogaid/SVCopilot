import { randomUUID } from "node:crypto";
import { extractOwnedValues, OWNERSHIP, type PitchDefinition } from "../domains/pitch/pitch-control.js";
import { newPitchControlWrite, pitchScriptMap, type PitchControlFact, type PitchWrite } from "../host/direct/pitch-control-programs.js";
import type { CapturedNote } from "../host/direct/read-captures.js";

export const GESTURES = {
  tail_fall: { label: "尾音下滑", fraction: 0.25, depthCents: 40 },
  onset_scoop: { label: "起音上滑", fraction: 0.2, depthCents: 50 },
} as const;
export const CENTS_PER_SEMITONE = 100;
const EASE_SEGMENTS = 4;
export type Gesture = keyof typeof GESTURES;
export type GestureRequest = {
  gesture: Gesture;
  depthCents?: number;
  noteFraction?: number;
  depthScale?: number;
  spanScale?: number;
};

export function notePitch(note: CapturedNote) {
  return note.pitch + note.detuneCents / CENTS_PER_SEMITONE;
}

type Curve = Extract<PitchDefinition, { kind: "curve" }>;
type Plan = {
  note: CapturedNote;
  controlId: string;
  previousIndex: number;
  definition: Curve;
  write: PitchWrite;
};

/** 以音符边缘为锚点。细改时直接从上一次宿主读回的点恢复跨度和深度。 */
export function planGesture(notes: CapturedNote[], controls: PitchControlFact[], request: GestureRequest): Plan {
  const tail = request.gesture === "tail_fall";
  const ordered = notes.toSorted((a, b) => a.onsetBlick - b.onsetBlick || a.indexInGroup - b.indexInGroup);
  const note = tail ? ordered.at(-1) : ordered[0];
  if (!note || note.durationBlick < 1) throw new Error("请在钢琴卷帘中选择有时长的音符。");

  const anchor = tail ? note.onsetBlick + note.durationBlick : note.onsetBlick;
  const generator = `visual_pitch/${request.gesture}/${note.onsetBlick}/${note.pitch}`;
  const matches = controls.flatMap((control, index) => {
    const tags = extractOwnedValues(pitchScriptMap(control.scriptData));
    return control.kind === "curve" && control.positionBlick === anchor && tags?.owner === OWNERSHIP.ownerValue
      && tags.generator === generator && tags.controlId ? [{ index, id: tags.controlId, control }] : [];
  });
  if (matches.length > 1) throw new Error("目标音符有多个相同标记的手势，请先在编辑器中保留一个。");
  const prior = matches[0];
  if (!prior && (request.spanScale !== undefined || request.depthScale !== undefined)) {
    throw new Error("先在同一目标音符上创建手势，再按比例调整。");
  }

  let observedDepth: number = GESTURES[request.gesture].depthCents;
  let observedWidth = note.durationBlick * GESTURES[request.gesture].fraction;
  if (prior) {
    const { points, pitchSemitone } = prior.control;
    const first = points[0], last = points.at(-1);
    if (!first || !last) throw new Error("目标控件缺少曲线点。");
    observedWidth = last.timeFromAnchorBlick - first.timeFromAnchorBlick;
    const low = tail ? last : first;
    observedDepth = (notePitch(note) - pitchSemitone - low.pitchFromAnchorSemitone) * CENTS_PER_SEMITONE;
  }
  const cents = request.depthCents ?? observedDepth * (request.depthScale ?? 1);
  const width = Math.max(1, Math.round(request.noteFraction !== undefined
    ? request.noteFraction * note.durationBlick : observedWidth * (request.spanScale ?? 1)));
  if (!Number.isFinite(cents) || cents <= 0 || width > note.durationBlick) {
    throw new Error("手势跨度应在音符以内，深度应为有限的正音分数。");
  }

  const segments = Math.min(width, EASE_SEGMENTS);
  const points = Array.from({ length: segments + 1 }, (_, i) => {
    const elapsed = Math.round(i * width / segments);
    const t = elapsed / width;
    const eased = t * t * (3 - 2 * t);
    return {
      timeFromAnchorBlick: tail ? elapsed - width : elapsed,
      pitchFromAnchorSemitone: -cents / CENTS_PER_SEMITONE * (tail ? eased : 1 - eased),
    };
  });
  const definition: Curve = { kind: "curve", positionBlick: anchor, pitchSemitone: notePitch(note), points };
  const controlId = prior?.id ?? `pc_${randomUUID()}`;
  const write: PitchWrite = prior
    ? { op: "update", index: prior.index, definition, setPosition: false, setPitch: prior.control.pitchSemitone !== definition.pitchSemitone, setPoints: true }
    : newPitchControlWrite(controlId, generator, definition);
  return { note, definition, previousIndex: prior?.index ?? -1, controlId, write };
}
