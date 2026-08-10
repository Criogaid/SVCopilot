import { codedError } from "../../../foundation/coded-error.js";
import {
  blickAtSeconds,
  secondsAtBlick,
  type TempoMark,
} from "../../../foundation/musical-time.js";
import { isRecord } from "../../../contracts/value-shape.js";
import {
  sameTechniqueSeconds as sameSeconds,
  TECHNIQUE_SECOND_QUANTUM,
} from "./numeric-policy.js";

const MAX_UNIFORM_SECONDS_FRAMES = 20_000;

type GridValue = number | null;
interface NormalizedSource {
  startBlick: number;
  intervalBlick: number;
  values: GridValue[];
  tempoMarks: TempoMark[];
  quarterBlick: number;
  sampleIntervalSeconds?: number;
  maxGapSeconds?: number;
}
interface GridSourceSummary {
  startBlick: number;
  intervalBlick: number;
  frames: number;
  finiteFrames: number;
}
export interface ReadyUniformSecondsGrid {
  readonly status: "ready";
  readonly timeGrid: "uniform_seconds";
  readonly frames: number;
  readonly sampleRateHz: number;
  readonly sampleIntervalSeconds: number;
  readonly timeSeconds: readonly number[];
  readonly blicks: readonly number[];
  readonly values: readonly GridValue[];
  readonly mask: readonly boolean[];
  readonly source: Readonly<GridSourceSummary>;
  readonly resampling: Readonly<{
    method: "linear_within_finite_run";
    maxGapSeconds: number;
    crossedTempoChange: boolean;
  }>;
}
export interface UnavailableUniformSecondsGrid extends Record<string, unknown> {
  readonly status: "unavailable";
  readonly reason: string;
  readonly source: Readonly<GridSourceSummary>;
}
export type UniformSecondsGrid = ReadyUniformSecondsGrid | UnavailableUniformSecondsGrid;
export interface FiniteRun { start: number; endExclusive: number }

export function buildUniformSecondsGrid(input: unknown): UniformSecondsGrid {
  const source = normalizeSource(input);
  if (source.values.length === 0) return unavailableGrid(source, "source_empty");

  const mappedSeconds = source.values.map((_, index) =>
    secondsAtBlick(
      source.tempoMarks,
      source.quarterBlick,
      source.startBlick + index * source.intervalBlick
    )
  );
  if (
    !mappedSeconds.every(isFiniteNumber)
    || mappedSeconds.some((seconds, index) => index > 0 && seconds <= mappedSeconds[index - 1])
  ) {
    return unavailableGrid(source, "tempo_mapping_unavailable");
  }
  const sourceSeconds = mappedSeconds;
  if (sourceSeconds.length < 2) return unavailableGrid(source, "source_single_frame");

  const inferredIntervalSeconds = sourceSeconds[1] - sourceSeconds[0];
  const sampleIntervalSeconds = source.sampleIntervalSeconds ?? inferredIntervalSeconds;
  if (!Number.isFinite(sampleIntervalSeconds) || sampleIntervalSeconds <= 0) {
    return unavailableGrid(source, "sample_interval_unavailable");
  }
  const maxGapSeconds = source.maxGapSeconds ?? sampleIntervalSeconds * 3;
  if (!Number.isFinite(maxGapSeconds) || maxGapSeconds <= 0) {
    return unavailableGrid(source, "max_gap_unavailable");
  }

  const startSeconds = sourceSeconds[0];
  const endSeconds = sourceSeconds[sourceSeconds.length - 1];
  const frames = Math.floor(
    (endSeconds - startSeconds) / sampleIntervalSeconds + TECHNIQUE_SECOND_QUANTUM
  ) + 1;
  if (!Number.isSafeInteger(frames) || frames < 1 || frames > MAX_UNIFORM_SECONDS_FRAMES) {
    return unavailableGrid(source, "uniform_grid_limit_exceeded", {
      requestedFrames: frames,
      maximumFrames: MAX_UNIFORM_SECONDS_FRAMES,
    });
  }

  const timeSeconds = Array.from(
    { length: frames },
    (_, index) => startSeconds + index * sampleIntervalSeconds
  );
  const mappedBlicks = timeSeconds.map((seconds) =>
    blickAtSeconds(source.tempoMarks, source.quarterBlick, seconds)
  );
  if (!mappedBlicks.every(isFiniteNumber)) {
    return unavailableGrid(source, "tempo_mapping_unavailable");
  }
  const blicks = mappedBlicks;
  const values = resampleFiniteRuns({
    sourceSeconds,
    sourceValues: source.values,
    startSeconds,
    sampleIntervalSeconds,
    frames,
    maxGapSeconds,
  });
  const mask = values.map(isFiniteNumber);

  return freezeGrid({
    status: "ready",
    timeGrid: "uniform_seconds",
    frames,
    sampleRateHz: 1 / sampleIntervalSeconds,
    sampleIntervalSeconds,
    timeSeconds,
    blicks,
    values,
    mask,
    source: sourceSummary(source),
    resampling: {
      method: "linear_within_finite_run",
      maxGapSeconds,
      crossedTempoChange: crossesTempoChange(source.tempoMarks, source),
    },
  });
}

export function compareUniformSecondsGridAxes(
  left: UniformSecondsGrid | null | undefined,
  right: UniformSecondsGrid | null | undefined
) {
  if (left?.status !== "ready" || right?.status !== "ready") {
    return {
      compatible: false as const,
      reason: "time_grid_unavailable",
      before: left?.status === "unavailable" ? left.reason : null,
      after: right?.status === "unavailable" ? right.reason : null,
    };
  }
  if (left.frames !== right.frames) {
    return { compatible: false as const, reason: "frame_count_differs" };
  }
  if (!sameSeconds(left.sampleIntervalSeconds, right.sampleIntervalSeconds)) {
    return { compatible: false as const, reason: "sample_interval_differs" };
  }
  for (let index = 0; index < left.timeSeconds.length; index += 1) {
    if (!sameSeconds(left.timeSeconds[index], right.timeSeconds[index])) {
      return { compatible: false as const, reason: "time_axis_differs", frameIndex: index };
    }
  }
  return { compatible: true as const };
}

export function splitFiniteRuns(mask: unknown, minimumRunFrames = 1): FiniteRun[] {
  if (!Array.isArray(mask) || mask.some((value) => typeof value !== "boolean")) {
    throw codedError("INVALID_TIME_GRID_INPUT", "finite-run mask must be a boolean array");
  }
  if (!Number.isSafeInteger(minimumRunFrames) || minimumRunFrames < 1) {
    throw codedError("INVALID_TIME_GRID_INPUT", "minimumRunFrames must be a positive safe integer");
  }
  const booleanMask: boolean[] = mask;
  const runs: FiniteRun[] = [];
  let start: number | null = null;
  for (let index = 0; index <= booleanMask.length; index += 1) {
    if (index < booleanMask.length && booleanMask[index]) {
      if (start === null) start = index;
      continue;
    }
    if (start !== null && index - start >= minimumRunFrames) {
      runs.push({ start, endExclusive: index });
    }
    start = null;
  }
  return runs;
}

function normalizeSource(input: unknown): NormalizedSource {
  if (!isRecord(input)) throw codedError("INVALID_TIME_GRID_INPUT", "input must be an object");
  assertKnownKeys(
    input,
    [
      "startBlick",
      "intervalBlick",
      "values",
      "tempoMarks",
      "quarterBlick",
      "sampleIntervalSeconds",
      "maxGapSeconds",
    ],
    "input"
  );
  const startBlick = input.startBlick;
  const intervalBlick = input.intervalBlick;
  const quarterBlick = input.quarterBlick;
  if (typeof startBlick !== "number" || !Number.isSafeInteger(startBlick) || startBlick < 0) {
    throw codedError("INVALID_TIME_GRID_INPUT", "startBlick must be a non-negative safe integer");
  }
  if (typeof intervalBlick !== "number" || !Number.isSafeInteger(intervalBlick) || intervalBlick < 1) {
    throw codedError("INVALID_TIME_GRID_INPUT", "intervalBlick must be a positive safe integer");
  }
  if (!Array.isArray(input.values)) {
    throw codedError("INVALID_TIME_GRID_INPUT", "values must be an array");
  }
  if (!Array.isArray(input.tempoMarks)) {
    throw codedError("INVALID_TIME_GRID_INPUT", "tempoMarks must be an array");
  }
  if (typeof quarterBlick !== "number" || !Number.isFinite(quarterBlick) || quarterBlick <= 0) {
    throw codedError("INVALID_TIME_GRID_INPUT", "quarterBlick must be positive");
  }
  const sampleIntervalSeconds = optionalPositiveNumber(input.sampleIntervalSeconds, "sampleIntervalSeconds");
  const maxGapSeconds = optionalPositiveNumber(input.maxGapSeconds, "maxGapSeconds");
  return {
    startBlick,
    intervalBlick,
    values: input.values.map((value) => (
      typeof value === "number" && Number.isFinite(value) ? value : null
    )),
    tempoMarks: input.tempoMarks.map(normalizeTempoMark),
    quarterBlick,
    ...(sampleIntervalSeconds === undefined ? {} : { sampleIntervalSeconds }),
    ...(maxGapSeconds === undefined ? {} : { maxGapSeconds }),
  };
}

function optionalPositiveNumber(value: unknown, field: string): number | undefined {
  if (value === undefined) return undefined;
  if (typeof value !== "number" || !Number.isFinite(value) || value <= 0) {
    throw codedError("INVALID_TIME_GRID_INPUT", `${field} must be a positive finite number`);
  }
  return value;
}

function normalizeTempoMark(value: unknown): TempoMark {
  if (!isRecord(value)) {
    return { positionBlick: Number.NaN, positionSeconds: undefined, bpm: undefined };
  }
  return {
    positionBlick: typeof value.positionBlick === "number" ? value.positionBlick : Number.NaN,
    positionSeconds: value.positionSeconds,
    bpm: value.bpm,
  };
}

interface ResampleInput {
  sourceSeconds: number[];
  sourceValues: GridValue[];
  startSeconds: number;
  sampleIntervalSeconds: number;
  frames: number;
  maxGapSeconds: number;
}

function resampleFiniteRuns(input: ResampleInput): GridValue[] {
  const { sourceSeconds, sourceValues, startSeconds, sampleIntervalSeconds, frames, maxGapSeconds } = input;
  const values: GridValue[] = new Array(frames).fill(null);
  let runStart = 0;
  while (runStart < sourceValues.length) {
    if (!isFiniteNumber(sourceValues[runStart])) {
      runStart += 1;
      continue;
    }
    let runEnd = runStart;
    while (
      runEnd + 1 < sourceValues.length
      && isFiniteNumber(sourceValues[runEnd + 1])
      && sourceSeconds[runEnd + 1] - sourceSeconds[runEnd]
      <= maxGapSeconds + TECHNIQUE_SECOND_QUANTUM
    ) {
      runEnd += 1;
    }
    fillFiniteRun({ values, sourceSeconds, sourceValues, runStart, runEnd, startSeconds, sampleIntervalSeconds });
    runStart = runEnd + 1;
  }
  return values;
}

interface FillRunInput {
  values: GridValue[];
  sourceSeconds: number[];
  sourceValues: GridValue[];
  runStart: number;
  runEnd: number;
  startSeconds: number;
  sampleIntervalSeconds: number;
}

function fillFiniteRun(input: FillRunInput): void {
  const { values, sourceSeconds, sourceValues, runStart, runEnd, startSeconds, sampleIntervalSeconds } = input;
  const firstGridIndex = Math.max(
    0,
    Math.ceil((sourceSeconds[runStart] - startSeconds) / sampleIntervalSeconds - TECHNIQUE_SECOND_QUANTUM)
  );
  const lastGridIndex = Math.min(
    values.length - 1,
    Math.floor((sourceSeconds[runEnd] - startSeconds) / sampleIntervalSeconds + TECHNIQUE_SECOND_QUANTUM)
  );
  let sourceIndex = runStart;
  for (let gridIndex = firstGridIndex; gridIndex <= lastGridIndex; gridIndex += 1) {
    const seconds = startSeconds + gridIndex * sampleIntervalSeconds;
    while (
      sourceIndex < runEnd
      && sourceSeconds[sourceIndex + 1] < seconds - TECHNIQUE_SECOND_QUANTUM
    ) {
      sourceIndex += 1;
    }
    const sourceValue = sourceValues[sourceIndex];
    if (sameSeconds(seconds, sourceSeconds[sourceIndex]) && isFiniteNumber(sourceValue)) {
      values[gridIndex] = sourceValue;
      continue;
    }
    if (sourceIndex >= runEnd || !sameSeconds(seconds, sourceSeconds[runEnd])) {
      const leftSeconds = sourceSeconds[sourceIndex];
      const rightSeconds = sourceSeconds[sourceIndex + 1];
      const leftValue = sourceValues[sourceIndex];
      const rightValue = sourceValues[sourceIndex + 1];
      if (
        rightSeconds === undefined
        || !isFiniteNumber(leftValue)
        || !isFiniteNumber(rightValue)
        || seconds < leftSeconds - TECHNIQUE_SECOND_QUANTUM
        || seconds > rightSeconds + TECHNIQUE_SECOND_QUANTUM
      ) continue;
      const ratio = Math.min(1, Math.max(0, (seconds - leftSeconds) / (rightSeconds - leftSeconds)));
      values[gridIndex] = leftValue + ratio * (rightValue - leftValue);
      continue;
    }
    const runEndValue = sourceValues[runEnd];
    if (isFiniteNumber(runEndValue)) values[gridIndex] = runEndValue;
  }
}

function crossesTempoChange(tempoMarks: TempoMark[], source: NormalizedSource): boolean {
  const endBlick = source.startBlick + (source.values.length - 1) * source.intervalBlick;
  return tempoMarks.some(
    (mark) =>
      Number.isFinite(mark.positionBlick)
      && mark.positionBlick > source.startBlick
      && mark.positionBlick <= endBlick
  );
}

function unavailableGrid(
  source: NormalizedSource,
  reason: string,
  details: Record<string, unknown> = {}
): UnavailableUniformSecondsGrid {
  return Object.freeze({ status: "unavailable", reason, source: Object.freeze(sourceSummary(source)), ...details });
}

function sourceSummary(source: NormalizedSource): GridSourceSummary {
  return {
    startBlick: source.startBlick,
    intervalBlick: source.intervalBlick,
    frames: source.values.length,
    finiteFrames: source.values.filter(isFiniteNumber).length,
  };
}

function freezeGrid(grid: Omit<ReadyUniformSecondsGrid, "timeSeconds" | "blicks" | "values" | "mask" | "source" | "resampling"> & {
  timeSeconds: number[];
  blicks: number[];
  values: GridValue[];
  mask: boolean[];
  source: GridSourceSummary;
  resampling: ReadyUniformSecondsGrid["resampling"];
}): ReadyUniformSecondsGrid {
  return Object.freeze({
    ...grid,
    timeSeconds: Object.freeze(grid.timeSeconds),
    blicks: Object.freeze(grid.blicks),
    values: Object.freeze(grid.values),
    mask: Object.freeze(grid.mask),
    source: Object.freeze(grid.source),
    resampling: Object.freeze(grid.resampling),
  });
}

function assertKnownKeys(value: Record<string, unknown>, allowed: readonly string[], label: string): void {
  const unknown = Object.keys(value).filter((key) => !allowed.includes(key));
  if (unknown.length > 0) {
    throw codedError("INVALID_TIME_GRID_INPUT", `${label} has unknown fields`, { unknown });
  }
}

function isFiniteNumber(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value);
}
