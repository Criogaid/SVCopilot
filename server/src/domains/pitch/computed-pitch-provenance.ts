type DynamicBoundaryValue = ReturnType<typeof JSON.parse>;

import { isRecord } from "../../contracts/value-shape.js";

export function createComputedPitchProvenanceEvidence(
  values: readonly unknown[],
  requestedFrames: number,
) {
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
export function inspectComputedPitchSeries(series: unknown) {
  if (!isRecord(series)) {
    return { status: "incomplete" };
  }
  const record = series as Record<string, unknown>;
  const evidence = record.evidence;
  const values = record.values;
  const startBlick = record.startBlick;
  const intervalBlick = record.intervalBlick;
  const frames = record.frames;
  if (
    !Number.isSafeInteger(startBlick)
    || (startBlick as number) < 0
    || !Number.isSafeInteger(intervalBlick)
    || (intervalBlick as number) < 1
    || !Number.isSafeInteger(frames)
    || (frames as number) < 1
    || !Array.isArray(values)
    || values.length !== frames
    || !isRecord(evidence)
    || !Number.isSafeInteger((evidence as DynamicBoundaryValue).requestedFrames)
    || !Number.isSafeInteger((evidence as DynamicBoundaryValue).observedFrames)
    || !Array.isArray((evidence as DynamicBoundaryValue).nullFrameIndices)
  ) {
    return { status: "incomplete" };
  }

  const expected = createComputedPitchProvenanceEvidence(values, frames as number);
  if (
    (evidence as DynamicBoundaryValue).requestedFrames !== expected.requestedFrames
    || (evidence as DynamicBoundaryValue).observedFrames !== expected.observedFrames
    || !sameSafeIntegerArray((evidence as DynamicBoundaryValue).nullFrameIndices, expected.nullFrameIndices)
  ) {
    return { status: "mismatch", expected, observed: evidence };
  }
  return { status: "valid", expected, observed: evidence };
}

function sameSafeIntegerArray(left: readonly unknown[], right: readonly unknown[]) {
  return left.length === right.length && left.every((value, index) => (
    Number.isSafeInteger(value) && value === right[index]
  ));
}
