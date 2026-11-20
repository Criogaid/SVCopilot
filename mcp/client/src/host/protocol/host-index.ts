import { codedError } from "../../foundation/coded-error.js";

export function toExternalHostIndex(nativeIndex: unknown, source: string): number {
  if (typeof nativeIndex !== "number" || !Number.isSafeInteger(nativeIndex) || nativeIndex < 1) {
    throw codedError(
      "HOST_CALL_FAILED",
      `${source} returned an invalid native 1-based index: ${String(nativeIndex)}`
    );
  }
  return nativeIndex - 1;
}

export function requireExternalHostIndex(externalIndex: unknown, source: string): number {
  if (typeof externalIndex !== "number" || !Number.isSafeInteger(externalIndex) || externalIndex < 0) {
    throw codedError(
      "HOST_CALL_FAILED",
      `${source} returned an invalid external 0-based index: ${String(externalIndex)}`
    );
  }
  return externalIndex;
}
