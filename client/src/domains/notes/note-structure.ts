import { DirectHostSession, type DirectLease } from "../../host/direct/direct-session.js";
import type { MusicalOperation } from "../../host/direct/musical-edit-programs.js";
import { isCaptureError } from "../../host/direct/read-captures.js";
import { projectNoteFingerprint } from "./note-fingerprint-reader.js";
import {
  appendSharedTargetDryRunWarnings,
  ensureSharedTargetConfirmed,
  resolveContextTarget,
  assertSharedTargetConfirmed,
  contextGroupNoteCount,
  requireGroupContext,
  resolveRangeTargetScope,
  selectRangeFingerprints,
  type ContextSource,
} from "../../context/context-target.js";
import {
  MUTATION_PROCESSING_WAIT_KINDS,
  nestedProcessingStatus,
  normalizeProcessingWaitTiming,
  waitForProcessing,
  waitForDirectProcessing,
} from "../../execution/processing.js";
import { preparePlanExecution } from "../../execution/plan-reference.js";
import { dryRunFromAction } from "../../execution/mutation-action.js";
import { codedError } from "../../foundation/coded-error.js";
import { SHARED_TARGET_CONFIRMATION_POLICY } from "../../context/shared-target.js";
import { isRecord } from "../../contracts/value-shape.js";
import { isUnknownHostOutcomeError } from "../../host/protocol/host-outcome.js";
import { toExternalHostIndex } from "../../host/protocol/host-index.js";
import { rollbackError, undoEvidence } from "../../contracts/transaction-evidence.js";
import type { ExclusiveSession, SnapshotService } from "../../context/snapshot.js";
import type { NoteFingerprint, RangeOccurrence, ScopeSource } from "../../context/scope-source.js";
import type { NoteFingerprintRecord } from "./note-fingerprint-reader.js";
import type { ArtifactStore } from "../../artifacts/artifact-store.js";
import { NOTE_FIELD_SPECS } from "./note-patch.js";

type Warning = { code: string; message: string };
type LyricsJoin = (typeof NOTE_LYRICS_JOIN_POLICIES)[number];
type ProcessingWaitKind = "none" | Parameters<typeof waitForProcessing>[1]["kind"];
type SleepFunction = (ms: number) => void | Promise<void>;
type HostRoots = { sv: unknown; project: unknown; [key: string]: unknown };
interface StructureScope {
  call<T = unknown>(
    handle: unknown,
    method: string,
    args?: unknown[],
    options?: Record<string, unknown>
  ): Promise<T>;
  releaseAll(): Promise<void>;
}

interface StructureServiceOptions {
  sleepFn?: SleepFunction;
  now?: () => number;
  artifactStore?: ArtifactStore | null;
  sessionId?: string | null;
}

interface InsertNote {
  onsetBlick: number;
  durationBlick: number;
  pitch: number;
  lyrics?: string;
  phonemesOverride?: string;
  languageOverride?: string;
}

interface InsertOperation { op: "insert"; note: InsertNote }
interface DeleteOperation {
  op: "delete";
  noteIndex: number;
  expected?: Record<string, unknown>;
}
interface SplitOperation {
  op: "split";
  noteIndex: number;
  atBlick: number;
  secondLyrics: string;
}
interface MergeOperation { op: "merge"; notes: number[]; lyricsJoin: LyricsJoin }
type StructureOperation =
  | InsertOperation
  | DeleteOperation
  | SplitOperation
  | MergeOperation;

interface StructureInput {
  contextId: string;
  operations: StructureOperation[];
  occurrence?: number;
  allowSharedTargetMutation: boolean;
  dryRun: boolean;
  atomic: boolean;
  waitFor: ProcessingWaitKind;
  timeoutMs: number;
  pollIntervalMs: number;
}

type StructureResolved = Awaited<ReturnType<typeof resolveContextTarget>> & {
  scope: StructureScope;
  roots: HostRoots;
  group: unknown;
  target: unknown;
  notes: unknown[];
  fingerprints: NoteFingerprintRecord[];
  occurrence?: RangeOccurrence;
};

type StructurePlanningTarget = Pick<StructureResolved, "fingerprints" | "notes" | "occurrence" | "groupNoteCount">;

interface PlannedDelete extends DeleteOperation {
  position: number;
  note: unknown;
  fingerprint: NoteFingerprintRecord;
}
interface PlannedSplit extends SplitOperation {
  position: number;
  note: unknown;
  fingerprint: NoteFingerprintRecord;
}
interface OrderedMergeNote {
  position: number;
  note: unknown;
  fingerprint: NoteFingerprintRecord;
  noteIndex: number;
}
interface PlannedMerge extends MergeOperation { ordered: OrderedMergeNote[] }
type PlannedOperation = InsertOperation | PlannedDelete | PlannedSplit | PlannedMerge;

interface StructurePlan {
  operations: PlannedOperation[];
  summaries: Array<Record<string, unknown>>;
  mismatches: Array<Record<string, unknown>>;
  noteCountDelta: number;
}

type StructureInverse =
  | { op: "removeByHandle"; note: unknown }
  | { op: "addBackup"; backup: unknown }
  | { op: "setDuration"; note: unknown; value: number }
  | { op: "setLyrics"; note: unknown; value: unknown };

interface StructureCheck {
  op: StructureOperation["op"];
  note: unknown;
  getter: string;
  expected: unknown;
}

interface StructureVerification {
  attempted: true;
  passed: boolean;
  evidence: {
    observedNoteCount: unknown;
    expectedNoteCount: number;
    fieldChecks: number;
    fieldMismatches?: Array<Record<string, unknown>>;
  };
}

interface ProcessingObservation {
  ok: boolean;
  status: string;
  data: {
    state: string;
    attempts: number | null;
    elapsedMs: number | null;
    evidence: unknown;
  };
  error?: { code: string; message: string };
  warnings: Warning[];
}

// 结构操作按调用方顺序逐个执行；每步都在执行时读取活动 index，避免删除导致的漂移。
// MAX_OPERATIONS 导出供 harmony 规划器对齐单次可提交批量上限。
export const MAX_OPERATIONS = 64;
export const NOTE_STRUCTURE_OPERATION_TYPES = Object.freeze([
  "insert",
  "delete",
  "split",
  "merge",
] as const);
export const NOTE_LYRICS_JOIN_POLICIES = Object.freeze(["first", "concat"] as const);

export function normalizeNoteLyricsJoin(value: unknown, label: string): LyricsJoin {
  if (value !== undefined && !isLyricsJoin(value)) {
    throw codedError("INVALID_ARGUMENTS", `${label} must be "first" or "concat"`);
  }
  return value ?? "first";
}

export class NoteStructureService {
  readonly session: ExclusiveSession | DirectHostSession;
  readonly snapshotService: SnapshotService;
  readonly sleep?: SleepFunction;
  readonly now: () => number;
  readonly artifactStore: ArtifactStore | null;
  readonly sessionId: string | null;

  constructor(
    session: ExclusiveSession | DirectHostSession,
    snapshotService: SnapshotService,
    { sleepFn, now = () => Date.now(), artifactStore = null, sessionId = null }: StructureServiceOptions = {}
  ) {
    this.session = session;
    this.snapshotService = snapshotService;
    this.sleep = sleepFn;
    this.now = now;
    this.artifactStore = artifactStore;
    this.sessionId = sessionId;
  }

  async restructureNotes(request: unknown) {
    const planExecution = preparePlanExecution({
      request,
      expectedTargetTool: "sv_restructure_notes",
      sessionId: this.sessionId,
      artifactStore: this.artifactStore,
    });
    const resolvedRequest = planExecution.request;
    const planScopeSource = planExecution.scopeSource;
    const input = normalizeRequest(resolvedRequest);
    const session = this.session;
    const result = await planExecution.run<Record<string, unknown>>(() => session instanceof DirectHostSession
      ? this.restructureDirect(session, input, planScopeSource)
      : session.withExclusive(async (host) => {
      let resolved: StructureResolved | undefined;
      let boundaryCalls = 0;
      let writeAttempted = false;
      const inverses: StructureInverse[] = [];
      const appliedOperations: Array<Record<string, unknown>> = [];
      const warnings: Warning[] = [];
      const startedAt = this.now();
      const atomicity = input.atomic ? "verified_compensation" : "none";
      try {
        const source = planScopeSource
          ? { kind: "plan_capsule" as const, capsule: planScopeSource.capsule }
          : {
              kind: "snapshot" as const,
              stored: this.snapshotService.getContext(input.contextId, host.epoch()),
            };
        resolved = await resolveContextTarget(host, source, {
          verify: true,
          acceptRange: true,
          occurrence: input.occurrence,
          noteIndicesInGroup: operationNoteIndexList(input),
          allowEmptyGroup: true,
        });
        const scope = resolved.scope;
        const initialNoteCount = await scope.call<number>(resolved.target, "getNumNotes");

        const plan = buildPlan(input, resolved, initialNoteCount);
        if (plan.mismatches.length > 0) {
          return {
            ...failedResult(
              "EXPECTED_MISMATCH",
              "One or more expected values did not match the current note state.",
              "none"
            ),
            atomicity,
            data: { mismatches: plan.mismatches, plannedOperations: [] },
            rollback: { attempted: false, verified: null },
          };
        }

        if (input.dryRun) {
          appendSharedTargetDryRunWarnings(resolved, input, warnings);
          return {
            ok: true,
            status: "dry_run",
            effects: "none",
            atomicity,
            data: {
              initialNoteCount,
              expectedNoteCount: initialNoteCount + plan.noteCountDelta,
              plannedOperations: plan.summaries,
              appliedOperations: [],
            },
            rollback: { attempted: false, verified: null },
            undo: undoEvidence(0),
            verification: { attempted: false, passed: null },
            warnings,
            timing: { elapsedMs: this.now() - startedAt },
          };
        }

        await ensureSharedTargetConfirmed(resolved, input);

        await scope.call(resolved.roots.project, "newUndoRecord", []);
        boundaryCalls += 1;

        let applyError: unknown = null;
        const checks: StructureCheck[] = [];
        try {
          for (const operation of plan.operations) {
            if (!writeAttempted) this.snapshotService.store.invalidateGroup(host.epoch(), resolved, input.contextId);
            writeAttempted = true;
            // inverse 条目在每个宿主 mutation 生效后立即入账，op 中途失败也有完整补偿。
            // checks 收集每个 op 的字段级后置条件，统一在写后读回验证。
            const summary = await applyOperation(scope, resolved, operation, inverses, checks);
            appliedOperations.push(summary);
          }
        } catch (error) {
          applyError = error;
        }

        // 读回 getter 抛错也必须走补偿路径，而不是漏到外层 catch。
        let verifyError: unknown = null;
        let verification: StructureVerification | null = null;
        if (!applyError) {
          try {
            verification = await verifyStructure(scope, resolved, plan, initialNoteCount, checks);
          } catch (error) {
            verifyError = error;
          }
        }

        if (applyError || verifyError || verification?.passed === false) {
          const causeError = applyError ?? verifyError;
          const failure = causeError
            ? {
                code: errorCode(causeError),
                message: causeError instanceof Error ? causeError.message : String(causeError),
              }
            : {
                code: "POSTCONDITION_FAILED",
                message: "The group did not match the planned structure after write-back verification.",
              };
          if (causeError && isUnknownHostOutcomeError(causeError)) {
            await this._closeBoundary(scope, resolved, warnings, () => (boundaryCalls += 1));
            return {
              ...failedResult(failure.code, failure.message, "unknown"),
              status: "outcome_unknown",
              atomicity,
              data: { plannedOperations: plan.summaries, appliedOperations },
              rollback: { attempted: false, verified: null },
              undo: undoEvidence(boundaryCalls),
              warnings,
              timing: { elapsedMs: this.now() - startedAt },
            };
          }
          if (!input.atomic) {
            await this._closeBoundary(scope, resolved, warnings, () => (boundaryCalls += 1));
            return {
              ...failedResult(failure.code, failure.message, "may_remain"),
              status: "partial",
              atomicity,
              data: { plannedOperations: plan.summaries, appliedOperations },
              rollback: { attempted: false, verified: null },
              undo: undoEvidence(boundaryCalls),
              ...(verification ? { verification } : {}),
              warnings,
              timing: { elapsedMs: this.now() - startedAt },
            };
          }
          const rollback = await rollbackStructure(scope, resolved, inverses, initialNoteCount);
          await this._closeBoundary(scope, resolved, warnings, () => (boundaryCalls += 1));
          return {
            ...failedResult(
              failure.code,
              failure.message,
              rollback.verified ? "reverted" : rollback.outcomeUnknown ? "unknown" : "may_remain"
            ),
            status: rollback.verified ? "rolled_back" : "rollback_failed",
            atomicity,
            data: { plannedOperations: plan.summaries, appliedOperations },
            rollback: {
              attempted: true,
              verified: rollback.verified,
              ...(rollback.error ? { error: rollback.error } : {}),
            },
            undo: undoEvidence(boundaryCalls),
            ...(verification ? { verification } : {}),
            warnings,
            timing: { elapsedMs: this.now() - startedAt },
          };
        }

        await this._closeBoundary(scope, resolved, warnings, () => (boundaryCalls += 1));

        let processing: ProcessingObservation | null = null;
        const waitKind = input.waitFor;
        if (waitKind !== "none") {
          // 提交与结构读回已完成、Undo 边界已关闭；处理观测失败只降级 processing 子结果，
          // 绝不把已验证成功的写入误报为 outcome_unknown/partial（对齐 phrase-edit）。
          try {
            processing = await waitForProcessing(host, {
              roots: resolved.roots,
              group: resolved.group,
              kind: waitKind,
              expectedNotes: initialNoteCount + plan.noteCountDelta,
              requireNonEmpty: false,
              includeValues: true,
              minimumObservedFrames: 1,
              stablePolls: 1,
              timeoutMs: input.timeoutMs,
              pollIntervalMs: input.pollIntervalMs,
              sleepFn: this.sleep,
              now: this.now,
            });
            warnings.push(...processing.warnings);
          } catch (error) {
            processing = {
              ok: false,
              status: "processing_observation_failed",
              data: { state: "unknown", attempts: null, elapsedMs: null, evidence: null },
              error: {
                code: errorCode(error),
                message: error instanceof Error ? error.message : String(error),
              },
              warnings: [],
            };
            warnings.push({
              code: "PROCESSING_OBSERVATION_FAILED",
              message: error instanceof Error ? error.message : String(error),
            });
          }
        }

        if (!verification) {
          throw codedError("INTERNAL_ERROR", "structure verification did not produce a result");
        }
        return {
          ok: true,
          // 写入已通过读回验证，因此根级恒为 succeeded：processing 观察是提交之后的
          // 附加信息，它的结论降级为 processing.status（§4.5 / §10.6 规则 4）。
          status: "succeeded",
          effects: "verified",
          atomicity,
          data: {
            initialNoteCount,
            finalNoteCount: verification.evidence.observedNoteCount,
            plannedOperations: plan.summaries,
            appliedOperations,
            ...(processing
              ? {
                  processing: {
                    status: nestedProcessingStatus(processing),
                    state: processing.data.state,
                    attempts: processing.data.attempts,
                    elapsedMs: processing.data.elapsedMs,
                    evidence: processing.data.evidence,
                    ...(processing.error ? { error: processing.error } : {}),
                  },
                }
              : {}),
          },
          rollback: { attempted: false, verified: null },
          undo: undoEvidence(boundaryCalls),
          verification,
          warnings,
          timing: { elapsedMs: this.now() - startedAt },
        };
      } catch (error) {
        const unknown = isUnknownHostOutcomeError(error);
        const effects = writeAttempted ? (unknown ? "unknown" : "may_remain") : "none";
        // 已开启但未关闭的 Undo 边界尽力关闭，失败只记警告。
        if (boundaryCalls === 1 && !unknown && resolved) {
          await this._closeBoundary(resolved.scope, resolved, warnings, () => (boundaryCalls += 1));
        }
        return {
          ...failedResult(
            errorCode(error),
            error instanceof Error ? error.message : String(error),
            effects,
            errorDetails(error)
          ),
          status: writeAttempted ? (unknown ? "outcome_unknown" : "partial") : "failed",
          atomicity,
          data: { appliedOperations },
          rollback: { attempted: false, verified: null },
          undo: undoEvidence(boundaryCalls),
          warnings,
        };
      } finally {
        await resolved?.scope.releaseAll();
      }
    }));
    return result;
  }

  private async restructureDirect(
    session: DirectHostSession,
    input: StructureInput,
    planSource: Extract<ContextSource, { kind: "plan_capsule" }> | null,
  ) {
    const startedAt = this.now();
    const atomicity = input.atomic ? "verified_compensation" : "none";
    const warnings: Warning[] = [];
    const noRollback = { attempted: false, verified: null };
    const timing = () => ({ elapsedMs: this.now() - startedAt });
    try {
      return await session.withExclusive(async (lease) => {
        const epoch = lease.epoch();
        const source: ContextSource = planSource ?? {
          kind: "snapshot", stored: this.snapshotService.getContext(input.contextId, epoch),
        };
        const capture = await captureStructureTarget(lease, source, input);
        const { path, data, project, resolved } = capture;
        const initialNoteCount = data.group.noteCount;
        const plan = buildPlan(input, resolved, initialNoteCount);
        if (plan.mismatches.length > 0) {
          return {
            ...failedResult("EXPECTED_MISMATCH", "One or more expected values did not match the current note state.", "none"),
            atomicity, data: { mismatches: plan.mismatches, plannedOperations: [] }, rollback: noRollback,
          };
        }
        const expectedNoteCount = initialNoteCount + plan.noteCountDelta;
        const plannedOperations = plan.summaries;
        if (input.dryRun) {
          appendSharedTargetDryRunWarnings(resolved, input, warnings);
          return {
            ok: true, status: "dry_run", effects: "none", atomicity,
            data: { initialNoteCount, expectedNoteCount, plannedOperations, appliedOperations: [] },
            rollback: noRollback, undo: undoEvidence(0), verification: { attempted: false, passed: null },
            warnings, timing: timing(),
          };
        }
        if (resolved.contextKind === "range") assertSharedTargetConfirmed(resolved.occurrence, input, data.occurrences);
        const invalidate = () => this.snapshotService.store.invalidateGroup(epoch, { ...path, ...data.group }, input.contextId);
        const commit = () => lease.commit("commitNoteStructureV1", {
          path, project, group: data.group, notes: data.notes,
          ...(resolved.contextKind === "range" ? { occurrences: data.occurrences } : {}),
          allowShared: input.allowSharedTargetMutation, atomic: input.atomic, expectedNoteCount,
          operations: plan.operations.map((operation): MusicalOperation => {
            if (operation.op === "insert") return { op: "insert", note: { ...operation.note } };
            if (operation.op === "merge") return { op: "merge", notes: operation.notes, lyricsJoin: operation.lyricsJoin };
            if (operation.op === "split") return { op: "split", noteIndex: operation.noteIndex,
              atBlick: operation.atBlick, secondLyrics: operation.secondLyrics };
            return { op: "delete", noteIndex: operation.noteIndex };
          }),
        });
        let report: Awaited<ReturnType<typeof commit>>;
        try {
          report = await commit();
        } catch (error) {
          if (!isUnknownHostOutcomeError(error)) throw error;
          invalidate();
          return {
            ...failedResult(errorCode(error), error instanceof Error ? error.message : String(error), "unknown"),
            status: "outcome_unknown", atomicity, data: { plannedOperations, appliedOperations: [] },
            rollback: noRollback, warnings, timing: timing(),
          };
        }
        if (report.status === "rejected") throw codedError(report.error.code, report.error.message);
        invalidate();
        if (report.closeError !== undefined) warnings.push({ code: "UNDO_BOUNDARY_CLOSE_FAILED", message: report.closeError });
        const undo = undoEvidence(report.boundaries);
        const appliedOperations = report.operations;
        const verification = report.verification && {
          attempted: true,
          passed: report.status === "verified",
          evidence: { ...report.verification, expectedNoteCount },
        };
        if (report.status !== "verified") {
          const reverted = report.status === "reverted";
          return {
            ...failedResult(report.error.code, report.error.message, reverted ? "reverted" : "may_remain"),
            status: report.status === "partial" ? "partial" : reverted ? "rolled_back" : "rollback_failed",
            atomicity, data: { plannedOperations, appliedOperations }, undo,
            rollback: report.status === "partial" ? noRollback : {
              attempted: true, verified: reverted, ...(report.restoreError ? { error: report.restoreError } : {}),
            },
            ...(verification ? { verification } : {}), warnings, timing: timing(),
          };
        }
        let processing: ProcessingObservation | null = null;
        if (input.waitFor !== "none") {
          try {
            processing = await waitForDirectProcessing(lease, epoch, { ...path, expectedGroupUuid: data.group.targetGroupUuid }, {
              kind: input.waitFor, expectedNotes: expectedNoteCount, requireNonEmpty: false,
              includeValues: true, minimumObservedFrames: 1, stablePolls: 1,
              timeoutMs: input.timeoutMs, pollIntervalMs: input.pollIntervalMs, sleepFn: this.sleep, now: this.now,
            });
            warnings.push(...processing.warnings);
          } catch (error) {
            const message = error instanceof Error ? error.message : String(error);
            processing = {
              ok: false, status: "processing_observation_failed",
              data: { state: "unknown", attempts: null, elapsedMs: null, evidence: null },
              error: { code: errorCode(error), message }, warnings: [],
            };
            warnings.push({ code: "PROCESSING_OBSERVATION_FAILED", message });
          }
        }
        return {
          ok: true, status: "succeeded", effects: "verified", atomicity, undo, verification,
          rollback: noRollback, warnings, timing: timing(),
          data: {
            initialNoteCount, finalNoteCount: report.verification.observedNoteCount, plannedOperations, appliedOperations,
            ...(processing ? { processing: { status: nestedProcessingStatus(processing), ...processing.data,
              ...(processing.error ? { error: processing.error } : {}) } } : {}),
          },
        };
      });
    } catch (error) {
      return {
        ...failedResult(errorCode(error), error instanceof Error ? error.message : String(error), "none", errorDetails(error)),
        atomicity, data: { appliedOperations: [] }, rollback: noRollback, warnings,
      };
    }
  }

  async _closeBoundary(
    scope: StructureScope,
    resolved: StructureResolved,
    warnings: Warning[],
    onSuccess: () => void
  ): Promise<void> {
    try {
      await scope.call(resolved.roots.project, "newUndoRecord", []);
      onSuccess();
    } catch (error) {
      warnings.push({
        code: "UNDO_BOUNDARY_CLOSE_FAILED",
        message: error instanceof Error ? error.message : String(error),
      });
    }
  }
}

async function captureStructureTarget(lease: DirectLease, source: ContextSource, input: StructureInput) {
  const epoch = lease.epoch();
  let expected: NoteFingerprint[];
  let expectedUuid: unknown, trackIndex: unknown, groupIndex: unknown, offset: unknown, pitchOffset: unknown;
  let occurrence: RangeOccurrence | undefined;
  let contextKind: string;
  let groupNoteCount: number;
  if (source.kind === "plan_capsule" || source.stored.context.kind === "range") {
    const scope = resolveRangeTargetScope(source as ScopeSource, input.occurrence, epoch, true);
    occurrence = scope.occurrence;
    ({ targetGroupUuid: expectedUuid, trackIndex, groupIndex, timeOffsetBlick: offset, pitchOffsetSemitone: pitchOffset } = occurrence);
    expected = selectRangeFingerprints(scope, { noteIndicesInGroup: operationNoteIndexList(input) });
    contextKind = "range";
    groupNoteCount = scope.groupNoteCount;
  } else {
    const context = requireGroupContext(source, input.occurrence);
    ({ trackIndex, groupIndex, fingerprints: expected, kind: contextKind } = context.context);
    const group = context.baseData.group ?? context.baseData.tracks?.[0]?.groups?.[0];
    ({ uuid: expectedUuid, timeOffsetBlick: offset, pitchOffsetSemitone: pitchOffset } = group ?? {});
    groupNoteCount = contextGroupNoteCount(context, expected.length) ?? expected.length;
  }
  if (typeof trackIndex !== "number" || typeof groupIndex !== "number" || typeof expectedUuid !== "string") {
    throw codedError("INVALID_CONTEXT", "context has no stable vocal target locator");
  }
  const path = { trackIndex, groupIndex };
  const { data, epoch: observedEpoch, project } = await lease.read("readNoteEditV1", {
    path, expectedUuid, indices: expected.map((note) => note.indexInGroup), attributes: {},
  });
  if (isCaptureError(data)) throw codedError(data.error.code, data.error.message);
  if (observedEpoch !== epoch || data.group.targetGroupUuid !== expectedUuid
    || (typeof offset === "number" && offset !== data.group.timeOffsetBlick)
    || (typeof pitchOffset === "number" && pitchOffset !== data.group.pitchOffsetSemitone)
    || data.notes.length !== expected.length || data.notes.some((note, index) =>
      !deepEqual(projectNoteFingerprint(note), projectNoteFingerprint(expected[index])))) {
    throw codedError("STALE_CONTEXT", "the target or notes changed after snapshot capture");
  }
  const fingerprints = data.notes.map((note): NoteFingerprintRecord => ({ ...note }));
  return {
    path, project, data,
    resolved: { occurrence, contextKind, fingerprints, notes: data.notes, groupNoteCount },
  };
}

function buildPlan(
  input: StructureInput,
  resolved: StructurePlanningTarget,
  initialNoteCount: number
): StructurePlan {
  const mismatches: Array<Record<string, unknown>> = [];
  const summaries: Array<Record<string, unknown>> = [];
  const operations: PlannedOperation[] = [];
  const usedPositions = new Set<number>();
  let noteCountDelta = 0;

  const claimPosition = (noteIndex: number, position: number): void => {
    if (usedPositions.has(position)) {
      throw codedError(
        "DUPLICATE_NOTE_INDEX",
        `note index is used by more than one operation: ${noteIndex}`
      );
    }
    usedPositions.add(position);
  };

  for (const [index, op] of input.operations.entries()) {
    if (op.op === "insert") {
      noteCountDelta += 1;
      operations.push({ ...op });
      summaries.push({ op: "insert", note: op.note });
      continue;
    }
    if (op.op === "delete") {
      const position = resolveOpNoteIndex(op.noteIndex, input, resolved, index);
      claimPosition(op.noteIndex, position);
      const fingerprint = resolved.fingerprints[position];
      for (const [field, expected] of Object.entries(op.expected ?? {})) {
        if (!deepEqual(fingerprint[field], expected)) {
          mismatches.push({ note: op.noteIndex, field, expected, observed: fingerprint[field] });
        }
      }
      noteCountDelta -= 1;
      // note 被宿主 handle 占用，因此组内身份存在 noteIndex 上。
      operations.push({ ...op, position, note: resolved.notes[position], fingerprint });
      summaries.push({ op: "delete", note: fingerprint.indexInGroup });
      continue;
    }
    if (op.op === "split") {
      const position = resolveOpNoteIndex(op.noteIndex, input, resolved, index);
      claimPosition(op.noteIndex, position);
      const fingerprint = resolved.fingerprints[position];
      const onset = fingerprint.onsetBlick;
      const end = onset + fingerprint.durationBlick;
      if (op.atBlick <= onset || op.atBlick >= end) {
        throw codedError(
          "INVALID_ARGUMENTS",
          `operations[${index}].atBlick must be strictly inside the note (${onset}, ${end})`
        );
      }
      noteCountDelta += 1;
      // note 被宿主 handle 占用，因此组内身份存在 noteIndex 上。
      operations.push({ ...op, position, note: resolved.notes[position], fingerprint });
      summaries.push({
        op: "split",
        note: op.noteIndex,
        atBlick: op.atBlick,
        secondLyrics: op.secondLyrics,
      });
      continue;
    }
    // merge：notes 必须是组内 index 连续的音符，按时间升序合并进第一个。
    const positions = op.notes.map((noteIndex) =>
      resolveOpNoteIndex(noteIndex, input, resolved, index)
    );
    for (const [itemIndex, position] of positions.entries()) {
      claimPosition(op.notes[itemIndex], position);
    }
    const fingerprints = positions.map((position) => resolved.fingerprints[position]);
    const sorted = [...fingerprints].sort((a, b) => a.indexInGroup - b.indexInGroup);
    for (let itemIndex = 1; itemIndex < sorted.length; itemIndex += 1) {
      if (sorted[itemIndex].indexInGroup !== sorted[itemIndex - 1].indexInGroup + 1) {
        throw codedError(
          "INVALID_ARGUMENTS",
          `operations[${index}].notes must reference consecutive notes in the group`
        );
      }
    }
    const order = positions
      .map((position, itemIndex) => ({
        position,
        fingerprint: fingerprints[itemIndex],
        note: op.notes[itemIndex],
      }))
      .sort((a, b) => a.fingerprint.indexInGroup - b.fingerprint.indexInGroup);
    noteCountDelta -= op.notes.length - 1;
    operations.push({
      ...op,
      ordered: order.map((item) => ({
        position: item.position,
        // note 是宿主 handle（写入用），noteIndex 是组内身份——两者不能同名。
        note: resolved.notes[item.position],
        fingerprint: item.fingerprint,
        noteIndex: item.note,
      })),
    });
    summaries.push({ op: "merge", notes: op.notes, lyricsJoin: op.lyricsJoin });
  }
  void initialNoteCount;
  return { operations, summaries, mismatches, noteCountDelta };
}

// 只配置 detached Note；入组、写入日志和 Undo 仍由各事务负责。
export async function createDetachedNote(
  scope: Pick<StructureScope, "call">,
  sv: unknown,
  data: InsertNote
): Promise<unknown> {
  const note = await scope.call(sv, "create", ["Note"], { inferredType: "Note" });
  await scope.call(note, "setTimeRange", [data.onsetBlick, data.durationBlick]);
  await scope.call(note, "setPitch", [data.pitch]);
  for (const [field, value] of Object.entries(data)) {
    if (["onsetBlick", "durationBlick", "pitch"].includes(field) || value === undefined) continue;
    const spec = NOTE_FIELD_SPECS.find((candidate) => candidate.field === field);
    if (!spec) throw codedError("UNKNOWN_FIELD", `unsupported note field: ${field}`);
    await scope.call(note, spec.setter, [value]);
  }
  return note;
}

// 克隆保留未公开的宿主属性；原音符时长与入组顺序由事务的补偿策略决定。
export async function cloneSplitNote(
  scope: Pick<StructureScope, "call">,
  original: unknown,
  atBlick: number,
  endBlick: number,
  secondLyrics: string
): Promise<unknown> {
  const second = await scope.call(original, "clone", [], { inferredType: "Note" });
  await scope.call(second, "setTimeRange", [atBlick, endBlick - atBlick]);
  await scope.call(second, "setLyrics", [secondLyrics]);
  return second;
}

async function applyOperation(
  scope: StructureScope,
  resolved: StructureResolved,
  operation: PlannedOperation,
  inverses: StructureInverse[],
  checks: StructureCheck[]
): Promise<Record<string, unknown>> {
  if (operation.op === "insert") {
    const note = await createDetachedNote(scope, undefined, operation.note);
    const hostIndex = await scope.call(resolved.target, "addNote", [note]);
    inverses.push({ op: "removeByHandle", note });
    checks.push(
      { op: "insert", note, getter: "getOnset", expected: operation.note.onsetBlick },
      { op: "insert", note, getter: "getDuration", expected: operation.note.durationBlick },
      { op: "insert", note, getter: "getPitch", expected: operation.note.pitch }
    );
    if (operation.note.lyrics !== undefined) {
      checks.push({ op: "insert", note, getter: "getLyrics", expected: operation.note.lyrics });
    }
    if (operation.note.phonemesOverride !== undefined) {
      checks.push({
        op: "insert",
        note,
        getter: "getPhonemes",
        expected: operation.note.phonemesOverride,
      });
    }
    if (operation.note.languageOverride !== undefined) {
      checks.push({
        op: "insert",
        note,
        getter: "getLanguageOverride",
        expected: operation.note.languageOverride,
      });
    }
    return {
      op: "insert",
      hostIndex,
      indexInGroup: toExternalHostIndex(hostIndex, "NoteGroup.addNote"),
    };
  }
  if (operation.op === "delete") {
    // 删除前保存深拷贝作为补偿；removeNote 用执行时的活动 index。
    const backup = await scope.call(operation.note, "clone", [], { inferredType: "Note" });
    const liveIndex = await scope.call(operation.note, "getIndexInParent");
    await scope.call(resolved.target, "removeNote", [liveIndex]);
    inverses.push({ op: "addBackup", backup });
    return { op: "delete", note: operation.noteIndex, removedHostIndex: liveIndex };
  }
  if (operation.op === "split") {
    const original = operation.note;
    const onset = operation.fingerprint.onsetBlick;
    const end = onset + operation.fingerprint.durationBlick;
    const second = await cloneSplitNote(scope, original, operation.atBlick, end, operation.secondLyrics);
    const hostIndex = await scope.call(resolved.target, "addNote", [second]);
    inverses.push({ op: "removeByHandle", note: second });
    await scope.call(original, "setDuration", [operation.atBlick - onset]);
    inverses.push({ op: "setDuration", note: original, value: operation.fingerprint.durationBlick });
    checks.push(
      { op: "split", note: original, getter: "getDuration", expected: operation.atBlick - onset },
      { op: "split", note: second, getter: "getOnset", expected: operation.atBlick },
      { op: "split", note: second, getter: "getDuration", expected: end - operation.atBlick },
      { op: "split", note: second, getter: "getLyrics", expected: operation.secondLyrics },
      { op: "split", note: second, getter: "getPitch", expected: operation.fingerprint.pitch }
    );
    return {
      op: "split",
      note: operation.noteIndex,
      secondHostIndex: toExternalHostIndex(hostIndex, "NoteGroup.addNote") + 1,
    };
  }
  // merge
  const first = operation.ordered[0];
  const last = operation.ordered[operation.ordered.length - 1];
  // 执行期用活动 index 复核相邻性：同请求中先前的 insert/split 可能已把新音符排进
  // 计划相邻的 merge 音符之间，按计划期指纹继续合并会把它静默埋进时值里（对齐 phrase-edit）。
  const liveIndices: number[] = [];
  for (const item of operation.ordered) {
    const liveIndex = await scope.call<number>(item.note, "getIndexInParent");
    if (!Number.isSafeInteger(liveIndex) || liveIndex < 1) {
      throw codedError(
        "STALE_CONTEXT",
        `merge note is no longer in the target group: ${item.noteIndex}`
      );
    }
    liveIndices.push(liveIndex);
  }
  for (let itemIndex = 1; itemIndex < liveIndices.length; itemIndex += 1) {
    if (liveIndices[itemIndex] !== liveIndices[itemIndex - 1] + 1) {
      throw codedError(
        "INVALID_ARGUMENTS",
        "merge notes are no longer consecutive at execution time; an earlier operation in this request placed a note between them"
      );
    }
  }
  const span =
    last.fingerprint.onsetBlick + last.fingerprint.durationBlick - first.fingerprint.onsetBlick;
  const mergedLyrics =
    operation.lyricsJoin === "concat"
      ? operation.ordered.map((item) => item.fingerprint.lyrics).join("")
      : first.fingerprint.lyrics;
  for (const item of [...operation.ordered.slice(1)].reverse()) {
    const backup = await scope.call(item.note, "clone", [], { inferredType: "Note" });
    const liveIndex = await scope.call(item.note, "getIndexInParent");
    await scope.call(resolved.target, "removeNote", [liveIndex]);
    inverses.push({ op: "addBackup", backup });
  }
  await scope.call(first.note, "setDuration", [span]);
  inverses.push({ op: "setDuration", note: first.note, value: first.fingerprint.durationBlick });
  if (mergedLyrics !== first.fingerprint.lyrics) {
    await scope.call(first.note, "setLyrics", [mergedLyrics]);
    inverses.push({ op: "setLyrics", note: first.note, value: first.fingerprint.lyrics });
  }
  checks.push(
    { op: "merge", note: first.note, getter: "getDuration", expected: span },
    { op: "merge", note: first.note, getter: "getLyrics", expected: mergedLyrics }
  );
  return { op: "merge", notes: operation.notes, mergedDurationBlick: span };
}

async function verifyStructure(
  scope: StructureScope,
  resolved: StructureResolved,
  plan: StructurePlan,
  initialNoteCount: number,
  checks: StructureCheck[]
): Promise<StructureVerification> {
  const observedNoteCount = await scope.call<number>(resolved.target, "getNumNotes");
  const expectedNoteCount = initialNoteCount + plan.noteCountDelta;
  const fieldMismatches: Array<Record<string, unknown>> = [];
  for (const check of checks) {
    const observed = await scope.call(check.note, check.getter, []);
    if (observed !== check.expected) {
      fieldMismatches.push({
        op: check.op,
        getter: check.getter,
        expected: check.expected,
        observed,
      });
    }
  }
  const passed = observedNoteCount === expectedNoteCount && fieldMismatches.length === 0;
  return {
    attempted: true,
    passed,
    evidence: {
      observedNoteCount,
      expectedNoteCount,
      fieldChecks: checks.length,
      ...(fieldMismatches.length > 0 ? { fieldMismatches } : {}),
    },
  };
}

async function rollbackStructure(
  scope: StructureScope,
  resolved: StructureResolved,
  inverses: StructureInverse[],
  initialNoteCount: number
) {
  const errors: Array<Record<string, unknown>> = [];
  // 单个补偿写失败不终止其余补偿；宿主超时/断开才放弃。
  for (const inverse of [...inverses].reverse()) {
    try {
      if (inverse.op === "removeByHandle") {
        const liveIndex = await scope.call(inverse.note, "getIndexInParent");
        await scope.call(resolved.target, "removeNote", [liveIndex]);
      } else if (inverse.op === "addBackup") {
        await scope.call(resolved.target, "addNote", [inverse.backup]);
      } else if (inverse.op === "setDuration") {
        await scope.call(inverse.note, "setDuration", [inverse.value]);
      } else if (inverse.op === "setLyrics") {
        await scope.call(inverse.note, "setLyrics", [inverse.value]);
      }
    } catch (error) {
      if (isUnknownHostOutcomeError(error)) {
        return { verified: false, outcomeUnknown: true, error: rollbackError(error) };
      }
      errors.push({ op: inverse.op, ...rollbackError(error) });
    }
  }
  try {
    const observedNoteCount = await scope.call(resolved.target, "getNumNotes");
    // 逐项确认恢复效果：setDuration/setLyrics 读回旧值，addBackup 确认已回到组内。
    let fieldsVerified = true;
    for (const inverse of inverses) {
      if (inverse.op === "setDuration") {
        if ((await scope.call(inverse.note, "getDuration", [])) !== inverse.value) fieldsVerified = false;
      } else if (inverse.op === "setLyrics") {
        if ((await scope.call(inverse.note, "getLyrics", [])) !== inverse.value) fieldsVerified = false;
      } else if (inverse.op === "addBackup") {
        const index = await scope.call<number>(inverse.backup, "getIndexInParent", []);
        if (!Number.isSafeInteger(index) || index < 1) fieldsVerified = false;
      }
    }
    const verified =
      errors.length === 0 && observedNoteCount === initialNoteCount && fieldsVerified;
    return {
      verified,
      outcomeUnknown: false,
      ...(errors.length > 0 ? { error: errors[0], errors } : {}),
    };
  } catch (error) {
    return {
      verified: false,
      outcomeUnknown: isUnknownHostOutcomeError(error),
      error: rollbackError(error),
      ...(errors.length > 0 ? { errors } : {}),
    };
  }
}

// 请求引用到的组内 index 全集：insert 不引用任何音符，delete/split 一个，merge 多个。
function operationNoteIndexList(input: StructureInput): number[] {
  const indexes: number[] = [];
  for (const op of input.operations) {
    if (op.op === "delete" || op.op === "split") indexes.push(op.noteIndex);
    if (op.op === "merge") indexes.push(...op.notes);
  }
  return indexes;
}

// 组内 index -> 已解析上下文里的位置。两种失败保持可区分（§3.2 规则 5）。
function resolveOpNoteIndex(
  noteIndex: number,
  _input: StructureInput,
  resolved: StructurePlanningTarget,
  operationIndex: number
): number {
  const position = resolved.fingerprints.findIndex(
    (fingerprint) => fingerprint.indexInGroup === noteIndex
  );
  if (position < 0) {
    const groupNoteCount =
      resolved.groupNoteCount ?? resolved.occurrence?.groupNoteCount ?? resolved.fingerprints.length;
    if (noteIndex >= groupNoteCount) {
      throw codedError(
        "NOTE_INDEX_OUT_OF_RANGE",
        `operations[${operationIndex}] note index ${noteIndex} is outside the note group`,
        { got: noteIndex, max: groupNoteCount - 1 }
      );
    }
    throw codedError(
      "NOTE_NOT_IN_CONTEXT",
      `operations[${operationIndex}] note ${noteIndex} exists but was not captured in this context`,
      { got: noteIndex }
    );
  }
  return position;
}

function normalizeRequest(request: unknown): StructureInput {
  if (!isRecord(request)) throw codedError("INVALID_ARGUMENTS", "request must be an object");
  if (typeof request.contextId !== "string" || !request.contextId) {
    throw codedError("INVALID_ARGUMENTS", "contextId is required; take it from sv_snapshot");
  }
  if (!Array.isArray(request.operations) || request.operations.length === 0) {
    throw codedError("INVALID_ARGUMENTS", "operations must be a non-empty array");
  }
  if (request.operations.length > MAX_OPERATIONS) {
    throw codedError("INVALID_ARGUMENTS", `operations must contain at most ${MAX_OPERATIONS} items`);
  }
  const operations = request.operations.map((op, index) => normalizeOperation(op, index));
  const waitFor = request.waitFor ?? "phonemes";
  if (!isProcessingWaitKind(waitFor)) {
    throw codedError("INVALID_ARGUMENTS", "waitFor must be none, phonemes, or computedAttributes");
  }
  if (request.atomic !== undefined && typeof request.atomic !== "boolean") {
    throw codedError("INVALID_ARGUMENTS", "atomic must be a boolean");
  }
  const occurrence = request.occurrence;
  if (occurrence !== undefined && !isNonNegativeSafeInteger(occurrence)) {
    throw codedError(
      "INVALID_ARGUMENTS",
      "occurrence must be a non-negative occurrence ordinal when provided"
    );
  }
  if (
    request.allowSharedTargetMutation !== undefined &&
    typeof request.allowSharedTargetMutation !== "boolean"
  ) {
    throw codedError("INVALID_ARGUMENTS", "allowSharedTargetMutation must be a boolean");
  }
  return {
    contextId: request.contextId,
    operations,
    occurrence,
    allowSharedTargetMutation:
      request.allowSharedTargetMutation ?? SHARED_TARGET_CONFIRMATION_POLICY.default,
    dryRun: dryRunFromAction(request.action),
    atomic: request.atomic !== false,
    waitFor,
    ...normalizeProcessingWaitTiming(request),
  };
}

function normalizeOperation(op: unknown, index: number): StructureOperation {
  if (!isRecord(op)) throw codedError("INVALID_ARGUMENTS", `operations[${index}] must be an object`);
  const label = `operations[${index}]`;
  if (!isStructureOperationType(op.op)) {
    throw codedError("INVALID_ARGUMENTS", `${label}.op must be insert, delete, split, or merge`);
  }
  if (op.op === "insert") {
    const note = op.note;
    if (!isRecord(note)) throw codedError("INVALID_ARGUMENTS", `${label}.note must be an object`);
    if (!isNonNegativeSafeInteger(note.onsetBlick)) {
      throw codedError("INVALID_ARGUMENTS", `${label}.note.onsetBlick must be a non-negative integer`);
    }
    if (!isPositiveSafeInteger(note.durationBlick)) {
      throw codedError("INVALID_ARGUMENTS", `${label}.note.durationBlick must be a positive integer`);
    }
    if (!isMidiPitch(note.pitch)) {
      throw codedError("INVALID_ARGUMENTS", `${label}.note.pitch must be an integer MIDI pitch 0-127`);
    }
    assertOptionalNoteStrings(note, label);
    return {
      op: "insert",
      note: {
        onsetBlick: note.onsetBlick,
        durationBlick: note.durationBlick,
        pitch: note.pitch,
        ...(note.lyrics !== undefined ? { lyrics: note.lyrics } : {}),
        ...(note.phonemesOverride !== undefined ? { phonemesOverride: note.phonemesOverride } : {}),
        ...(note.languageOverride !== undefined ? { languageOverride: note.languageOverride } : {}),
      },
    };
  }
  if (op.op === "delete") {
    if (!isNonNegativeSafeInteger(op.noteIndex)) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `${label}.noteIndex must be a non-negative note index in the group`
      );
    }
    if (op.expected !== undefined && !isRecord(op.expected)) {
      throw codedError("INVALID_ARGUMENTS", `${label}.expected must be an object`);
    }
    return { op: "delete", noteIndex: op.noteIndex, expected: op.expected };
  }
  if (op.op === "split") {
    if (!isNonNegativeSafeInteger(op.noteIndex)) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `${label}.noteIndex must be a non-negative note index in the group`
      );
    }
    if (!isPositiveSafeInteger(op.atBlick)) {
      throw codedError("INVALID_ARGUMENTS", `${label}.atBlick must be a positive integer (group-local blick)`);
    }
    if (op.secondLyrics !== undefined && typeof op.secondLyrics !== "string") {
      throw codedError("INVALID_ARGUMENTS", `${label}.secondLyrics must be a string`);
    }
    return { op: "split", noteIndex: op.noteIndex, atBlick: op.atBlick, secondLyrics: op.secondLyrics ?? "-" };
  }
  if (op.op === "merge") {
    if (
      !Array.isArray(op.notes) ||
      op.notes.length < 2 ||
      !op.notes.every(isNonNegativeSafeInteger)
    ) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `${label}.notes must be an array of at least two non-negative note indexes`
      );
    }
    return {
      op: "merge",
      notes: op.notes,
      lyricsJoin: normalizeNoteLyricsJoin(op.lyricsJoin, `${label}.lyricsJoin`),
    };
  }
  throw codedError("INTERNAL_ERROR", `${label}.op passed validation but has no handler`);
}

function isLyricsJoin(value: unknown): value is LyricsJoin {
  return NOTE_LYRICS_JOIN_POLICIES.some((candidate) => candidate === value);
}

function isProcessingWaitKind(value: unknown): value is ProcessingWaitKind {
  return MUTATION_PROCESSING_WAIT_KINDS.some((candidate) => candidate === value);
}

function isStructureOperationType(
  value: unknown
): value is StructureOperation["op"] {
  return NOTE_STRUCTURE_OPERATION_TYPES.some((candidate) => candidate === value);
}

function isNonNegativeSafeInteger(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value) && value >= 0;
}

function isPositiveSafeInteger(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value) && value >= 1;
}

function isMidiPitch(value: unknown): value is number {
  return isNonNegativeSafeInteger(value) && value <= 127;
}

function assertOptionalNoteStrings(
  note: Record<string, unknown>,
  label: string
): asserts note is Record<string, unknown> & {
  lyrics?: string;
  phonemesOverride?: string;
  languageOverride?: string;
} {
  for (const field of ["lyrics", "phonemesOverride", "languageOverride"] as const) {
    if (note[field] !== undefined && typeof note[field] !== "string") {
      throw codedError("INVALID_ARGUMENTS", `${label}.note.${field} must be a string`);
    }
  }
}

function errorCode(error: unknown): string {
  return isRecord(error) && typeof error.code === "string"
    ? error.code
    : "HOST_CALL_FAILED";
}

function errorDetails(error: unknown): unknown {
  return isRecord(error) ? error.details : undefined;
}

function deepEqual(a: unknown, b: unknown): boolean {
  return JSON.stringify(a) === JSON.stringify(b);
}

function failedResult(
  code: string,
  message: string,
  effects: string,
  details?: unknown
) {
  return {
    ok: false,
    status: "failed",
    effects,
    error: {
      code,
      message,
      outcome:
        effects === "none" || effects === "reverted"
          ? "unchanged"
          : effects === "unknown"
            ? "unknown"
            : "partial",
      retryable: false,
      ...(details !== undefined ? { details } : {}),
    },
    undo: undoEvidence(0),
    verification: { attempted: false, passed: null },
    warnings: [],
  };
}
