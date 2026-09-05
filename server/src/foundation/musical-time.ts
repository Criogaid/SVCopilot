import { codedError } from "./coded-error.js";
import { isRecord } from "../contracts/value-shape.js";

export interface RationalBeat {
  numerator: number;
  denominator: number;
}

export interface NormalizedMusicalPoint {
  bar: number;
  beat: number | RationalBeat;
  beatNumerator: number;
  beatDenominator: number;
}

export interface MeterMark {
  position: number;
  positionBlick: number;
  numerator: number;
  denominator: number;
}

export interface TempoMark {
  positionBlick: number;
  positionSeconds: unknown;
  bpm: unknown;
}

type UnknownRecord = Record<string, unknown>;
export function normalizeMusicalPoint(
  point: unknown,
  label = "position"
): NormalizedMusicalPoint {
  if (!isRecord(point)) throw codedError("INVALID_MUSICAL_POSITION", `${label} must be an object`);
  const record = point as UnknownRecord;
  if (typeof record.bar !== "number" || !Number.isSafeInteger(record.bar) || record.bar < 1) {
    throw codedError(
      "INVALID_MUSICAL_POSITION",
      `${label}.bar must be an integer >= 1 (bars are 1-based)`
    );
  }
  const beat = normalizeBeat(record.beat ?? 1, `${label}.beat`);
  return {
    bar: record.bar,
    beat: beat.publicValue,
    beatNumerator: beat.numerator,
    beatDenominator: beat.denominator,
  };
}

export function publicMusicalPoint(
  point: Pick<NormalizedMusicalPoint, "bar" | "beat">
): { bar: number; beat: number | RationalBeat } {
  return { bar: point.bar, beat: point.beat };
}

export function musicalToBlick(
  point: NormalizedMusicalPoint,
  meterMarks: readonly MeterMark[],
  quarterBlick: number
): number {
  const hostMeasure = point.bar - 1;
  let active = meterMarks[0];
  for (const mark of meterMarks) {
    if (mark.position <= hostMeasure) active = mark;
    else break;
  }
  if (!active) throw codedError("INVALID_MUSICAL_POSITION", "the project has no measure marks");
  // 拍空间为 [1, N+1)：最后一拍内部的小数位（如 4/4 的 4.5）合法，到达下一小节 downbeat 才越界。
  if (
    point.beatNumerator >=
    checkedMultiply(active.numerator + 1, point.beatDenominator, "beat range")
  ) {
    throw codedError(
      "INVALID_MUSICAL_POSITION",
      `beat ${formatBeat(point)} is outside the active ${active.numerator}/${active.denominator} measure`
    );
  }

  const wholeBlick = checkedMultiply(quarterBlick, 4, "whole-note timebase");
  const barNumerator = checkedMultiply(active.numerator, wholeBlick, "bar length");
  if (barNumerator % active.denominator !== 0) {
    throw codedError("LOSSY_MUSICAL_POSITION", "the active meter cannot be represented in integer blicks");
  }
  const barLength = barNumerator / active.denominator;
  const beatOffsetNumerator = point.beatNumerator - point.beatDenominator;
  const beatOffsetScale = checkedMultiply(
    point.beatDenominator,
    active.denominator,
    "beat denominator"
  );
  const beatOffsetBlickNumerator = checkedMultiply(
    beatOffsetNumerator,
    wholeBlick,
    "beat offset"
  );
  if (beatOffsetBlickNumerator % beatOffsetScale !== 0) {
    throw codedError(
      "LOSSY_MUSICAL_POSITION",
      `beat ${formatBeat(point)} cannot be represented exactly in integer blicks`
    );
  }
  const segmentBars = hostMeasure - active.position;
  const position =
    active.positionBlick + segmentBars * barLength + beatOffsetBlickNumerator / beatOffsetScale;
  if (!Number.isSafeInteger(position)) {
    throw codedError("MUSICAL_POSITION_OVERFLOW", "musical position exceeds safe integer blick range");
  }
  return position;
}

export function blickToMusical(
  blick: number,
  meterMarks: readonly MeterMark[],
  quarterBlick: number
) {
  let active = meterMarks[0];
  for (const mark of meterMarks) {
    if (mark.positionBlick <= blick) active = mark;
    else break;
  }
  if (!active) throw codedError("INVALID_MUSICAL_POSITION", "the project has no measure marks");
  const wholeBlick = quarterBlick * 4;
  const barLength = (active.numerator * wholeBlick) / active.denominator;
  const beatLength = wholeBlick / active.denominator;
  const offset = blick - active.positionBlick;
  const barInSegment = Math.floor(offset / barLength);
  const withinBar = offset - barInSegment * barLength;
  const beat = Math.floor(withinBar / beatLength);
  return {
    bar: active.position + barInSegment + 1,
    beat: beat + 1,
    tickInBeatBlick: withinBar - beat * beatLength,
    numerator: active.numerator,
    denominator: active.denominator,
  };
}

export function normalizeMeterMarks(raw: unknown): MeterMark[] {
  const marks = (Array.isArray(raw) ? raw : [])
    .filter((mark): mark is UnknownRecord => isRecord(mark))
    .map((mark) => ({
      position: mark.position,
      positionBlick: mark.positionBlick,
      numerator: mark.numerator,
      denominator: mark.denominator,
    }))
    .filter(
      (mark): mark is MeterMark =>
        typeof mark.position === "number" &&
        Number.isSafeInteger(mark.position) &&
        typeof mark.positionBlick === "number" &&
        Number.isFinite(mark.positionBlick) &&
        typeof mark.numerator === "number" &&
        Number.isSafeInteger(mark.numerator) &&
        mark.numerator >= 1 &&
        typeof mark.denominator === "number" &&
        Number.isSafeInteger(mark.denominator) &&
        mark.denominator >= 1
    )
    .sort((left, right) => left.position - right.position);
  if (marks.length === 0) {
    throw codedError("HOST_DATA_INVALID", "TimeAxis returned no usable measure marks");
  }
  return marks;
}

export function numberToFraction(value: unknown, label = "number"): RationalBeat {
  if (typeof value !== "number" || !Number.isFinite(value)) {
    throw codedError("INVALID_MUSICAL_POSITION", `${label} must be finite`);
  }
  return decimalNumberToFraction(value, label);
}

// tempoMarks 由宿主提供 positionBlick/positionSeconds/bpm（升序），无需自行积分；
// 取位置之前最近的标记外推。数据不可用时返回 null，由调用方降级而不是抛错。
export function secondsAtBlick(
  tempoMarks: readonly TempoMark[],
  quarterBlick: number,
  blick: number
): number | null {
  if (!Array.isArray(tempoMarks) || tempoMarks.length === 0) return null;
  if (!Number.isFinite(quarterBlick) || quarterBlick <= 0) return null;
  let mark = tempoMarks[0];
  for (const candidate of tempoMarks) {
    if (candidate.positionBlick <= blick) mark = candidate;
    else break;
  }
  if (
    typeof mark.bpm !== "number" ||
    !Number.isFinite(mark.bpm) ||
    mark.bpm <= 0 ||
    typeof mark.positionSeconds !== "number" ||
    !Number.isFinite(mark.positionSeconds)
  ) {
    return null;
  }
  return mark.positionSeconds + ((blick - mark.positionBlick) / quarterBlick) * (60 / mark.bpm);
}

export function blickAtSeconds(
  tempoMarks: readonly TempoMark[],
  quarterBlick: number,
  seconds: number
): number | null {
  if (!Array.isArray(tempoMarks) || tempoMarks.length === 0) return null;
  if (!Number.isFinite(quarterBlick) || quarterBlick <= 0) return null;
  let mark = tempoMarks[0];
  for (const candidate of tempoMarks) {
    if (
      typeof candidate.positionSeconds === "number" &&
      Number.isFinite(candidate.positionSeconds) &&
      candidate.positionSeconds <= seconds
    ) {
      mark = candidate;
    } else break;
  }
  if (
    typeof mark.bpm !== "number" ||
    !Number.isFinite(mark.bpm) ||
    mark.bpm <= 0 ||
    typeof mark.positionSeconds !== "number" ||
    !Number.isFinite(mark.positionSeconds)
  ) {
    return null;
  }
  return mark.positionBlick + (seconds - mark.positionSeconds) * quarterBlick * (mark.bpm / 60);
}

function normalizeBeat(
  value: unknown,
  label: string
): RationalBeat & { publicValue: number | RationalBeat } {
  if (isRecord(value)) {
    const record = value as UnknownRecord;
    const { numerator, denominator } = record;
    if (
      typeof numerator !== "number" ||
      typeof denominator !== "number" ||
      !Number.isSafeInteger(numerator) ||
      !Number.isSafeInteger(denominator) ||
      numerator < 1 ||
      denominator < 1 ||
      numerator < denominator
    ) {
      throw codedError(
        "INVALID_MUSICAL_POSITION",
        `${label} rational must have safe integer numerator >= denominator >= 1`
      );
    }
    const divisor = greatestCommonDivisor(numerator, denominator);
    return {
      numerator: numerator / divisor,
      denominator: denominator / divisor,
      publicValue: { numerator: numerator / divisor, denominator: denominator / divisor },
    };
  }
  if (typeof value !== "number" || !Number.isFinite(value) || value < 1) {
    throw codedError(
      "INVALID_MUSICAL_POSITION",
      `${label} must be a finite number >= 1 or {numerator, denominator}`
    );
  }
  const fraction = numberToFraction(value, label);
  return { ...fraction, publicValue: value };
}

function decimalNumberToFraction(value: number, label: string): RationalBeat {
  const text = String(value).toLowerCase();
  const [coefficient, exponentText] = text.split("e");
  const exponent = exponentText === undefined ? 0 : Number(exponentText);
  const [whole, fraction = ""] = coefficient.split(".");
  const digits = `${whole}${fraction}`;
  let numerator = Number(digits);
  let denominator = 10 ** fraction.length;
  if (!Number.isSafeInteger(numerator) || !Number.isSafeInteger(denominator)) {
    throw codedError("INVALID_MUSICAL_POSITION", `${label} has too much decimal precision`);
  }
  if (exponent > 0) numerator *= 10 ** exponent;
  if (exponent < 0) denominator *= 10 ** -exponent;
  if (!Number.isSafeInteger(numerator) || !Number.isSafeInteger(denominator)) {
    throw codedError("INVALID_MUSICAL_POSITION", `${label} exceeds safe rational precision`);
  }
  const divisor = greatestCommonDivisor(Math.abs(numerator), denominator);
  return { numerator: numerator / divisor, denominator: denominator / divisor };
}

function greatestCommonDivisor(left: number, right: number): number {
  let a = left;
  let b = right;
  while (b !== 0) {
    const remainder = a % b;
    a = b;
    b = remainder;
  }
  return a || 1;
}

function checkedMultiply(left: number, right: number, label: string): number {
  const value = left * right;
  if (!Number.isSafeInteger(value)) {
    throw codedError("MUSICAL_POSITION_OVERFLOW", `${label} exceeds safe integer range`);
  }
  return value;
}

function formatBeat(point: Pick<NormalizedMusicalPoint, "beatNumerator" | "beatDenominator">): string {
  return point.beatDenominator === 1
    ? String(point.beatNumerator)
    : `${point.beatNumerator}/${point.beatDenominator}`;
}

export function normalizeTempoMarks(raw: unknown) {
  return (Array.isArray(raw) ? raw : [])
    .filter(isRecord)
    .map((mark) => ({
      positionBlick: mark.position,
      positionSeconds: mark.positionSeconds,
      bpm: mark.bpm,
    }))
    .filter(
      (mark): mark is { positionBlick: number; positionSeconds: unknown; bpm: number } =>
        typeof mark.positionBlick === "number" && typeof mark.bpm === "number"
    )
    .filter((mark) => Number.isFinite(mark.positionBlick) && Number.isFinite(mark.bpm))
    .sort((a, b) => a.positionBlick - b.positionBlick);
}
