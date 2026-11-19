import { isRecord } from "../../contracts/value-shape.js";

export type TransactionError = { code: string; message: string };
type ExecutedBase<T> = {
  boundaries: 1 | 2;
  attempted: number;
  applied: number;
  verification?: T;
  closeError?: string;
};
type ExecutedReport<T, R> = ExecutedBase<T> & (
  | { status: "verified"; verification: T }
  | { status: "partial"; error: TransactionError }
  | { status: "reverted" | "restore_failed"; error: TransactionError;
      restored: R; unrestored: number[]; restoreError?: TransactionError }
);
export type CommitReport<T, R> =
  | { status: "rejected"; error: TransactionError; reason?: "project_changed" }
  | ExecutedReport<T, R>;

export function isTransactionError(value: unknown): value is TransactionError {
  return isRecord(value) && typeof value.code === "string" && typeof value.message === "string";
}

export function decodeCommitReport<T, R>(
  value: unknown,
  decodeVerification: (input: unknown) => T | null,
  decodeRestored: (input: unknown) => R | null,
  writeCount: number,
  atomic: boolean,
): CommitReport<T, R> | null {
  if (!isRecord(value)) return null;
  if (value.status === "rejected") {
    const { error, reason } = value;
    if (!isTransactionError(error) || Object.keys(value).length !== (reason === undefined ? 2 : 3)
      || (reason !== undefined && (reason !== "project_changed" || error.code !== "STALE_CONTEXT"))) return null;
    return { status: "rejected", error, reason };
  }
  const { status, boundaries, attempted, applied, closeError } = value;
  if ((boundaries !== 1 && boundaries !== 2) || typeof attempted !== "number"
    || !Number.isSafeInteger(attempted) || attempted <= 0 || attempted > writeCount
    || typeof applied !== "number" || !Number.isSafeInteger(applied)
    || (applied !== attempted && applied !== attempted - 1)
    || (boundaries === 1 ? typeof closeError !== "string" : closeError !== undefined)) return null;
  const verification = value.verification === undefined ? undefined : decodeVerification(value.verification);
  if (verification === null || (verification !== undefined && applied !== writeCount)) return null;
  const base: ExecutedBase<T> = { boundaries, attempted, applied, verification, closeError: typeof closeError === "string" ? closeError : undefined };
  if (status === "verified") {
    return applied === writeCount && verification !== undefined && value.error === undefined
      ? { ...base, status, verification } : null;
  }
  if (!isTransactionError(value.error)) return null;
  if (status === "partial" && !atomic) return { ...base, status, error: value.error };
  if (!atomic || (status !== "reverted" && status !== "restore_failed")) return null;
  const restored = decodeRestored(value.restored);
  const unrestored: unknown = value.unrestored;
  if (restored === null || !Array.isArray(unrestored) || (status === "reverted") !== (unrestored.length === 0)
    || !unrestored.every((index: unknown, position) =>
      typeof index === "number" && Number.isSafeInteger(index) && index >= 0 && index < attempted
      && (position === 0 || index > unrestored[position - 1]))
    || (value.restoreError !== undefined && !isTransactionError(value.restoreError))) return null;
  return { ...base, status, error: value.error, restored, unrestored, restoreError: value.restoreError };
}
