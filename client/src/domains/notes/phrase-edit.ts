import { DirectHostSession } from "../../host/direct/direct-session.js";
import { matchesPhrasePreview, musicalObservationLiteral, type MusicalOperation, type PhraseCommitInput, type PhrasePreview } from "../../host/direct/musical-edit-programs.js";
import { isCaptureError } from "../../host/direct/read-captures.js";
import { appendSharedTargetDryRunWarnings, assertSharedTargetConfirmed } from "../../context/context-target.js";
import { normalizeAttributes } from "./note-fields.js";
import {
  applyCurvePlan,
  normalizeCurveInput,
  prepareCurvePlan,
  prepareDirectPhraseCurves,
  readPointsInRange,
  rollbackCurve,
  resolveParameterName,
  verifyCurve,
} from "../pitch/parameter-curve.js";
import {
  MUTATION_PROCESSING_WAIT_KINDS,
  nestedProcessingStatus,
  normalizeProcessingWaitTiming,
  waitForProcessing,
  waitForDirectProcessing,
} from "../../execution/processing.js";
import { ServiceTiming } from "../../foundation/service-timing.js";
import { runChunkedMutation } from "../../execution/chunked-mutation.js";
import { isUnknownHostOutcomeError } from "../../host/protocol/host-outcome.js";
import { toExternalHostIndex } from "../../host/protocol/host-index.js";
import { projectNoteFingerprint, readNoteFingerprints } from "./note-fingerprint-reader.js";
import type { NoteFingerprintRecord } from "./note-fingerprint-reader.js";
import { createHostScope } from "../../context/snapshot.js";
import { resolveMutationScope } from "../../context/scope-source.js";
import { normalizeVoiceParameters } from "../voice/voice-parameters.js";
import { dryRunFromAction } from "../../execution/mutation-action.js";
import { NOTE_FIELD_SPECS, patchedNoteFieldValue, validateNoteFieldValue } from "./note-patch.js";
import {
  NOTE_STRUCTURE_OPERATION_TYPES,
  cloneSplitNote,
  createDetachedNote,
  normalizeNoteLyricsJoin,
} from "./note-structure.js";
import { codedError } from "../../foundation/coded-error.js";
import {
  scanTargetOccurrences,
  SHARED_TARGET_CONFIRMATION_POLICY,
} from "../../context/shared-target.js";
import { isRecord } from "../../contracts/value-shape.js";
import type {
  ExclusiveSession,
  HostScope,
  HostSession,
  SnapshotEntry,
  SnapshotService,
} from "../../context/snapshot.js";
import type { RangeOccurrence, ScopeStoreEntry } from "../../context/scope-source.js";

export const PHRASE_EDIT_REQUEST_LIMITS = Object.freeze({
  curves: 16,
  notePatches: 200,
  structureOperations: 100,
});
const MAX_CURVE_VERIFY_POINTS = 4_000;

type Warning = { code: string; message: string; [key: string]: unknown };
type SleepFunction = (ms: number) => void | Promise<void>;
type ProcessingWaitKind = "none" | "phonemes" | "computedAttributes";
type CurveInput = ReturnType<typeof normalizeCurveInput>;
type FingerprintProjection = ReturnType<typeof projectNoteFingerprint>;

interface CurveVerification {
  attempted: boolean;
  passed: boolean | null;
  phase?: string;
  evidence?: unknown;
}

interface CurvePlan extends Record<string, unknown> {
  typeName: string;
  automation: unknown;
  range: unknown;
  journal: unknown;
  definition: unknown;
  planned: unknown[];
  simplifyThreshold?: number;
  verification?: CurveVerification | null;
  observed?: unknown[];
}

type PhraseStored = SnapshotEntry & ScopeStoreEntry;

function asPhraseStored(entry: SnapshotEntry): PhraseStored {
  return entry as PhraseStored;
}

interface PhraseServiceOptions {
  sleepFn?: SleepFunction;
  now?: () => number;
}

interface PhraseTargetInput {
  contextId: string;
  occurrence: number;
  expectedGroupUuid?: string;
  allowSharedTargetMutation: boolean;
}

interface NotePatch {
  note: number;
  set: Record<string, unknown>;
  expected?: Record<string, unknown>;
}

interface InsertedNote extends Record<string, unknown> {
  onsetBlick: number;
  durationBlick: number;
  pitch: number;
}

type StructureOperation = MusicalOperation;

interface PhraseInput {
  target: PhraseTargetInput;
  notePatches: NotePatch[];
  structureOperations: StructureOperation[];
  curves: CurveInput[];
  voicePatch?: Record<string, unknown>;
  dryRun: boolean;
  atomic: boolean;
  waitFor: ProcessingWaitKind;
  timeoutMs: number;
  pollIntervalMs: number;
}

type PhraseOccurrence = RangeOccurrence & {
  trackIndex: number;
  groupIndex: number;
  targetGroupUuid: string;
  noteFingerprints: NoteFingerprintRecord[];
  timeOffsetBlick?: number;
  sharedTargetOccurrences?: unknown[];
};

interface HostRoots {
  project: unknown;
  sv: unknown;
  [key: string]: unknown;
}

interface PhraseResolved {
  roots: HostRoots;
  track: unknown;
  reference: unknown;
  originalTarget: unknown;
  originalTargetUuid: string;
  originalVoice: Record<string, unknown> | null;
  projectTargetOccurrences: unknown[];
  knownTargetOccurrenceCount: number;
  mutatesSharedTarget: boolean;
  occurrence: PhraseOccurrence;
  mutationScope: unknown;
  contextData: Record<string, unknown>;
  groupTimeOffsetBlick: number;
  groupOnsetBlick: number | null;
}

interface NoteDiff {
  note: number;
  field: string;
  before: unknown;
  after: unknown;
}

interface NotePlan {
  requested: number;
  changedNotes: number;
  diff: NoteDiff[];
}

interface StructurePlan {
  operations: Array<Record<string, unknown>>;
  initialNoteCount: number;
  finalNoteCount: number;
  countScope: "target_group";
}

interface VoiceDiff {
  path: string;
  before: unknown;
  after: unknown;
}

interface VoicePlan {
  changed: boolean;
  before: Record<string, unknown> | null;
  planned: Record<string, unknown> | null;
  diff: VoiceDiff[];
}

interface NoteState extends NoteFingerprintRecord {
  attributes: unknown;
}

interface ModeledNote {
  snapshotIndex: number | null;
  data: Record<string, unknown> & {
    onsetBlick: number;
    durationBlick: number;
    lyrics?: unknown;
  };
}

interface PreparedPhrase {
  resolved: PhraseResolved;
  clone: unknown | null;
  cloneUuid: string | null;
  backup: unknown | null;
  backupNotes: NoteState[] | null;
  finalNotes: NoteState[] | null;
  detachedTarget: Record<string, unknown> | null;
  curvePlans: CurvePlan[];
  liveCurvePlans: CurvePlan[];
  notePlan: NotePlan;
  structurePlan: StructurePlan;
  voice: VoicePlan;
  finalNoteCount: number;
  hasChanges: boolean;
  preflightMode: "detached_note_group" | "live_non_structural" | "live_structural_model";
}

interface MutationState {
  touchedCurves: CurvePlan[];
  notesTouched: boolean;
  voiceWritten: boolean;
}

type MutationChunk =
  | { kind: "curve"; plan: CurvePlan }
  | { kind: "notes" }
  | { kind: "voice" };

interface PhraseVerification {
  attempted: boolean;
  passed: boolean;
  phase: string;
  evidence?: Record<string, unknown>;
}

interface ProcessingObservation {
  ok: boolean;
  status: string;
  data: { state: string; evidence: unknown; [key: string]: unknown };
  error?: unknown;
  warnings: Warning[];
}

interface RollbackStep extends Record<string, unknown> {
  kind: string;
  verified: boolean;
  error?: unknown;
}

type ServiceTimings = ReturnType<ServiceTiming["finish"]>;

type PhraseSummary = Pick<PreparedPhrase, "cloneUuid" | "curvePlans" | "notePlan" | "structurePlan" | "voice" | "finalNoteCount" | "preflightMode">;
type PhraseResultTarget = Pick<PhraseResolved, "occurrence" | "originalTargetUuid" | "projectTargetOccurrences" | "knownTargetOccurrenceCount" | "mutatesSharedTarget">;

interface PhraseSuccessOptions {
  input: PhraseInput;
  resolved: PhraseResultTarget;
  prepared: PhraseSummary;
  status: string;
  effects: string;
  boundaryCalls: number;
  processing: ProcessingObservation | null;
  verification?: PhraseVerification | null;
  warnings: Warning[];
  timings: ServiceTimings;
}

interface PhraseFailureOptions {
  atomicity: string;
  error: unknown;
  status: string;
  effects: string;
  boundaryCalls: number;
  rollback: Record<string, unknown>;
  prepared: PhraseSummary | null;
  warnings: Warning[];
  timings: ServiceTimings;
}

export class PhraseEditService {
  readonly session: ExclusiveSession | DirectHostSession;
  readonly snapshotService: SnapshotService;
  readonly sleep?: SleepFunction;
  readonly now: () => number;

  constructor(
    session: ExclusiveSession | DirectHostSession,
    snapshotService: SnapshotService,
    { sleepFn, now = () => Date.now() }: PhraseServiceOptions = {}
  ) {
    this.session = session;
    this.snapshotService = snapshotService;
    this.sleep = sleepFn;
    this.now = now;
  }

  async edit(request: unknown) {
    const timer = new ServiceTiming({
      now: this.now,
      phaseNames: [
        "preflightReadMs",
        "detachedPrepareMs",
        "hostWriteMs",
        "verificationMs",
        "processingWaitMs",
        "rollbackMs",
      ],
    });
    let input: PhraseInput;
    try {
      input = normalizeRequest(request);
    } catch (error) {
      return validationFailure(error, timer.finish());
    }
    timer.requestCoordinator();
    const session = this.session;
    if (session instanceof DirectHostSession) return this.editDirect(session, input, timer);
    return session.withExclusive(async (host) => {
      timer.acquiredCoordinator();
      const capture = createHostScope(host);
      let boundaryCalls = 0;
      const mutationState: MutationState = {
        touchedCurves: [],
        notesTouched: false,
        voiceWritten: false,
      };
      let preparedForFailure: PreparedPhrase | null = null;
      const warnings: Warning[] = [];
      try {
        const resolved = await timer.measure("preflightReadMs", () =>
          resolveTarget(
            capture,
            host,
            {
              kind: "snapshot",
              stored: asPhraseStored(
                this.snapshotService.getContext(input.target.contextId, host.epoch())
              ),
            },
            input.target,
            {
              readOnly: input.dryRun,
              scanSharedTargets:
                !input.dryRun &&
                (input.notePatches.length > 0 ||
                  input.structureOperations.length > 0 ||
                  input.curves.length > 0),
              readVoice: input.voicePatch !== undefined,
              readGeometry: input.curves.length > 0,
            }
          )
        );
        const prepared = await timer.measure("detachedPrepareMs", () =>
          prepareDetachedPhrase(capture, resolved, input, host)
        );
        preparedForFailure = prepared;
        if (input.dryRun) {
          if (
            input.notePatches.length > 0 ||
            input.structureOperations.length > 0 ||
            input.curves.length > 0
          ) {
            warnings.push({
              code: "SHARED_TARGET_CHECK_DEFERRED",
              message:
                "Project-wide shared-target scanning is deferred to commit; dry-run remains side-effect free.",
            });
          }
          if (
            resolved.knownTargetOccurrenceCount > 1 &&
            input.target.allowSharedTargetMutation !== true
          ) {
            warnings.push({
              code: "SHARED_TARGET_DRY_RUN",
              message:
                "This dry-run is safe, but commit requires allowSharedTargetMutation:true because every occurrence shares one target NoteGroup.",
            });
          }
          return phraseSuccess({
            input,
            resolved,
            prepared,
            status: "dry_run",
            effects: "none",
            boundaryCalls,
            processing: null,
            warnings,
            timings: timer.finish(),
          });
        }
        if (!prepared.hasChanges) {
          return phraseSuccess({
            input,
            resolved,
            prepared,
            status: "no_change",
            effects: "none",
            boundaryCalls,
            processing: null,
            verification: {
              attempted: true,
              passed: true,
              phase: preflightVerificationPhase(prepared),
            },
            warnings,
            timings: timer.finish(),
          });
        }

        await timer.measure("hostWriteMs", async () => {
          await capture.call(resolved.roots.project, "newUndoRecord", []);
          boundaryCalls += 1;
        });

        const chunks: MutationChunk[] = prepared.liveCurvePlans.map(
          (plan): MutationChunk => ({ kind: "curve", plan })
        );
        if (input.notePatches.length > 0 || input.structureOperations.length > 0) {
          chunks.push({ kind: "notes" });
        }
        if (prepared.voice.changed) chunks.push({ kind: "voice" });
        const rollbackSteps: RollbackStep[] = [];
        let verification: PhraseVerification | null = null;
        let notesRolledBack = false;
        const chunkResult = await runChunkedMutation({
          // detached/live preflight 已在 Undo 之前建立曲线、音符和 voice 的完整 journal。
          chunks,
          applyChunk: async (chunk) => {
            this.snapshotService.store.invalidateGroup(host.epoch(), chunk.kind === "voice" ? {
              trackIndex: resolved.occurrence.trackIndex, groupIndex: resolved.occurrence.groupIndex,
            } : resolved.occurrence, input.target.contextId);
            try {
              if (chunk.kind === "curve") {
                mutationState.touchedCurves.push(chunk.plan);
                await timer.measure("hostWriteMs", () => applyCurvePlan(capture, chunk.plan));
              } else if (chunk.kind === "notes") {
                mutationState.notesTouched = true;
                // onset 写入可能立即重排组内 index；所有引用必须先绑定到稳定 handle。
                const liveNotes = await resolveOccurrenceNotes(
                  capture,
                  resolved.originalTarget,
                  resolved.occurrence
                );
                await timer.measure("hostWriteMs", async () => {
                  await applyNotePatches(capture, liveNotes, input.notePatches);
                  await applyStructureOperations(
                    capture,
                    resolved.roots,
                    resolved.originalTarget,
                    input.structureOperations,
                    liveNotes
                  );
                });
              } else {
                mutationState.voiceWritten = true;
                await timer.measure("hostWriteMs", () =>
                  capture.call(resolved.reference, "setVoice", [prepared.voice.planned])
                );
              }
              return { ok: true };
            } catch (error) {
              if (isUnknownHostOutcomeError(error)) throw error;
              return { ok: false, error };
            }
          },
          verifyAll: async () => {
            verification = await timer.measure("verificationMs", () =>
              verifyCommittedPhrase(capture, resolved, prepared)
            );
            if (verification.passed) return { ok: true };
            const error = codedError(
              "POSTCONDITION_FAILED",
              "the committed phrase did not match the verified detached plan"
            );
            return { ok: false, error: Object.assign(error, { verification }) };
          },
          rollbackChunk: async (chunk) => {
            if (chunk.kind === "voice") {
              await timer.measure("rollbackMs", () =>
                capture.call(resolved.reference, "setVoice", [resolved.originalVoice])
              );
              const observed = normalizeVoiceParameters(
                await capture.call(resolved.reference, "getVoice", [], {
                  resultFormat: "typed-v2",
                })
              );
              const verified = voiceValueEqual(observed, resolved.originalVoice);
              rollbackSteps.push({ kind: "voice", verified });
              return { ok: verified };
            }
            if (chunk.kind === "notes") {
              if (notesRolledBack) return { ok: true };
              notesRolledBack = true;
              await timer.measure("rollbackMs", () =>
                restoreGroupNotes(capture, resolved.originalTarget, prepared.backup)
              );
              const observed = await readGroupNoteStates(capture, resolved.originalTarget);
              const verified = jsonEqual(observed, prepared.backupNotes);
              rollbackSteps.push({
                kind: "notes",
                verified,
                expectedNoteCount: prepared.backupNotes!.length,
                observedNoteCount: observed.length,
              });
              return { ok: verified };
            }
            const rollback = await timer.measure("rollbackMs", () =>
              rollbackCurve(
                capture,
                chunk.plan.automation,
                chunk.plan.range,
                chunk.plan.journal,
                chunk.plan.definition
              )
            );
            rollbackSteps.push({
              kind: `curve:${chunk.plan.typeName}`,
              verified: rollback.verified,
              ...(rollback.error ? { error: rollback.error } : {}),
            });
            return {
              ok: rollback.verified,
              ...(rollback.error ? { error: rollback.error } : {}),
            };
          },
          verifyRollback: async () => {
            const observedTarget = await capture.call(resolved.reference, "getTarget", [], {
              inferredType: "NoteGroup",
            });
            const observedTargetUuid = await capture.call(observedTarget, "getUUID");
            const targetStep = {
              kind: "target",
              verified: observedTargetUuid === resolved.originalTargetUuid,
              observedTargetUuid,
            };
            rollbackSteps.push(targetStep);
            return {
              ok: rollbackSteps.every((step) => step.verified),
              evidence: { steps: rollbackSteps },
            };
          },
          shouldRollback: (error) => input.atomic && !isUnknownHostOutcomeError(error),
          classifyUnknownOutcome: (error) =>
            isUnknownHostOutcomeError(error) ? "outcome_unknown" : "partial",
        });

        if (!chunkResult.ok) {
          const chunkError = chunkResult.error ?? {
            code: "CHUNK_APPLY_FAILED",
            message: "phrase mutation chunk failed",
          };
          const chunkRollback = chunkResult.rollback;
          await tryCloseBoundary(capture, resolved.roots.project, warnings, () => {
            boundaryCalls += 1;
          });
          const failure = Object.assign(
            codedError(chunkError.code, chunkError.message),
            chunkError
          );
          return phraseFailure({
            atomicity: phraseAtomicity(input),
            error: failure,
            status: chunkResult.status,
            effects: chunkResult.status === "rolled_back" ? "reverted" : chunkResult.effects,
            boundaryCalls,
            rollback: {
              attempted: chunkRollback.attempted,
              verified: chunkRollback.verified,
              outcomeUnknown: chunkResult.status === "outcome_unknown",
              evidence: { steps: rollbackSteps },
              ...(chunkRollback.failures.length > 0
                ? { failures: chunkRollback.failures }
                : {}),
            },
            prepared,
            warnings,
            timings: timer.finish(),
          });
        }

        await timer.measure("hostWriteMs", async () => {
          await closeUndoBoundary(capture, resolved.roots.project, warnings);
          boundaryCalls += 1;
        });

        let processing: ProcessingObservation | null = null;
        const waitKind = input.waitFor;
        if (waitKind !== "none") {
          try {
            processing = await timer.measure("processingWaitMs", () =>
              waitForProcessing(host, {
                roots: resolved.roots,
                group: resolved.reference,
                kind: waitKind,
                expectedNotes: prepared.finalNoteCount,
                requireNonEmpty: false,
                includeValues: true,
                minimumObservedFrames: 1,
                stablePolls: 1,
                timeoutMs: input.timeoutMs,
                pollIntervalMs: input.pollIntervalMs,
                sleepFn: this.sleep,
                now: this.now,
              })
            );
            warnings.push(...processing.warnings);
          } catch (error) {
            // 提交和回读已完成；处理数据只是后续观测，失败不能制造第二次 Undo 或撤销音乐修改。
            processing = {
              ok: false,
              status: "processing_observation_failed",
              data: { state: "unknown", evidence: null },
              error: failureEvidence(error),
              warnings: [],
            };
            warnings.push({
              code: "PROCESSING_OBSERVATION_FAILED",
              message: error instanceof Error ? error.message : String(error),
            });
          }
        }
        return phraseSuccess({
          input,
          resolved,
          prepared,
          // 提交与读回验证均已完成，因此根级恒为 succeeded；processing 观察的结论
          // 降级为 processing.status（§4.5 / §10.6 规则 4）。
          status: "succeeded",
          effects: "verified",
          boundaryCalls,
          processing,
          verification,
          warnings,
          timings: timer.finish(),
        });
      } catch (error) {
        const unknown = isUnknownHostOutcomeError(error);
        const mutationAttempted =
          mutationState.touchedCurves.length > 0 ||
          mutationState.notesTouched ||
          mutationState.voiceWritten;
        if (!mutationAttempted) {
          return phraseFailure({
            atomicity: phraseAtomicity(input),
            error,
            status: "failed",
            effects: "none",
            boundaryCalls,
            rollback: { attempted: false, verified: null },
            prepared: preparedForFailure,
            warnings,
            timings: timer.finish(),
          });
        }
        if (unknown || !input.atomic) {
          await tryCloseBoundary(
            capture,
            preparedForFailure?.resolved.roots.project,
            warnings,
            () => {
            boundaryCalls += 1;
          });
          return phraseFailure({
            atomicity: phraseAtomicity(input),
            error,
            status: unknown ? "outcome_unknown" : "partial",
            effects: unknown ? "unknown" : "may_remain",
            boundaryCalls,
            rollback: { attempted: false, verified: null },
            prepared: preparedForFailure,
            warnings,
            timings: timer.finish(),
          });
        }

        if (!preparedForFailure) throw error;
        const failedPrepared = preparedForFailure;
        const rollback = await timer.measure("rollbackMs", () =>
          rollbackPhrase(
            capture,
            failedPrepared.resolved,
            failedPrepared,
            mutationState
          )
        );
        await tryCloseBoundary(
          capture,
          failedPrepared.resolved.roots.project,
          warnings,
          () => {
          boundaryCalls += 1;
        });
        return phraseFailure({
          atomicity: phraseAtomicity(input),
          error,
          status: rollback.verified ? "rolled_back" : "rollback_failed",
          effects: rollback.verified ? "reverted" : rollback.outcomeUnknown ? "unknown" : "may_remain",
          boundaryCalls,
          rollback,
          prepared: preparedForFailure,
          warnings,
          timings: timer.finish(),
        });
      } finally {
        await capture.releaseAll();
      }
    });
  }

  private async editDirect(session: DirectHostSession, input: PhraseInput, timer: ServiceTiming) {
    let prepared: PhraseSummary | null = null;
    const warnings: Warning[] = [];
    const noRollback = { attempted: false, verified: null };
    const fail = (error: unknown, status = "failed", effects = "none", boundaryCalls = 0, rollback: Record<string, unknown> = noRollback) =>
      phraseFailure({ atomicity: phraseAtomicity(input), error, status, effects, boundaryCalls, rollback, prepared, warnings, timings: timer.finish() });
    try {
      return await session.withExclusive(async (lease) => {
        timer.acquiredCoordinator();
        const epoch = lease.epoch();
        const source = { kind: "snapshot" as const, stored: asPhraseStored(this.snapshotService.getContext(input.target.contextId, epoch)) };
        const scope = resolveMutationScope({ source, occurrence: input.target.occurrence, expectedEpoch: epoch, requireCapturedNotes: false });
        const occurrence = scope.occurrence as PhraseOccurrence;
        const { trackIndex, groupIndex, targetGroupUuid } = occurrence;
        if (!targetGroupUuid) throw codedError("INVALID_TARGET", "instrumental occurrences cannot be edited as phrases");
        if (input.target.expectedGroupUuid !== undefined && input.target.expectedGroupUuid !== targetGroupUuid) {
          throw codedError("STALE_CONTEXT", "the requested group UUID does not match the captured occurrence");
        }
        const path = { trackIndex, groupIndex };
        const needsNotes = input.notePatches.length > 0 || input.structureOperations.length > 0;
        const needsSharedTarget = needsNotes || input.curves.length > 0;
        const scan = needsSharedTarget && !input.dryRun;
        const noteIndices = new Set(input.notePatches.map(({ note }) => note));
        const claimed = new Set<number>();
        for (const operation of input.structureOperations) {
          for (const index of operationNoteIndexes(operation)) {
            if (claimed.has(index)) throw codedError("DUPLICATE_NOTE_INDEX", `note index is used by multiple structure operations: ${index}`);
            noteIndices.add(index);
            claimed.add(index);
          }
        }
        for (const index of noteIndices) {
          if (!scope.noteByIndex.has(index)) throw codedError("NOTE_NOT_IN_CONTEXT", `note ${index} is not part of this occurrence`, { got: index });
        }
        const simplify = input.curves.some((curve) => curve.simplifyThreshold !== undefined);
        const indices = (!input.dryRun && needsNotes || simplify) ? [...scope.noteByIndex.keys()] : [...noteIndices];
        const attributes = Object.fromEntries(input.notePatches.filter(({ set, expected }) =>
          Object.hasOwn(set, "attributes") || Object.hasOwn(expected ?? {}, "attributes")).map(({ note }) => [String(note), true] as const));
        const { data, project, epoch: observedEpoch } = await timer.measure("preflightReadMs", () =>
          lease.read("readPhraseV1", { path, expectedUuid: targetGroupUuid, indices, attributes, scan, voice: input.voicePatch !== undefined }));
        if (isCaptureError(data)) throw codedError(data.error.code, data.error.message);
        if (observedEpoch !== epoch || data.group.targetGroupUuid !== targetGroupUuid
          || (typeof occurrence.timeOffsetBlick === "number" && occurrence.timeOffsetBlick !== data.group.timeOffsetBlick)
          || (typeof occurrence.pitchOffsetSemitone === "number" && occurrence.pitchOffsetSemitone !== data.group.pitchOffsetSemitone)
          || data.notes.length !== indices.length || data.notes.some((note, position) =>
            !jsonEqual(projectNoteFingerprint(note), projectNoteFingerprint(scope.noteByIndex.get(indices[position])))
            || Object.hasOwn(note, "attributes") !== Object.hasOwn(attributes, String(note.indexInGroup)))
          || (input.voicePatch !== undefined && !Object.hasOwn(data, "voice"))) {
          throw codedError("STALE_CONTEXT", "the phrase target or notes changed after snapshot capture");
        }
        const projectTargetOccurrences = data.occurrences.map(({ trackIndex, groupIndex, timeOffsetBlick }) =>
          ({ trackIndex, groupIndex, timeOffsetBlick }));
        const knownTargetOccurrenceCount = Math.max(projectTargetOccurrences.length, occurrence.sharedTargetOccurrences?.length ?? 0);
        if (scan) assertSharedTargetConfirmed(occurrence, input.target, projectTargetOccurrences);
        else if (needsSharedTarget) appendSharedTargetDryRunWarnings({ contextKind: "range", occurrence }, input.target, warnings);
        const resolved = { occurrence, originalTargetUuid: targetGroupUuid, projectTargetOccurrences, knownTargetOccurrenceCount,
          mutatesSharedTarget: scan };

        const noteByIndex = new Map(data.notes.map((note) => [note.indexInGroup, note]));
        const writes: PhraseCommitInput["writes"] = [];
        const notePlan = await planNotePatches(input.notePatches, async (note, field) => {
          const observed = noteByIndex.get(note);
          if (!observed) throw codedError("STALE_CONTEXT", `note ${note} no longer exists`);
          const fingerprint: Record<string, unknown> = projectNoteFingerprint(observed);
          return field === "attributes" ? normalizeAttributes(observed.attributes) : fingerprint[field];
        }, async (note, field, requested, planned) => {
          writes.push({ note, field, value: field === "attributes" ? requested : planned,
            expected: musicalObservationLiteral(planned) });
          return planned;
        });
        const originalVoice = normalizeVoiceParameters(data.voice);
        const voice = planVoicePatch(isRecord(originalVoice) ? originalVoice : null, input.voicePatch);
        const curveCapture = input.curves.length === 0 ? null : await timer.measure("preflightReadMs", () =>
          prepareDirectPhraseCurves(lease, input.target, input.curves, { epoch, snapshotService: this.snapshotService }));
        if (curveCapture && (curveCapture.epoch !== epoch || !jsonEqual(curveCapture.group, data.group))) {
          throw codedError("STALE_CONTEXT", "the phrase target changed between note and Automation captures");
        }
        const curvePlans = curveCapture?.plans.map(requireCurvePlan) ?? [];
        const initialNoteCount = data.group.noteCount;
        const finalNoteCount = initialNoteCount + input.structureOperations.reduce((delta, operation) =>
          delta + (operation.op === "merge" ? 1 - operation.notes.length : operation.op === "delete" ? -1 : 1), 0);
        const model = input.structureOperations.length > 0 && hasCompleteGroupCapture(occurrence, initialNoteCount)
          ? planStructureOperationsInMemory(occurrence.noteFingerprints, notePlan.diff, input.structureOperations) : null;
        const structurePlan: StructurePlan = model ?? {
          operations: input.structureOperations.map((op) => ({ ...op })), initialNoteCount, finalNoteCount, countScope: "target_group",
        };
        const hasChanges = writes.length > 0 || input.structureOperations.length > 0 || voice.changed || simplify
          || curvePlans.some((plan) => !jsonEqual(plan.journal, plan.planned));
        const notes = new Map(curveCapture?.notes.map((note) => [note.indexInGroup, note]));
        for (const note of data.notes) notes.set(note.indexInGroup, note.attributes === undefined ? note
          : { ...note, attributes: musicalObservationLiteral(note.attributes) });
        const commitInput: PhraseCommitInput = structuredClone({
          path, project, group: data.group, notes: [...notes.values()], ...(scan ? { occurrences: data.occurrences } : {}),
          allowShared: input.target.allowSharedTargetMutation, atomic: input.atomic, operations: input.structureOperations,
          expectedNoteCount: finalNoteCount, writes, plans: curveCapture?.writes ?? [], maxPoints: MAX_CURVE_VERIFY_POINTS,
          ...(curveCapture ? { onsetBlick: curveCapture.onsetBlick, ...(curveCapture.time ? { time: curveCapture.time } : {}) } : {}),
          ...(voice.changed ? { voice: { before: musicalObservationLiteral(voice.before), after: musicalObservationLiteral(voice.planned) } } : {}),
        } satisfies PhraseCommitInput);
        const summary: PhraseSummary = {
          cloneUuid: null, curvePlans, notePlan, structurePlan, voice, finalNoteCount,
          preflightMode: model ? "live_structural_model" : "live_non_structural",
        };
        prepared = summary;
        const recordPreview = (preview: PhrasePreview) => {
          summary.cloneUuid = preview.cloneUuid ?? null;
          if (!preview.cloneUuid) return;
          summary.preflightMode = "detached_note_group";
          summary.structurePlan = { ...structurePlan, operations: preview.operations, finalNoteCount: preview.finalNoteCount };
          for (const plan of curvePlans) plan.verification = { attempted: true, passed: true, phase: "detached_preflight" };
        };
        const success = (status: string, effects = "none", boundaryCalls = 0, processing: ProcessingObservation | null = null,
          verification?: PhraseVerification) =>
          phraseSuccess({ input, resolved, prepared: summary, status, effects, boundaryCalls, processing, verification, warnings, timings: timer.finish() });
        if (input.dryRun) {
          if ((input.structureOperations.length > 0 && !model) || simplify) {
            const observed = await timer.measure("detachedPrepareMs", () => lease.read("previewPhraseV1", commitInput));
            if (isCaptureError(observed.data)) throw codedError(observed.data.error.code, observed.data.error.message);
            if (observed.epoch !== epoch || !matchesPhrasePreview(observed.data, commitInput)) {
              throw codedError("STALE_CONTEXT", "the detached phrase plan did not match the requested target and operations");
            }
            recordPreview(observed.data);
          }
          return success("dry_run");
        }
        if (!hasChanges) return success("no_change");
        const invalidate = () => this.snapshotService.store.invalidateGroup(epoch,
          needsSharedTarget ? { ...path, targetGroupUuid } : path, input.target.contextId);
        const commit = () => lease.commit("commitPhraseV1", commitInput);
        let report: Awaited<ReturnType<typeof commit>>;
        try {
          report = await timer.measure("hostWriteMs", commit);
        } catch (error) {
          if (!isUnknownHostOutcomeError(error)) throw error;
          invalidate();
          return fail(error, "outcome_unknown", "unknown");
        }
        if (report.status === "rejected") throw codedError(report.error.code, report.error.message);
        invalidate();
        recordPreview(report.preview);
        if (report.closeError !== undefined) warnings.push({ code: "UNDO_BOUNDARY_CLOSE_FAILED", message: report.closeError });
        if (report.status !== "verified") {
          const error = codedError(report.error.code, report.error.message);
          if (report.status === "partial") return fail(error, "partial", "may_remain", report.boundaries);
          const reverted = report.status === "reverted";
          return fail(error, reverted ? "rolled_back" : "rollback_failed", reverted ? "reverted" : "may_remain", report.boundaries, {
            attempted: true, verified: reverted, outcomeUnknown: false, evidence: { steps: report.restored },
            ...(report.restoreError ? { error: report.restoreError } : {}),
          });
        }
        for (const plan of curvePlans) plan.verification = { attempted: true, passed: true, phase: "commit_readback" };
        let processing: ProcessingObservation | null = null;
        if (input.waitFor !== "none") {
          const kind = input.waitFor;
          try {
            processing = await timer.measure("processingWaitMs", () => waitForDirectProcessing(lease, epoch,
              { ...path, expectedGroupUuid: targetGroupUuid }, {
                kind, expectedNotes: finalNoteCount, requireNonEmpty: false, includeValues: true,
                minimumObservedFrames: 1, stablePolls: 1, timeoutMs: input.timeoutMs, pollIntervalMs: input.pollIntervalMs,
                sleepFn: this.sleep, now: this.now,
              }));
            warnings.push(...processing.warnings);
          } catch (error) {
            processing = { ok: false, status: "processing_observation_failed", data: { state: "unknown", evidence: null },
              error: failureEvidence(error), warnings: [] };
            warnings.push({ code: "PROCESSING_OBSERVATION_FAILED", message: error instanceof Error ? error.message : String(error) });
          }
        }
        return success("succeeded", "verified", report.boundaries, processing,
          { attempted: true, passed: true, phase: "commit_readback", evidence: { ...report.verification } });
      });
    } catch (error) {
      return fail(error);
    }
  }
}

async function resolveTarget(
  capture: HostScope,
  host: HostSession,
  source: NonNullable<Parameters<typeof resolveMutationScope>[0]>["source"],
  targetInput: PhraseTargetInput,
  {
    readOnly = false,
    scanSharedTargets = true,
    readVoice = true,
    readGeometry = true,
  }: {
    readOnly?: boolean;
    scanSharedTargets?: boolean;
    readVoice?: boolean;
    readGeometry?: boolean;
  } = {}
): Promise<PhraseResolved> {
  const mutationScope = resolveMutationScope({
    source,
    occurrence: targetInput.occurrence,
    expectedEpoch: host.epoch(),
    requireCapturedNotes: false,
  });
  const occurrence = mutationScope.occurrence as PhraseOccurrence;
  if (typeof occurrence.targetGroupUuid !== "string" || occurrence.targetGroupUuid.length === 0) {
    throw codedError("INVALID_TARGET", "instrumental occurrences cannot be edited as phrases");
  }
  const roots = await capture.roots();
  const track = await capture.call(roots.project, "getTrack", [occurrence.trackIndex + 1], {
    inferredType: "Track",
  });
  const reference = await capture.call(track, "getGroupReference", [occurrence.groupIndex + 1], {
    inferredType: "NoteGroupReference",
  });
  if (await capture.call(reference, "isInstrumental")) {
    throw codedError("INVALID_TARGET", "instrumental occurrences cannot be edited as phrases");
  }
  const originalTarget = await capture.call(reference, "getTarget", [], {
    inferredType: "NoteGroup",
  });
  const originalTargetUuid = await capture.call(originalTarget, "getUUID");
  const expectedUuid = targetInput.expectedGroupUuid ?? occurrence.targetGroupUuid;
  if (originalTargetUuid !== expectedUuid) {
    throw codedError(
      "STALE_CONTEXT",
      `expected group UUID ${expectedUuid}, observed ${originalTargetUuid}`
    );
  }
  const normalizedVoice = readVoice
    ? normalizeVoiceParameters(
        await capture.call(reference, "getVoice", [], { resultFormat: "typed-v2" })
      )
    : null;
  const originalVoice = normalizedVoice === null
    ? null
    : normalizedVoice as Record<string, unknown>;
  const projectTargetOccurrences = scanSharedTargets
    ? await scanTargetOccurrences(capture, roots.project, originalTargetUuid)
    : [];
  const knownSharedCount = Math.max(
    projectTargetOccurrences.length,
    occurrence.sharedTargetOccurrences?.length ?? 0
  );
  if (
    knownSharedCount > 1 &&
    scanSharedTargets &&
    !readOnly &&
    targetInput.allowSharedTargetMutation !== true
  ) {
    const error = codedError(
      "SHARED_TARGET_REQUIRES_CONFIRMATION",
      "the target NoteGroup has multiple project occurrences; set allowSharedTargetMutation:true to confirm a project-wide edit"
    );
    throw Object.assign(error, { projectTargetOccurrences });
  }
  return {
    roots,
    track,
    reference,
    originalTarget,
    originalTargetUuid,
    originalVoice,
    projectTargetOccurrences,
    knownTargetOccurrenceCount: knownSharedCount,
    mutatesSharedTarget: scanSharedTargets,
    occurrence,
    mutationScope,
    contextData: mutationScope.context,
    groupTimeOffsetBlick: readGeometry
      ? await capture.call(reference, "getTimeOffset")
      : occurrence.timeOffsetBlick,
    groupOnsetBlick: readGeometry ? await capture.call(reference, "getOnset") : null,
  };
}

async function prepareDetachedPhrase(
  capture: HostScope,
  resolved: PhraseResolved,
  input: PhraseInput,
  host: HostSession
): Promise<PreparedPhrase> {
  const curvesAreDeterministic = input.curves.every(
    (curve) => curve.simplifyThreshold === undefined
  );
  if (
    input.dryRun &&
    input.structureOperations.length > 0 &&
    curvesAreDeterministic
  ) {
    const modeled = await prepareStructuralDryRun(capture, resolved, input, host);
    if (modeled) return modeled;
  }
  const canUseLivePreflight =
    input.structureOperations.length === 0 &&
    curvesAreDeterministic &&
    (input.notePatches.length === 0 || input.dryRun);
  if (canUseLivePreflight) {
    return prepareNonStructuralPhrase(capture, resolved, input, host);
  }
  await verifyContextFingerprints(capture, resolved, host);
  const backup = await capture.call(resolved.originalTarget, "clone", [], {
    inferredType: "NoteGroup",
  });
  const clone = await capture.call(backup, "clone", [], { inferredType: "NoteGroup" });
  const cloneUuid = await capture.call(clone, "getUUID");
  const detachedTarget = {
    roots: resolved.roots,
    reference: resolved.reference,
    group: clone,
    groupUuid: cloneUuid,
    groupTimeOffsetBlick: resolved.groupTimeOffsetBlick,
    groupOnsetBlick: resolved.groupOnsetBlick,
    contextOccurrence: resolved.occurrence,
    contextData: resolved.contextData,
  };

  const liveTarget = {
    ...detachedTarget,
    group: resolved.originalTarget,
    groupUuid: resolved.originalTargetUuid,
  };
  const liveCurvePlans = await prepareCurves(capture, liveTarget, input.curves);
  const curvePlans = await prepareCurves(capture, detachedTarget, input.curves);
  for (const plan of curvePlans) {
    await applyCurvePlan(capture, plan);
    const observed = await readPointsInRange(capture, plan.automation, plan.range, {
      maxPoints: MAX_CURVE_VERIFY_POINTS,
    });
    plan.observed = observed.points;
    plan.verification = await verifyCurve(
      capture,
      plan.automation,
      plan.planned,
      plan.observed,
      plan.definition,
      plan.simplifyThreshold,
      observed.truncated
    );
    if (plan.verification?.passed !== true) {
      throw codedError(
        "DETACHED_PREPARATION_FAILED",
        `detached Automation ${plan.typeName} failed read-back verification`
      );
    }
  }

  // clone 也遵循宿主的自动排序语义，因此预检同样先固定 index → handle。
  const detachedNotes = await resolveOccurrenceNotes(capture, clone, resolved.occurrence);
  const notePlan = await applyNotePatches(capture, detachedNotes, input.notePatches);
  const structurePlan = await applyStructureOperations(
    capture,
    resolved.roots,
    clone,
    input.structureOperations,
    detachedNotes
  );
  const finalNoteCount = await capture.call(clone, "getNumNotes");
  const backupNotes = await readGroupNoteStates(capture, backup);
  const finalNotes = await readGroupNoteStates(capture, clone);
  const voice = planVoicePatch(resolved.originalVoice, input.voicePatch);
  const curvesChanged = curvePlans.some(
    (plan) => !jsonEqual(plan.journal, plan.observed)
  );
  return {
    resolved,
    clone,
    cloneUuid,
    backup,
    backupNotes,
    finalNotes,
    detachedTarget,
    curvePlans,
    liveCurvePlans,
    notePlan,
    structurePlan,
    voice,
    finalNoteCount,
    hasChanges:
      !jsonEqual(backupNotes, finalNotes) ||
      curvesChanged ||
      voice.changed,
    preflightMode: "detached_note_group",
  };
}

async function prepareNonStructuralPhrase(
  capture: HostScope,
  resolved: PhraseResolved,
  input: PhraseInput,
  host: HostSession
): Promise<PreparedPhrase> {
  const liveTarget = {
    roots: resolved.roots,
    reference: resolved.reference,
    group: resolved.originalTarget,
    groupUuid: resolved.originalTargetUuid,
    groupTimeOffsetBlick: resolved.groupTimeOffsetBlick,
    groupOnsetBlick: resolved.groupOnsetBlick,
    contextOccurrence: resolved.occurrence,
    contextData: resolved.contextData,
  };
  const liveCurvePlans = await prepareCurves(capture, liveTarget, input.curves);
  for (const plan of liveCurvePlans) {
    plan.verification = { attempted: false, passed: null, phase: "live_preflight" };
  }
  let notePlan: NotePlan = { requested: 0, changedNotes: 0, diff: [] };
  if (input.notePatches.length > 0) {
    const noteIndexes = input.notePatches.map((patch) => patch.note);
    const liveNotes = await resolveOccurrenceNotes(
      capture,
      resolved.originalTarget,
      resolved.occurrence,
      noteIndexes
    );
    const observedFingerprints = await verifyContextFingerprints(capture, resolved, host, {
      noteIndexes,
      notesByIndex: liveNotes,
    });
    notePlan = await applyNotePatches(capture, liveNotes, input.notePatches, {
      write: false,
      baselineByNote: observedFingerprints,
    });
  }
  const voice = planVoicePatch(resolved.originalVoice, input.voicePatch);
  const noteCount = await capture.call(resolved.originalTarget, "getNumNotes");
  return {
    resolved,
    clone: null,
    cloneUuid: null,
    backup: null,
    backupNotes: null,
    finalNotes: null,
    detachedTarget: null,
    curvePlans: liveCurvePlans,
    liveCurvePlans,
    notePlan,
    structurePlan: {
      operations: [],
      initialNoteCount: noteCount,
      finalNoteCount: noteCount,
      countScope: "target_group",
    },
    voice,
    finalNoteCount: noteCount,
    hasChanges:
      notePlan.changedNotes > 0 ||
      liveCurvePlans.some((plan) => !jsonEqual(plan.journal, plan.planned)) ||
      voice.changed,
    preflightMode: "live_non_structural",
  };
}

async function prepareStructuralDryRun(
  capture: HostScope,
  resolved: PhraseResolved,
  input: PhraseInput,
  host: HostSession
): Promise<PreparedPhrase | null> {
  const noteCount = await capture.call(resolved.originalTarget, "getNumNotes");
  if (!hasCompleteGroupCapture(resolved.occurrence, noteCount)) return null;

  const liveTarget = {
    roots: resolved.roots,
    reference: resolved.reference,
    group: resolved.originalTarget,
    groupUuid: resolved.originalTargetUuid,
    groupTimeOffsetBlick: resolved.groupTimeOffsetBlick,
    groupOnsetBlick: resolved.groupOnsetBlick,
    contextOccurrence: resolved.occurrence,
    contextData: resolved.contextData,
  };
  const liveCurvePlans = await prepareCurves(capture, liveTarget, input.curves);
  for (const plan of liveCurvePlans) {
    plan.verification = { attempted: false, passed: null, phase: "live_preflight" };
  }

  const referencedNoteIndexes = [
    ...new Set([
      ...input.notePatches.map((patch) => patch.note),
      ...input.structureOperations.flatMap(operationNoteIndexes),
    ]),
  ];
  const liveNotes = await resolveOccurrenceNotes(
    capture,
    resolved.originalTarget,
    resolved.occurrence,
    referencedNoteIndexes
  );
  const observedFingerprints = await verifyContextFingerprints(capture, resolved, host, {
    noteIndexes: referencedNoteIndexes,
    notesByIndex: liveNotes,
  });
  const notePlan = await applyNotePatches(capture, liveNotes, input.notePatches, {
    write: false,
    baselineByNote: observedFingerprints,
  });
  const structurePlan = planStructureOperationsInMemory(
    resolved.occurrence.noteFingerprints,
    notePlan.diff,
    input.structureOperations
  );
  const voice = planVoicePatch(resolved.originalVoice, input.voicePatch);
  return {
    resolved,
    clone: null,
    cloneUuid: null,
    backup: null,
    backupNotes: null,
    finalNotes: null,
    detachedTarget: null,
    curvePlans: liveCurvePlans,
    liveCurvePlans,
    notePlan,
    structurePlan,
    voice,
    finalNoteCount: structurePlan.finalNoteCount,
    hasChanges:
      input.structureOperations.length > 0 ||
      notePlan.changedNotes > 0 ||
      liveCurvePlans.some((plan) => !jsonEqual(plan.journal, plan.planned)) ||
      voice.changed,
    preflightMode: "live_structural_model",
  };
}

function hasCompleteGroupCapture(occurrence: PhraseOccurrence, noteCount: number): boolean {
  const fingerprints = Array.isArray(occurrence.noteFingerprints)
    ? occurrence.noteFingerprints
    : [];
  if (fingerprints.length !== noteCount) return false;
  const indices = new Set(fingerprints.map((fingerprint) => fingerprint.indexInGroup));
  if (indices.size !== noteCount) return false;
  for (let index = 0; index < noteCount; index += 1) {
    if (!indices.has(index)) return false;
  }
  return true;
}

function planStructureOperationsInMemory(
  fingerprints: NoteFingerprintRecord[],
  noteDiff: NoteDiff[],
  operations: StructureOperation[]
): StructurePlan {
  let notes: ModeledNote[] = [...fingerprints]
    .sort((left, right) => left.indexInGroup - right.indexInGroup)
    .map((fingerprint) => ({
      snapshotIndex: fingerprint.indexInGroup,
      data: { ...fingerprint },
    }));
  const sortNotes = () => {
    // V8 的 Array#sort 是稳定排序；同 onset 时保留宿主当前顺序。
    notes.sort((left, right) => left.data.onsetBlick - right.data.onsetBlick);
  };
  const findSnapshotNote = (noteIndex: number): ModeledNote | null =>
    notes.find((note) => note.snapshotIndex === noteIndex) ?? null;

  for (const change of noteDiff) {
    const note = findSnapshotNote(change.note);
    if (!note) continue;
    note.data[change.field] = change.after;
    if (change.field === "onsetBlick") sortNotes();
  }

  const results: Array<Record<string, unknown>> = [];
  const claimed = new Set<number>();
  for (const operation of operations) {
    for (const noteIndex of operationNoteIndexes(operation)) {
      if (claimed.has(noteIndex)) {
        throw codedError(
          "DUPLICATE_NOTE_INDEX",
          `note index is used by multiple structure operations: ${noteIndex}`
        );
      }
      if (!findSnapshotNote(noteIndex)) {
        throw codedError("NOTE_NOT_IN_CONTEXT", `note ${noteIndex} is not part of this occurrence`, {
          got: noteIndex,
        });
      }
      claimed.add(noteIndex);
    }

    if (operation.op === "insert") {
      const inserted: ModeledNote = {
        snapshotIndex: null,
        data: { ...operation.note },
      };
      notes.push(inserted);
      sortNotes();
      results.push({ op: "insert", indexInGroup: notes.indexOf(inserted) });
      continue;
    }
    if (operation.op === "delete") {
      const note = findSnapshotNote(operation.noteIndex)!;
      notes.splice(notes.indexOf(note), 1);
      results.push({ op: "delete", noteIndex: operation.noteIndex });
      continue;
    }
    if (operation.op === "split") {
      const note = findSnapshotNote(operation.noteIndex)!;
      const onset = note.data.onsetBlick;
      const end = onset + note.data.durationBlick;
      if (operation.atBlick <= onset || operation.atBlick >= end) {
        throw codedError("INVALID_ARGUMENTS", "split atBlick must be strictly inside the note");
      }
      note.data.durationBlick = operation.atBlick - onset;
      notes.push({
        snapshotIndex: null,
        data: {
          ...note.data,
          onsetBlick: operation.atBlick,
          durationBlick: end - operation.atBlick,
          lyrics: operation.secondLyrics,
        },
      });
      sortNotes();
      results.push({ op: "split", noteIndex: operation.noteIndex, atBlick: operation.atBlick });
      continue;
    }

    const ordered = operation.notes
      .map((noteIndex) => ({ noteIndex, note: findSnapshotNote(noteIndex)! }))
      .sort((left, right) => notes.indexOf(left.note) - notes.indexOf(right.note));
    const positions = ordered.map((item) => notes.indexOf(item.note));
    for (let index = 1; index < positions.length; index += 1) {
      if (positions[index]! !== positions[index - 1]! + 1) {
        throw codedError("INVALID_ARGUMENTS", "merge notes must be consecutive");
      }
    }
    const first = ordered[0]!.note;
    const last = ordered.at(-1)!.note;
    const mergedLyrics =
      operation.lyricsJoin === "concat"
        ? ordered.map((item) => item.note.data.lyrics).join("")
        : first.data.lyrics;
    first.data.durationBlick =
      last.data.onsetBlick + last.data.durationBlick - first.data.onsetBlick;
    first.data.lyrics = mergedLyrics;
    const removed = new Set(ordered.slice(1).map((item) => item.note));
    notes = notes.filter((note) => !removed.has(note));
    results.push({ op: "merge", notes: operation.notes, lyricsJoin: operation.lyricsJoin });
  }

  const expectedNoteCount =
    fingerprints.length +
    operations.reduce((delta, operation) => {
      if (operation.op === "insert" || operation.op === "split") return delta + 1;
      if (operation.op === "delete") return delta - 1;
      return delta - (operation.notes.length - 1);
    }, 0);
  if (notes.length !== expectedNoteCount) {
    throw codedError(
      "INTERNAL_ERROR",
      `modeled structure expected ${expectedNoteCount} notes, observed ${notes.length}`
    );
  }
  return {
    operations: results,
    initialNoteCount: fingerprints.length,
    finalNoteCount: notes.length,
    countScope: "target_group",
  };
}

async function verifyContextFingerprints(
  capture: HostScope,
  resolved: PhraseResolved,
  host: HostSession,
  {
    noteIndexes = null,
    notesByIndex = null,
  }: {
    noteIndexes?: number[] | null;
    notesByIndex?: Map<number, unknown> | null;
  } = {}
): Promise<Map<number, FingerprintProjection>> {
  const requested = noteIndexes === null ? null : new Set(noteIndexes);
  const expectedFingerprints = resolved.occurrence.noteFingerprints.filter(
    (fingerprint) => requested === null || requested.has(fingerprint.indexInGroup)
  );
  if (requested !== null && expectedFingerprints.length !== requested.size) {
    const missing = noteIndexes?.find(
      (index) => !expectedFingerprints.some((fingerprint) => fingerprint.indexInGroup === index)
    );
    throw codedError("NOTE_NOT_IN_CONTEXT", `note ${missing} is not part of this occurrence`, {
      got: missing,
    });
  }
  if (expectedFingerprints.length === 0) return new Map();

  // 写入仍需要 note handle；先按 occurrence 顺序解析，再一次性批量读指纹。
  const notes = [];
  for (const expected of expectedFingerprints) {
    const note =
      notesByIndex?.get(expected.indexInGroup) ??
      (await capture.call(resolved.originalTarget, "getNote", [expected.indexInGroup + 1], {
        inferredType: "Note",
      }));
    if (!note?.__handle__) throw codedError("STALE_CONTEXT", `note ${expected.indexInGroup} no longer exists`);
    notes.push(note);
  }
  const observedFingerprints = await readNoteFingerprints(capture, {
    host: host as Parameters<typeof readNoteFingerprints>[1]["host"],
    notes,
    trackIndex: resolved.occurrence.trackIndex,
    groupReferenceIndex: resolved.occurrence.groupIndex,
    expectedGroupUuid: resolved.originalTargetUuid,
    noteIndicesInGroup: expectedFingerprints.map((expected) => expected.indexInGroup),
  });
  const observedByIndex = new Map<number, FingerprintProjection>();

  for (const [position, expected] of expectedFingerprints.entries()) {
    const observed = projectNoteFingerprint(observedFingerprints[position]);
    const comparable = projectNoteFingerprint(expected);
    if (!jsonEqual(observed, comparable)) {
      const error = codedError("STALE_CONTEXT", `note ${expected.indexInGroup} changed after snapshot`);
      throw Object.assign(error, {
        noteIndex: expected.indexInGroup,
        expectedFingerprint: comparable,
        observedFingerprint: observed,
      });
    }
    observedByIndex.set(expected.indexInGroup, observed);
  }
  return observedByIndex;
}

function requireCurvePlan(value: unknown): CurvePlan {
  if (
    !isRecord(value)
    || typeof value.typeName !== "string"
    || !Array.isArray(value.planned)
  ) {
    throw codedError("INTERNAL_ERROR", "prepared curve plan has an invalid shape");
  }
  return value as CurvePlan;
}

async function prepareCurves(
  capture: HostScope,
  target: Record<string, unknown>,
  curves: CurveInput[]
): Promise<CurvePlan[]> {
  const resolvedInputs: Array<CurveInput & {
    requestedParameter: string;
    parameter: string;
  }> = [];
  const ownerByParameter = new Map<string, number>();
  for (let index = 0; index < curves.length; index += 1) {
    const requestedParameter = curves[index].parameter;
    const parameter = await resolveParameterName(capture, target, requestedParameter);
    const key = parameter.toLowerCase();
    if (ownerByParameter.has(key)) {
      throw codedError(
        "DUPLICATE_PARAMETER",
        `curves[${ownerByParameter.get(key)}] and curves[${index}] both resolve to ${parameter}`
      );
    }
    ownerByParameter.set(key, index);
    resolvedInputs.push({ ...curves[index], requestedParameter, parameter });
  }
  const plans: CurvePlan[] = [];
  for (let index = 0; index < resolvedInputs.length; index += 1) {
    const plan = await prepareCurvePlan(capture, target, resolvedInputs[index], index);
    plans.push(requireCurvePlan(plan));
  }
  return plans;
}

async function resolveOccurrenceNotes(
  capture: HostScope,
  group: unknown,
  occurrence: PhraseOccurrence,
  noteIndexes: number[] | null = null
): Promise<Map<number, unknown>> {
  const requested = noteIndexes === null ? null : new Set(noteIndexes);
  const fingerprints = occurrence.noteFingerprints.filter(
    (fingerprint) => requested === null || requested.has(fingerprint.indexInGroup)
  );
  if (requested !== null && fingerprints.length !== requested.size) {
    const missing = noteIndexes?.find(
      (index) => !fingerprints.some((fingerprint) => fingerprint.indexInGroup === index)
    );
    throw codedError("NOTE_NOT_IN_CONTEXT", `note ${missing} is not part of this occurrence`, {
      got: missing,
    });
  }
  const notes = new Map<number, unknown>();
  for (const fingerprint of fingerprints) {
    const note = await capture.call(group, "getNote", [fingerprint.indexInGroup + 1], {
      inferredType: "Note",
    });
    if (!note?.__handle__) {
      throw codedError("STALE_CONTEXT", `note ${fingerprint.indexInGroup} no longer exists`);
    }
    notes.set(fingerprint.indexInGroup, note);
  }
  return notes;
}

async function applyNotePatches(
  capture: HostScope,
  notesByIndex: Map<number, unknown>,
  patches: NotePatch[],
  {
    write = true,
    baselineByNote = new Map<number, FingerprintProjection>(),
  }: {
    write?: boolean;
    baselineByNote?: Map<number, FingerprintProjection>;
  } = {}
): Promise<NotePlan> {
  return planNotePatches(patches, async (index, field) => {
    const note = notesByIndex.get(index);
    if (!note) throw codedError("NOTE_NOT_IN_CONTEXT", `note ${index} is not part of this occurrence`, { got: index });
    const baseline: Record<string, unknown> = baselineByNote.get(index) ?? {};
    return Object.hasOwn(baseline, field) ? baseline[field] : readNoteField(capture, note, field);
  }, write ? async (index, field, requested, planned) => {
    const note = notesByIndex.get(index);
    // setAttributes 只更新给定字段，完整的 planned 用来验证读回。
    await writeNoteField(capture, note, field, field === "attributes" ? requested : planned);
    const observed = await readNoteField(capture, note, field);
    if (!noteFieldEqual(field, observed, planned)) {
      throw codedError("DETACHED_PREPARATION_FAILED", `note ${index}.${field} did not read back`);
    }
    return observed;
  } : undefined);
}

async function planNotePatches(
  patches: NotePatch[],
  read: (note: number, field: string) => Promise<unknown>,
  write?: (note: number, field: string, requested: unknown, planned: unknown) => Promise<unknown>,
): Promise<NotePlan> {
  const diff: NoteDiff[] = [];
  for (const patch of patches) {
    const values = new Map<string, unknown>();
    const readCurrent = async (field: string): Promise<unknown> => {
      if (!values.has(field)) values.set(field, await read(patch.note, field));
      return values.get(field);
    };
    for (const [field, expected] of Object.entries(patch.expected ?? {})) {
      const observed = await readCurrent(field);
      if (!noteFieldEqual(field, observed, expected)) {
        const error = codedError("EXPECTED_MISMATCH", `note ${patch.note}.${field} changed`);
        throw Object.assign(error, { expected, observed });
      }
    }
    for (const [field, requested] of Object.entries(patch.set)) {
      const before = await readCurrent(field);
      const planned = patchedNoteFieldValue(field, before, requested);
      if (noteFieldEqual(field, before, planned)) continue;
      const observed = write ? await write(patch.note, field, requested, planned) : planned;
      values.set(field, observed);
      diff.push({ note: patch.note, field, before, after: observed });
    }
  }
  return {
    requested: patches.length,
    changedNotes: new Set(diff.map((item) => item.note)).size,
    diff,
  };
}

function noteFieldSpec(field: string) {
  return NOTE_FIELD_SPECS.find((spec) => spec.field === field);
}

// 宿主可能以 float32 存储 detune/attributes 浮点值，读回带量化误差；
// 这两个字段按 voiceValueEqual 的相对容差比较，其余字段（blick/pitch/文本）仍精确比较。
function noteFieldEqual(field: string, observed: unknown, expected: unknown): boolean {
  if (field === "detuneCents" || field === "attributes") {
    return voiceValueEqual(observed, expected);
  }
  return jsonEqual(observed, expected);
}

async function applyStructureOperations(
  capture: HostScope,
  roots: HostRoots,
  clone: unknown,
  operations: StructureOperation[],
  originalNotes: Map<number, unknown>
): Promise<StructurePlan> {
  const initialNoteCount = await capture.call(clone, "getNumNotes");
  const results = [];
  const claimed = new Set();
  for (const operation of operations) {
    for (const noteIndex of operationNoteIndexes(operation)) {
      if (claimed.has(noteIndex)) {
        throw codedError(
          "DUPLICATE_NOTE_INDEX",
          `note index is used by multiple structure operations: ${noteIndex}`
        );
      }
      if (!originalNotes.has(noteIndex)) {
        throw codedError(
          "NOTE_NOT_IN_CONTEXT",
          `note ${noteIndex} is not part of this occurrence`,
          { got: noteIndex }
        );
      }
      claimed.add(noteIndex);
    }
    if (operation.op === "insert") {
      const note = await createDetachedNote(capture, roots.sv, operation.note);
      const hostIndex = await capture.call(clone, "addNote", [note]);
      results.push({
        op: "insert",
        indexInGroup: toExternalHostIndex(hostIndex, "NoteGroup.addNote"),
      });
      continue;
    }
    if (operation.op === "delete") {
      const note = originalNotes.get(operation.noteIndex);
      const hostIndex = await capture.call(note, "getIndexInParent");
      await capture.call(clone, "removeNote", [hostIndex]);
      results.push({ op: "delete", noteIndex: operation.noteIndex });
      continue;
    }
    if (operation.op === "split") {
      const note = originalNotes.get(operation.noteIndex);
      const onset = await capture.call(note, "getOnset");
      const duration = await capture.call(note, "getDuration");
      const end = onset + duration;
      if (operation.atBlick <= onset || operation.atBlick >= end) {
        throw codedError("INVALID_ARGUMENTS", "split atBlick must be strictly inside the note");
      }
      const second = await cloneSplitNote(capture, note, operation.atBlick, end, operation.secondLyrics);
      await capture.call(note, "setDuration", [operation.atBlick - onset]);
      toExternalHostIndex(
        await capture.call(clone, "addNote", [second]),
        "NoteGroup.addNote"
      );
      results.push({ op: "split", noteIndex: operation.noteIndex, atBlick: operation.atBlick });
      continue;
    }
    const ordered: Array<{ noteIndex: number; note: unknown; hostIndex: number }> = [];
    for (const noteIndex of operation.notes) {
      const note = originalNotes.get(noteIndex);
      const hostIndex = await capture.call(note, "getIndexInParent");
      if (!Number.isSafeInteger(hostIndex) || hostIndex < 1) {
        throw codedError("STALE_CONTEXT", `merge note is no longer in the target group: ${noteIndex}`);
      }
      ordered.push({ noteIndex, note, hostIndex });
    }
    ordered.sort((left, right) => left.hostIndex - right.hostIndex);
    const indices = ordered.map((item) => item.hostIndex);
    for (let index = 1; index < indices.length; index += 1) {
      if (indices[index]! !== indices[index - 1]! + 1) {
        throw codedError("INVALID_ARGUMENTS", "merge notes must be consecutive");
      }
    }
    const first = ordered[0]!.note;
    const firstOnset = await capture.call(first, "getOnset");
    const last = ordered.at(-1)!.note;
    const lastEnd = (await capture.call(last, "getOnset")) + (await capture.call(last, "getDuration"));
    const lyrics =
      operation.lyricsJoin === "concat"
        ? (await Promise.all(ordered.map((item) => capture.call(item.note, "getLyrics")))).join("")
        : await capture.call(first, "getLyrics");
    for (const item of [...ordered.slice(1)].reverse()) {
      await capture.call(clone, "removeNote", [await capture.call(item.note, "getIndexInParent")]);
    }
    await capture.call(first, "setDuration", [lastEnd - firstOnset]);
    await capture.call(first, "setLyrics", [lyrics]);
    results.push({ op: "merge", notes: operation.notes, lyricsJoin: operation.lyricsJoin });
  }
  const observedNoteCount = await capture.call(clone, "getNumNotes");
  const expectedNoteCount =
    initialNoteCount +
    operations.reduce((delta, operation) => {
      if (operation.op === "insert" || operation.op === "split") return delta + 1;
      if (operation.op === "delete") return delta - 1;
      return delta - (operation.notes.length - 1);
    }, 0);
  if (observedNoteCount !== expectedNoteCount) {
    throw codedError(
      "DETACHED_PREPARATION_FAILED",
      `expected ${expectedNoteCount} notes after structure edits, observed ${observedNoteCount}`
    );
  }
  return {
    operations: results,
    initialNoteCount,
    finalNoteCount: observedNoteCount,
    countScope: "target_group",
  };
}

function planVoicePatch(
  original: Record<string, unknown> | null,
  patch: Record<string, unknown> | undefined
): VoicePlan {
  if (!patch) return { changed: false, before: original, planned: original, diff: [] };
  const diff: VoiceDiff[] = [];
  const planned = mergeObservableVoice(original, patch, "voicePatch", diff);
  return { changed: diff.length > 0, before: original, planned, diff };
}

function mergeObservableVoice(
  original: unknown,
  patch: unknown,
  path: string,
  diff: VoiceDiff[]
): Record<string, unknown> {
  if (!isRecord(original) || !isRecord(patch)) {
    throw codedError("INVALID_ARGUMENTS", `${path} must patch an observable voice object`);
  }
  const merged = { ...original };
  for (const [key, value] of Object.entries(patch)) {
    if (!Object.hasOwn(original, key)) {
      throw codedError("UNKNOWN_VOICE_PARAMETER", `${path}.${key} is not observable on this occurrence`);
    }
    const childPath = `${path}.${key}`;
    if (isRecord(value)) {
      merged[key] = mergeObservableVoice(original[key], value, childPath, diff);
    } else {
      if (!isJsonScalar(value)) {
        throw codedError("INVALID_ARGUMENTS", `${childPath} must be a JSON scalar or object`);
      }
      validateVoiceScalar(original[key], value, childPath);
      if (!jsonEqual(original[key], value)) diff.push({ path: childPath, before: original[key], after: value });
      merged[key] = value;
    }
  }
  return merged;
}

async function verifyCommittedPhrase(
  capture: HostScope,
  resolved: PhraseResolved,
  prepared: PreparedPhrase
): Promise<PhraseVerification> {
  const observedTarget = await capture.call(resolved.reference, "getTarget", [], {
    inferredType: "NoteGroup",
  });
  const observedUuid = await capture.call(observedTarget, "getUUID");
  const observedNotes =
    prepared.finalNotes === null ? null : await readGroupNoteStates(capture, observedTarget);
  const observedNoteCount =
    observedNotes?.length ?? await capture.call(observedTarget, "getNumNotes");
  const normalizedObservedVoice = prepared.voice.changed
    ? normalizeVoiceParameters(
        await capture.call(resolved.reference, "getVoice", [], { resultFormat: "typed-v2" })
      )
    : null;
  const observedVoice = isRecord(normalizedObservedVoice) ? normalizedObservedVoice : null;
  const voicePassed =
    !prepared.voice.changed ||
    patchMatches(prepared.voice.planned, observedVoice, prepared.voice.diff);
  const curveChecks: Array<{
    parameter: string;
    passed: boolean;
    evidence: unknown;
  }> = [];
  for (const plan of prepared.liveCurvePlans) {
    const automation = await capture.call(observedTarget, "getParameter", [plan.typeName], {
      inferredType: "Automation",
    });
    const observed = await readPointsInRange(capture, automation, plan.range, {
      maxPoints: MAX_CURVE_VERIFY_POINTS,
    });
    const verification = await verifyCurve(
      capture,
      automation,
      plan.planned,
      observed.points,
      plan.definition,
      plan.simplifyThreshold,
      observed.truncated
    );
    plan.verification = verification;
    curveChecks.push({ parameter: plan.typeName, passed: verification.passed, evidence: verification.evidence });
  }
  const notesPassed =
    observedNoteCount === prepared.finalNoteCount &&
    (prepared.finalNotes === null || jsonEqual(observedNotes, prepared.finalNotes));
  const curvesPassed = curveChecks.every((check) => check.passed);
  return {
    attempted: true,
    phase: "commit_readback",
    passed:
      observedUuid === resolved.originalTargetUuid &&
      voicePassed &&
      notesPassed &&
      curvesPassed,
    evidence: {
      expectedTargetUuid: resolved.originalTargetUuid,
      observedTargetUuid: observedUuid,
      expectedNoteCount: prepared.finalNoteCount,
      observedNoteCount,
      voicePassed,
      notesPassed,
      curvesPassed,
      curveChecks,
    },
  };
}

async function rollbackPhrase(
  capture: HostScope,
  resolved: PhraseResolved,
  prepared: PreparedPhrase,
  state: MutationState
) {
  const steps: RollbackStep[] = [];
  let outcomeUnknown = false;
  const attempt = async (
    kind: string,
    action: () => Promise<(Record<string, unknown> & { verified?: boolean }) | undefined>
  ): Promise<void> => {
    try {
      const evidence = await action();
      steps.push({
        kind,
        verified: evidence?.verified !== false,
        ...(evidence ?? {}),
      });
    } catch (error) {
      const unknown = isUnknownHostOutcomeError(error);
      outcomeUnknown ||= unknown;
      steps.push({ kind, verified: false, error: failureEvidence(error) });
    }
  };

  if (state.voiceWritten) {
    await attempt("voice", async () => {
      await capture.call(resolved.reference, "setVoice", [resolved.originalVoice]);
      const observed = normalizeVoiceParameters(
        await capture.call(resolved.reference, "getVoice", [], { resultFormat: "typed-v2" })
      );
      return { verified: voiceValueEqual(observed, resolved.originalVoice) };
    });
  }
  if (state.notesTouched) {
    await attempt("notes", async () => {
      await restoreGroupNotes(capture, resolved.originalTarget, prepared.backup!);
      const observed = await readGroupNoteStates(capture, resolved.originalTarget);
      return {
        verified: jsonEqual(observed, prepared.backupNotes),
        expectedNoteCount: prepared.backupNotes!.length,
        observedNoteCount: observed.length,
      };
    });
  }
  for (const plan of [...state.touchedCurves].reverse()) {
    await attempt(`curve:${plan.typeName}`, async () => {
      const result = await rollbackCurve(
        capture,
        plan.automation,
        plan.range,
        plan.journal,
        plan.definition
      );
      return { ...result, verified: result.verified };
    });
  }
  await attempt("target", async () => {
    const observedTarget = await capture.call(resolved.reference, "getTarget", [], {
      inferredType: "NoteGroup",
    });
    const observedTargetUuid = await capture.call(observedTarget, "getUUID");
    return {
      verified: observedTargetUuid === resolved.originalTargetUuid,
      observedTargetUuid,
    };
  });
  const failureStep = steps.find((step) => step.error);
  return {
    attempted: true,
    verified: steps.every((step) => step.verified),
    outcomeUnknown,
    evidence: { steps },
    ...(failureStep?.error ? { error: failureStep.error } : {}),
  };
}

async function restoreGroupNotes(capture: HostScope, target: unknown, backup: unknown): Promise<void> {
  const currentCount = await capture.call(target, "getNumNotes");
  for (let index = currentCount; index >= 1; index -= 1) {
    await capture.call(target, "removeNote", [index]);
  }
  const backupCount = await capture.call(backup, "getNumNotes");
  for (let index = 1; index <= backupCount; index += 1) {
    const source = await capture.call(backup, "getNote", [index], { inferredType: "Note" });
    const note = await capture.call(source, "clone", [], { inferredType: "Note" });
    await capture.call(target, "addNote", [note]);
  }
}

async function readGroupNoteStates(capture: HostScope, group: unknown): Promise<NoteState[]> {
  const count = await capture.call(group, "getNumNotes");
  const notes = [];
  for (let index = 1; index <= count; index += 1) {
    const note = await capture.call(group, "getNote", [index], { inferredType: "Note" });
    notes.push({
      ...(await readNoteFingerprint(capture, note)),
      attributes: await capture.call(note, "getAttributes", [], { resultFormat: "typed-v2" }),
    });
  }
  return notes;
}

async function readNoteFingerprint(
  capture: HostScope,
  note: unknown
): Promise<NoteFingerprintRecord> {
  return {
    indexInGroup: toExternalHostIndex(
      await capture.call(note, "getIndexInParent"),
      "Note.getIndexInParent"
    ),
    onsetBlick: await capture.call(note, "getOnset"),
    durationBlick: await capture.call(note, "getDuration"),
    pitch: await capture.call(note, "getPitch"),
    lyrics: await capture.call(note, "getLyrics"),
    phonemesOverride: await capture.call(note, "getPhonemes"),
    languageOverride: await capture.call(note, "getLanguageOverride"),
    detuneCents: await capture.call(note, "getDetune"),
  };
}

async function readNoteField(
  capture: HostScope,
  note: unknown,
  field: string
): Promise<unknown> {
  const spec = noteFieldSpec(field);
  if (!spec) throw codedError("UNKNOWN_FIELD", `unsupported note field: ${field}`);
  const value = await capture.call(note, spec.getter, [], {
    ...(field === "attributes" ? { resultFormat: "typed-v2" } : {}),
  });
  if (
    field === "attributes" &&
    isRecord(value) &&
    value.$sv === "table" &&
    value.shape === "unknown" &&
    Array.isArray(value.entries) &&
    value.entries.length === 0
  ) {
    return {};
  }
  return value;
}

async function writeNoteField(
  capture: HostScope,
  note: unknown,
  field: string,
  value: unknown
): Promise<unknown> {
  const spec = noteFieldSpec(field);
  if (!spec) throw codedError("UNKNOWN_FIELD", `unsupported note field: ${field}`);
  return capture.call(note, spec.setter, [value]);
}

function patchMatches(
  _expected: Record<string, unknown> | null,
  observed: Record<string, unknown> | null,
  diff: VoiceDiff[]
): boolean {
  return diff.every((item) =>
    voiceValueEqual(readPath(observed, item.path.slice("voicePatch.".length)), item.after)
  );
}

function readPath(value: unknown, path: string): unknown {
  return path.split(".").reduce<unknown>(
    (current, key) => isRecord(current) ? current[key] : undefined,
    value
  );
}

async function closeUndoBoundary(
  capture: HostScope,
  project: unknown,
  warnings: Warning[]
): Promise<void> {
  try {
    await capture.call(project, "newUndoRecord", []);
  } catch (error) {
    warnings.push({
      code: "UNDO_BOUNDARY_CLOSE_FAILED",
      message: error instanceof Error ? error.message : String(error),
    });
    throw error;
  }
}

async function tryCloseBoundary(
  capture: HostScope,
  project: unknown,
  warnings: Warning[],
  onClosed: () => void
): Promise<void> {
  if (!project) return;
  try {
    await capture.call(project, "newUndoRecord", []);
    onClosed();
  } catch (error) {
    warnings.push({
      code: "UNDO_BOUNDARY_CLOSE_FAILED",
      message: error instanceof Error ? error.message : String(error),
    });
  }
}

function phraseSuccess(options: PhraseSuccessOptions) {
  const { input, resolved, prepared, status, effects, boundaryCalls, processing, verification, warnings, timings } = options;
  return {
    ok: true,
    status,
    effects,
    atomicity: phraseAtomicity(input),
    preflightMode: prepared.preflightMode,
    target: {
      contextId: input.target.contextId,
      occurrence: input.target.occurrence,
      trackIndex: resolved.occurrence.trackIndex,
      groupIndex: resolved.occurrence.groupIndex,
      groupUuid: resolved.originalTargetUuid,
      ...(prepared.cloneUuid ? { detachedPlanUuid: prepared.cloneUuid } : {}),
      projectTargetOccurrences: resolved.projectTargetOccurrences,
      knownTargetOccurrenceCount: resolved.knownTargetOccurrenceCount,
      targetSemantics:
        !resolved.mutatesSharedTarget && prepared.voice.changed && prepared.curvePlans.length === 0
          ? effects === "verified"
            ? "occurrence_voice_mutated"
            : "occurrence_voice_observed"
          : effects === "verified"
          ? resolved.knownTargetOccurrenceCount > 1
            ? "shared_target_mutated_with_confirmation"
            : "single_target_mutated"
          : resolved.knownTargetOccurrenceCount > 1
            ? "shared_target_observed"
            : "single_target_observed",
    },
    changes: phraseChanges(prepared),
    undo: {
      boundaryCallsCompleted: boundaryCalls,
      expectedUserUndoSteps: boundaryCalls === 2 ? 1 : boundaryCalls === 0 ? 0 : null,
    },
    verification: verification ?? {
      attempted: true,
      passed: true,
      phase: preflightVerificationPhase(prepared),
    },
    ...(processing
      ? {
          processing: {
            status: nestedProcessingStatus(processing),
            state: processing.data.state,
            evidence: processing.data.evidence,
            ...(processing.error ? { error: processing.error } : {}),
          },
        }
      : {}),
    warnings,
    timings,
  };
}

function preflightVerificationPhase(prepared: PhraseSummary): string {
  return prepared.preflightMode === "detached_note_group"
    ? "detached_preflight"
    : "live_preflight";
}

function phraseFailure(options: PhraseFailureOptions) {
  const {
    atomicity,
    error,
    status,
    effects,
    boundaryCalls,
    rollback,
    prepared,
    warnings,
    timings,
  } = options;
  return {
    ok: false,
    status,
    effects,
    atomicity,
    error: failureEvidence(error),
    rollback,
    undo: {
      boundaryCallsCompleted: boundaryCalls,
      expectedUserUndoSteps: boundaryCalls === 2 ? 1 : boundaryCalls === 0 ? 0 : null,
    },
    ...(prepared ? { changes: phraseChanges(prepared, "compact") } : {}),
    warnings,
    timings,
  };
}

// 单一响应形状（§4.4 规则 14）：不再有 compact/standard/verbose 分支。
//
// 保留 diff、丢弃逐点 resolvedPositions/plannedPoints，不是任意取舍：diff 有界于
// operation cap（模型据它判断"改了什么"），而逐点展开会随曲线长度线性增长且没有
// 上限。让调用方选形状会让同一个 operation 有三种契约，模型必须先猜该要哪一种。
function phraseChanges(prepared: PhraseSummary, _shape?: unknown) {
  const curves = prepared.curvePlans.map((plan) => ({
    parameter: plan.typeName,
    points: plan.planned.length,
    verified: plan.verification?.passed ?? null,
  }));
  return {
    notePatches: {
      requested: prepared.notePlan.requested,
      changedNotes: prepared.notePlan.changedNotes,
      diff: prepared.notePlan.diff,
    },
    structure: prepared.structurePlan,
    curves,
    voice: {
      changed: prepared.voice.changed,
      diff: prepared.voice.diff,
    },
    finalNoteCount: prepared.finalNoteCount,
  };
}

function phraseAtomicity(input: PhraseInput): string {
  return input.atomic
    ? "operation_specific_preflight_live_journal_with_verified_compensation"
    : "none";
}

function validationFailure(error: unknown, timings: ServiceTimings) {
  return {
    ok: false,
    status: "failed",
    effects: "none",
    error: failureEvidence(error),
    rollback: { attempted: false, verified: null },
    undo: { boundaryCallsCompleted: 0, expectedUserUndoSteps: 0 },
    verification: { attempted: false, passed: null },
    warnings: [],
    timings,
  };
}

function normalizeRequest(request: unknown): PhraseInput {
  if (!isRecord(request)) throw codedError("INVALID_ARGUMENTS", "request must be an object");
  const target = request.target;
  if (
    !isRecord(target) ||
    typeof target.contextId !== "string" ||
    !target.contextId ||
    !isNonNegativeSafeInteger(target.occurrence)
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      "target requires contextId and a non-negative occurrence ordinal"
    );
  }
  if (
    target.expectedGroupUuid !== undefined &&
    (typeof target.expectedGroupUuid !== "string" || !target.expectedGroupUuid)
  ) {
    throw codedError("INVALID_ARGUMENTS", "target.expectedGroupUuid must be a non-empty string");
  }
  if (
    target.allowSharedTargetMutation !== undefined &&
    typeof target.allowSharedTargetMutation !== "boolean"
  ) {
    throw codedError("INVALID_ARGUMENTS", "target.allowSharedTargetMutation must be a boolean");
  }
  const notePatches = normalizeNotePatches(request.notePatches ?? []);
  const structureOperations = normalizeStructureOperations(request.structureOperations ?? []);
  const structurallyEditedNotes = new Set(structureOperations.flatMap(operationNoteIndexes));
  const overlappingPatch = notePatches.find((patch) => structurallyEditedNotes.has(patch.note));
  if (overlappingPatch) {
    throw codedError(
      "OVERLAPPING_NOTE_EDIT",
      `note ${overlappingPatch.note} cannot be patched and structurally edited in one transaction`
    );
  }
  const curves = normalizeCurves(request.curves ?? []);
  const voicePatch = request.voicePatch;
  if (voicePatch !== undefined && !isRecord(voicePatch)) {
    throw codedError("INVALID_ARGUMENTS", "voicePatch must be an object");
  }
  if (
    notePatches.length === 0 &&
    structureOperations.length === 0 &&
    curves.length === 0 &&
    voicePatch === undefined
  ) {
    throw codedError("INVALID_ARGUMENTS", "at least one phrase edit is required");
  }
  const waitFor = request.waitFor ?? "none";
  if (!isProcessingWaitKind(waitFor)) {
    throw codedError("INVALID_ARGUMENTS", "waitFor must be none, phonemes, or computedAttributes");
  }
  return {
    target: {
      contextId: target.contextId,
      occurrence: target.occurrence,
      expectedGroupUuid: target.expectedGroupUuid,
      allowSharedTargetMutation:
        target.allowSharedTargetMutation ?? SHARED_TARGET_CONFIRMATION_POLICY.default,
    },
    notePatches,
    structureOperations,
    curves,
    voicePatch,
    dryRun: dryRunFromAction(request.action),
    atomic: request.atomic !== false,
    waitFor,
    ...normalizeProcessingWaitTiming(request),
  };
}

function normalizeNotePatches(value: unknown): NotePatch[] {
  if (!Array.isArray(value) || value.length > PHRASE_EDIT_REQUEST_LIMITS.notePatches) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `notePatches must contain at most ${PHRASE_EDIT_REQUEST_LIMITS.notePatches} items`
    );
  }
  const seen = new Set<number>();
  return value.map((patch, index) => {
    if (!isRecord(patch) || !isNonNegativeSafeInteger(patch.note)) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `notePatches[${index}].note must be a non-negative note index in the group`
      );
    }
    if (!isRecord(patch.set) || Object.keys(patch.set).length === 0) {
      throw codedError("INVALID_ARGUMENTS", `notePatches[${index}].set must be a non-empty object`);
    }
    if (seen.has(patch.note)) {
      throw codedError(
        "DUPLICATE_NOTE_INDEX",
        `note ${patch.note} appears in multiple notePatches`
      );
    }
    seen.add(patch.note);
    validateNoteFields(patch.set, `notePatches[${index}].set`, true);
    if (patch.expected !== undefined) {
      if (!isRecord(patch.expected)) {
        throw codedError("INVALID_ARGUMENTS", `notePatches[${index}].expected must be an object`);
      }
      validateNoteFields(patch.expected, `notePatches[${index}].expected`, false);
    }
    return { note: patch.note, set: patch.set, expected: patch.expected };
  });
}

function validateNoteFields(
  value: Record<string, unknown>,
  label: string,
  validateValues: boolean
): void {
  for (const [field, fieldValue] of Object.entries(value)) {
    const spec = noteFieldSpec(field);
    if (!spec) throw codedError("UNKNOWN_FIELD", `${label}.${field} is not patchable`);
    if (validateValues) validateNoteFieldValue(spec, fieldValue, `${label}.${field}`);
  }
}

function normalizeStructureOperations(value: unknown): StructureOperation[] {
  if (!Array.isArray(value) || value.length > PHRASE_EDIT_REQUEST_LIMITS.structureOperations) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `structureOperations must contain at most ${PHRASE_EDIT_REQUEST_LIMITS.structureOperations} items`
    );
  }
  return value.map((operation, index) => {
    if (!isRecord(operation) || !isStructureOperationType(operation.op)) {
      throw codedError("INVALID_ARGUMENTS", `structureOperations[${index}].op is invalid`);
    }
    if (operation.op === "insert") {
      if (!isRecord(operation.note)) {
        throw codedError("INVALID_ARGUMENTS", `structureOperations[${index}].note is required`);
      }
      validateInsertedNote(operation.note, index);
      return { op: "insert", note: operation.note };
    }
    if (operation.op === "merge") {
      if (
        !Array.isArray(operation.notes) ||
        operation.notes.length < 2 ||
        !operation.notes.every(isNonNegativeSafeInteger)
      ) {
        throw codedError("INVALID_ARGUMENTS", `structureOperations[${index}].notes is invalid`);
      }
      return {
        op: "merge",
        notes: operation.notes,
        lyricsJoin: normalizeNoteLyricsJoin(
          operation.lyricsJoin,
          `structureOperations[${index}].lyricsJoin`
        ),
      };
    }
    if (!isNonNegativeSafeInteger(operation.noteIndex)) {
      throw codedError(
        "INVALID_ARGUMENTS",
        `structureOperations[${index}].noteIndex must be a non-negative note index`
      );
    }
    if (operation.op === "split") {
      if (typeof operation.atBlick !== "number" || !Number.isSafeInteger(operation.atBlick)) {
        throw codedError("INVALID_ARGUMENTS", `structureOperations[${index}].atBlick must be an integer`);
      }
      return {
        op: "split",
        noteIndex: operation.noteIndex,
        atBlick: operation.atBlick,
        secondLyrics: typeof operation.secondLyrics === "string" ? operation.secondLyrics : "-",
      };
    }
    return { op: "delete", noteIndex: operation.noteIndex };
  });
}

function validateInsertedNote(
  note: Record<string, unknown>,
  index: number
): asserts note is InsertedNote {
  if (!isNonNegativeSafeInteger(note.onsetBlick)) {
    throw codedError("INVALID_ARGUMENTS", `structureOperations[${index}].note.onsetBlick is invalid`);
  }
  if (
    typeof note.durationBlick !== "number"
    || !Number.isSafeInteger(note.durationBlick)
    || note.durationBlick < 1
  ) {
    throw codedError("INVALID_ARGUMENTS", `structureOperations[${index}].note.durationBlick is invalid`);
  }
  if (
    typeof note.pitch !== "number"
    || !Number.isSafeInteger(note.pitch)
    || note.pitch < 0
    || note.pitch > 127
  ) {
    throw codedError("INVALID_ARGUMENTS", `structureOperations[${index}].note.pitch is invalid`);
  }
  validateNoteFields(
    Object.fromEntries(
      Object.entries(note).filter(([field]) => !["onsetBlick", "durationBlick", "pitch"].includes(field))
    ),
    `structureOperations[${index}].note`,
    true
  );
}

function normalizeCurves(value: unknown): CurveInput[] {
  if (!Array.isArray(value) || value.length > PHRASE_EDIT_REQUEST_LIMITS.curves) {
    throw codedError(
      "INVALID_ARGUMENTS",
      `curves must contain at most ${PHRASE_EDIT_REQUEST_LIMITS.curves} items`
    );
  }
  return value.map((curve) => normalizeCurveInput(curve));
}

function isNonNegativeSafeInteger(value: unknown): value is number {
  return typeof value === "number" && Number.isSafeInteger(value) && value >= 0;
}

function isProcessingWaitKind(value: unknown): value is ProcessingWaitKind {
  return MUTATION_PROCESSING_WAIT_KINDS.some((candidate) => candidate === value);
}

function isStructureOperationType(
  value: unknown
): value is (typeof NOTE_STRUCTURE_OPERATION_TYPES)[number] {
  return NOTE_STRUCTURE_OPERATION_TYPES.some((candidate) => candidate === value);
}

function operationNoteIndexes(operation: StructureOperation): number[] {
  if (operation.op === "insert") return [];
  if (operation.op === "merge") return operation.notes;
  return [operation.noteIndex];
}

function failureEvidence(error: unknown) {
  const record = isRecord(error) ? error : {};
  return {
    code: typeof record.code === "string" ? record.code : "HOST_CALL_FAILED",
    message: error instanceof Error ? error.message : String(error),
    outcome: isUnknownHostOutcomeError(error) ? "unknown" : "unchanged",
    ...(record.verification ? { verification: record.verification } : {}),
  };
}

function jsonEqual(left: unknown, right: unknown): boolean {
  if (left === right) return true;
  if (Array.isArray(left) && Array.isArray(right)) {
    return left.length === right.length && left.every((item, index) => jsonEqual(item, right[index]));
  }
  if (isRecord(left) && isRecord(right)) {
    const leftKeys = Object.keys(left);
    const rightKeys = Object.keys(right);
    return (
      leftKeys.length === rightKeys.length &&
      leftKeys.every((key) => Object.hasOwn(right, key) && jsonEqual(left[key], right[key]))
    );
  }
  return false;
}

function isJsonScalar(value: unknown): value is null | string | number | boolean {
  return value === null || ["string", "number", "boolean"].includes(typeof value);
}

function validateVoiceScalar(observed: unknown, requested: unknown, path: string): void {
  if (typeof observed === "number") {
    if (typeof requested !== "number" || !Number.isFinite(requested)) {
      throw codedError("INVALID_ARGUMENTS", `${path} must be a finite number`);
    }
    return;
  }
  if (observed === null) {
    if (requested !== null) {
      throw codedError("INVALID_ARGUMENTS", `${path} must remain null because its type is unavailable`);
    }
    return;
  }
  if (typeof requested !== typeof observed) {
    throw codedError("INVALID_ARGUMENTS", `${path} must be a ${typeof observed}`);
  }
}

function voiceValueEqual(observed: unknown, expected: unknown): boolean {
  if (typeof observed === "number" && typeof expected === "number") {
    const tolerance = Math.max(1e-6, Math.abs(expected) * 1e-6);
    return Number.isFinite(observed) && Math.abs(observed - expected) <= tolerance;
  }
  if (Array.isArray(observed) && Array.isArray(expected)) {
    return (
      observed.length === expected.length &&
      observed.every((value, index) => voiceValueEqual(value, expected[index]))
    );
  }
  if (isRecord(observed) && isRecord(expected)) {
    const observedKeys = Object.keys(observed);
    const expectedKeys = Object.keys(expected);
    return (
      observedKeys.length === expectedKeys.length &&
      observedKeys.every(
        (key) => Object.hasOwn(expected, key) && voiceValueEqual(observed[key], expected[key])
      )
    );
  }
  return observed === expected;
}
