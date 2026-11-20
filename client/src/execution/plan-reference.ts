// 规划引用解析：把只读 plan artifact 展开为目标 mutation 工具的规范请求。
// 目标工具仍须走自己的 normalization、target resolution、shared-target 检查、live preflight 和 rollback。
import { canonicalClone } from "../foundation/canonical-json.js";
import { MUTATION_ACTIONS } from "./mutation-action.js";
import { operationNameForTool } from "../mcp/operation-catalog.js";
import { planExecutionOptionsFor } from "./plan-execution-policy.js";
import {
  assertSealedCapsuleSatisfies,
  type RangeOccurrence,
  type ScopeStoreEntry,
} from "../context/scope-source.js";
import { codedError } from "../foundation/coded-error.js";
import { isRecord } from "../contracts/value-shape.js";
import type { ArtifactStore } from "../artifacts/artifact-store.js";
import type { PlanExecutionLedger } from "./plan-ledger.js";

type MutableRecord = Record<string, unknown>;
type PlanCapsule = ScopeStoreEntry;
type PlanPayload = {
  targetTool: string;
  mutationRequest: MutableRecord;
  capsule: PlanCapsule;
};
type PlanScopeSource = { kind: "plan_capsule"; capsule: PlanCapsule };
/**
 * PlanRef 执行句柄。`run` 是唯一的 commit 窗口：它自己开、自己关。
 */
export type PreparedPlanExecution = {
  /** planRef 展开后的规范 mutation 请求；直接请求时原样透传。 */
  request: unknown;
  /** 计划自带的只读 capsule；直接请求时为 null，调用方改用 SnapshotStore。 */
  scopeSource: PlanScopeSource | null;
  /** 在 ledger 的 commit 窗口内执行宿主工作，并用其结果结清窗口。 */
  run: <T>(work: () => Promise<T>) => Promise<T>;
};
type PreparePlanExecutionOptions = {
  request: unknown;
  expectedTargetTool: string;
  sessionId?: string | null;
  artifactStore?: ArtifactStore | null;
};
type ResolvePlanReferenceOptions = {
  planRef: unknown;
  action: unknown;
  confirmations?: unknown;
  executionOptions?: unknown;
  expectedTargetTool: string;
  sessionId: string;
  artifactStore: ArtifactStore;
};
type CapsuleSource = {
  stored: ScopeStoreEntry;
  occurrence: RangeOccurrence;
  noteIndexes?: number[];
  tempoDependent?: boolean;
};
type BuildPlanArtifactOptions = {
  targetTool: string;
  mutationRequest: MutableRecord;
  targetGroupUuid?: string;
  occurrence?: number;
  expectedTimeOffsetBlick?: number;
  fingerprints?: MutableRecord;
  capsule?: CapsuleSource;
};

/**
 * 解析 planRef，返回目标 mutation 工具的规范请求。
 *
 * **不推进 ledger 状态**，只在 commit 时校验此刻是否可提交。sealed→committing 的推进
 * 归 preparePlanExecution().run() 所有，因为它必须紧贴宿主写入并由同一处结清。
 *
 * @param {object} options
 * @param {string} options.planRef - 裸 artifactId 字符串（§4.3）
 * @param {string} options.expectedTargetTool - 调用方期望的目标工具名
 * @param {string} options.sessionId
 * @param {ArtifactStore} options.artifactStore - 其 planLedger 缺省时不做执行态检查
 * @returns {{ targetTool: string, mutationRequest: object, ledgerRef: string|null }}
 */
export function resolvePlanReference({
  planRef,
  action,
  confirmations,
  executionOptions,
  expectedTargetTool,
  sessionId,
  artifactStore,
}: ResolvePlanReferenceOptions) {
  if (typeof planRef !== "string" || planRef.length === 0) {
    throw codedError("INVALID_ARGUMENTS", "planRef must be the artifactId string from apply.planRef");
  }

  // 目标校验完全在服务端：kind、实例归属与 targetTool 都按 artifactId 查 sealed
  // payload 得到。调用方回传 contentHash 从不构成校验——它与 artifactId 出自同一次
  // 响应，不匹配只说明调用方改坏了自己刚收到的东西。
  const artifact = artifactStore.resolve({
    artifactId: planRef,
    expectedKind: "plan",
    sessionId,
  });

  const plan = asPlanPayload(artifact.payload);
  if (plan.targetTool !== expectedTargetTool) {
    throw codedError(
      "PLAN_TARGET_MISMATCH",
      `plan targets ${plan.targetTool}, expected ${expectedTargetTool}`
    );
  }
  if (!MUTATION_ACTIONS.some((candidate) => candidate === action)) {
    throw codedError("INVALID_ARGUMENTS", "planRef action must be dry_run or commit");
  }
  // PlanRef 始终消费自身封存的只读 capsule。若原 Context 尚在时改走 SnapshotStore，
  // 同一个计划就会在 TTL 前后进入两套 target-resolution 路径，只有过期后才暴露缺陷。
  if (!plan.capsule) {
    throw codedError("PLAN_CAPSULE_INCOMPLETE", "plan artifact does not contain a scope capsule");
  }
  assertSealedCapsuleSatisfies(
    operationNameForTool(plan.targetTool),
    plan.capsule,
    plan.capsule.epoch
  );
  const scopeSource = { kind: "plan_capsule" as const, capsule: cloneValue(plan.capsule) };

  const mutationRequest = cloneValue(plan.mutationRequest);
  // Plan capsule 只封存目标 occurrence，因此它在 capsule 内的 ordinal 恒为 0。
  // PlanRef 始终使用 capsule，因此这里无条件把原 Context ordinal 重映射为 0。
  if (Number.isSafeInteger(mutationRequest.occurrence)) mutationRequest.occurrence = 0;
  const target = isRecord(mutationRequest.target) ? mutationRequest.target : null;
  if (target && Number.isSafeInteger(target.occurrence)) {
    target.occurrence = 0;
  }
  // 执行请求只带 action（§10.6）；dryRun 布尔已从整个 surface 删除。
  mutationRequest.action = action;
  applyConfirmations(mutationRequest, expectedTargetTool, confirmations);
  applyExecutionOptions(mutationRequest, expectedTargetTool, executionOptions);

  // ledger 检查必须排在**全部纯参数校验之后**：一个连参数都没通过校验的请求根本没碰
  // 宿主，不该在 ledger 上留下任何痕迹。而它又必须排在返回调用方之前——否则调用方会
  // 先把一个早已提交的计划规范化一遍，才在动手时才发现它不能提交。
  //
  // 这里只**检查**不推进。推进（beginCommit）归 run() 所有：先前 resolve 里就推进的
  // 写法让「窗口何时打开」与「谁负责关闭」分处两个模块，于是每个调用方都得自己记得在
  // 每条返回路径上 settle，而 note-patch / note-structure 的 normalizeRequest 抛错路径
  // 就漏掉了这一步——条目停在 committing，后续 commit 一律 PLAN_ALREADY_EXECUTED，
  // 而宿主从未被触碰。
  const planLedger = artifactStore.planLedger ?? null;
  if (planLedger) {
    if (action === "commit") planLedger.assertCommittable(planRef);
    else planLedger.noteDryRun(planRef);
  }

  return {
    targetTool: plan.targetTool,
    mutationRequest,
    // commit 的结果必须回填 ledger；null 表示这次不是 commit 或未启用 ledger。
    ledgerRef: planLedger && action === "commit" ? planRef : null,
    scopeSource,
  };
}

/**
 * PlanRef 执行适配器：把「展开 planRef」与「持有 ledger 的 commit 窗口」收敛到一处。
 *
 * 直接请求（无 planRef）原样透传，`run` 退化为直接调用——调用方因此不需要分支。
 *
 * 关键契约由 `run` 自己持有，而不是交给调用方记住：
 *
 *   1. `beginCommit` 只在 `run` 内部、紧贴宿主工作之前发生。调用方在 `run` 之前做的
 *      一切（normalizeRequest 等纯校验）抛错都不会在 ledger 上留痕。
 *   2. 正常返回的窗口必定被结清：`run` 拿到结果后立刻 settle，调用方无从跳过。
 *      抛错则**刻意不**结清，停在 `committing`——那正是「已开始提交、结局未知」的诚实
 *      状态。dry-run 也不得重开提交窗口；必须重新快照并生成新计划。
 *
 * 曾经这两条都是调用方的义务，四个 executor 里有两个漏了第一条。
 */
export function preparePlanExecution({
  request,
  expectedTargetTool,
  sessionId,
  artifactStore,
}: PreparePlanExecutionOptions): PreparedPlanExecution {
  const requestRecord = isRecord(request) ? request : {};
  if (!requestRecord.planRef || !artifactStore || !sessionId) {
    return {
      request,
      scopeSource: null,
      run: async (work) => work(),
    };
  }
  const resolved = resolvePlanReference({
    planRef: requestRecord.planRef,
    action: requestRecord.action,
    confirmations: requestRecord.confirmations,
    executionOptions: requestRecord.executionOptions,
    expectedTargetTool,
    sessionId,
    artifactStore,
  });
  const planLedger = artifactStore.planLedger ?? null;
  const ledgerRef = resolved.ledgerRef;
  return {
    request: resolved.mutationRequest,
    scopeSource: resolved.scopeSource,
    run: async (work) => {
      if (!planLedger || !ledgerRef) return work();
      planLedger.beginCommit(ledgerRef);
      const result = await work();
      return settlePlanLedger(planLedger, ledgerRef, result);
    },
  };
}

/**
 * 用写入结果推进 ledger 终态。
 *
 * **不导出**：调用时机是 preparePlanExecution().run() 的内部不变量。以前它是导出的，
 * 于是「窗口谁来关」变成四个 executor 各自的义务，而 JSDoc 里写着「必须在每条返回
 * 路径上调用」的那句话拦不住任何人漏掉一条。零写入的失败（failed/conflict）由 ledger
 * 自己退回 dry_run_seen，因此这里无须区分。
 */
function settlePlanLedger<T>(
  planLedger: PlanExecutionLedger | null | undefined,
  ledgerRef: string | null,
  result: T
): T {
  if (!planLedger || !ledgerRef) return result;
  const status = isRecord(result) && typeof result.status === "string" ? result.status : null;
  // status 不在写入结论矩阵里（例如 dry_run）说明调用方把非 commit 结果传了进来；
  // 静默忽略比抛错更危险，但这里也不能让一次记账失败掩盖真实的写入结果。
  try {
    if (status) planLedger.settle(ledgerRef, status);
  } catch {
    // ledger 记账失败不改变宿主已经发生的事实，因此不覆盖 result。
  }
  return result;
}

/**
 * 构建用于封存的 plan payload。
 *
 * @param {object} options
 * @param {string} options.targetTool
 * @param {object} options.mutationRequest
 * @param {string} [options.targetGroupUuid]
 * @param {number} [options.occurrence]
 * @param {number} [options.expectedTimeOffsetBlick]
 * @param {object} [options.fingerprints]
 * @param {{stored: object, occurrence: object, noteIndexes?: number[]}} options.capsule
 *   要封存的 context capsule 来源。capsule **只能**在这里构造：以前
 *   capsule builder 是导出的，于是"构造 capsule"和"校验 capsule 是否完整"
 *   分处两个模块，没有任何一处同时看得见两侧——`groupNoteCount` 被漏封存的缺陷正是
 *   藏在这道缝里。现在唯一的入口就是这个函数，构造完立刻校验。
 * @returns {{ kind: "plan", payload: object }}
 */
export function buildPlanArtifact({
  targetTool,
  mutationRequest,
  targetGroupUuid,
  occurrence,
  expectedTimeOffsetBlick,
  fingerprints = {},
  capsule,
}: BuildPlanArtifactOptions) {
  if (capsule === undefined) {
    throw codedError("PLAN_CAPSULE_INCOMPLETE", "an actionable plan must seal a scope capsule");
  }
  const sealedCapsule = buildPlanCapsule(capsule.stored, capsule.occurrence, {
    noteIndexes: capsule.noteIndexes,
    tempoDependent: capsule.tempoDependent,
  });
  // capsule 完整性在**封存时**校验，而不是等 apply 走到一半。
  //
  // 这条校验（CAPSULE_REQUIREMENTS_BY_OPERATION + assertCapsuleSatisfies）此前只被
  // 测试调用过，生产路径一次都没走到——于是 capsule 漏掉 groupNoteCount 的真实缺陷
  // 一直没人发现：每个越界检查都写成 `groupNoteCount ?? fingerprints.length`，而
  // capsule 只封存被触及的那几个指纹，回退值因此是被过滤后的数量。
  //
  // 放在这里而不是 resolve 时：封存是 planner 自己的代码路径，此刻失败指向的是
  // planner 少存了东西；等到 resolve 才发现，报错会出现在无辜的执行方那一侧。
  assertSealedCapsuleSatisfies(
    operationNameForTool(targetTool),
    sealedCapsule,
    sealedCapsule.epoch
  );
  return {
    kind: "plan",
    payload: {
      targetTool,
      mutationRequest,
      ...(targetGroupUuid !== undefined ? { targetGroupUuid } : {}),
      ...(occurrence !== undefined ? { occurrence } : {}),
      ...(expectedTimeOffsetBlick !== undefined ? { expectedTimeOffsetBlick } : {}),
      fingerprints,
      capsule: sealedCapsule,
    },
  };
}

// 选择器是组内 index（§3.1）。不传表示"封存全部指纹"。
//
// **不导出**：capsule 的唯一构造入口是 buildPlanArtifact，它构造完立刻校验完整性。
// 以前这个函数是导出的，于是五个 planner 各自构造 capsule、而校验器住在另一个模块里，
// 两边谁也不认识谁——那道缝正是 groupNoteCount 缺陷藏身的地方。
function buildPlanCapsule(
  stored: ScopeStoreEntry,
  occurrence: RangeOccurrence,
  { noteIndexes, tempoDependent = false }: Pick<CapsuleSource, "noteIndexes" | "tempoDependent"> = {}
): ScopeStoreEntry {
  if (!stored || typeof stored.contextId !== "string" || !occurrence) {
    throw codedError("INVALID_ARGUMENTS", "plan context snapshot requires a stored context and occurrence");
  }
  if (tempoDependent && (
    typeof stored.context.quarterBlick !== "number" || stored.context.quarterBlick <= 0 ||
    !Number.isSafeInteger(stored.context.quarterBlick) ||
    !Array.isArray(stored.context.tempoMarks) || stored.context.tempoMarks.length === 0 ||
    !stored.context.tempoMarks.every((mark) => isRecord(mark) &&
      typeof mark.positionBlick === "number" && Number.isFinite(mark.positionBlick) &&
      typeof mark.positionSeconds === "number" && Number.isFinite(mark.positionSeconds) &&
      typeof mark.bpm === "number" && Number.isFinite(mark.bpm) && mark.bpm > 0)
  )) {
    throw codedError("PLAN_CAPSULE_INCOMPLETE", "seconds-based plans require a usable tempo map and quarter timebase");
  }
  const fingerprints = Array.isArray(occurrence.noteFingerprints)
    ? occurrence.noteFingerprints
    : [];
  let selectedFingerprints = fingerprints;
  if (noteIndexes !== undefined) {
    // 选择器是组内 index（§3.1）：字符串 ID 只是同一事实的更长写法，而 index 在
    // 快照里稳定、能直接与 expectedNotes 对齐。
    if (
      !Array.isArray(noteIndexes) ||
      noteIndexes.some((index) => !Number.isSafeInteger(index) || index < 0)
    ) {
      throw codedError(
        "INVALID_ARGUMENTS",
        "plan context snapshot noteIndexes must be non-negative integers"
      );
    }
    const requested = new Set<number>(noteIndexes);
    selectedFingerprints = fingerprints.filter(
      (fingerprint) => isRecord(fingerprint) && requested.has(fingerprint.indexInGroup)
    );
    if (selectedFingerprints.length !== requested.size) {
      throw codedError(
        "INVALID_ARGUMENTS",
        "plan context snapshot noteIndexes must belong to the selected occurrence"
      );
    }
  }
  // Capsule 只保留恢复 live preflight 所需字段；分析结果、voice、Automation 等大块数据不进入计划。
  const minimalOccurrence: RangeOccurrence = {
    // capsule 只封存一个 occurrence，因此它在 capsule 内的 ordinal 恒为 0——原 Context
    // 里的 ordinal 不能带进来：capsule 的 occurrences 数组只有一项，带一个非 0 的编号
    // 会让 scope-source 的 ordinal 一致性检查（正确地）拒绝它。
    occurrence: 0,
    trackIndex: occurrence.trackIndex,
    groupIndex: occurrence.groupIndex,
    targetGroupUuid: occurrence.targetGroupUuid,
    ...(typeof occurrence.timeOffsetBlick === "number" && Number.isFinite(occurrence.timeOffsetBlick)
      ? { timeOffsetBlick: occurrence.timeOffsetBlick }
      : {}),
    ...(typeof occurrence.pitchOffsetSemitone === "number" &&
    Number.isFinite(occurrence.pitchOffsetSemitone)
      ? { pitchOffsetSemitone: occurrence.pitchOffsetSemitone }
      : {}),
    // groupNoteCount 必须原样封存，绝不能靠 noteFingerprints.length 推导。
    //
    // capsule 通常只保留被计划触及的那几个音符（noteIndexes 过滤），而每个越界检查
    // 都写成 `occurrence.groupNoteCount ?? fingerprints.length`。少了它，回退值就是
    // **被过滤后**的数量：一个 9 音符的组只封存 1 个指纹时，note 5 会被判成
    // NOTE_INDEX_OUT_OF_RANGE——那是个假的结构漂移报告，而真正的越界与它无法区分。
    groupNoteCount:
      occurrence.groupNoteCount ?? (Array.isArray(fingerprints) ? fingerprints.length : 0),
    sharedTargetOccurrences: Array.isArray(occurrence.sharedTargetOccurrences)
      ? occurrence.sharedTargetOccurrences
      : [],
    noteFingerprints: selectedFingerprints,
  };
  return {
    epoch: stored.epoch,
    context: {
      kind: ((isRecord(stored.context) ? stored.context.kind : undefined) ?? "range") as "range",
      occurrences: [minimalOccurrence],
      ...(tempoDependent ? {
        quarterBlick: stored.context.quarterBlick,
        tempoMarks: cloneValue(stored.context.tempoMarks),
      } : {}),
    },
  };
}

function applyConfirmations(
  request: MutableRecord,
  targetTool: string,
  confirmations: unknown
): void {
  if (confirmations === undefined) return;
  if (!isRecord(confirmations)) {
    throw codedError("INVALID_ARGUMENTS", "confirmations must be an object");
  }
  const unknown = Object.keys(confirmations).filter((key) => key !== "allowSharedTargetMutation");
  if (unknown.length > 0) {
    throw codedError("INVALID_ARGUMENTS", `unknown confirmation: ${unknown.join(", ")}`);
  }
  if (
    confirmations.allowSharedTargetMutation !== undefined &&
    typeof confirmations.allowSharedTargetMutation !== "boolean"
  ) {
    throw codedError("INVALID_ARGUMENTS", "allowSharedTargetMutation confirmation must be a boolean");
  }
  if (confirmations.allowSharedTargetMutation === undefined) return;
  if (targetTool === "sv_patch_notes" || targetTool === "sv_restructure_notes") {
    request.allowSharedTargetMutation = confirmations.allowSharedTargetMutation;
    return;
  }
  request.target = {
    ...(isRecord(request.target) ? request.target : {}),
    allowSharedTargetMutation: confirmations.allowSharedTargetMutation,
  };
}

function applyExecutionOptions(
  request: MutableRecord,
  targetTool: string,
  executionOptions: unknown
): void {
  if (executionOptions === undefined) return;
  if (!isRecord(executionOptions)) {
    throw codedError("INVALID_ARGUMENTS", "executionOptions must be an object");
  }
  const allowed = planExecutionOptionsFor(targetTool);
  const unknown = Object.keys(executionOptions).filter((key) => !Object.hasOwn(allowed, key));
  if (unknown.length > 0) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `executionOptions not supported by ${targetTool}: ${unknown.join(", ")}`
    );
  }
  Object.assign(request, cloneValue(executionOptions));
}

function cloneValue<T>(value: T): T {
  return canonicalClone(value) as T;
}

// ArtifactStore 的 payload 是 `unknown`：它存任何 kind，无从静态知道自己装的是什么。
// 因此收窄发生在**读取处**，而不是靠让 store 假装自己只存 plan。以前 plan-reference
// 自己声明了一个「payload 是 PlanPayload」的 ArtifactStore 结构类型，与真实类型并不
// 兼容，于是 5 个服务的接线只能靠 constructJs 抹掉类型才编得过——参数顺序写错、
// option 键名拼错都不会报错，只在对着真实宿主跑时才炸。
function asPlanPayload(payload: unknown): PlanPayload {
  if (!isRecord(payload) || typeof payload.targetTool !== "string") {
    throw codedError("PLAN_PAYLOAD_MALFORMED", "plan artifact payload does not declare a targetTool");
  }
  if (!isRecord(payload.mutationRequest)) {
    throw codedError(
      "PLAN_PAYLOAD_MALFORMED",
      "plan artifact payload does not contain a mutationRequest object"
    );
  }
  return payload as unknown as PlanPayload;
}
