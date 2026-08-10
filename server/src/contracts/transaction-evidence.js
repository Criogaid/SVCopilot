/**
 * 两次 newUndoRecord 调用围成一个用户可见 Undo 步骤；其他边界状态不可推断步数。
 */
export function undoEvidence(boundaryCallsCompleted, { automaticRollback = false } = {}) {
  return {
    boundaryCallsCompleted,
    expectedUserUndoSteps: boundaryCallsCompleted === 2 ? 1 : null,
    automaticRollback,
  };
}

export function rollbackError(error) {
  return {
    code: typeof error?.code === "string" ? error.code : "ROLLBACK_FAILED",
    message: error instanceof Error ? error.message : String(error),
  };
}
