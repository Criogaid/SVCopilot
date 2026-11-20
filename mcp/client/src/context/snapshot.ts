import { randomBytes } from "node:crypto";

import { analyzePhonemeResult, observedArrayIndices } from "../domains/notes/phoneme-state.js";
import { collectHandleRefs } from "../host/protocol/wire-codec.js";
import { normalizeVoiceParameters } from "../domains/voice/voice-parameters.js";
import { ServiceTiming } from "../foundation/service-timing.js";
import { projectNoteFingerprint } from "../domains/notes/note-fingerprint-reader.js";
import { toExternalHostIndex } from "../host/protocol/host-index.js";
import { codedError } from "../foundation/coded-error.js";
import { isRecord } from "../contracts/value-shape.js";
import { DirectHostSession, type DirectLease } from "../host/direct/direct-session.js";
import { isCaptureError, type CapturedGroup } from "../host/direct/read-captures.js";

// 宿主调度器按运行时方法名返回不同形状，此边界无法静态枚举。
export type HostValue = any;

type ContextUnavailableReason =
  | "unknown"
  | "expired"
  | "epoch_changed"
  | "invalidated_by_mutation"
  | "evicted_by_quota";

interface ContextQuotas {
  maxEntries: number;
  maxContextBytes: number;
  maxTotalBytes: number;
  maxTombstones: number;
}

interface SnapshotStoreOptions {
  ttlMs?: number;
  quotas?: Partial<ContextQuotas>;
  now?: () => number;
}

export type SnapshotEntry = Record<string, HostValue> & {
  contextId: string;
  epoch: number;
  context: Record<string, HostValue>;
  createdAt: number;
  expiresAt: number;
  accountedBytes: number;
};

interface SnapshotRequest {
  pageSize?: unknown;
  cursor?: unknown;
  scope?: unknown;
  include?: unknown;
}

interface SnapshotServiceOptions {
  store?: SnapshotStore;
  now?: () => number;
}

export interface HostSession {
  epoch(): number;
  roots(): Promise<HostValue>;
  call(input: Record<string, HostValue>): Promise<HostValue>;
  index(input: Record<string, HostValue>): Promise<HostValue>;
  free(handle: HostValue): Promise<unknown>;
  supportsOp?(operation: string): boolean;
  bulk?(command: Record<string, unknown>): Promise<unknown>;
}

export interface ExclusiveSession {
  withExclusive<T>(callback: (host: HostSession) => Promise<T>): Promise<T>;
}

export interface HostScope {
  roots(): Promise<HostValue>;
  call(handle: HostValue, method: string, args?: HostValue[], options?: Record<string, HostValue>): Promise<HostValue>;
  index(field: string, handle?: HostValue): Promise<HostValue>;
  releaseAll(): Promise<void>;
}

interface NormalizedSnapshotScope {
  kind: "selection" | "project" | "group";
  trackIndex?: number;
  groupIndex?: number;
}

interface TrackSummary extends Record<string, HostValue> {
  index: number;
  name: HostValue;
  groupCount: number;
  groups?: GroupSummary[];
  continuedFromPreviousPage?: boolean;
  continuesOnNextPage?: boolean;
  fragment?: boolean;
}

interface GroupSummary extends Record<string, HostValue> {
  index: number;
  instrumental: boolean;
  noteCount: number;
  processing?: HostValue;
  name?: HostValue;
  uuid?: HostValue;
  voice?: HostValue;
}

export const SNAPSHOT_PAGE_SIZE_POLICY = Object.freeze({
  minimum: 1,
  maximum: 200,
  default: 100,
});
export const SNAPSHOT_SCOPE_KINDS = Object.freeze(["selection", "project", "group"]);
export const SNAPSHOT_INCLUDE_KINDS = Object.freeze([
  "structure",
  "notes",
  "voiceParameters",
  "processing",
]);
export const EDITABLE_GROUP_CONTEXT_KINDS = Object.freeze(
  SNAPSHOT_SCOPE_KINDS.filter((kind) => kind !== "project")
);
const SNAPSHOT_DEFAULT_INCLUDES = Object.freeze({
  selection: Object.freeze(["notes", "voiceParameters", "processing"]),
  traversal: Object.freeze(["structure"]),
});
export const MAX_SNAPSHOT_NOTES = 2_000;
export const MAX_PROJECT_PAGE_ITEMS = 16;

export function isEditableGroupSnapshotContext(context: unknown): boolean {
  if (!isRecord(context)) return false;
  return EDITABLE_GROUP_CONTEXT_KINDS.includes(
    (context as Record<string, unknown>).kind as string
  );
}

// TTL 从 5 分钟提高到 30 分钟，消除「读大 Artifact -> 分析 -> 生成大请求 ->
// UNKNOWN_CONTEXT」整轮重做。但延长租期必须与字节配额同时落地：否则 64 个
// 373-note Context 可以长期共存，把 TTL 收益换成无界驻留内存。
export const DEFAULT_CONTEXT_TTL_MS = 30 * 60_000;
export const MAX_CONTEXT_TTL_MS = 60 * 60_000;
export const DEFAULT_CONTEXT_QUOTAS = Object.freeze({
  maxEntries: 64,
  maxContextBytes: 8 * 1024 * 1024,
  maxTotalBytes: 64 * 1024 * 1024,
  // tombstone 让 UNKNOWN_CONTEXT 能区分 expired / evicted_by_quota /
  // invalidated_by_mutation / epoch_changed，而不是一律报 unknown。
  maxTombstones: 256,
});

// Context 失效原因。伪造的 ID 只能是 unknown，不得声称可恢复。
export const CONTEXT_UNAVAILABLE_REASONS = Object.freeze([
  "unknown",
  "expired",
  "epoch_changed",
  "invalidated_by_mutation",
  "evicted_by_quota",
]);

export class SnapshotStore {
  readonly ttlMs: number;
  readonly quotas: ContextQuotas;
  readonly now: () => number;
  readonly entries: Map<string, SnapshotEntry>;
  readonly tombstones: Map<string, { reason: ContextUnavailableReason; at: number }>;
  accountedBytes: number;
  evictions: number;

  constructor({
    ttlMs = DEFAULT_CONTEXT_TTL_MS,
    quotas = {},
    now = () => Date.now(),
  }: SnapshotStoreOptions = {}) {
    if (!Number.isSafeInteger(ttlMs) || ttlMs <= 0) {
      throw new TypeError("SnapshotStore ttlMs must be a positive safe integer");
    }
    this.ttlMs = Math.min(ttlMs, MAX_CONTEXT_TTL_MS);
    this.quotas = {
      ...DEFAULT_CONTEXT_QUOTAS,
      ...quotas,
    };
    this.now = now;
    this.entries = new Map();
    // contextId -> { reason, at }。只登记失效原因和时间，不留内容。
    this.tombstones = new Map();
    this.accountedBytes = 0;
    this.evictions = 0;
  }

  create(
    snapshot: Record<string, HostValue>,
    prepare?: (entry: SnapshotEntry) => undefined
  ): SnapshotEntry {
    this._prune();
    const contextId = createContextId();
    const entry = {
      ...snapshot,
      contextId,
      createdAt: this.now(),
      expiresAt: this.now() + this.ttlMs,
    } as SnapshotEntry;
    prepare?.(entry);
    entry.accountedBytes = estimateRetainedBytes(entry);
    this._admit(entry);
    return this.entries.get(contextId)!;
  }

  get(contextId: string): SnapshotEntry | null {
    this._prune();
    return this.entries.get(contextId) ?? null;
  }

  /**
   * Context 不可用的原因。有界 tombstone 之外一律是 unknown——伪造的 ID
   * 不得被描述成"过期"，那会让调用方以为重试或重新快照必然可行。
   *
   * @param {string} contextId
   * @returns {"unknown"|"expired"|"epoch_changed"|"invalidated_by_mutation"|"evicted_by_quota"}
   */
  reasonFor(contextId: string): ContextUnavailableReason | null {
    this._prune();
    if (this.entries.has(contextId)) return null;
    return this.tombstones.get(contextId)?.reason ?? "unknown";
  }

  delete(contextId: string, reason: ContextUnavailableReason = "invalidated_by_mutation"): boolean {
    const entry = this.entries.get(contextId);
    if (!entry) return false;
    this.accountedBytes -= entry.accountedBytes ?? 0;
    this.entries.delete(contextId);
    this._tombstone(contextId, reason);
    return true;
  }

  /** 首次写入前失效相关快照；回滚或结局未知也不重新启用旧证据。 */
  invalidateGroup(
    epoch: number,
    target: { targetGroupUuid?: string | null; trackIndex?: number; groupIndex?: number },
    contextId?: string
  ): void {
    for (const [id, entry] of this.entries) {
      if (entry.epoch !== epoch) continue;
      const context = entry.context;
      const occurrences = context.kind === "range" ? context.occurrences : [context];
      const related = Array.isArray(occurrences) && occurrences.some((occurrence) => {
        const uuid = occurrence.targetGroupUuid ?? entry.baseData?.group?.uuid
          ?? entry.baseData?.tracks?.[0]?.groups?.[0]?.uuid;
        return (typeof target.targetGroupUuid === "string" && target.targetGroupUuid === uuid) ||
          (typeof target.trackIndex === "number" && typeof target.groupIndex === "number" &&
            occurrence.trackIndex === target.trackIndex && occurrence.groupIndex === target.groupIndex);
      });
      if (id === contextId || context.kind === "project" || related) this.delete(id);
    }
  }


  /**
   * 存储可观测面，供 doctor 报告。accountedBytes 是逻辑驻留字节
   * （canonical payload 的 UTF-8 bytes），不是 V8 heap 实测值。
   */
  stats() {
    this._prune();
    return {
      entries: this.entries.size,
      accountedBytes: this.accountedBytes,
      evictions: this.evictions,
      ttlMs: this.ttlMs,
      maxTotalBytes: this.quotas.maxTotalBytes,
    };
  }

  encodeCursor(contextId: string, offset: number, kind = "notes"): string {
    return Buffer.from(JSON.stringify({ contextId, offset, kind }), "utf8").toString("base64url");
  }

  decodeCursor(cursor: string): { contextId: string; offset: number; kind?: string } | null {
    try {
      const parsed = JSON.parse(Buffer.from(cursor, "base64url").toString("utf8"));
      if (
        typeof parsed.contextId !== "string" ||
        !Number.isSafeInteger(parsed.offset) ||
        (parsed.kind !== undefined && typeof parsed.kind !== "string")
      ) {
        return null;
      }
      return parsed;
    } catch {
      return null;
    }
  }

  _admit(entry: SnapshotEntry): void {
    const maxBytes = Math.min(this.quotas.maxContextBytes, this.quotas.maxTotalBytes);
    if (entry.accountedBytes > maxBytes) {
      throw codedError(
        "CONTEXT_CAPACITY_EXCEEDED",
        `snapshot context ${entry.accountedBytes} bytes exceeds max ${maxBytes}`
      );
    }
    this.entries.set(entry.contextId, entry);
    this.accountedBytes += entry.accountedBytes;
    this.tombstones.delete(entry.contextId);
    this._enforceQuotas(entry.contextId);
  }

  // 当前新建 Context 必须返回给调用方，淘汰时仅保护它。
  _enforceQuotas(protectedId: string): void {
    while (
      this.entries.size > this.quotas.maxEntries ||
      this.accountedBytes > this.quotas.maxTotalBytes
    ) {
      const victim = this._oldestEvictable(protectedId);
      if (victim === null) break;
      const entry = this.entries.get(victim)!;
      this.accountedBytes -= entry.accountedBytes ?? 0;
      this.entries.delete(victim);
      this._tombstone(victim, "evicted_by_quota");
      this.evictions += 1;
    }
  }

  _oldestEvictable(protectedId: string): string | null {
    for (const key of this.entries.keys()) {
      if (key === protectedId) continue;
      return key;
    }
    return null;
  }

  _tombstone(contextId: string, reason: ContextUnavailableReason): void {
    this.tombstones.set(contextId, { reason, at: this.now() });
    while (this.tombstones.size > this.quotas.maxTombstones) {
      const oldest = this.tombstones.keys().next().value;
      if (oldest !== undefined) this.tombstones.delete(oldest);
    }
  }

  _prune() {
    const now = this.now();
    for (const [key, entry] of this.entries) {
      if (entry.expiresAt <= now) {
        this.accountedBytes -= entry.accountedBytes ?? 0;
        this.entries.delete(key);
        this._tombstone(key, "expired");
      }
    }
    // tombstone 也必须有界：按 TTL 之外再留一个 TTL 的诊断窗口。
    const cutoff = now - this.ttlMs;
    for (const [key, record] of this.tombstones) {
      if (record.at <= cutoff) this.tombstones.delete(key);
    }
  }
}

/**
 * 统一的 UNKNOWN_CONTEXT 错误。Context 失效有五种原因，调用方的正确动作各不相同：
 * expired / evicted_by_quota 重新快照即可；epoch_changed 说明桥重连过；
 * invalidated_by_mutation 说明写入已尝试，旧快照不可复用；unknown 则可能根本是伪造的 ID。
 * 只报一个笼统的"not found or expired"会让模型猜。
 *
 * @param {SnapshotStore} store
 * @param {string} contextId
 * @param {string} [label] - 多 context 请求里用于定位是哪一个
 * @returns {Error}
 */
export function unknownContextError(
  store: SnapshotStore,
  contextId: string,
  label?: string
): Error & { code: string; details: { reason: ContextUnavailableReason } } {
  const reason = store?.reasonFor?.(contextId) ?? "unknown";
  const prefix = label ? `${label}: ` : "";
  return Object.assign(
    new Error(`${prefix}contextId is not available (${reason}); re-run sv_snapshot_range`),
    { code: "UNKNOWN_CONTEXT", details: { reason } }
  );
}

// 96-bit Base64URL 随机值，不使用 UUID 文本，也不编码时间或宿主身份。

function createContextId() {
  return `c_${randomBytes(12).toString("base64url")}`;
}

// 逻辑驻留字节：canonical payload 的 UTF-8 bytes。这不是 V8 heap 实测值，
// 字段名（accountedBytes）必须体现这一点，避免被当成真实内存占用。
function estimateRetainedBytes(entry: SnapshotEntry): number {
  try {
    return Buffer.byteLength(JSON.stringify(entry) ?? "", "utf8");
  } catch {
    // 循环引用等无法序列化的情况不应让快照失败；退化为 0 并继续按条数配额约束。
    return 0;
  }
}

export class SnapshotService {
  readonly session: ExclusiveSession | DirectHostSession;
  readonly store: SnapshotStore;
  readonly now: () => number;

  constructor(
    session: ExclusiveSession | DirectHostSession,
    { store = new SnapshotStore(), now = () => Date.now() }: SnapshotServiceOptions = {}
  ) {
    this.session = session;
    this.store = store;
    this.now = now;
  }

  async snapshot(request: SnapshotRequest = {}) {
    const timer = new ServiceTiming({
      now: this.now,
      phaseNames: ["hostReadMs", "serializationMs"],
    });
    const pageSize = normalizePageSize(request.pageSize);
    if (request.cursor !== undefined) return this._readCursor(request.cursor, pageSize, timer);

    const scope = normalizeScope(request.scope);
    const include = new Set(
      Array.isArray(request.include)
        ? request.include
        : scope.kind === "selection"
          ? SNAPSHOT_DEFAULT_INCLUDES.selection
          : SNAPSHOT_DEFAULT_INCLUDES.traversal
    );
    timer.requestCoordinator();
    if (this.session instanceof DirectHostSession) {
      return this.session.withExclusive((lease) => this.readDirectPage(lease, scope, include, pageSize, timer));
    }

    return this.session.withExclusive(async (host) => {
      timer.acquiredCoordinator();
      const capture = createHostScope(host);
      try {
        const roots = await timer.measure("hostReadMs", () => capture.roots());
        const observedAt = new Date(this.now()).toISOString();
        if (scope.kind === "project") {
          const trackCount = await capture.call(roots.project, "getNumTracks");
          const stored = this.store.create({
            epoch: host.epoch(),
            scope,
            observedAt,
            context: { kind: "project" },
            // 跨页只保存位置和纯数据，绝不让 Lua handle 跨请求存活。
            traversal: initialProjectTraversal(trackCount),
            include: [...include],
          });
          // 必须等待整页结束；外层 finally 会释放本页登记的全部 handle。
          const result = await timer.measure("hostReadMs", () =>
            captureProjectPage(capture, roots, stored, pageSize, this.store)
          );
          return { ...result, timings: timer.finish() };
        }
        const captured = await timer.measure("hostReadMs", async () =>
          scope.kind === "selection"
            ? captureSelection(capture, roots, include)
            : captureGroup(
                capture,
                roots,
                scope as NormalizedSnapshotScope & { trackIndex: number; groupIndex: number },
                include
              )
        );
        return await this.storeSnapshotCapture(captured, scope, observedAt, host.epoch(), pageSize, timer);
      } finally {
        await capture.releaseAll();
      }
    });
  }
  private async storeSnapshotCapture(
    captured: ReturnType<typeof formatSelectionCapture> | ReturnType<typeof formatGroupCapture>,
    scope: NormalizedSnapshotScope,
    observedAt: string,
    epoch: number,
    pageSize: number,
    timer: ServiceTiming
  ) {
    const stored = this.store.create({ epoch, scope, observedAt, ...captured });
    const result = await timer.measure("serializationMs", async () =>
      formatSnapshotPage(stored, 0, pageSize, this.store)
    );
    return { ...result, timings: timer.finish() };
  }

  private async readDirectPage(
    lease: DirectLease,
    scope: NormalizedSnapshotScope,
    include: Set<string>,
    pageSize: number,
    timer: ServiceTiming,
    stored?: SnapshotEntry,
    cursorOffset?: number
  ) {
    timer.acquiredCoordinator();
    if (stored) {
      this.getContext(stored.contextId, lease.epoch());
      if (stored.traversal.page !== cursorOffset) throw codedError("STALE_CURSOR", "project cursor has already been consumed");
    }
    const position = stored ? {
      trackIndex: stored.traversal.trackIndex,
      groupIndex: stored.traversal.groupIndex,
      noteIndex: stored.traversal.noteIndex,
    } : undefined;
    const previousTrack = position && stored?.traversal.trackSummaries[position.trackIndex];
    const observed = await timer.measure("hostReadMs", () => lease.read("snapshotV1", {
      scope, include: [...include],
      limit: scope.kind === "project" ? Math.min(pageSize, MAX_PROJECT_PAGE_ITEMS) : MAX_SNAPSHOT_NOTES,
      ...(position && stored ? { position, trackCount: stored.traversal.trackCount } : {}),
      ...(previousTrack ? { trackSummary: previousTrack } : {}),
    }));
    if (stored) this.getContext(stored.contextId, observed.epoch);
    const captured = observed.data;
    if (isCaptureError(captured)) throw codedError(captured.error.code, captured.error.message);
    if (captured.kind !== scope.kind) throw codedError("HOST_RESPONSE_UNCERTAIN", "snapshot capture kind does not match request");
    const observedAt = new Date(this.now()).toISOString();
    const notes = captured.notes.map((note) => ({
      ...note, endBlick: note.onsetBlick + note.durationBlick,
    }));
    if (captured.kind === "project") {
      const entry = stored ?? this.store.create({
        epoch: observed.epoch, scope, observedAt, context: { kind: "project" },
        traversal: initialProjectTraversal(captured.trackCount), include: [...include],
      });
      const tracks = captured.tracks.map((track) => {
        const { groups, ...summary } = track;
        entry.traversal.trackSummaries[track.index] = summary;
        return { ...summary, groups: groups?.map((group) => projectDirectGroup(group, include, false)) ?? [] };
      });
      const result = formatProjectCapture(entry, pageSize, this.store, captured.position, tracks, notes, captured.emitted);
      return { ...result, timings: timer.finish() };
    }
    const group = projectDirectGroup(captured.group, include, captured.kind === "selection");
    const capturedPage = captured.kind === "selection"
      ? formatSelectionCapture(captured.track, group, notes, include.has("processing")
        ? summarizeSelectionPhonemes(notes, captured.group.phonemesRaw) : undefined)
      : formatGroupCapture(captured.trackCount, captured.track, group, notes);
    return this.storeSnapshotCapture(capturedPage, scope, observedAt, observed.epoch, pageSize, timer);
  }

  getContext(contextId: string, epoch: number): SnapshotEntry {
    const entry = this.store.get(contextId);
    if (!entry) throw codedError("UNKNOWN_CONTEXT", `snapshot context not found: ${contextId}`);
    if (entry.epoch !== epoch) {
      throw codedError(
        "STALE_CONTEXT",
        `snapshot belongs to bridge epoch ${entry.epoch}; current epoch is ${epoch}`
      );
    }
    return entry;
  }

  async _readCursor(cursor: unknown, pageSize: number, timer: ServiceTiming) {
    if (typeof cursor !== "string" || !cursor) {
      throw codedError("INVALID_CURSOR", "cursor must be a non-empty string");
    }
    const decoded = this.store.decodeCursor(cursor);
    if (!decoded) throw codedError("INVALID_CURSOR", "cursor is malformed");
    const stored = this.store.get(decoded.contextId);
    if (!stored) throw codedError("EXPIRED_CURSOR", "cursor snapshot has expired");
    if (stored.traversal) {
      if (decoded.kind !== "project" || decoded.offset !== stored.traversal.page) {
        throw codedError("STALE_CURSOR", "project cursor has already been consumed");
      }
      timer.requestCoordinator();
      if (this.session instanceof DirectHostSession) {
        return this.session.withExclusive((lease) => this.readDirectPage(
          lease, { kind: "project" }, new Set<string>(stored.include), pageSize, timer, stored, decoded.offset
        ));
      }
      return this.session.withExclusive(async (host) => {
        timer.acquiredCoordinator();
        if (stored.epoch !== host.epoch()) {
          throw codedError(
            "STALE_CONTEXT",
            `snapshot belongs to bridge epoch ${stored.epoch}; current epoch is ${host.epoch()}`
          );
        }
        const capture = createHostScope(host);
        try {
          const roots = await capture.roots();
          const result = await timer.measure("hostReadMs", () =>
            captureProjectPage(capture, roots, stored, pageSize, this.store)
          );
          return { ...result, timings: timer.finish() };
        } finally {
          await capture.releaseAll();
        }
      });
    }
    const result = await timer.measure("serializationMs", async () =>
      formatSnapshotPage(stored, decoded.offset, pageSize, this.store)
    );
    return { ...result, timings: timer.finish() };
  }
}

async function captureSelection(capture: HostScope, roots: HostValue, include: Set<string>) {
  const currentTrack = await capture.call(roots.mainEditor, "getCurrentTrack", [], {
    inferredType: "Track",
  });
  const currentGroup = await capture.call(roots.mainEditor, "getCurrentGroup", [], {
    inferredType: "NoteGroupReference",
  });
  const selection = await capture.call(roots.mainEditor, "getSelection", [], {
    inferredType: "TrackInnerSelectionState",
  });
  const selectedNotes = await capture.call(selection, "getSelectedNotes", [], {
    resultFormat: "typed-v2",
    resultShape: "array",
    inferredType: "Note",
  });

  const trackIndex = toExternalHostIndex(
    await capture.call(currentTrack, "getIndexInParent"),
    "Track.getIndexInParent"
  );
  const groupIndex = toExternalHostIndex(
    await capture.call(currentGroup, "getIndexInParent"),
    "NoteGroupReference.getIndexInParent"
  );
  const track = await readTrackSummary(capture, currentTrack, trackIndex);
  const group = await readGroupSummary(capture, currentGroup, groupIndex, include);
  const notes = [];
  for (const note of Array.isArray(selectedNotes) ? selectedNotes : []) {
    notes.push(await readNote(capture, note));
  }
  let rawPhonemes: unknown;
  if (include.has("processing") && notes.length > 0) {
    rawPhonemes = await capture.call(roots.sv, "getPhonemesForGroup", [currentGroup], {
      resultFormat: "typed-v2",
      resultShape: "array",
      resultLength: group.noteCount,
    });
  }
  return formatSelectionCapture(track, group, notes,
    include.has("processing") ? summarizeSelectionPhonemes(notes, rawPhonemes) : undefined);
}

function summarizeSelectionPhonemes(notes: readonly { indexInGroup: number }[], raw: unknown) {
  if (notes.length === 0) return analyzePhonemeResult([], 0);
  const values: unknown[] = Array.isArray(raw) ? raw : [];
  const observed = new Set(observedArrayIndices(values));
  const observedIndices: number[] = [];
  const selected = notes.map(({ indexInGroup }, index) => {
    if (observed.has(indexInGroup)) observedIndices.push(index);
    return values[indexInGroup] ?? null;
  });
  return analyzePhonemeResult(selected, notes.length, { observedIndices });
}

function formatSelectionCapture(
  track: TrackSummary,
  group: GroupSummary,
  notes: Array<{ indexInGroup: number }>,
  processing?: ReturnType<typeof analyzePhonemeResult>
) {
  const trackIndex = track.index;
  const groupIndex = group.index;

  return {
    baseData: {
      scope: "selection",
      emptyReason: notes.length === 0 ? "NO_SELECTED_NOTES" : null,
      indexBase: 0,
      units: { time: "blick", pitch: "midi", detune: "cent" },
      track,
      group,
      ...(processing ? { processing } : {}),
      capabilities: { singerIdentity: "unobservable" },
    },
    notes,
    context: {
      kind: "selection",
      trackIndex,
      groupIndex,
      noteIndices: notes.map((note) => note.indexInGroup),
      fingerprints: notes.map(projectNoteFingerprint),
    },
  };
}

async function captureGroup(
  capture: HostScope,
  roots: HostValue,
  scope: NormalizedSnapshotScope & { trackIndex: number; groupIndex: number },
  include: Set<string>
) {
  const project = roots.project;
  const trackCount = await capture.call(project, "getNumTracks");
  if (scope.trackIndex >= trackCount) {
    throw codedError(
      "TRACK_INDEX_OUT_OF_RANGE",
      `trackIndex ${scope.trackIndex} is outside 0-${Math.max(0, trackCount - 1)} (native index ${scope.trackIndex + 1})`
    );
  }
  const notes = [];
  const { trackIndex, groupIndex } = scope;
  const trackHandle = await capture.call(project, "getTrack", [trackIndex + 1], {
    inferredType: "Track",
  });
  const track = await readTrackSummary(capture, trackHandle, trackIndex);
  if (groupIndex >= track.groupCount) {
    throw codedError(
      "GROUP_INDEX_OUT_OF_RANGE",
      `groupIndex ${groupIndex} is outside 0-${Math.max(0, track.groupCount - 1)} for trackIndex ${trackIndex} (native index ${groupIndex + 1})`
    );
  }
  const groupHandle = await capture.call(trackHandle, "getGroupReference", [groupIndex + 1], {
    inferredType: "NoteGroupReference",
  });
  const group = await readGroupSummary(capture, groupHandle, groupIndex, include);
  if (include.has("processing")) {
    group.processing = await readProcessingSummary(capture, roots, groupHandle, group);
  }
  if (include.has("notes") && !group.instrumental) {
    const target = await capture.call(groupHandle, "getTarget", [], { inferredType: "NoteGroup" });
    const noteCount = await capture.call(target, "getNumNotes");
    for (let noteIndex = 0; noteIndex < noteCount; noteIndex += 1) {
      if (notes.length >= MAX_SNAPSHOT_NOTES) break;
      const noteHandle = await capture.call(target, "getNote", [noteIndex + 1], {
        inferredType: "Note",
      });
      notes.push({
        trackIndex,
        groupIndex,
        ...(await readNote(capture, noteHandle)),
      });
    }
  }
  return formatGroupCapture(trackCount, track, group, notes);
}

function formatGroupCapture(
  trackCount: number,
  track: TrackSummary,
  group: GroupSummary,
  notes: Array<{ indexInGroup: number }>
) {
  track.groups = [group];
  const groupContext = {
    kind: "group",
    trackIndex: track.index,
    groupIndex: group.index,
    noteIndices: notes.map((note) => note.indexInGroup),
    fingerprints: notes.map(projectNoteFingerprint),
  };
  const processing = group.processing;
  return {
    baseData: {
      scope: "group",
      indexBase: 0,
      units: { time: "blick", pitch: "midi", detune: "cent" },
      trackCount,
      tracks: [track],
      ...(processing ? { processing } : {}),
      capabilities: { singerIdentity: "unobservable" },
      snapshotNoteLimitReached: notes.length >= MAX_SNAPSHOT_NOTES,
    },
    notes,
    context: groupContext,
  };
}

async function captureProjectPage(
  capture: HostScope,
  roots: HostValue,
  stored: SnapshotEntry,
  requestedPageSize: number,
  store: SnapshotStore
) {
  const state = stored.traversal;
  // 遍历只推进影子游标；整页成功后一次性提交回 stored.traversal。
  // 否则中途宿主报错（如不改 epoch 的 HOST_TIMEOUT）会把已推进的索引留在游标里，
  // 同 cursor 重试时静默跳过这些音符/组，最后还谎报 snapshotComplete。
  const shadow = {
    trackIndex: state.trackIndex,
    groupIndex: state.groupIndex,
    noteIndex: state.noteIndex,
  };
  const include = new Set(stored.include);
  const includeNotes = include.has("notes");
  const effectivePageSize = Math.min(requestedPageSize, MAX_PROJECT_PAGE_ITEMS);
  const pageTracks: TrackSummary[] = [];
  const pageTrackMap = new Map();
  const notes = [];
  let emitted = 0;

  const addTrack = (summary: TrackSummary): TrackSummary => {
    let track = pageTrackMap.get(summary.index);
    if (!track) {
      track = { ...summary, groups: [] };
      pageTrackMap.set(summary.index, track);
      pageTracks.push(track);
    }
    return track;
  };

  while (shadow.trackIndex < state.trackCount && emitted < effectivePageSize) {
    const trackIndex = shadow.trackIndex;
    const trackHandle = await capture.call(roots.project, "getTrack", [trackIndex + 1], {
      inferredType: "Track",
    });
    let trackSummary = state.trackSummaries[trackIndex];
    if (!trackSummary) {
      trackSummary = await readTrackSummary(capture, trackHandle, trackIndex);
      state.trackSummaries[trackIndex] = trackSummary;
    }
    const pageTrack = addTrack(trackSummary);

    if (trackSummary.groupCount === 0) {
      shadow.trackIndex += 1;
      shadow.groupIndex = 0;
      shadow.noteIndex = 0;
      emitted += 1;
      continue;
    }

    while (shadow.groupIndex < trackSummary.groupCount && emitted < effectivePageSize) {
      const groupIndex = shadow.groupIndex;
      const groupHandle = await capture.call(trackHandle, "getGroupReference", [groupIndex + 1], {
        inferredType: "NoteGroupReference",
      });
      const group = await readGroupSummary(
        capture,
        groupHandle,
        groupIndex,
        include as Set<string>
      );
      if (include.has("processing")) {
        group.processing = await readProcessingSummary(capture, roots, groupHandle, group);
      }
      pageTrack.groups!.push(group);

      if (!includeNotes || group.noteCount === 0 || group.instrumental) {
        shadow.groupIndex += 1;
        shadow.noteIndex = 0;
        emitted += 1;
        continue;
      }

      const target = await capture.call(groupHandle, "getTarget", [], { inferredType: "NoteGroup" });
      while (shadow.noteIndex < group.noteCount && emitted < effectivePageSize) {
        const noteIndex = shadow.noteIndex;
        const noteHandle = await capture.call(target, "getNote", [noteIndex + 1], {
          inferredType: "Note",
        });
        notes.push({ trackIndex, groupIndex, ...(await readNote(capture, noteHandle)) });
        shadow.noteIndex += 1;
        emitted += 1;
      }
      if (shadow.noteIndex < group.noteCount) break;
      shadow.groupIndex += 1;
      shadow.noteIndex = 0;
    }

    if (shadow.groupIndex < trackSummary.groupCount) break;
    shadow.trackIndex += 1;
    shadow.groupIndex = 0;
    shadow.noteIndex = 0;
  }
  return formatProjectCapture(stored, requestedPageSize, store, shadow, pageTracks, notes, emitted);
}

function initialProjectTraversal(trackCount: number) {
  return {
    page: 0, emitted: 0, trackCount, trackIndex: 0, groupIndex: 0, noteIndex: 0,
    trackSummaries: Object.create(null),
  };
}

function formatProjectCapture(
  stored: SnapshotEntry,
  requestedPageSize: number,
  store: SnapshotStore,
  shadow: { trackIndex: number; groupIndex: number; noteIndex: number },
  pageTracks: TrackSummary[],
  notes: Array<{ indexInGroup: number }>,
  emitted: number
) {
  const state = stored.traversal;
  const startedMidTrack = state.groupIndex > 0 || state.noteIndex > 0;
  const startTrackIndex = state.trackIndex;
  const effectivePageSize = Math.min(requestedPageSize, MAX_PROJECT_PAGE_ITEMS);
  state.trackIndex = shadow.trackIndex;
  state.groupIndex = shadow.groupIndex;
  state.noteIndex = shadow.noteIndex;
  state.page += 1;
  state.emitted += emitted;
  const complete = state.trackIndex >= state.trackCount;
  // 单轨可能跨页出现（每页只带它的一部分 group/note）；显式标注让调用方知道必须
  // 按 track index 合并跨页分片，而不是把每页的 groups 当作该轨的全集。
  const endedMidTrack = !complete && (state.groupIndex > 0 || state.noteIndex > 0);
  const firstTrack = pageTracks.find((track) => track.index === startTrackIndex);
  if (startedMidTrack && firstTrack) firstTrack.continuedFromPreviousPage = true;
  const lastTrack = pageTracks[pageTracks.length - 1];
  if (endedMidTrack && lastTrack) lastTrack.continuesOnNextPage = true;
  for (const track of pageTracks) {
    if (track.continuedFromPreviousPage || track.continuesOnNextPage) track.fragment = true;
  }
  const nextCursor = complete ? null : store.encodeCursor(stored.contextId, state.page, "project");
  const returnedGroups = pageTracks.reduce(
    (count, track) => count + (track.groups?.length ?? 0),
    0
  );
  const warnings = [];
  if (requestedPageSize > effectivePageSize) {
    warnings.push({
      code: "PROJECT_PAGE_LIMIT_APPLIED",
      message: `Project traversal is limited to ${MAX_PROJECT_PAGE_ITEMS} host-backed items per page.`,
    });
  }
  return {
    ok: true,
    status: "succeeded",
    contextId: stored.contextId,
    observedAt: stored.observedAt,
    contextExpiresAt: new Date(stored.expiresAt).toISOString(),
    consistency: "best-effort-paged",
    data: {
      scope: "project",
      indexBase: 0,
      units: { time: "blick", pitch: "midi", detune: "cent" },
      trackCount: state.trackCount,
      tracks: pageTracks,
      notes,
      snapshotComplete: complete,
      capabilities: { singerIdentity: "unobservable" },
    },
    page: {
      unit: "traversalItems",
      offset: state.emitted - emitted,
      count: emitted,
      total: null,
      returned: {
        tracks: pageTracks.length,
        groups: returnedGroups,
        notes: notes.length,
      },
      requestedSize: requestedPageSize,
      effectiveSize: effectivePageSize,
      nextCursor,
      truncated: !complete,
    },
    warnings,
  };
}

async function readTrackSummary(
  capture: HostScope,
  track: HostValue,
  index: number
): Promise<TrackSummary> {
  return {
    index,
    name: await capture.call(track, "getName"),
    groupCount: await capture.call(track, "getNumGroups"),
  };
}

async function readGroupSummary(
  capture: HostScope,
  groupReference: HostValue,
  index: number,
  include: Set<string>
): Promise<GroupSummary> {
  const instrumental = await capture.call(groupReference, "isInstrumental");
  const summary: GroupSummary = {
    index,
    instrumental,
    isMain: await capture.call(groupReference, "isMain"),
    onsetBlick: await capture.call(groupReference, "getOnset"),
    timeOffsetBlick: await capture.call(groupReference, "getTimeOffset"),
    pitchOffsetSemitone: await capture.call(groupReference, "getPitchOffset"),
    noteCount: 0,
  };
  if (!instrumental) {
    const target = await capture.call(groupReference, "getTarget", [], {
      inferredType: "NoteGroup",
    });
    summary.name = await capture.call(target, "getName");
    summary.uuid = await capture.call(target, "getUUID");
    summary.noteCount = await capture.call(target, "getNumNotes");
  }
  if (include.has("voiceParameters")) {
    summary.voice = {
      identityStatus: "unobservable",
      parameters: normalizeVoiceParameters(
        await capture.call(groupReference, "getVoice", [], {
          resultFormat: "typed-v2",
        })
      ),
    };
  }
  return summary;
}

async function readProcessingSummary(
  capture: HostScope,
  roots: HostValue,
  groupReference: HostValue,
  group: GroupSummary
) {
  if (group.instrumental) return summarizeGroupPhonemes(group, null);
  const phonemes = await capture.call(roots.sv, "getPhonemesForGroup", [groupReference], {
    resultFormat: "typed-v2",
    resultShape: "array",
    resultLength: group.noteCount,
  });
  return summarizeGroupPhonemes(group, phonemes);
}

function summarizeGroupPhonemes(group: GroupSummary, phonemes: unknown) {
  if (group.instrumental) {
    return { state: "not_applicable", expectedNotes: 0, computedItems: 0, nonEmptyPhonemes: 0 };
  }
  return analyzePhonemeResult(phonemes, group.noteCount);
}

function projectDirectGroup(raw: CapturedGroup, include: Set<string>, selection: boolean): GroupSummary {
  const { voiceRaw, phonemesRaw, ...group } = raw;
  return {
    ...group,
    ...(include.has("voiceParameters") ? {
      voice: { identityStatus: "unobservable", parameters: normalizeVoiceParameters(voiceRaw) },
    } : {}),
    ...(include.has("processing") && !selection ? { processing: summarizeGroupPhonemes(group, phonemesRaw) } : {}),
  };
}


async function readNote(capture: HostScope, note: HostValue) {
  const indexInGroup = toExternalHostIndex(
    await capture.call(note, "getIndexInParent"),
    "Note.getIndexInParent"
  );
  const onsetBlick = await capture.call(note, "getOnset");
  const durationBlick = await capture.call(note, "getDuration");
  return {
    indexInGroup,
    onsetBlick,
    durationBlick,
    endBlick: onsetBlick + durationBlick,
    pitch: await capture.call(note, "getPitch"),
    lyrics: await capture.call(note, "getLyrics"),
    phonemesOverride: await capture.call(note, "getPhonemes"),
    languageOverride: await capture.call(note, "getLanguageOverride"),
    detuneCents: await capture.call(note, "getDetune"),
  };
}

export function createHostScope(host: HostSession): HostScope {
  const handles = new Map<number, HostValue>();
  const remember = (value: HostValue) => collectHandleRefs(value, handles);
  return {
    async roots() {
      const value = await host.roots();
      remember(value);
      return value;
    },
    async call(handle: HostValue, method: string, args: HostValue[] = [], options: Record<string, HostValue> = {}) {
      const value = await host.call({ handle, method, args, ...options });
      remember(value);
      return value;
    },
    async index(field: string, handle?: HostValue) {
      const value = await host.index({ handle, field });
      remember(value);
      return value;
    },
    async releaseAll() {
      for (const handle of [...handles.values()].reverse()) {
        await host.free(handle).catch(() => {});
      }
    },
  };
}

function formatSnapshotPage(
  stored: SnapshotEntry,
  offset: number,
  pageSize: number,
  store: SnapshotStore
) {
  const notes = (stored.notes as HostValue[]).slice(offset, offset + pageSize).map((note: HostValue, pageIndex: number) => ({
    id: `${stored.contextId}:n:${offset + pageIndex}`,
    ...note,
  }));
  const nextOffset = offset + notes.length;
  const nextCursor =
    nextOffset < stored.notes.length ? store.encodeCursor(stored.contextId, nextOffset) : null;
  return {
    ok: true,
    status:
      stored.scope.kind === "selection" && stored.context.noteIndices.length === 0
        ? "no_change"
        : "succeeded",
    contextId: stored.contextId,
    observedAt: stored.observedAt,
    // 每个 Context 引用携带自己的到期时间；调用方不必从 doctor 聚合值反推。
    contextExpiresAt: new Date(stored.expiresAt).toISOString(),
    consistency: "best-effort",
    data: { ...stored.baseData, notes },
    page: {
      offset,
      count: notes.length,
      total: stored.notes.length,
      nextCursor,
      truncated: nextCursor !== null,
    },
    warnings: [],
  };
}

function normalizeScope(scope: unknown): NormalizedSnapshotScope {
  if (scope === undefined) return { kind: "selection" };
  if (!isRecord(scope)) {
    throw codedError("INVALID_SCOPE", "scope.kind must be selection, project, or group");
  }
  const record = scope as Record<string, unknown>;
  if (!SNAPSHOT_SCOPE_KINDS.includes(record.kind as string)) {
    throw codedError("INVALID_SCOPE", "scope.kind must be selection, project, or group");
  }
  if (record.kind === "group") {
    if (typeof record.trackIndex !== "number" || !Number.isSafeInteger(record.trackIndex) || record.trackIndex < 0) {
      throw codedError("INVALID_SCOPE", "group scope needs a non-negative trackIndex");
    }
    if (typeof record.groupIndex !== "number" || !Number.isSafeInteger(record.groupIndex) || record.groupIndex < 0) {
      throw codedError("INVALID_SCOPE", "group scope needs a non-negative groupIndex");
    }
    return { kind: "group", trackIndex: record.trackIndex, groupIndex: record.groupIndex };
  }
  return { kind: record.kind as "selection" | "project" };
}

function normalizePageSize(value: unknown): number {
  if (value === undefined) return SNAPSHOT_PAGE_SIZE_POLICY.default;
  if (
    typeof value !== "number" ||
    !Number.isSafeInteger(value) ||
    value < SNAPSHOT_PAGE_SIZE_POLICY.minimum ||
    value > SNAPSHOT_PAGE_SIZE_POLICY.maximum
  ) {
    throw codedError(
      "INVALID_PAGE_SIZE",
      `pageSize must be ${SNAPSHOT_PAGE_SIZE_POLICY.minimum}-${SNAPSHOT_PAGE_SIZE_POLICY.maximum}`
    );
  }
  return value;
}
