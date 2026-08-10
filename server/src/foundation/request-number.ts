import { codedError } from "./coded-error.js";

export function checkedNumber(
  value: unknown,
  minimum: number,
  maximum: number,
  fallback: number,
  label: string
): number {
  if (value === undefined) return fallback;
  if (typeof value !== "number" || !Number.isFinite(value) || value < minimum || value > maximum) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `${label} must be a number between ${minimum} and ${maximum}`
    );
  }
  return value;
}

export function checkedInteger(
  value: unknown,
  minimum: number,
  maximum: number,
  fallback: number,
  label: string
): number {
  if (value === undefined) return fallback;
  if (typeof value !== "number" || !Number.isSafeInteger(value) || value < minimum || value > maximum) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `${label} must be an integer between ${minimum} and ${maximum}`
    );
  }
  return value;
}
