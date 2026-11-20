import { codedError } from "../foundation/coded-error.js";
// Plan 执行 ledger：同一个 planRef 不得被重复 commit（计划 §4.3.1）。
//
// Plan Artifact 是不可变的，所以执行状态不能写回 artifact 本身——那会让"不可变"
// 变成一句空话，也让 contentHash 不再稳定。因此执行状态放在这个独立、有配额的
// ledger 里，与 artifact 同租期、同实例隔离。
//
// 为什么必须有它：没有 ledger 时同一个 planRef 可以被无限次 commit，而重放对某些
// mutation 不是幂等的。最直接的例子是 `mode:"add"` 的曲线补丁——它按相对量叠加，
// Note fingerprint 并未改变，因此第二次 commit 能照样通过 live preflight，然后把
// 同一段 Automation 再加一遍。preflight 无法发现这一点：工程状态确实符合计划的前提，
// 只是计划已经生效过了。这个信息只存在于"我们是否已经执行过"，别处没有。
//
// 状态机（§4.3.1）：
//   sealed → dry_run_seen → committing → committed | rolled_back | uncertain
//
// `committing` 是必需的中间态而不是实现细节：宿主调用可能在返回前失败或超时，
// 那时我们既不能说"已提交"也不能说"未提交"。落在 committing 上的 planRef 一律
// 禁止重放——重放会在一个未知状态上再叠一次写入。

export const PLAN_LEDGER_STATES = Object.freeze([
  "sealed",
  "dry_run_seen",
  "committing",
  "committed",
  "rolled_back",
  "uncertain",
] as const);

type PlanLedgerState = (typeof PLAN_LEDGER_STATES)[number];
type OwnerInstanceId = string | null;
type LedgerEntry = {
  state: PlanLedgerState;
  ownerInstanceId: OwnerInstanceId;
  registeredAt: number;
  expiresAt: number;
  dryRunCount: number;
  commitAttempts: number;
  settledStatus?: string;
};

// 终态：到达后该 planRef 永久不可再 commit。
const TERMINAL_STATES = new Set<PlanLedgerState>(["committed", "rolled_back", "uncertain"]);

// 允许 commit 的前置状态。只有 dry_run_seen——sealed 表示还没 dry-run 过。
const COMMITTABLE_STATES = new Set<PlanLedgerState>(["dry_run_seen"]);

// 结果 status -> 终态。矩阵（result-status.js）里的写入结论在这里落到 ledger 上。
const TERMINAL_BY_STATUS = Object.freeze({
  succeeded: "committed",
  no_change: "committed",
  // 补偿已读回验证成功：宿主回到原状，但正确的下一步仍是重新快照再规划，
  // 因此不允许重放同一 payload（§4.5 的 retryable 语义）。
  rolled_back: "rolled_back",
  // 以下三类都无法证明宿主的最终状态，重放会在未知之上再写一次。
  rollback_failed: "uncertain",
  partial: "uncertain",
  outcome_unknown: "uncertain",
  // 零写入的失败：计划仍然可以在修正外部条件后重试，因此回到 dry_run_seen 而非终态。
  failed: null,
  conflict: null,
} satisfies Record<string, PlanLedgerState | null>);

type SettleStatus = keyof typeof TERMINAL_BY_STATUS;

export class PlanExecutionLedger {
  private readonly now: () => number;
  readonly ttlMs: number;
  readonly maxEntries: number;
  private readonly entries = new Map<string, LedgerEntry>();

  /**
   * @param options.now 当前时间函数
   * @param options.ttlMs 与 Artifact 租期一致
   * @param options.maxEntries 条数配额
   */
  constructor({
    now = () => Date.now(),
    ttlMs = 60 * 60 * 1000,
    maxEntries = 256,
  }: { now?: () => number; ttlMs?: number; maxEntries?: number } = {}) {
    this.now = now;
    this.ttlMs = ttlMs;
    this.maxEntries = maxEntries;
  }

  /** 登记刚封存的 plan。 */
  register(planRef: string, { ownerInstanceId = null }: { ownerInstanceId?: OwnerInstanceId } = {}): LedgerEntry {
    this._prune();
    if (this.entries.has(planRef)) {
      throw codedError("PLAN_ALREADY_REGISTERED", `planRef already in the ledger: ${planRef}`);
    }
    const entry: LedgerEntry = {
      state: "sealed",
      ownerInstanceId,
      registeredAt: this.now(),
      expiresAt: this.now() + this.ttlMs,
      dryRunCount: 0,
      commitAttempts: 0,
    };
    this.entries.set(planRef, entry);
    this._enforceQuota(planRef);
    return entry;
  }

  get(planRef: string): LedgerEntry | null {
    this._prune();
    return this.entries.get(planRef) ?? null;
  }

  /** dry-run 可重复执行且不推进终态。 */
  noteDryRun(
    planRef: string,
    { ownerInstanceId = null }: { ownerInstanceId?: OwnerInstanceId } = {}
  ): LedgerEntry {
    const entry = this._require(planRef, ownerInstanceId);
    if (TERMINAL_STATES.has(entry.state) || entry.state === "committing") {
      throw codedError(
        "PLAN_ALREADY_EXECUTED",
        `planRef is ${entry.state}; re-snapshot and re-plan instead of reusing it`
      );
    }
    entry.dryRunCount += 1;
    entry.state = "dry_run_seen";
    return entry;
  }

  /**
   * 检查 planRef 此刻是否可以 commit，**不**推进状态。
   *
   * 与 beginCommit 拆开是因为两件事必须发生在不同的时刻：可否提交的判定要尽早
   * （调用方还没做任何工作就该拿到 PLAN_ALREADY_EXECUTED / PLAN_DRY_RUN_REQUIRED），
   * 而 sealed→committing 的状态推进必须紧贴宿主写入，并由同一处结清。
   * 早推进会让一次纯参数错误永久卡死 planRef；晚判定会让调用方白做一遍规范化。
   *
   * 这不是 TOCTOU 漏洞：beginCommit 仍是唯一的权威闸门，它会对同一条目重复检查。
   * 本方法只是把同一判定提前给出，好让调用方尽早失败。
   */
  assertCommittable(
    planRef: string,
    { ownerInstanceId = null }: { ownerInstanceId?: OwnerInstanceId } = {}
  ): LedgerEntry {
    const entry = this._require(planRef, ownerInstanceId);
    this._assertCommittable(entry);
    return entry;
  }

  /** 进入 commit；返回值必须在写入后交给 settle。 */
  beginCommit(
    planRef: string,
    { ownerInstanceId = null }: { ownerInstanceId?: OwnerInstanceId } = {}
  ): LedgerEntry {
    const entry = this._require(planRef, ownerInstanceId);
    this._assertCommittable(entry);
    entry.state = "committing";
    entry.commitAttempts += 1;
    return entry;
  }

  private _assertCommittable(entry: LedgerEntry): void {
    if (TERMINAL_STATES.has(entry.state) || entry.state === "committing") {
      throw codedError(
        "PLAN_ALREADY_EXECUTED",
        `planRef is ${entry.state}; a sealed plan may be committed at most once`
      );
    }
    if (!COMMITTABLE_STATES.has(entry.state)) {
      throw codedError(
        "PLAN_DRY_RUN_REQUIRED",
        "submit the same planRef with action:\"dry_run\" and read plannedDiff before committing"
      );
    }
  }

  /** 用写入结果推进终态。 */
  settle(
    planRef: string,
    status: string,
    { ownerInstanceId = null }: { ownerInstanceId?: OwnerInstanceId } = {}
  ): LedgerEntry {
    const entry = this._require(planRef, ownerInstanceId);
    if (!Object.hasOwn(TERMINAL_BY_STATUS, status)) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `status "${status}" cannot settle a plan ledger entry; it is not a write conclusion`
      );
    }
    const terminal = TERMINAL_BY_STATUS[status as SettleStatus];
    entry.state = terminal ?? "dry_run_seen";
    entry.settledStatus = status;
    return entry;
  }

  /** 可观测面，供 doctor 报告。 */
  stats() {
    this._prune();
    const byState: Partial<Record<PlanLedgerState, number>> = Object.create(null);
    for (const entry of this.entries.values()) {
      byState[entry.state] = (byState[entry.state] ?? 0) + 1;
    }
    return { entries: this.entries.size, byState, ttlMs: this.ttlMs, maxEntries: this.maxEntries };
  }

  private _require(planRef: string, ownerInstanceId: OwnerInstanceId): LedgerEntry {
    this._prune();
    const entry = this.entries.get(planRef);
    if (!entry) {
      // 找不到条目时无法证明计划未执行，因此拒绝 commit。
      throw codedError(
        "UNKNOWN_PLAN_REF",
        `planRef is not in the execution ledger (expired or never sealed): ${planRef}`
      );
    }
    if (
      ownerInstanceId !== null &&
      entry.ownerInstanceId !== null &&
      entry.ownerInstanceId !== ownerInstanceId
    ) {
      throw codedError("PLAN_TARGET_MISMATCH", "planRef belongs to a different server instance");
    }
    return entry;
  }

  private _enforceQuota(protectedRef: string): void {
    while (this.entries.size > this.maxEntries) {
      const victim = [...this.entries.keys()].find((key) => key !== protectedRef);
      if (victim === undefined) break;
      this.entries.delete(victim);
    }
  }

  private _prune(): void {
    const now = this.now();
    for (const [planRef, entry] of this.entries) {
      if (entry.expiresAt <= now) this.entries.delete(planRef);
    }
  }
}
