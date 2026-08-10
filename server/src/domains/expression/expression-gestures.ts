// 非音高 expression gesture 展开。音高技法统一由 plan_pitch_gesture 处理。
import {
  resolveNoteIndex,
  type NoteFingerprint,
  type ResolvedMutationScope,
} from "../../context/scope-source.js";
import { codedError } from "../../foundation/coded-error.js";
import { isRecord } from "../../contracts/value-shape.js";

// 固定参数顺序，保证相同请求的操作排列和 PlanRef 内容稳定。
export const HAIRPIN_PARAMETER_ORDER = Object.freeze([
  "loudness",
  "tension",
  "breathiness",
  "voicing",
  "gender",
] as const);

export const HAIRPIN_AMOUNT_POLICY = Object.freeze({
  loudness: Object.freeze({ minimum: -24, maximum: 24 }),
  tension: Object.freeze({ minimum: -1, maximum: 1 }),
  breathiness: Object.freeze({ minimum: -1, maximum: 1 }),
  voicing: Object.freeze({ minimum: -1, maximum: 1 }),
  gender: Object.freeze({ minimum: -1, maximum: 1 }),
});
export const HAIRPIN_PEAK_POLICY = Object.freeze({ minimum: 0.05, maximum: 0.95, default: 0.6 });

const ALLOWED_HAIRPIN_FIELDS = Object.freeze(["type", "from", "to", "peak", "amounts"]);

type HairpinParameter = (typeof HAIRPIN_PARAMETER_ORDER)[number];
interface HairpinGesture extends Record<string, unknown> {
  type: "hairpin";
  from: number;
  to: number;
  peak?: number;
  amounts: Partial<Record<HairpinParameter, number>>;
}
interface ExpandedExpressionGesture {
  type: "hairpin";
  fromNote: NoteFingerprint;
  toNote: NoteFingerprint;
  parameter: HairpinParameter;
  amount: number;
  peakPosition?: number;
  source: { requestIndex: number; parameter: HairpinParameter };
}

// 形状校验先于 Context 查询，让调用方先得到自身请求的错误。
export function assertExpressionGestureShapes(
  gestures: unknown
): asserts gestures is HairpinGesture[] {
  if (!Array.isArray(gestures)) {
    throw codedError("INVALID_ARGUMENTS", "gestures must be an array", { path: "/gestures" });
  }
  for (const [index, gesture] of gestures.entries()) {
    const path = `/gestures/${index}`;
    if (!isRecord(gesture)) {
      throw codedError("INVALID_ARGUMENTS", "gesture must be an object", { path });
    }
    if (gesture.type !== "hairpin") {
      throw codedError(
        "INVALID_ARGUMENTS",
        "plan_expression supports hairpin only; use plan_pitch_gesture for pitch techniques",
        { path: `${path}/type`, rule: "hairpin" },
      );
    }
    assertKnownKeys(gesture, ALLOWED_HAIRPIN_FIELDS, path);
    requireIndex(gesture.from, `${path}/from`);
    requireIndex(gesture.to, `${path}/to`);
    if (gesture.from > gesture.to) {
      throw codedError("INVALID_ARGUMENTS", "hairpin needs from <= to", {
        path: `${path}/to`,
        rule: "to >= from",
      });
    }
    if (!isRecord(gesture.amounts) || Object.keys(gesture.amounts).length === 0) {
      throw codedError("INVALID_ARGUMENTS", "hairpin needs a non-empty amounts object", {
        path: `${path}/amounts`,
      });
    }
    const unknown = Object.keys(gesture.amounts).filter(
      (parameter) => !HAIRPIN_PARAMETER_ORDER.includes(parameter as HairpinParameter),
    );
    if (unknown.length > 0) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `hairpin amounts has no such parameter: ${unknown.join(", ")}`,
        { path: `${path}/amounts`, rule: HAIRPIN_PARAMETER_ORDER.join(", ") },
      );
    }
    checkNumber(
      gesture.peak,
      HAIRPIN_PEAK_POLICY.minimum,
      HAIRPIN_PEAK_POLICY.maximum,
      `${path}/peak`
    );
    for (const parameter of HAIRPIN_PARAMETER_ORDER) {
      if (!Object.hasOwn(gesture.amounts, parameter)) continue;
      const amount = gesture.amounts[parameter];
      const policy = HAIRPIN_AMOUNT_POLICY[parameter];
      checkNumber(amount, policy.minimum, policy.maximum, `${path}/amounts/${parameter}`, {
        required: true,
      });
      if (amount === 0) {
        throw codedError("INVALID_ARGUMENTS", "hairpin amount must be non-zero", {
          path: `${path}/amounts/${parameter}`,
        });
      }
    }
  }
}

export function expandExpressionGestures({
  gestures,
  scope,
}: { gestures: unknown; scope: ResolvedMutationScope }): ExpandedExpressionGesture[] {
  assertExpressionGestureShapes(gestures);
  const expanded: ExpandedExpressionGesture[] = [];
  for (const [requestIndex, gesture] of gestures.entries()) {
    const path = `/gestures/${requestIndex}`;
    const fromNote = resolveNoteIndex(scope, gesture.from, `${path}/from`);
    const toNote = resolveNoteIndex(scope, gesture.to, `${path}/to`);
    for (const parameter of HAIRPIN_PARAMETER_ORDER) {
      const amount = gesture.amounts[parameter];
      if (amount === undefined) continue;
      expanded.push({
        type: "hairpin",
        fromNote,
        toNote,
        parameter,
        amount,
        ...(gesture.peak === undefined ? {} : { peakPosition: gesture.peak }),
        source: { requestIndex, parameter },
      });
    }
  }
  return expanded;
}

function assertKnownKeys(
  value: Record<string, unknown>,
  allowed: readonly string[],
  path: string
): void {
  const unknown = Object.keys(value).filter((key) => !allowed.includes(key));
  if (unknown.length > 0) {
    throw codedError("INVALID_ARGUMENTS", `unknown field: ${unknown.join(", ")}`, {
      path,
      rule: allowed.join(", "),
    });
  }
}

function requireIndex(value: unknown, path: string): asserts value is number {
  if (typeof value !== "number" || !Number.isSafeInteger(value) || value < 0) {
    throw codedError("INVALID_ARGUMENTS", "note reference must be a non-negative integer index", { path });
  }
}

function checkNumber(
  value: unknown,
  minimum: number,
  maximum: number,
  path: string,
  { required = false }: { required?: boolean } = {}
): void {
  if (value === undefined) {
    if (!required) return;
    throw codedError("INVALID_ARGUMENTS", "value is required", { path });
  }
  if (typeof value !== "number" || !Number.isFinite(value) || value < minimum || value > maximum) {
    throw codedError("INVALID_ARGUMENTS", `value must be within [${minimum}, ${maximum}]`, {
      path,
      got: value,
    });
  }
}
