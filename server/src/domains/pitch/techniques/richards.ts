import {
  normalizedRichardsSegment,
  normalizedRichardsTransition,
} from "./model.js";

interface RichardsSegmentParameters {
  spanSeconds: number;
  inflectionSeconds: number;
  growthPerSecond: number;
  asymmetryB: number;
}

function segmentParameters(
  fromSeconds: number,
  toSeconds: number,
  inflectionSeconds: number,
  steepnessPerSecond: number,
  asymmetryB: number
): RichardsSegmentParameters {
  return {
    spanSeconds: toSeconds - fromSeconds,
    inflectionSeconds: inflectionSeconds - fromSeconds,
    growthPerSecond: steepnessPerSecond,
    asymmetryB,
  };
}

export function richardsSegment(
  timeSeconds: number,
  fromSeconds: number,
  toSeconds: number,
  inflectionSeconds: number,
  steepnessPerSecond: number,
  asymmetryB: number
): number {
  return normalizedRichardsSegment(
    timeSeconds - fromSeconds,
    segmentParameters(
      fromSeconds,
      toSeconds,
      inflectionSeconds,
      steepnessPerSecond,
      asymmetryB
    )
  );
}

export function richardsTransition(
  timeSeconds: number,
  fromSeconds: number,
  toSeconds: number,
  fromValue: number,
  toValue: number,
  inflectionSeconds: number,
  steepnessPerSecond: number,
  asymmetryB: number
): number {
  return normalizedRichardsTransition(
    timeSeconds - fromSeconds,
    fromValue,
    toValue,
    segmentParameters(
      fromSeconds,
      toSeconds,
      inflectionSeconds,
      steepnessPerSecond,
      asymmetryB
    )
  );
}
