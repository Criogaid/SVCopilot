import { isRecord } from "../../contracts/value-shape.js";

export function createComputedPitchProvenanceEvidence(values, requestedFrames) {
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
export function inspectComputedPitchSeries(series) {
  const evidence = series?.evidence;
  const values = series?.values;
  if (
    !Number.isSafeInteger(series?.startBlick)
    || series.startBlick < 0
    || !Number.isSafeInteger(series?.intervalBlick)
    || series.intervalBlick < 1
    || !Number.isSafeInteger(series?.frames)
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

function sameSafeIntegerArray(left, right) {
  return left.length === right.length && left.every((value, index) => (
    Number.isSafeInteger(value) && value === right[index]
  ));
}
