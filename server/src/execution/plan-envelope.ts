// 规划器统一交接信封（主计划 P0-D）。
//
// 问题：expression / lyrics / quantize / harmony / pitch gesture 五个规划器各自返回 applyRequests、
// patchRequest、restructureRequest 三种形状，LLM 必须记住四套协议才能找到"下一步调什么"。
// 本模块把它们收敛成一个 apply 顶层字段，各规划器仍自行决定 tool 与 arguments。
//
// 诚实性边界（不得在统一过程中被稀释）：
// - apply.arguments 必须逐字通过目标工具公布的 inputSchema，不做任何"信封专用"改写。
// - atomicity 一律是 "verified_compensation"（读回补偿），不是 ACID；工具返回的
//   rolled_back / rollback_failed / partial / outcome_unknown 语义不因信封改变。
// - plan 不是跳过 live preflight 的凭据：宿主没有 revision API，preconditions 只描述
//   规划时观测到的前提，仍由目标工具在写入前对活宿主重新校验。
// - expectedUserUndoSteps 是"用户需要按几次撤销"的诚实计数：expression 的非相邻表现手法簇
//   会拆成 K 次调用即 K 条 Undo 记录，不能谎报为 1。
//
// actionable plan 只通过 planRef 交接，响应不再内联 mutation 请求。

export const PLAN_ATOMICITY = "verified_compensation";

type ApplyArguments = Record<string, unknown>;
export type ApplyCall = { tool: string; arguments: ApplyArguments };
type AdditionalCall = ApplyCall & { callIndex: number };
export type ApplyEnvelope = {
  tool: string;
  arguments: ApplyArguments;
  atomicity: typeof PLAN_ATOMICITY;
  expectedUserUndoSteps: number;
  additionalCalls?: AdditionalCall[];
  callIndex?: number;
  callCount?: number;
  sequencing?: string;
  preconditions: Array<Record<string, unknown>>;
  requiresSharedTargetConfirmation?: true;
  sharedTargetNote?: string;
  planIsNotAPreflightToken: string;
  expiresAt?: string;
};

// 目标工具在写入前会对活宿主重新校验的前提条件。规划器只声明"我基于什么规划的"。
function preconditionsFor(calls: ApplyCall[]): Array<Record<string, unknown>> {
  const preconditions: Array<Record<string, unknown>> = [];
  const args = calls[0].arguments;
  if (typeof args.contextId === "string") {
    preconditions.push({
      kind: "context_valid",
      contextId: args.contextId,
      detail:
        "The sealed plan may restore its bounded context capsule while the artifact lease remains valid; the target tool still resolves the live target and rejects target drift before writing.",
    });
  }
  const target = isRecord(args.target) ? args.target : null;
  if (typeof target?.contextId === "string") {
    preconditions.push({
      kind: "context_valid",
      contextId: target.contextId,
      detail:
        "The sealed plan may restore its bounded context capsule while the artifact lease remains valid; the target tool still resolves the live target and rejects target drift before writing.",
    });
  }
  if (Array.isArray(args.patches) && args.patches.some((patch) => isRecord(patch) && patch.expected)) {
    preconditions.push({
      kind: "note_fields_unchanged",
      detail:
        "Each patch carries expected field values checked against the live note before any write (EXPECTED_MISMATCH → a human edited the note; re-snapshot and re-plan).",
    });
  }
  if (Array.isArray(target?.expectedNotes) && target.expectedNotes.length > 0) {
    preconditions.push({
      kind: "note_anchors_unchanged",
      noteCount: target.expectedNotes.length,
      detail:
        "Curve positions are anchored to these note fingerprints; a moved or edited note fails STALE_CONTEXT with effects none instead of writing at stale positions.",
    });
  }
  if (typeof target?.expectedTimeOffsetBlick === "number" && Number.isFinite(target.expectedTimeOffsetBlick)) {
    preconditions.push({
      kind: "reference_offset_unchanged",
      expectedTimeOffsetBlick: target.expectedTimeOffsetBlick,
      detail:
        "The whole NoteGroupReference must not have been moved via setTimeOffset since the snapshot.",
    });
  }
  return preconditions;
}

/** 构造统一 apply 信封。 */
export function buildApplyEnvelope(
  calls: ApplyCall[] | null,
  options: { sharedTargetConfirmationRequired?: boolean } = {}
): ApplyEnvelope | null {
  if (!Array.isArray(calls) || calls.length === 0) return null;
  const [first, ...rest] = calls;
  return {
    tool: first.tool,
    arguments: first.arguments,
    atomicity: PLAN_ATOMICITY,
    // K 次调用 = K 条用户可见的 Undo 记录。
    expectedUserUndoSteps: calls.length,
    ...(calls.length > 1
      ? {
          callIndex: 0,
          callCount: calls.length,
          // 必须按顺序提交；每次都先 dryRun 再提交，中途失败不会自动回滚已提交的前序调用。
          additionalCalls: rest.map((call, index) => ({
            callIndex: index + 1,
            tool: call.tool,
            arguments: call.arguments,
          })),
          sequencing:
            "Submit these calls in order, dry-running each before committing it. They are separate transactions: a failure in a later call does NOT roll back earlier committed calls.",
        }
      : {}),
    preconditions: preconditionsFor(calls),
    ...(options.sharedTargetConfirmationRequired
      ? {
          requiresSharedTargetConfirmation: true as const,
          sharedTargetNote:
            "The target NoteGroup has multiple project occurrences, so this edit changes all of them. Set allowSharedTargetMutation:true only on explicit human instruction.",
        }
      : {}),
    planIsNotAPreflightToken:
      "This plan does not authorize skipping live preflight: SynthV exposes no project revision, so the target tool re-validates against the live host before writing.",
  };
}

/** 把封存好的 PlanRef 装进 apply 信封。 */
export function sealApplyEnvelope(
  envelope: ApplyEnvelope | null,
  planRef: string | string[] | null,
  expiresAt: string | null
): ApplyEnvelope | null {
  // no-change：没有 actionable 内容，apply:null 是诚实答案。
  if (!envelope?.arguments) return envelope ?? null;
  const refs = Array.isArray(planRef) ? planRef : [planRef];
  const callCount = 1 + (envelope.additionalCalls?.length ?? 0);
  if (
    refs.length !== callCount ||
    refs.some((ref) => typeof ref !== "string" || ref.length === 0) ||
    new Set(refs).size !== refs.length ||
    typeof expiresAt !== "string" ||
    expiresAt.length === 0
  ) {
    throw planSealError();
  }
  return {
    ...envelope,
    arguments: { planRef: refs[0], action: "dry_run" },
    expiresAt,
    ...(envelope.additionalCalls
      ? {
          additionalCalls: envelope.additionalCalls.map((call, index) => ({
            ...call,
            arguments: { planRef: refs[index + 1], action: "dry_run" },
          })),
        }
      : {}),
  };
}

/** 封存失败的结构化错误。 */
export function planSealError(cause?: unknown): Error & { code: string; details?: object } {
  const error: Error & { code: string; details?: object } = Object.assign(
    new Error(
      "the plan could not be sealed into an artifact, so there is no planRef to hand back; " +
        "plans are submitted by planRef only (the inline payload path was removed because it " +
        "exceeds the response budget and bypasses replay protection). If the artifact quota is " +
        "full, release old artifacts you already hold, then re-run the planner."
    ),
    { code: "PLAN_SEAL_FAILED" }
  );
  if (isRecord(cause) && typeof cause.message === "string") {
    error.details = { cause: cause.message };
  }
  return error;
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return value !== null && typeof value === "object" && !Array.isArray(value);
}
