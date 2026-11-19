import {
  appendSharedTargetDryRunWarnings,
  assertSharedTargetConfirmed,
  contextGroupNoteCount,
  type ContextSource,
  ensureSharedTargetConfirmed,
  resolveContextTarget,
} from "../../context/context-target.js";
import { DirectHostSession } from "../../host/direct/direct-session.js";
import { capturePatchTarget } from "./note-patch-capture.js";
import type { NoteFieldValue } from "../../host/direct/note-edit-programs.js";
import { preparePlanExecution } from "../../execution/plan-reference.js";
import { createOperationDiagnostics } from "../../execution/operation-diagnostics.js";
import {
  MUTATION_PROCESSING_WAIT_KINDS,
  nestedProcessingStatus,
  normalizeProcessingWaitTiming,
  waitForProcessing,
  waitForDirectProcessing,
} from "../../execution/processing.js";
import { dryRunFromAction } from "../../execution/mutation-action.js";
import { codedError } from "../../foundation/coded-error.js";
import { SHARED_TARGET_CONFIRMATION_POLICY } from "../../context/shared-target.js";
import { getWireArrayMetadata } from "../../host/protocol/wire-codec.js";
import { isUnknownHostOutcomeError } from "../../host/protocol/host-outcome.js";
import { undoEvidence } from "../../contracts/transaction-evidence.js";
import { isRecord } from "../../contracts/value-shape.js";
import { assertKnownKeys } from "../../contracts/assert-known-keys.js";
import { MAX_SNAPSHOT_NOTES } from "../../context/snapshot.js";
import type { ExclusiveSession, HostSession, SnapshotService } from "../../context/snapshot.js";
import { artifactReference, type ArtifactStore } from "../../artifacts/artifact-store.js";
import { COMPACT_MAX_BYTES, ERROR_MAX_BYTES } from "../../foundation/response-budget.js";
import type { RangeOccurrence } from "../../context/scope-source.js";
import type { NoteFingerprintRecord } from "./note-fingerprint-reader.js";
import type { OperationDiagnostics } from "../../execution/operation-diagnostics.js";

import { FIELD_BY_NAME, FIELD_ORDER, NOTE_FIELD_FLOAT_TOLERANCE, NOTE_FIELD_SPECS, isNonNegativeSafeInteger, validateNoteFieldValue, type FieldSpec } from "./note-fields.js";
export { NOTE_FIELD_SPECS, validateNoteFieldValue } from "./note-fields.js";

type Warning = { code: string; message: string };
type SleepFunction = (ms: number) => void | Promise<void>;
type ProcessingWaitKind = "none" | Parameters<typeof waitForProcessing>[1]["kind"];
interface PatchServiceOptions {
  sleepFn?: SleepFunction;
  now?: () => number;
  artifactStore?: ArtifactStore | null;
  sessionId?: string | null;
}

interface PatchRequestItem {
  note: number;
  set: Record<string, unknown>;
  expected?: Record<string, unknown>;
}
export interface PatchInput {
  contextId: string;
  patches: PatchRequestItem[];
  lyrics?: { lyrics: string[]; phonemes?: Array<string | null>; languageOverride?: string };
  occurrence?: number;
  allowSharedTargetMutation: boolean;
  dryRun: boolean;
  atomic: boolean;
  diagnostics: boolean;
  waitFor: ProcessingWaitKind;
  requireNonEmptyPhonemes: boolean;
  timeoutMs: number;
  pollIntervalMs: number;
}

export interface PatchTargetFacts {
  notes: unknown[];
  fingerprints: NoteFingerprintRecord[];
  occurrence?: RangeOccurrence;
  contextKind: string;
  contextPositionByIndexInGroup: Map<number, number>;
  groupNoteCount?: number;
  targetNoteCount?: number;
}

type PatchResolved = Awaited<ReturnType<typeof resolveContextTarget>> & PatchTargetFacts & {
  roots: { sv: unknown; project: unknown; [key: string]: unknown };
  group: unknown;
};

interface PatchTarget {
  position: number;
  outputPosition: number;
  order: number;
  note: unknown;
  fingerprint: NoteFingerprintRecord;
  indexInGroup: number;
  set: Record<string, unknown>;
  expected: Record<string, unknown>;
  touchedFields: Set<string>;
  current: Record<string, unknown>;
}
interface PatchDiff {
  targetPosition: number;
  position: number;
  indexInGroup: number;
  field: string;
  from: unknown;
  to: unknown;
  writeValue: unknown;
  rollbackValue: unknown;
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

const PROCESSING_FIELDS = new Set<string>([
  "lyrics",
  "phonemesOverride",
  "languageOverride",
]);
export const MAX_PATCHES = 200;

export class NotePatchService {
  readonly session: ExclusiveSession | DirectHostSession;
  readonly snapshotService: SnapshotService;
  readonly sleep?: SleepFunction;
  readonly now: () => number;
  readonly artifactStore: ArtifactStore | null;
  readonly sessionId: string | null;

  constructor(
    session: ExclusiveSession | DirectHostSession,
    snapshotService: SnapshotService,
    { sleepFn, now = () => Date.now(), artifactStore = null, sessionId = null }: PatchServiceOptions = {}
  ) {
    this.session = session;
    this.snapshotService = snapshotService;
    this.sleep = sleepFn;
    this.now = now;
    this.artifactStore = artifactStore;
    this.sessionId = sessionId;
  }

  async patchNotes(request: unknown) {
    const requestRecord = isRecord(request) ? request : {};
    const diagnostics = createOperationDiagnostics({
      enabled: requestRecord.diagnostics === true,
      now: this.now,
    });
    const planExecution = preparePlanExecution({
      request,
      expectedTargetTool: "sv_patch_notes",
      sessionId: this.sessionId,
      artifactStore: this.artifactStore,
    });
    let resolvedRequest = planExecution.request;
    const planScopeSource = planExecution.scopeSource;
    if (diagnostics && resolvedRequest !== request) {
      resolvedRequest = {
        ...(isRecord(resolvedRequest) ? resolvedRequest : {}),
        diagnostics: true,
      };
    }
    const input = normalizeRequest(resolvedRequest);
    diagnostics?.markValidationComplete();
    diagnostics?.markCoordinatorRequested();
    const session = this.session;
    const result = await planExecution.run<Record<string, unknown>>(() => session instanceof DirectHostSession
      ? this.patchDirect(session, input, planScopeSource, diagnostics)
      : session.withExclusive(async (hostLease) => {
      diagnostics?.markCoordinatorAcquired();
      const host: HostSession = diagnostics
        ? diagnostics.instrumentHost(
            hostLease as Parameters<OperationDiagnostics["instrumentHost"]>[0]
          ) as HostSession
        : hostLease;
      let resolved: PatchResolved | undefined;
      let boundaryCalls = 0;
      let writeAttempted = false;
      const appliedDiff: PatchDiff[] = [];
      const warnings: Warning[] = [];
      const startedAt = this.now();
      const atomicity = input.atomic ? "verified_compensation" : "none";
      try {
        const restoreSource = () => planScopeSource
          ? { kind: "plan_capsule" as const, capsule: planScopeSource.capsule }
          : {
              kind: "snapshot" as const,
              stored: this.snapshotService.getContext(input.contextId, host.epoch()),
            };
        const source = diagnostics
          ? diagnostics.measureSync("contextRestoreMs", restoreSource)
          : restoreSource();
        resolved = await resolveContextTarget(host, source, {
          verify: true,
          acceptRange: true,
          // index 身份不含 occurrence 前缀，因此不能从引用里推导 occurrence。
          // 单 occurrence 自动选择与 AMBIGUOUS_CONTEXT 由 resolveContextTarget 负责。
          occurrence: input.occurrence,
          noteIndicesInGroup: input.lyrics ? undefined : input.patches.map((patch) => patch.note),
          diagnostics,
        }) as PatchResolved;
        assignLyrics(input, source, resolved);
        const targets = resolveNoteTargets(input, resolved);
        const targetByPosition = new Map(targets.map((target) => [target.position, target]));

        // 写入前读取每个将被 set/expected 触碰的字段当前值：既做冲突检查，也是补偿日志。
        const readPreflight = async () => {
          for (const target of targets) {
            target.current = {};
            for (const field of target.touchedFields) {
              // 指纹刚在同一 host lease 中完成 live 校验；attributes 不在指纹中，仍需单独读取。
              target.current[field] =
                field === "attributes"
                  ? await readField(host, target.note, requireFieldSpec(field))
                  : target.fingerprint[field];
            }
          }
        };
        if (diagnostics) {
          await diagnostics.measure("preflightReadMs", readPreflight);
        } else {
          await readPreflight();
        }

        const plan = planPatch(input, resolved, targets, warnings, startedAt, this.now, diagnostics);
        if ("result" in plan) return plan.result;
        const { plannedDiff } = plan;

        await ensureSharedTargetConfirmed(resolved, input);

        await host.call({ handle: resolved.roots.project, method: "newUndoRecord", args: [] });
        boundaryCalls += 1;

        let applyError: unknown = null;
        try {
          const applyWrites = async () => {
            for (const entry of plannedDiff) {
              const spec = requireFieldSpec(entry.field);
              const target = requirePatchTarget(targetByPosition, entry.targetPosition);
              if (!writeAttempted) this.snapshotService.store.invalidateGroup(host.epoch(), resolved!, input.contextId);
              writeAttempted = true;
              await host.call({
                handle: target.note,
                method: spec.setter,
                args: [entry.writeValue],
              });
              appliedDiff.push(entry);
            }
          };
          if (diagnostics) {
            await diagnostics.measure("writeMs", applyWrites);
          } else {
            await applyWrites();
          }
        } catch (error) {
          applyError = error;
        }

        // 读回 getter 本身也可能抛错；该错误必须走与 apply 失败相同的补偿路径，
        // 而不是漏到外层 catch 后既不回滚也不关闭 Undo 边界。
        let verifyError: unknown = null;
        let verificationEvidence: Record<string, unknown> | null = null;
        let verificationPassed: boolean | null = null;
        if (!applyError) {
          try {
            const verified = diagnostics
              ? await diagnostics.measure("verificationMs", () =>
                  this._verifyReadBack(host, targets)
                )
              : await this._verifyReadBack(host, targets);
            verificationEvidence = verified.evidence;
            verificationPassed = verified.passed;
            if (verified.unwrittenFieldMismatches > 0) {
              addUnwrittenWarning(warnings);
            }
          } catch (error) {
            verifyError = error;
          }
        }

        if (applyError || verifyError || verificationPassed === false) {
          const causeError = applyError ?? verifyError;
          const failure = causeError
            ? {
                code: errorCode(causeError),
                message: causeError instanceof Error ? causeError.message : String(causeError),
              }
            : {
                code: "POSTCONDITION_FAILED",
                message: "One or more values did not match after write-back verification.",
              };
          if (causeError && isUnknownHostOutcomeError(causeError)) {
            // 宿主超时/断开后连已写入多少都不可知；此时补偿写入只会更不可信。
            await this._closeUndoBoundary(host, resolved, warnings, () => (boundaryCalls += 1));
            return {
              ...failed(failure.code, failure.message, "unknown"),
              status: "outcome_unknown",
              atomicity,
              data: patchResultData(targets, plannedDiff, appliedDiff, null),
              rollback: { attempted: false, verified: null },
              undo: undoEvidence(boundaryCalls),
              warnings,
              timing: { elapsedMs: this.now() - startedAt },
            };
          }
          if (!input.atomic) {
            await this._closeUndoBoundary(host, resolved, warnings, () => (boundaryCalls += 1));
            return {
              ...failed(failure.code, failure.message, "may_remain"),
              status: "partial",
              atomicity,
              data: patchResultData(targets, plannedDiff, appliedDiff),
              rollback: { attempted: false, verified: null },
              undo: undoEvidence(boundaryCalls),
              ...(verificationEvidence
                ? {
                    verification: {
                      attempted: true,
                      passed: false,
                      evidence: verificationEvidence,
                    },
                  }
                : {}),
              warnings,
              timing: { elapsedMs: this.now() - startedAt },
            };
          }
          const rollback = diagnostics
            ? await diagnostics.measure("rollbackMs", () =>
                this._rollback(host, targetByPosition, appliedDiff)
              )
            : await this._rollback(host, targetByPosition, appliedDiff);
          await this._closeUndoBoundary(host, resolved, warnings, () => (boundaryCalls += 1));
          return {
            ...failed(
              failure.code,
              failure.message,
              rollback.verified ? "reverted" : rollback.outcomeUnknown ? "unknown" : "may_remain"
            ),
            status: rollback.verified ? "rolled_back" : "rollback_failed",
            atomicity,
            data: patchResultData(
              targets,
              plannedDiff,
              appliedDiff,
              rollback.outcomeUnknown ? null : (rollback.unrestoredNoteIndexes?.length ?? 0)
            ),
            rollback: {
              attempted: true,
              verified: rollback.verified,
              ...(rollback.error ? { error: rollback.error } : {}),
              ...(rollback.evidence ? { evidence: rollback.evidence } : {}),
            },
            undo: undoEvidence(boundaryCalls),
            ...(verificationEvidence
              ? {
                  verification: { attempted: true, passed: false, evidence: verificationEvidence },
                }
              : {}),
            warnings,
            timing: { elapsedMs: this.now() - startedAt },
          };
        }

        await this._closeUndoBoundary(host, resolved, warnings, () => (boundaryCalls += 1));

        const processingResolved = resolved;
        return await this.finishVerified(input, targets, plannedDiff, appliedDiff, verificationEvidence,
          boundaryCalls, warnings, startedAt, diagnostics, (kind) =>
            waitForProcessing(host, {
              roots: processingResolved.roots,
              group: processingResolved.group,
              kind,
              ...processingOptions(input, processingResolved, this.sleep, this.now),
            }));

      } catch (error) {
        const unknown = isUnknownHostOutcomeError(error);
        const effects = writeAttempted ? (unknown ? "unknown" : "may_remain") : "none";
        const attemptedChangedNotes = new Set(appliedDiff.map((entry) => entry.indexInGroup)).size;
        const remainingChangedNotes = writeAttempted
          ? unknown
            ? null
            : attemptedChangedNotes
          : 0;
        // 已开启但未关闭的 Undo 边界尽力关闭，失败只记警告。
        if (boundaryCalls === 1 && !unknown && resolved) {
          await this._closeUndoBoundary(host, resolved, warnings, () => (boundaryCalls += 1));
        }
        return {
          ...failed(
            errorCode(error),
            error instanceof Error ? error.message : String(error),
            effects,
            errorDetails(error)
          ),
          status: writeAttempted ? (unknown ? "outcome_unknown" : "partial") : "failed",
          atomicity,
          data: {
            processedNotes: resolved?.notes.length ?? 0,
            plannedChangedNotes: null,
            attemptedChangedNotes,
            remainingChangedNotes,
            actuallyChangedNotes: remainingChangedNotes,
          },
          rollback: { attempted: false, verified: null },
          undo: undoEvidence(boundaryCalls),
          warnings,
        };
      } finally {
        await resolved?.scope.releaseAll();
      }
    }));
    const response = externalizeNotePatchDetails(result, this.artifactStore, this.sessionId);
    return diagnostics ? { ...response, diagnostics: diagnostics.finish() } : response;
  }

  private async patchDirect(
    session: DirectHostSession, input: PatchInput, planScopeSource: Extract<ContextSource, { kind: "plan_capsule" }> | null,
    diagnostics: OperationDiagnostics | null,
  ) {
    const atomicity = input.atomic ? "verified_compensation" : "none";
    const warnings: Warning[] = [];
    let processedNotes = 0;
    try {
      return await session.withExclusive(async (lease) => {
        diagnostics?.markCoordinatorAcquired();
        const startedAt = this.now();
        const restoreSource = (): ContextSource => planScopeSource ?? {
          kind: "snapshot", stored: this.snapshotService.getContext(input.contextId, lease.epoch()),
        };
        const source = diagnostics ? diagnostics.measureSync("contextRestoreMs", restoreSource) : restoreSource();
        const { data, path, project, epoch, resolved } = await capturePatchTarget(lease, source, input, diagnostics);
        processedNotes = resolved.notes.length;
        assignLyrics(input, source, resolved);
        const targets = resolveNoteTargets(input, resolved);
        processedNotes = targets.length;
        for (const target of targets) {
          for (const field of target.touchedFields) {
            target.current[field] = field === "attributes"
              ? normalizeAttributes(data.notes[target.position].attributes) : target.fingerprint[field];
          }
        }
        const plan = planPatch(input, resolved, targets, warnings, startedAt, this.now, diagnostics);
        if ("result" in plan) return plan.result;
        const { plannedDiff } = plan;
        assertSharedTargetConfirmed(resolved.occurrence, input, data.occurrences.map(({ trackIndex, groupIndex, timeOffsetBlick }) =>
          ({ trackIndex, groupIndex, timeOffsetBlick })));
        const verify = targets.flatMap((target) => NOTE_FIELD_SPECS
          .filter(({ field }) => Object.hasOwn(target.set, field))
          .map(({ field }) => ({ note: target.indexInGroup, field,
            value: plainFact(patchedNoteFieldValue(field, target.current[field], target.set[field])) })));
        const invalidate = () => this.snapshotService.store.invalidateGroup(epoch, { ...path, ...data.group }, input.contextId);
        const commit = () => lease.commit("commitNotePatchV1", {
          ...data, path, project, atomic: input.atomic, verify,
          notes: data.notes.map((note) => note.attributes === undefined ? note : {
            ...note, attributes: note.attributes === null ? null : plainFact(normalizeAttributes(note.attributes)),
          }),
          writes: plannedDiff.map((entry) => ({ note: entry.indexInGroup, field: entry.field, value: entry.writeValue })),
        });
        let report: Awaited<ReturnType<typeof commit>>;
        try {
          report = diagnostics
            ? await diagnostics.measure("writeMs", () => diagnostics.recordProgramCall("commitNotePatchV1", commit))
            : await commit();
        } catch (error) {
          if (!isUnknownHostOutcomeError(error)) throw error;
          invalidate();
          return {
            ...failed(errorCode(error), error instanceof Error ? error.message : String(error), "unknown"),
            status: "outcome_unknown", atomicity,
            data: patchResultData(targets, plannedDiff, [], null),
            rollback: { attempted: false, verified: null }, warnings,
            timing: { elapsedMs: this.now() - startedAt },
          };
        }
        if (report.status === "rejected") throw codedError(report.error.code, report.error.message);
        invalidate();
        if (report.closeError !== undefined) warnings.push({ code: "UNDO_BOUNDARY_CLOSE_FAILED", message: report.closeError });
        const appliedDiff = plannedDiff.slice(0, report.applied);
        const mismatches = report.verification?.flatMap((item, index) => item.matches ? [] : [{
          note: item.note, field: item.field, expected: verify[index].value, observed: normalizedObserved(item),
        }]) ?? [];
        if (mismatches.some((item) => !plannedDiff.some((entry) => entry.indexInGroup === item.note && entry.field === item.field))) {
          addUnwrittenWarning(warnings);
        }
        const verificationEvidence = report.verification ? {
          observed: fieldsByNote(report.verification), ...(mismatches.length ? { mismatches } : {}),
        } : null;
        if (report.status === "verified") {
          return this.finishVerified(input, targets, plannedDiff, appliedDiff, verificationEvidence,
            report.boundaries, warnings, startedAt, diagnostics, (kind) => waitForDirectProcessing(lease, epoch, {
              ...path, expectedGroupUuid: data.group.targetGroupUuid,
            }, { kind, ...processingOptions(input, resolved, this.sleep, this.now), expectedNotes: data.group.noteCount }));
        }
        const reverted = report.status === "reverted";
        const attemptedDiff = plannedDiff.slice(0, report.attempted);
        const remaining = report.status === "partial" ? undefined : new Set(report.unrestored.map((index) => attemptedDiff[index].indexInGroup)).size;
        return {
          ...failed(report.error.code, report.error.message, reverted ? "reverted" : "may_remain"),
          status: report.status === "partial" ? "partial" : reverted ? "rolled_back" : "rollback_failed",
          atomicity, data: patchResultData(targets, plannedDiff, report.status === "partial" ? appliedDiff : attemptedDiff, remaining),
          rollback: report.status === "partial" ? { attempted: false, verified: null } : {
            attempted: true, verified: reverted,
            ...(report.restoreError ? { error: report.restoreError } : {}),
            evidence: { restored: fieldsByNote(report.restored) },
          },
          undo: undoEvidence(report.boundaries),
          ...(verificationEvidence ? { verification: { attempted: true, passed: false, evidence: verificationEvidence } } : {}),
          warnings, timing: { elapsedMs: this.now() - startedAt },
        };
      });
    } catch (error) {
      return {
        ...failed(errorCode(error), error instanceof Error ? error.message : String(error), "none", errorDetails(error)),
        atomicity,
        data: { processedNotes, plannedChangedNotes: null, attemptedChangedNotes: 0, remainingChangedNotes: 0, actuallyChangedNotes: 0 },
        rollback: { attempted: false, verified: null }, warnings,
      };
    }
  }

  private async finishVerified(
    input: PatchInput, targets: PatchTarget[], plannedDiff: PatchDiff[], appliedDiff: PatchDiff[],
    verificationEvidence: Record<string, unknown> | null, boundaryCalls: number, warnings: Warning[],
    startedAt: number, diagnostics: OperationDiagnostics | null,
    observeProcessing: (kind: Exclude<ProcessingWaitKind, "none">) => Promise<ProcessingObservation>,
  ) {
    const atomicity = input.atomic ? "verified_compensation" : "none";
    let processing: ProcessingObservation | null = null;
    // phonemes 关注文本字段；computedAttributes 还会因 attributes/pitch/detune 变化而重算。
    const processingFields =
      input.waitFor === "computedAttributes"
        ? new Set([...PROCESSING_FIELDS, "attributes", "pitch", "detuneCents"])
        : PROCESSING_FIELDS;
    const touchesProcessing = plannedDiff.some((entry) => processingFields.has(entry.field));
    const waitKind = input.waitFor;
    if (waitKind !== "none" && touchesProcessing) {
      // 提交与逐字段读回已完成、Undo 边界已关闭；处理观测只是后续附加信息。
      // 观测失败绝不能把已验证成功的写入降级为 outcome_unknown/partial（对齐 phrase-edit）。
      try {
        processing = diagnostics
          ? await diagnostics.measure("processingMs", () => observeProcessing(waitKind))
          : await observeProcessing(waitKind);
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

    return {
      ok: true,
      // 写入已通过逐字段读回验证，因此根级恒为 succeeded：processing 观察是提交之后
      // 的附加信息，它的结论降级为 processing.status（§4.5 / §10.6 规则 4）。
      status: "succeeded",
      effects: "verified",
      atomicity,
      data: {
        ...patchResultData(targets, plannedDiff, appliedDiff),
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
      verification: { attempted: true, passed: true, evidence: verificationEvidence },
      warnings,
      timing: { elapsedMs: this.now() - startedAt },
    };
  }

  async _verifyReadBack(host: HostSession, targets: PatchTarget[]) {
    const observed: Record<number, Record<string, unknown>> = {};
    const mismatches: Array<Record<string, unknown>> = [];
    let unwrittenFieldMismatches = 0;
    // preflight 不锁住宿主 UI；即使请求值当时未变，提交后仍须验证明确承诺的字段。
    for (const target of targets) {
      for (const spec of NOTE_FIELD_SPECS) {
        if (!Object.hasOwn(target.set, spec.field)) continue;
        const expected = patchedNoteFieldValue(spec.field, target.current[spec.field], target.set[spec.field]);
        const value = await readField(host, target.note, spec);
        observed[target.indexInGroup] = observed[target.indexInGroup] ?? {};
        observed[target.indexInGroup][spec.field] = value;
        if (!fieldMatches(spec, expected, value)) {
          mismatches.push({ note: target.indexInGroup, field: spec.field, expected, observed: value });
          if (fieldMatches(spec, expected, target.current[spec.field])) unwrittenFieldMismatches += 1;
        }
      }
    }
    return {
      passed: mismatches.length === 0,
      unwrittenFieldMismatches,
      evidence: { observed, ...(mismatches.length > 0 ? { mismatches } : {}) },
    };
  }

  // 补偿回滚只恢复已确认写出的字段，逆序执行并逐项读回确认。
  // 单个补偿写失败不终止其余补偿；宿主超时/断开才放弃（继续写只会更不可信）。
  async _rollback(
    host: HostSession,
    targetByPosition: Map<number, PatchTarget>,
    appliedDiff: PatchDiff[]
  ) {
    const evidence: { restored: Record<number, Record<string, unknown>> } = { restored: {} };
    const errors: Array<Record<string, unknown>> = [];
    for (const entry of [...appliedDiff].reverse()) {
      const spec = requireFieldSpec(entry.field);
      try {
        await host.call({
          handle: requirePatchTarget(targetByPosition, entry.targetPosition).note,
          method: spec.setter,
          args: [entry.rollbackValue],
        });
      } catch (error) {
        if (isUnknownHostOutcomeError(error)) {
          return {
            verified: false,
            evidence,
            outcomeUnknown: true,
            unrestoredNoteIndexes: [...new Set(appliedDiff.map((entry) => entry.indexInGroup))],
            error: {
              code: errorCode(error, "ROLLBACK_FAILED"),
              message: error instanceof Error ? error.message : String(error),
            },
          };
        }
        errors.push({
          note: entry.indexInGroup,
          field: entry.field,
          code: errorCode(error, "ROLLBACK_FAILED"),
          message: error instanceof Error ? error.message : String(error),
        });
      }
    }
    let verified = errors.length === 0;
    const unrestoredNoteIndexes = new Set(
      errors.filter((entry) => entry.note !== undefined).map((entry) => entry.note)
    );
    try {
      for (const entry of appliedDiff) {
        const spec = requireFieldSpec(entry.field);
        const value = await readField(
          host,
          requirePatchTarget(targetByPosition, entry.targetPosition).note,
          spec
        );
        evidence.restored[entry.indexInGroup] = evidence.restored[entry.indexInGroup] ?? {};
        evidence.restored[entry.indexInGroup][entry.field] = value;
        // 回滚后比较完整旧值；官方部分更新无法删除新增 key，此时如实报告未恢复。
        const restoredMatches =
          spec.kind === "attributes"
            ? jsonValueCloseEnough(value, entry.from)
            : fieldMatches(spec, entry.from, value);
        if (!restoredMatches) {
          verified = false;
          unrestoredNoteIndexes.add(entry.indexInGroup);
        }
      }
    } catch (error) {
      verified = false;
      for (const entry of appliedDiff) unrestoredNoteIndexes.add(entry.indexInGroup);
      errors.push({
        code: errorCode(error, "ROLLBACK_VERIFY_FAILED"),
        message: error instanceof Error ? error.message : String(error),
      });
    }
    return {
      verified,
      evidence,
      outcomeUnknown: false,
      unrestoredNoteIndexes: [...unrestoredNoteIndexes],
      ...(errors.length > 0 ? { error: errors[0], errors } : {}),
    };
  }

  async _closeUndoBoundary(
    host: HostSession,
    resolved: PatchResolved,
    warnings: Warning[],
    onSuccess: () => void
  ): Promise<void> {
    try {
      await host.call({ handle: resolved.roots.project, method: "newUndoRecord", args: [] });
      onSuccess();
    } catch (error) {
      warnings.push({
        code: "UNDO_BOUNDARY_CLOSE_FAILED",
        message: error instanceof Error ? error.message : String(error),
      });
    }
  }
}

function addUnwrittenWarning(warnings: Warning[]): void {
  warnings.push({
    code: "UNWRITTEN_FIELDS_CHANGED",
    message: "Explicitly requested fields drifted without a setter in this transaction; compensation restores only journaled writes, not those external changes.",
  });
}

function normalizedObserved(item: NoteFieldValue): unknown {
  return item.field === "attributes" ? normalizeAttributes(item.value) : item.value;
}

function fieldsByNote(fields: NoteFieldValue[]): Record<number, Record<string, unknown>> {
  const result: Record<number, Record<string, unknown>> = {};
  for (const field of fields) (result[field.note] ??= {})[field.field] = normalizedObserved(field);
  return result;
}

// 字面量不接收 wire codec 的非枚举元数据，稀疏序列保留实际出现的索引。
function plainFact(value: unknown): unknown {
  if (Array.isArray(value)) {
    const metadata = getWireArrayMetadata(value);
    if (metadata?.sparse) {
      return { $sv: "sparse-array", entries: metadata.observedIndices.map((index) => [index, plainFact(value[index])]) };
    }
    return value.map(plainFact);
  }
  if (isRecord(value)) return Object.fromEntries(Object.entries(value).map(([key, item]) => [key, plainFact(item)]));
  return value;
}

function assignLyrics(input: PatchInput, source: ContextSource, resolved: PatchTargetFacts): void {
  if (input.lyrics) {
    // 分配只覆盖完整捕获的目标，绝不把截断组或分页正文当成整个选区。
    if (source.kind === "snapshot" && source.stored.context.kind === "group"
        && contextGroupNoteCount(source.stored) !== resolved.notes.length) {
      throw codedError("INVALID_CONTEXT", "group notes were not fully captured; capture a narrower range");
    }
    if (resolved.contextKind === "range" && resolved.occurrence?.noteFingerprints?.length !== resolved.notes.length) {
      throw codedError("INVALID_CONTEXT", "range note fingerprints are incomplete or duplicated");
    }
    if (resolved.notes.length !== input.lyrics.lyrics.length) {
      throw codedError("LYRIC_COUNT_MISMATCH", `Captured ${resolved.notes.length} note(s), but received ${input.lyrics.lyrics.length} lyric item(s).`);
    }
    if (resolved.notes.length === 0) {
      throw codedError("NO_SELECTED_NOTES", "The snapshot context contains no notes.");
    }
    if (input.lyrics.phonemes && input.lyrics.phonemes.length !== resolved.notes.length) {
      throw codedError("PHONEME_COUNT_MISMATCH", `Captured ${resolved.notes.length} note(s), but received ${input.lyrics.phonemes.length} phoneme item(s).`);
    }
    const assignment = input.lyrics;
    input.patches = resolved.fingerprints.map((fingerprint, index) => ({
      note: fingerprint.indexInGroup,
      set: {
        lyrics: assignment.lyrics[index],
        ...(assignment.phonemes?.[index] != null ? { phonemesOverride: assignment.phonemes[index] } : {}),
        ...(assignment.languageOverride !== undefined ? { languageOverride: assignment.languageOverride } : {}),
      },
    }));
  }
}

function processingOptions(input: PatchInput, resolved: PatchTargetFacts, sleepFn: SleepFunction | undefined, now: () => number) {
  return {
    expectedNotes: resolved.groupNoteCount ?? resolved.targetNoteCount ?? resolved.notes.length,
    requireNonEmpty: input.requireNonEmptyPhonemes,
    includeValues: true,
    minimumObservedFrames: 1,
    stablePolls: 1,
    timeoutMs: input.timeoutMs,
    pollIntervalMs: input.pollIntervalMs,
    sleepFn,
    now,
  };
}

function planPatch(
  input: PatchInput, resolved: PatchTargetFacts, targets: PatchTarget[], warnings: Warning[],
  startedAt: number, now: () => number, diagnostics: OperationDiagnostics | null,
): { result: Record<string, unknown> } | { plannedDiff: PatchDiff[] } {
  const atomicity = input.atomic ? "verified_compensation" : "none";
  let expectedMismatches: Array<Record<string, unknown>> = [];
  let plannedDiff: PatchDiff[] = [];
  if (diagnostics) {
    diagnostics.measureSync("planningMs", () => {
      expectedMismatches = collectExpectedMismatches(targets);
      plannedDiff = expectedMismatches.length === 0 ? buildPlannedDiff(targets) : [];
    });
  } else {
    expectedMismatches = collectExpectedMismatches(targets);
    plannedDiff = expectedMismatches.length === 0 ? buildPlannedDiff(targets) : [];
  }
  if (expectedMismatches.length > 0) {
    return { result: {
      ...failed(
        "EXPECTED_MISMATCH",
        "One or more expected values did not match the current note state.",
        "none"
      ),
      atomicity,
      data: {
        processedNotes: targets.length,
        plannedChangedNotes: 0,
        attemptedChangedNotes: 0,
        remainingChangedNotes: 0,
        actuallyChangedNotes: 0,
        mismatches: expectedMismatches,
      },
      rollback: { attempted: false, verified: null },
    } };
  }

  const plannedChangedNotes = new Set(plannedDiff.map((entry) => entry.indexInGroup)).size;
  if (plannedDiff.some((entry) => entry.field === "onsetBlick")) {
    warnings.push({
      code: "NOTE_ORDER_MAY_CHANGE",
      message:
        "Changing note onsets may reorder notes inside the group; stored indexInGroup values become stale after this write.",
    });
  }

  if (input.dryRun) {
    appendSharedTargetDryRunWarnings(resolved, input, warnings);
    return { result: {
      ok: true,
      status: "dry_run",
      effects: "none",
      atomicity,
      data: {
        processedNotes: targets.length,
        plannedChangedNotes,
        attemptedChangedNotes: 0,
        remainingChangedNotes: 0,
        actuallyChangedNotes: 0,
        plannedDiff: publicDiff(plannedDiff),
        appliedDiff: [],
      },
      rollback: { attempted: false, verified: null },
      undo: undoEvidence(0),
      verification: { attempted: false, passed: null },
      warnings,
      timing: { elapsedMs: now() - startedAt },
    } };
  }

  if (plannedDiff.length === 0) {
    // no_change 没有写入，context 仍然准确；保留它让调用方免于无谓的重新快照
    // （与 dry_run/EXPECTED_MISMATCH 路径一致）。
    return { result: {
      ok: true,
      status: "no_change",
      effects: "none",
      atomicity,
      data: {
        processedNotes: targets.length,
        plannedChangedNotes: 0,
        attemptedChangedNotes: 0,
        remainingChangedNotes: 0,
        actuallyChangedNotes: 0,
        plannedDiff: [],
        appliedDiff: [],
      },
      rollback: { attempted: false, verified: null },
      undo: undoEvidence(0),
      verification: { attempted: true, passed: true, evidence: { observed: {} } },
      warnings,
      timing: { elapsedMs: now() - startedAt },
    } };
  }

  return { plannedDiff };
}

async function readField(
  host: HostSession,
  note: unknown,
  spec: FieldSpec
): Promise<unknown> {
  const value = await host.call({
    handle: note,
    method: spec.getter,
    args: [],
    ...(spec.kind === "attributes" ? { resultFormat: "typed-v2" } : {}),
  });
  return spec.kind === "attributes" ? normalizeAttributes(value) : value;
}

function resolveNoteTargets(input: PatchInput, resolved: PatchTargetFacts): PatchTarget[] {
  const seen = new Set<number>();
  const targets: PatchTarget[] = [];
  for (const patch of input.patches) {
    const { position, outputPosition } = resolvePatchReference(patch, input, resolved);
    if (seen.has(position)) {
      throw codedError(
        "DUPLICATE_NOTE_INDEX",
        `the same note appears more than once: ${patch.note}`
      );
    }
    seen.add(position);
    const touchedFields = new Set([
      ...Object.keys(patch.set),
      ...Object.keys(patch.expected ?? {}),
    ]);
    targets.push({
      position,
      outputPosition,
      note: resolved.notes[position],
      fingerprint: resolved.fingerprints[position],
      indexInGroup: resolved.fingerprints[position].indexInGroup,
      set: patch.set,
      expected: patch.expected ?? {},
      touchedFields,
      current: {},
      order: 0,
    });
  }
  // 目标按上下文位置升序排列，保证写入顺序确定。
  targets.sort((a, b) => a.position - b.position);
  targets.forEach((target, index) => (target.order = index));
  return targets;
}

// 组内 index → 上下文位置。三种上下文都用同一条路径：指纹数组里找 indexInGroup。
//
// 越界与"合法但未捕获"必须分开（§3.2 规则 5）：越界靠重试永远不会成功，未捕获则
// 需要重新捕获更宽的范围——合并成一个码会让模型分不清该怎么办。
function resolvePatchReference(
  patch: PatchRequestItem,
  _input: PatchInput,
  resolved: PatchTargetFacts
): { position: number; outputPosition: number } {
  const position = resolved.fingerprints.findIndex(
    (fingerprint) => fingerprint.indexInGroup === patch.note
  );
  if (position < 0) {
    const groupNoteCount =
      resolved.occurrence?.groupNoteCount ?? resolved.fingerprints.length;
    if (patch.note >= groupNoteCount) {
      throw codedError(
        "NOTE_INDEX_OUT_OF_RANGE",
        `note index ${patch.note} is outside the note group`,
        { got: patch.note, max: groupNoteCount - 1 }
      );
    }
    throw codedError(
      "NOTE_NOT_IN_CONTEXT",
      `note ${patch.note} exists but was not captured in this context`,
      { got: patch.note }
    );
  }
  const outputPosition = resolved.contextKind === "range"
    ? resolved.contextPositionByIndexInGroup.get(patch.note)
    : position;
  if (outputPosition === undefined) {
    throw codedError("INTERNAL_ERROR", "resolved note is missing its context position");
  }
  return { position, outputPosition };
}

function collectExpectedMismatches(
  targets: PatchTarget[]
): Array<Record<string, unknown>> {
  const mismatches: Array<Record<string, unknown>> = [];
  for (const target of targets) {
    for (const [field, expectedValue] of Object.entries(target.expected)) {
      const spec = requireFieldSpec(field);
      const current = target.current[field];
      const matches =
        spec.kind === "attributes"
          ? attributeKeysMatch(expectedValue, current)
          : spec.kind === "finiteNumber"
            ? numbersClose(current, expectedValue)
            : jsonValueEquals(current, expectedValue);
      if (!matches) {
        mismatches.push({
          note: target.indexInGroup,
          field,
          expected: expectedValue,
          observed: current,
        });
      }
    }
  }
  return mismatches;
}

export function patchedNoteFieldValue(field: string, current: unknown, requested: unknown): unknown {
  return field === "attributes"
    ? { ...(isRecord(current) ? current : {}), ...(isRecord(requested) ? requested : {}) }
    : requested;
}

function buildPlannedDiff(targets: PatchTarget[]): PatchDiff[] {
  const diff: PatchDiff[] = [];
  for (const spec of NOTE_FIELD_SPECS) {
    for (const target of targets) {
      if (!Object.hasOwn(target.set, spec.field)) continue;
      const from = target.current[spec.field];
      // 官方 setAttributes 是部分更新；只把请求字段送回宿主，避免把 typed-v2 的
      // NaN/Inf 信封或空 table 形状标记误当作 Note 属性写入。
      const writeValue = target.set[spec.field];
      const to = patchedNoteFieldValue(spec.field, from, writeValue);
      if (fieldMatches(spec, to, from)) continue;
      diff.push({
        targetPosition: target.position,
        position: target.outputPosition,
        indexInGroup: target.indexInGroup,
        field: spec.field,
        from,
        to,
        writeValue,
        rollbackValue:
          spec.kind === "attributes"
            ? pickAttributeValues(from, isRecord(writeValue) ? Object.keys(writeValue) : [])
            : from,
      });
    }
  }
  // 按 (note 位置, 字段表顺序) 排序，得到确定性的逐音符写入序列。
  diff.sort(
    (a, b) =>
      a.position - b.position
      || (FIELD_ORDER.get(a.field) ?? 0) - (FIELD_ORDER.get(b.field) ?? 0)
  );
  return diff;
}

function fieldMatches(spec: FieldSpec, requested: unknown, observed: unknown): boolean {
  // 写入的 attributes 已是全量合并对象，读回按完整对象比较（含浮点容差）。
  if (spec.kind === "attributes") return jsonValueCloseEnough(observed, requested);
  // 宿主可能以 float32 存储 detune 等浮点字段，读回带量化误差；精确比较会误触发回滚。
  if (spec.kind === "finiteNumber") return numbersClose(observed, requested);
  return jsonValueEquals(observed, requested);
}

// attributes 的 expected 仍是部分匹配：只要求请求过的 key 与观测值一致。
function attributeKeysMatch(requested: unknown, observed: unknown): boolean {
  if (!isRecord(requested)) return false;
  if (!isRecord(observed)) return false;
  return Object.entries(requested).every(([key, value]) =>
    jsonValueCloseEnough(observed[key], value)
  );
}

// 浮点相对容差比较：覆盖 float32 量化（相对误差 ~1.2e-7 < 1e-6）。
// 只用于浮点字段；blick/pitch 等整数结构字段必须精确比较。
function numbersClose(a: unknown, b: unknown): boolean {
  if (a === b) return true;
  if (typeof a !== "number" || typeof b !== "number") return false;
  if (Number.isNaN(a) && Number.isNaN(b)) return true;
  return Math.abs(a - b) <= Math.max(NOTE_FIELD_FLOAT_TOLERANCE, Math.abs(b) * NOTE_FIELD_FLOAT_TOLERANCE);
}

function jsonValueCloseEnough(a: unknown, b: unknown): boolean {
  if (typeof a === "number" || typeof b === "number") return numbersClose(a, b);
  if (a === b) return true;
  if (Array.isArray(a) && Array.isArray(b)) {
    return a.length === b.length && a.every((item, index) => jsonValueCloseEnough(item, b[index]));
  }
  if (isRecord(a) && isRecord(b)) {
    const keysA = Object.keys(a);
    const keysB = Object.keys(b);
    if (keysA.length !== keysB.length) return false;
    return keysA.every((key) => Object.hasOwn(b, key) && jsonValueCloseEnough(a[key], b[key]));
  }
  return false;
}

// 管道解码出的嵌套对象是 null-prototype；比较必须按 JSON 值结构进行，
// 不能用 isDeepStrictEqual（它区分 prototype，会把合法读回判为不等）。
function jsonValueEquals(a: unknown, b: unknown): boolean {
  if (a === b) return true;
  if (typeof a === "number" && typeof b === "number") {
    return Number.isNaN(a) && Number.isNaN(b);
  }
  if (Array.isArray(a) && Array.isArray(b)) {
    return a.length === b.length && a.every((item, index) => jsonValueEquals(item, b[index]));
  }
  if (isRecord(a) && isRecord(b)) {
    const keysA = Object.keys(a);
    const keysB = Object.keys(b);
    if (keysA.length !== keysB.length) return false;
    return keysA.every((key) => Object.hasOwn(b, key) && jsonValueEquals(a[key], b[key]));
  }
  return false;
}

// attemptedChangedNotes 是"曾写过"的音符数；remainingChangedNotes 是最终仍偏离原值的数量
// （成功 = attempted；已验证回滚 = 0；结果不可知 = null）。actuallyChangedNotes 与后者同义。
function patchResultData(
  targets: PatchTarget[],
  plannedDiff: PatchDiff[],
  appliedDiff: PatchDiff[],
  remainingChangedNotes?: number | null
) {
  const attempted = new Set(appliedDiff.map((entry) => entry.indexInGroup)).size;
  const remaining = remainingChangedNotes === undefined ? attempted : remainingChangedNotes;
  return {
    processedNotes: targets.length,
    plannedChangedNotes: new Set(plannedDiff.map((entry) => entry.indexInGroup)).size,
    attemptedChangedNotes: attempted,
    remainingChangedNotes: remaining,
    actuallyChangedNotes: remaining,
    plannedDiff: publicDiff(plannedDiff),
    appliedDiff: publicDiff(appliedDiff),
  };
}

function publicDiff(diff: PatchDiff[]) {
  return diff.map(
    ({
      writeValue: _writeValue,
      rollbackValue: _rollbackValue,
      targetPosition: _targetPosition,
      ...entry
    }) => entry
  );
}

function pickAttributeValues(source: unknown, keys: string[]): Record<string, unknown> {
  const record = isRecord(source) ? source : {};
  const selected: Record<string, unknown> = {};
  for (const key of keys) {
    if (Object.hasOwn(record, key)) selected[key] = record[key];
  }
  return selected;
}

function normalizeAttributes(value: unknown): Record<string, unknown> {
  if (
    isRecord(value) &&
    value.$sv === "table" &&
    value.shape === "unknown" &&
    Array.isArray(value.entries) &&
    value.entries.length === 0
  ) {
    return {};
  }
  return isRecord(value) ? value : {};
}

function requireFieldSpec(field: string): FieldSpec {
  const spec = FIELD_BY_NAME.get(field);
  if (!spec) {
    throw codedError("INTERNAL_ERROR", `validated patch field is missing: ${field}`);
  }
  return spec;
}

function requirePatchTarget(
  targets: Map<number, PatchTarget>,
  position: number
): PatchTarget {
  const target = targets.get(position);
  if (!target) {
    throw codedError("INTERNAL_ERROR", `resolved patch target is missing: ${position}`);
  }
  return target;
}

function isProcessingWaitKind(value: unknown): value is ProcessingWaitKind {
  return MUTATION_PROCESSING_WAIT_KINDS.some((candidate) => candidate === value);
}

function errorCode(error: unknown, fallback = "HOST_CALL_FAILED"): string {
  return isRecord(error) && typeof error.code === "string" ? error.code : fallback;
}

function errorDetails(error: unknown): unknown {
  return isRecord(error) ? error.details : undefined;
}

function normalizeRequest(request: unknown): PatchInput {
  if (!isRecord(request)) throw codedError("INVALID_ARGUMENTS", "request must be an object");
  if (typeof request.contextId !== "string" || !request.contextId) {
    throw codedError("INVALID_ARGUMENTS", "contextId is required; take it from sv_snapshot");
  }
  let lyrics: PatchInput["lyrics"];
  if (request.lyrics !== undefined) {
    if (request.patches !== undefined || !isRecord(request.lyrics)) {
      throw codedError("INVALID_ARGUMENTS", "provide either patches or a lyrics assignment object");
    }
    const assignment = request.lyrics;
    assertKnownKeys(assignment, ["lyrics", "phonemes", "languageOverride"], "lyrics");
    if (!Array.isArray(assignment.lyrics) || assignment.lyrics.length > MAX_SNAPSHOT_NOTES
        || !assignment.lyrics.every((item) => typeof item === "string")) {
      throw codedError("INVALID_ARGUMENTS", `lyrics.lyrics must contain at most ${MAX_SNAPSHOT_NOTES} strings`);
    }
    if (assignment.phonemes !== undefined && (!Array.isArray(assignment.phonemes)
        || assignment.phonemes.length > MAX_SNAPSHOT_NOTES
        || !assignment.phonemes.every((item) => item === null || typeof item === "string"))) {
      throw codedError("INVALID_ARGUMENTS", `lyrics.phonemes must contain at most ${MAX_SNAPSHOT_NOTES} strings or null values`);
    }
    if (assignment.languageOverride !== undefined && typeof assignment.languageOverride !== "string") {
      throw codedError("INVALID_ARGUMENTS", "lyrics.languageOverride must be a string");
    }
    lyrics = {
      lyrics: assignment.lyrics as string[],
      phonemes: assignment.phonemes as Array<string | null> | undefined,
      languageOverride: assignment.languageOverride as string | undefined,
    };
  }
  if (!lyrics && (!Array.isArray(request.patches) || request.patches.length === 0)) {
    throw codedError("INVALID_ARGUMENTS", "patches must be a non-empty array");
  }
  const requestedPatches = lyrics ? [] : request.patches as unknown[];
  if (requestedPatches.length > MAX_PATCHES) {
    throw codedError("INVALID_ARGUMENTS", `patches must contain at most ${MAX_PATCHES} items`);
  }
  const patches = requestedPatches.map((patch, index) => {
    if (!isRecord(patch)) throw codedError("INVALID_ARGUMENTS", `patches[${index}] must be an object`);
    // 身份只有一种写法：组内 index（§3.1）。三种上下文（range/group/selection）的
    // 指纹都带 indexInGroup，且 selection/group 都锁定单个 group，因此 index 在
    // 每种上下文内都唯一。
    if (!isNonNegativeSafeInteger(patch.note)) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `patches[${index}].note must be a non-negative note index in the group`
      );
    }
    if (!isRecord(patch.set) || Object.keys(patch.set).length === 0) {
      throw codedError("INVALID_ARGUMENTS", `patches[${index}].set must set at least one field`);
    }
    validateFieldObject(patch.set, `patches[${index}].set`, true);
    if (patch.expected !== undefined) {
      if (!isRecord(patch.expected)) {
        throw codedError("INVALID_ARGUMENTS", `patches[${index}].expected must be an object`);
      }
      validateFieldObject(patch.expected, `patches[${index}].expected`, false);
    }
    return {
      note: patch.note,
      set: patch.set,
      expected: patch.expected,
    };
  });
  const waitFor = request.waitFor ?? "phonemes";
  if (!isProcessingWaitKind(waitFor)) {
    throw codedError("INVALID_ARGUMENTS", "waitFor must be none, phonemes, or computedAttributes");
  }
  if (request.requireNonEmptyPhonemes !== undefined && typeof request.requireNonEmptyPhonemes !== "boolean") {
    throw codedError("INVALID_ARGUMENTS", "requireNonEmptyPhonemes must be a boolean");
  }
  if (request.atomic !== undefined && typeof request.atomic !== "boolean") {
    throw codedError("INVALID_ARGUMENTS", "atomic must be a boolean");
  }
  if (request.diagnostics !== undefined && typeof request.diagnostics !== "boolean") {
    throw codedError("INVALID_ARGUMENTS", "diagnostics must be a boolean");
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
    patches,
    lyrics,
    occurrence,
    allowSharedTargetMutation:
      request.allowSharedTargetMutation ?? SHARED_TARGET_CONFIRMATION_POLICY.default,
    dryRun: dryRunFromAction(request.action),
    atomic: request.atomic !== false,
    diagnostics: request.diagnostics === true,
    waitFor,
    requireNonEmptyPhonemes: request.requireNonEmptyPhonemes === true,
    ...normalizeProcessingWaitTiming(request),
  };
}

function validateFieldObject(
  record: Record<string, unknown>,
  label: string,
  validateValues: boolean
): void {
  for (const [field, value] of Object.entries(record)) {
    const spec = FIELD_BY_NAME.get(field);
    if (!spec) {
      throw codedError(
        "UNKNOWN_FIELD",
        `${label}.${field} is not a patchable note field; supported: ${[...FIELD_BY_NAME.keys()].join(", ")}`
      );
    }
    if (validateValues) validateNoteFieldValue(spec, value, `${label}.${field}`);
  }
}

function failed(code: string, message: string, effects: string, details?: unknown) {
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

function externalizeNotePatchDetails(
  response: Record<string, unknown>,
  artifactStore: ArtifactStore | null,
  sessionId: string | null
): Record<string, unknown> {
  const budget = response.ok === false ? ERROR_MAX_BYTES : COMPACT_MAX_BYTES;
  if (!artifactStore || !sessionId || Buffer.byteLength(JSON.stringify(response), "utf8") <= budget / 2) {
    return response;
  }
  const warnings = Array.isArray(response.warnings) ? response.warnings : [];
  try {
    const detailRef = artifactReference(artifactStore.seal({
      kind: "note-patch-detail",
      schemaVersion: "1",
      sessionId,
      payload: response,
    }));
    const { plannedDiff, appliedDiff, mismatches, processing, ...counts } = isRecord(response.data) ? response.data : {};
    const { evidence: verificationEvidence, ...verification } = isRecord(response.verification) ? response.verification : {};
    const { evidence: rollbackEvidence, ...rollback } = isRecord(response.rollback) ? response.rollback : {};
    const { evidence: processingEvidence, ...processingSummary } = isRecord(processing) ? processing : {};
    return {
      ...response,
      data: { ...counts, ...(processing ? { processing: processingSummary } : {}) },
      verification,
      rollback,
      detailRef,
      warnings: [...warnings, {
        code: "NOTE_PATCH_DETAILS_EXTERNALIZED",
        message: "Per-note diffs and verification, rollback, and processing evidence moved to detailRef; transaction status and counts remain inline.",
      }],
    };
  } catch (error) {
    // 封存失败不能改变写入结论，也不能删掉唯一的恢复证据。
    return {
      ...response,
      warnings: [...warnings, {
        code: "NOTE_PATCH_DETAIL_ARTIFACT_UNAVAILABLE",
        message: error instanceof Error ? error.message : String(error),
      }],
    };
  }
}
