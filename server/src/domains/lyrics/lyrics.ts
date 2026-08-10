import { isDeepStrictEqual } from "node:util";

import { contextGroupNoteCount, resolveContextTarget } from "../../context/context-target.js";
import {
  MUTATION_PROCESSING_WAIT_KINDS,
  nestedProcessingStatus,
  normalizeProcessingWaitTiming,
  waitForProcessing,
} from "../../execution/processing.js";
import { codedError } from "../../foundation/coded-error.js";
import { isUnknownHostOutcomeError } from "../../host/protocol/host-outcome.js";
import { undoEvidence } from "../../contracts/transaction-evidence.js";
import { isRecord } from "../../contracts/value-shape.js";
import type { ExclusiveSession, SnapshotService } from "../../context/snapshot.js";

type ProcessingResult = Awaited<ReturnType<typeof waitForProcessing>>;
interface ProcessingObservationFailure {
  ok: false;
  status: "processing_observation_failed";
  data: { state: "unknown"; attempts: null; elapsedMs: null; evidence: null };
  error: { code: string; message: string };
  warnings: Array<{ code: string; message: string }>;
}

export class LyricsService {
  session: ExclusiveSession;
  snapshotService: SnapshotService;
  sleep?: (ms: number) => void | Promise<void>;
  now: () => number;
  constructor(
    session: ExclusiveSession,
    snapshotService: SnapshotService,
    {
      sleepFn,
      now = () => Date.now(),
    }: { sleepFn?: (ms: number) => void | Promise<void>; now?: () => number } = {}
) {
    this.session = session;
    this.snapshotService = snapshotService;
    this.sleep = sleepFn;
    this.now = now;
  }

  async setLyrics(request: unknown) {
    const input = normalizeRequest(request);
    let contextId = input.contextId;
    if (!contextId) {
      const snapshot = await this.snapshotService.snapshot({
        scope: { kind: "selection" },
        include: ["notes", "processing"],
        pageSize: 200,
      });
      if (typeof snapshot.contextId !== "string") {
        throw codedError("INVALID_CONTEXT", "selection snapshot did not return a contextId");
      }
      contextId = snapshot.contextId;
      if (snapshot.status === "no_change") {
        return failed("NO_SELECTED_NOTES", "No notes are selected.", "none");
      }
    }

    if (typeof contextId !== "string") {
      throw codedError("INVALID_CONTEXT", "lyrics mutation requires a contextId");
    }
    const activeContextId = contextId;
    return this.session.withExclusive(async (host) => {
      let resolved: Awaited<ReturnType<typeof resolveContextTarget>> | undefined;
      let boundaryCalls = 0;
      const mutatedNoteIndices = new Set<number>();
      let processedNotes = 0;
      let plannedChangedNotes = 0;
      let writeAttempted = false;
      const warnings: Array<{ code: string; message: string }> = [];
      const startedAt = this.now();
      try {
        const stored = this.snapshotService.getContext(activeContextId, host.epoch());
        resolved = await resolveContextTarget(
          host,
          { kind: "snapshot", stored },
          { verify: true }
        );
        if (resolved.notes.length !== input.lyrics.length) {
          return failed(
            "LYRIC_COUNT_MISMATCH",
            `Selected ${resolved.notes.length} note(s), but received ${input.lyrics.length} lyric item(s).`,
            "none"
          );
        }
        if (resolved.notes.length === 0) {
          return failed("NO_SELECTED_NOTES", "The snapshot context contains no notes.", "none");
        }
        if (input.phonemes && input.phonemes.length !== resolved.notes.length) {
          return failed(
            "PHONEME_COUNT_MISMATCH",
            `Selected ${resolved.notes.length} note(s), but received ${input.phonemes.length} phoneme item(s).`,
            "none"
          );
        }

        processedNotes = resolved.notes.length;
        const changes = resolved.fingerprints.map((current, index) => ({
          lyrics: current.lyrics !== input.lyrics[index],
          phonemes:
            input.phonemes?.[index] !== null &&
            input.phonemes?.[index] !== undefined &&
            current.phonemesOverride !== input.phonemes[index],
          language:
            input.languageOverride !== undefined &&
            current.languageOverride !== input.languageOverride,
        }));
        plannedChangedNotes = changes.filter(
          (change) => change.lyrics || change.phonemes || change.language
        ).length;
        if (plannedChangedNotes === 0) {
          // no_change 没有写入，context 仍然准确；保留它（与 dry_run 路径一致）。
          return {
            ok: true,
            status: "no_change",
            effects: "none",
            data: {
              processedNotes,
              actuallyChangedNotes: 0,
              changedNotes: 0,
              lyrics: resolved.fingerprints.map((item) => item.lyrics),
              ...(input.phonemes
                ? { phonemes: resolved.fingerprints.map((item) => item.phonemesOverride) }
                : {}),
              ...(input.languageOverride !== undefined
                ? {
                    languageOverride: input.languageOverride,
                    languages: resolved.fingerprints.map((item) => item.languageOverride),
                  }
                : {}),
            },
            undo: undoEvidence(0),
            verification: {
              attempted: true,
              passed: true,
              evidence: verificationEvidence(
                resolved.fingerprints.map((item) => item.lyrics),
                input.phonemes
                  ? resolved.fingerprints.map((item) => item.phonemesOverride)
                  : null,
                input.languageOverride !== undefined
                  ? resolved.fingerprints.map((item) => item.languageOverride)
                  : null
              ),
            },
            warnings,
            timing: { elapsedMs: this.now() - startedAt },
          };
        }

        await host.call({
          handle: resolved.roots.project,
          method: "newUndoRecord",
          args: [],
        });
        boundaryCalls += 1;

        try {
          for (let index = 0; index < resolved.notes.length; index += 1) {
            const note = resolved.notes[index];
            if (changes[index].lyrics) {
              writeAttempted = true;
              await host.call({ handle: note, method: "setLyrics", args: [input.lyrics[index]] });
              mutatedNoteIndices.add(index);
            }
            if (changes[index].phonemes) {
              writeAttempted = true;
              await host.call({
                handle: note,
                method: "setPhonemes",
                args: [input.phonemes?.[index]],
              });
              mutatedNoteIndices.add(index);
            }
            if (changes[index].language) {
              writeAttempted = true;
              await host.call({
                handle: note,
                method: "setLanguageOverride",
                args: [input.languageOverride],
              });
              mutatedNoteIndices.add(index);
            }
          }
        } finally {
          try {
            await host.call({
              handle: resolved.roots.project,
              method: "newUndoRecord",
              args: [],
            });
            boundaryCalls += 1;
          } catch (error) {
            warnings.push({
              code: "UNDO_BOUNDARY_CLOSE_FAILED",
              message: error instanceof Error ? error.message : String(error),
            });
          }
        }

        const observedLyrics: unknown[] = [];
        const observedPhonemes: unknown[] = [];
        const observedLanguages: unknown[] = [];
        for (const note of resolved.notes) {
          observedLyrics.push(await host.call({ handle: note, method: "getLyrics", args: [] }));
          if (input.phonemes) {
            observedPhonemes.push(
              await host.call({ handle: note, method: "getPhonemes", args: [] })
            );
          }
          if (input.languageOverride !== undefined) {
            observedLanguages.push(
              await host.call({ handle: note, method: "getLanguageOverride", args: [] })
            );
          }
        }

        const lyricsVerified = isDeepStrictEqual(observedLyrics, input.lyrics);
        const phonemesVerified =
          !input.phonemes ||
          input.phonemes.every(
            (expected, index) => expected === null || expected === observedPhonemes[index]
          );
        const languageVerified =
          input.languageOverride === undefined ||
          observedLanguages.every((value) => value === input.languageOverride);
        if (!lyricsVerified || !phonemesVerified || !languageVerified) {
          return {
            ok: false,
            status: "verification_failed",
            effects: "may_remain",
            error: {
              code: "POSTCONDITION_FAILED",
              message: "One or more note values did not match after write-back verification.",
              outcome: "partial",
              retryable: false,
            },
            data: {
              processedNotes,
              plannedChangedNotes,
              actuallyChangedNotes: mutatedNoteIndices.size,
              appliedNotes: mutatedNoteIndices.size,
              observedLyrics,
              observedPhonemes,
              observedLanguages,
            },
            undo: undoEvidence(boundaryCalls),
            verification: {
              attempted: true,
              passed: false,
              evidence: verificationEvidence(
                observedLyrics,
                input.phonemes ? observedPhonemes : null,
                input.languageOverride !== undefined ? observedLanguages : null
              ),
            },
            warnings,
          };
        }

        let processing: ProcessingResult | ProcessingObservationFailure | null = null;
        if (input.waitFor !== "none") {
          // 写入与读回验证已完成、Undo 边界已关闭；处理观测失败只降级 processing 子结果，
          // 绝不把已验证成功的写入误报为 outcome_unknown/partial（对齐 phrase-edit）。
          try {
            processing = await waitForProcessing(host, {
              roots: resolved.roots,
              group: resolved.group,
              kind: input.waitFor,
              expectedNotes: contextGroupNoteCount(stored, resolved.notes.length) ?? undefined,
              requireNonEmpty: input.requireNonEmptyPhonemes,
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
              status: "processing_observation_failed" as const,
              data: { state: "unknown", attempts: null, elapsedMs: null, evidence: null },
              error: {
                code: errorCode(error) ?? "HOST_CALL_FAILED",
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
        this.snapshotService.store.delete(activeContextId);

        return {
          ok: true,
          // 写入已通过读回验证，因此根级恒为 succeeded：processing 观察是提交之后的
          // 附加信息，它的结论降级为 processing.status（§4.5 / §10.6 规则 4）。
          status: "succeeded",
          effects: "verified",
          data: {
            processedNotes,
            actuallyChangedNotes: plannedChangedNotes,
            changedNotes: plannedChangedNotes,
            lyrics: observedLyrics,
            ...(input.phonemes ? { phonemes: observedPhonemes } : {}),
            ...(input.languageOverride !== undefined
              ? { languageOverride: input.languageOverride }
              : {}),
            ...(processing
              ? {
                  processing: {
                    status: nestedProcessingStatus({ status: processing.status }),
                    state: processing.data.state,
                    attempts: processing.data.attempts,
                    elapsedMs: processing.data.elapsedMs,
                    evidence: processing.data.evidence,
                    ...("error" in processing ? { error: processing.error } : {}),
                  },
                }
              : {}),
          },
          undo: undoEvidence(boundaryCalls),
          verification: {
            attempted: true,
            passed: true,
            evidence: verificationEvidence(
              observedLyrics,
              input.phonemes ? observedPhonemes : null,
              input.languageOverride !== undefined ? observedLanguages : null
            ),
          },
          warnings,
          timing: { elapsedMs: this.now() - startedAt },
        };
      } catch (error) {
        const outcome = writeAttempted
          ? isUnknownHostOutcomeError(error)
            ? "unknown"
            : "partial"
          : "none";
        return {
          ...failed(
            errorCode(error) ?? "HOST_CALL_FAILED",
            error instanceof Error ? error.message : String(error),
            outcome === "none" ? "none" : outcome === "unknown" ? "unknown" : "may_remain"
          ),
          status: outcome === "unknown" ? "outcome_unknown" : outcome === "partial" ? "partial" : "failed",
          data: {
            processedNotes,
            plannedChangedNotes,
            actuallyChangedNotes: mutatedNoteIndices.size,
            appliedNotes: mutatedNoteIndices.size,
          },
          undo: undoEvidence(boundaryCalls),
          warnings,
        };
      } finally {
        if (writeAttempted) this.snapshotService.store.delete(activeContextId);
        await resolved?.scope.releaseAll();
      }
    });
  }
}

function normalizeRequest(request: unknown): {
  contextId?: string;
  lyrics: string[];
  phonemes?: Array<string | null>;
  languageOverride?: string;
  waitFor: "none" | "phonemes" | "computedAttributes";
  requireNonEmptyPhonemes: boolean;
  timeoutMs: number;
  pollIntervalMs: number;
} {
  if (!isRecord(request)) {
    throw codedError("INVALID_ARGUMENTS", "request must be an object");
  }
  if (request.contextId !== undefined && typeof request.contextId !== "string") {
    throw codedError("INVALID_ARGUMENTS", "contextId must be a string");
  }
  if (!Array.isArray(request.lyrics) || !request.lyrics.every((item) => typeof item === "string")) {
    throw codedError("INVALID_ARGUMENTS", "lyrics must be an array of strings");
  }
  if (
    request.phonemes !== undefined &&
    (!Array.isArray(request.phonemes) ||
      !request.phonemes.every((item) => item === null || typeof item === "string"))
  ) {
    throw codedError("INVALID_ARGUMENTS", "phonemes must be an array of strings or null values");
  }
  if (request.languageOverride !== undefined && typeof request.languageOverride !== "string") {
    throw codedError("INVALID_ARGUMENTS", "languageOverride must be a string");
  }
  if (
    request.requireNonEmptyPhonemes !== undefined &&
    typeof request.requireNonEmptyPhonemes !== "boolean"
  ) {
    throw codedError("INVALID_ARGUMENTS", "requireNonEmptyPhonemes must be a boolean");
  }
  const waitFor = request.waitFor ?? "phonemes";
  if (
    typeof waitFor !== "string"
    || !MUTATION_PROCESSING_WAIT_KINDS.includes(waitFor)
  ) {
    throw codedError("INVALID_ARGUMENTS", "waitFor must be none, phonemes, or computedAttributes");
  }
  return {
    contextId: request.contextId,
    lyrics: request.lyrics as string[],
    phonemes: request.phonemes as Array<string | null> | undefined,
    languageOverride: request.languageOverride as string | undefined,
    waitFor: waitFor as "none" | "phonemes" | "computedAttributes",
    requireNonEmptyPhonemes: request.requireNonEmptyPhonemes === true,
    ...normalizeProcessingWaitTiming(request),
  };
}

function verificationEvidence(
  observedLyrics: unknown[],
  observedPhonemes: unknown[] | null,
  observedLanguages: unknown[] | null
) {
  return {
    observedLyrics,
    ...(observedPhonemes ? { observedPhonemes } : {}),
    ...(observedLanguages ? { observedLanguages } : {}),
  };
}

function failed(code: string, message: string, effects: "none" | "unknown" | "may_remain") {
  return {
    ok: false,
    status: "failed",
    effects,
    error: { code, message, outcome: effects === "none" ? "unchanged" : "partial", retryable: false },
    undo: undoEvidence(0),
    verification: { attempted: false, passed: null },
    warnings: [],
  };
}

function errorCode(error: unknown): string | null {
  return isRecord(error) && typeof error.code === "string" ? error.code : null;
}
