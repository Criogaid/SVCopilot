import { codedError } from "./coded-error.js";

export function checkedNumber(value, minimum, maximum, fallback, label) {
  if (value === undefined) return fallback;
  if (!Number.isFinite(value) || value < minimum || value > maximum) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `${label} must be a number between ${minimum} and ${maximum}`
    );
  }
  return value;
}

export function checkedInteger(value, minimum, maximum, fallback, label) {
  if (value === undefined) return fallback;
  if (!Number.isSafeInteger(value) || value < minimum || value > maximum) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `${label} must be an integer between ${minimum} and ${maximum}`
    );
  }
  return value;
}
