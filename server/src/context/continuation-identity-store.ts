// continuation 身份记录的有界 TTL 存储。
//
// harmony-plan / lyric-align / quantize-plan 的 continuation 都要在跨 context 续跑时
// 校验目标是否还是同一个 NoteGroup。三者此前各带一份完全相同的存储机制：
//   1. 按 expiresAt <= now 清理过期项；
//   2. 写入前先 delete 再 set，用 Map 的插入顺序表示"写入新旧"；
//   3. 超过 256 项时淘汰最早写入的那项。
// 只有这三条是重复的，所以只有这三条进来。
//
// **这不是访问型 LRU。** get 刻意不刷新淘汰顺序，只有再次 remember 才刷新。
// 顺序表达的是"最近一次被记录"，不是"最近一次被读取"——把它改成访问型 LRU 会让
// 一轮只读校验就把本该淘汰的旧身份救活，从而改变淘汰边界上的行为。
//
// 留在各领域模块的（它们的差异是真实的，塞进来只会得到浅模块）：
//   - continuationIdentityKey：harmony 用 label+track+group 且可能返回 null，
//     lyric-align 用 JSON.stringify([track, group, startNote])，quantize 少一个字段；
//   - payload 构造：UUID、start note index、note-structure 摘要各不相同；
//   - harmony 一次记录 source/target 两项的逻辑；
//   - continuation 响应体与 workflow 文本。

/** 默认上限，与收敛前三处各自的 MAX_CONTINUATION_IDENTITIES 一致。 */
export const DEFAULT_MAX_CONTINUATION_IDENTITIES = 256;

interface ContinuationIdentityStoreOptions {
  now?: () => number;
  maxEntries?: number;
}

type ContinuationEntry<Payload extends object> = Payload & { expiresAt: number };

export class ContinuationIdentityStore<Payload extends object = Record<string, unknown>> {
  readonly now: () => number;
  readonly maxEntries: number;
  readonly entries: Map<string, ContinuationEntry<Payload>>;
  /**
   * @param {object} options
   * @param {() => number} options.now - 当前时间源（毫秒），便于测试注入。
   * @param {number} [options.maxEntries] - 上限项数，超出后淘汰最早写入项。
   */
  constructor({ now, maxEntries = DEFAULT_MAX_CONTINUATION_IDENTITIES }: ContinuationIdentityStoreOptions = {}) {
    if (typeof now !== "function") {
      throw new TypeError("ContinuationIdentityStore requires a now() function");
    }
    if (!Number.isSafeInteger(maxEntries) || maxEntries <= 0) {
      throw new TypeError("maxEntries must be a positive safe integer");
    }
    this.now = now;
    this.maxEntries = maxEntries;
    this.entries = new Map();
  }

  /**
   * 删除所有 expiresAt <= now 的项。
   * 边界是 <=：expiresAt 恰好等于 now 视为已过期，与收敛前一致。
   */
  prune() {
    const now = this.now();
    for (const [key, entry] of this.entries) {
      if (entry.expiresAt <= now) this.entries.delete(key);
    }
  }

  /**
   * 读取一项。**不刷新淘汰顺序**，也不做过期判定——过期由 prune 负责，
   * 调用方在每轮开始时先 prune 再 get，保持收敛前的时序。
   *
   * @param {string|null|undefined} key
   * @returns {object|null}
   */
  get(key: string | null | undefined): ContinuationEntry<Payload> | null {
    if (typeof key !== "string") return null;
    return this.entries.get(key) ?? null;
  }

  /**
   * 记录一项并把它移到写入顺序的末尾（先 delete 再 set）。
   * expiresAt 非有限数或已过期时不记录，与收敛前一致。
   *
   * @param {string} key
   * @param {object} payload - 领域自定义载荷，原样存放。
   * @param {number} expiresAt - 毫秒时间戳。
   * @returns {boolean} 是否真的记录了。
   */
  remember(key: string, payload: Payload, expiresAt: number): boolean {
    if (typeof key !== "string") return false;
    if (!Number.isFinite(expiresAt) || expiresAt <= this.now()) return false;
    this.entries.delete(key);
    this.entries.set(key, { ...payload, expiresAt });
    while (this.entries.size > this.maxEntries) {
      const oldest = this.entries.keys().next().value;
      if (oldest !== undefined) this.entries.delete(oldest);
    }
    return true;
  }

  /** 当前项数，仅用于测试与诊断。 */
  get size() {
    return this.entries.size;
  }
}
