import { isRecord } from "../../contracts/value-shape.js";

export interface ComputedPitchProvenanceEvidence {
  requestedFrames: number;
  observedFrames: number;
  nullFrameIndices: number[];
}

export interface ComputedPitchSeries {
  startBlick: number;
  intervalBlick: number;
  frames: number;
  values: unknown[];
  evidence: ComputedPitchProvenanceEvidence;
}

export type ComputedPitchInspection =
  | { status: "incomplete" }
  | {
      status: "mismatch" | "valid";
      expected: ComputedPitchProvenanceEvidence;
      observed: Record<string, unknown>;
    };

export function createComputedPitchProvenanceEvidence(
  values: readonly unknown[],
  requestedFrames: number
): ComputedPitchProvenanceEvidence {
  return {
    requestedFrames,
    observedFrames: values.filter(Number.isFinite).length,
    nullFrameIndices: values.flatMap((value, index) => (
      Number.isFinite(value) ? [] : [index]
    )),
  };
}

/**
 * 校验 snapshot 保存的 computed-pitch 序列及其派生证据，不决定调用方的错误政策。
 */
export function inspectComputedPitchSeries(series: unknown): ComputedPitchInspection {
  if (!isRecord(series)) return { status: "incomplete" };
  const evidence = series.evidence;
  const values = series.values;
  if (
    !Number.isSafeInteger(series.startBlick)
    || typeof series.startBlick !== "number"
    || series.startBlick < 0
    || !Number.isSafeInteger(series.intervalBlick)
    || typeof series.intervalBlick !== "number"
    || series.intervalBlick < 1
    || !Number.isSafeInteger(series.frames)
    || typeof series.frames !== "number"
    || series.frames < 1
    || !Array.isArray(values)
    || values.length !== series.frames
    || !isRecord(evidence)
    || !Number.isSafeInteger(evidence.requestedFrames)
    || !Number.isSafeInteger(evidence.observedFrames)
    || !Array.isArray(evidence.nullFrameIndices)
  ) {
    return { status: "incomplete" };
  }

  const expected = createComputedPitchProvenanceEvidence(values, series.frames);
  if (
    evidence.requestedFrames !== expected.requestedFrames
    || evidence.observedFrames !== expected.observedFrames
    || !sameSafeIntegerArray(evidence.nullFrameIndices, expected.nullFrameIndices)
  ) {
    return { status: "mismatch", expected, observed: evidence };
  }
  return { status: "valid", expected, observed: evidence };
}

function sameSafeIntegerArray(left: unknown[], right: number[]): boolean {
  return left.length === right.length && left.every((value, index) => (
    Number.isSafeInteger(value) && value === right[index]
  ));
}
