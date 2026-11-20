/**
 * 两次 newUndoRecord 调用围成一个用户可见 Undo 步骤；其他边界状态不可推断步数。
 */
export function undoEvidence(
  boundaryCallsCompleted: number,
  { automaticRollback = false }: { automaticRollback?: boolean } = {}
) {
  return {
    boundaryCallsCompleted,
    expectedUserUndoSteps: boundaryCallsCompleted === 2 ? 1 : null,
    automaticRollback,
  };
}

export function rollbackError(error: unknown) {
  const code = (error as { code?: unknown } | null | undefined)?.code;
  return {
    code: typeof code === "string" ? code : "ROLLBACK_FAILED",
    message: error instanceof Error ? error.message : String(error),
  };
}
