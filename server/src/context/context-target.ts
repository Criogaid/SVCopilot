import { isDeepStrictEqual } from "node:util";

import { scanTargetOccurrences, type TargetOccurrence } from "./shared-target.js";
import { measureDiagnosticPhase, type OperationDiagnostics } from "../execution/operation-diagnostics.js";
import {
  createBulkStats,
  projectNoteFingerprint,
  readNoteFingerprints,
} from "../domains/notes/note-fingerprint-reader.js";
import {
  createHostScope,
  isEditableGroupSnapshotContext,
  type HostScope,
  type HostSession,
  type SnapshotEntry,
} from "./snapshot.js";
import {
  resolveMutationScope,
  resolveNoteIndex,
  type NoteFingerprint,
  type ResolvedMutationScope,
  type ScopeSource,
} from "./scope-source.js";
import { codedError } from "../foundation/coded-error.js";

type HostValue = Awaited<ReturnType<HostScope["call"]>>;

interface ResolveContextTargetOptions {
  verify?: boolean;
  acceptRange?: boolean;
  occurrence?: number;
  noteIndicesInGroup?: number[];
  allowEmptyGroup?: boolean;
  diagnostics?: OperationDiagnostics | null;
}

export type ContextSource =
  | { kind: "snapshot"; stored: SnapshotEntry }
  | Extract<ScopeSource, { kind: "plan_capsule" }>;

interface SharedTargetInput {
  allowSharedTargetMutation?: boolean;
}

interface Warning {
  code: string;
  message: string;
}

interface ResolvedTarget extends Record<string, HostValue> {
  scope: HostScope;
  roots: HostValue;
  contextKind: string;
  occurrence?: ResolvedMutationScope["occurrence"];
}

export async function resolveContextTarget(
  host: HostSession,
  source: ContextSource,
  {
    verify = true,
    acceptRange = false,
    occurrence,
    noteIndicesInGroup,
    allowEmptyGroup = false,
    diagnostics = null,
  }: ResolveContextTargetOptions = {}
) {
  const snapshot = source?.kind === "snapshot" ? source.stored : null;
  const isRangeSource =
    source?.kind === "plan_capsule" || snapshot?.context?.kind === "range";
  if (isRangeSource) {
    if (!acceptRange) {
      throw codedError(
        "INVALID_CONTEXT",
        "this operation requires a group or selection context; range contexts are not accepted"
      );
    }
    return resolveRangeContextTarget(host, source as ScopeSource, {
      verify,
      occurrence,
      noteIndicesInGroup,
      allowEmptyGroup,
      diagnostics,
    });
  }
  const stored = requireGroupContext(source, occurrence);
  const scope = createHostScope(host);
  const bulkStats = createBulkStats();
  try {
    let roots: HostValue;
    let track: HostValue;
    let group: HostValue;
    let target: HostValue;
    let expectedGroupUuid: HostValue = null;
    await measureDiagnosticPhase(diagnostics, "targetResolutionMs", async () => {
      roots = await scope.roots();
      track = await scope.call(roots.project, "getTrack", [stored.context.trackIndex + 1], {
        inferredType: "Track",
      });
      group = await scope.call(track, "getGroupReference", [stored.context.groupIndex + 1], {
        inferredType: "NoteGroupReference",
      });
      target = await scope.call(group, "getTarget", [], { inferredType: "NoteGroup" });
      expectedGroupUuid =
        stored.baseData.group?.uuid ?? stored.baseData.tracks?.[0]?.groups?.[0]?.uuid ?? null;
      if (expectedGroupUuid !== null) {
        const currentGroupUuid = await scope.call(target, "getUUID");
        if (currentGroupUuid !== expectedGroupUuid) {
          throw codedError("STALE_CONTEXT", "the target note group changed after snapshot capture");
        }
      }
    });
    const notes: HostValue[] = [];
    const fingerprints: HostValue[] = [];
    await measureDiagnosticPhase(diagnostics, "fingerprintVerificationMs", async () => {
      // 写入仍需要 note handle，因此 getNote 保留；被替换掉的是每音符 8 次 getter 往返。
      for (const index of stored.context.noteIndices) {
        const note = await scope.call(target, "getNote", [index + 1], { inferredType: "Note" });
        if (!note?.__handle__) throw codedError("STALE_CONTEXT", `note ${index} no longer exists`);
        notes.push(note);
      }
      // 指纹走有界批量读取；旧桥自动回退到在上面这些 handle 上逐 getter。
      fingerprints.push(
        ...(await readNoteFingerprints(scope, {
          host,
          notes,
          trackIndex: stored.context.trackIndex,
          groupReferenceIndex: stored.context.groupIndex,
          expectedGroupUuid,
          noteIndicesInGroup: stored.context.noteIndices,
          stats: bulkStats,
        }))
      );
      diagnostics?.recordBulkStats(bulkStats);

      if (verify && !isDeepStrictEqual(fingerprints, stored.context.fingerprints)) {
        throw codedError("STALE_CONTEXT", "notes changed after the snapshot was captured");
      }
    });
    return {
      scope,
      roots,
      track,
      group,
      target,
      notes,
      fingerprints,
      contextKind: stored.context.kind,
      targetGroupUuid: expectedGroupUuid as string | null,
      trackIndex: stored.context.trackIndex as number,
      groupIndex: stored.context.groupIndex as number,
      groupNoteCount: contextGroupNoteCount(stored, fingerprints.length),
      bulkStats,
    };
  } catch (error) {
    await scope.releaseAll();
    if (isResolveError(error)) throw error;
    throw codedError(
      "STALE_CONTEXT",
      `could not resolve snapshot target: ${error instanceof Error ? error.message : String(error)}`
    );
  }
}

// range context 的可编辑解析：语义与 sv_edit_phrase 的 resolveTarget 一致 ——
// 按 occurrence 定位 reference/target、比对 target UUID、逐音符校验指纹（含 detuneCents）。
async function resolveRangeContextTarget(
  host: HostSession,
  source: ScopeSource,
  { verify, occurrence: requestedOrdinal, noteIndicesInGroup, allowEmptyGroup, diagnostics }: Required<
    Pick<ResolveContextTargetOptions, "verify" | "allowEmptyGroup">
> & Pick<ResolveContextTargetOptions, "occurrence" | "noteIndicesInGroup" | "diagnostics">
) {
  const mutationScope = resolveRangeTargetScope(source, requestedOrdinal, host.epoch(), allowEmptyGroup);
  const occurrence = mutationScope.occurrence;
  const expectedFingerprints = selectRangeFingerprints(mutationScope, {
    noteIndicesInGroup,
  });

  const scope = createHostScope(host);
  const bulkStats = createBulkStats();
  try {
    let roots: HostValue;
    let track: HostValue;
    let group: HostValue;
    let target: HostValue;
    let targetNoteCount: HostValue;
    await measureDiagnosticPhase(diagnostics, "targetResolutionMs", async () => {
      roots = await scope.roots();
      track = await scope.call(roots.project, "getTrack", [occurrence.trackIndex! + 1], {
        inferredType: "Track",
      });
      group = await scope.call(track, "getGroupReference", [occurrence.groupIndex! + 1], {
        inferredType: "NoteGroupReference",
      });
      if (await scope.call(group, "isInstrumental")) {
        throw codedError("INVALID_TARGET", "instrumental occurrences cannot be edited as note groups");
      }
      target = await scope.call(group, "getTarget", [], { inferredType: "NoteGroup" });
      const currentGroupUuid = await scope.call(target, "getUUID");
      if (currentGroupUuid !== occurrence.targetGroupUuid) {
        throw codedError("STALE_CONTEXT", "the target note group changed after snapshot capture");
      }
      targetNoteCount = await scope.call(target, "getNumNotes");
    });
    const notes: HostValue[] = [];
    const fingerprints: HostValue[] = [];
    const positionByIndexInGroup = new Map<number, number>();
    const contextPositionByIndexInGroup = new Map<number, number | undefined>();
    const allContextPositions = new Map(
      (occurrence.noteFingerprints ?? []).map((fingerprint, index) => [fingerprint.indexInGroup, index])
    );
    await measureDiagnosticPhase(diagnostics, "fingerprintVerificationMs", async () => {
      // 批量读取前先做范围校验：越界必须仍然报 STALE_CONTEXT，
      // 而不是让整批以宿主的索引错误失败、丢掉是哪个音符过期的信息。
      for (const expected of expectedFingerprints) {
        if (!Number.isSafeInteger(expected.indexInGroup) || expected.indexInGroup >= targetNoteCount) {
          throw codedError("STALE_CONTEXT", `note ${expected.indexInGroup} no longer exists`);
        }
      }
      // 写入仍需要 note handle；先按 occurrence 顺序解析，再一次性批量读指纹。
      const resolvedNotes: HostValue[] = [];
      for (const expected of expectedFingerprints) {
        const note = await scope.call(target, "getNote", [expected.indexInGroup + 1], {
          inferredType: "Note",
        });
        if (!note?.__handle__) {
          throw codedError("STALE_CONTEXT", `note ${expected.indexInGroup} no longer exists`);
        }
        resolvedNotes.push(note);
      }
      const observedFingerprints = await readNoteFingerprints(scope, {
        host,
        notes: resolvedNotes,
        trackIndex: occurrence.trackIndex,
        groupReferenceIndex: occurrence.groupIndex,
        expectedGroupUuid: occurrence.targetGroupUuid,
        noteIndicesInGroup: expectedFingerprints.map((expected) => expected.indexInGroup),
        stats: bulkStats,
      });
      diagnostics?.recordBulkStats(bulkStats);
      for (const [position, expected] of expectedFingerprints.entries()) {
        const note = resolvedNotes[position];
        const observed = observedFingerprints[position];
        if (verify && !isDeepStrictEqual(observed, projectNoteFingerprint(expected))) {
          throw codedError(
            "STALE_CONTEXT",
            `note ${expected.indexInGroup} changed after the snapshot was captured`
          );
        }
        positionByIndexInGroup.set(expected.indexInGroup, notes.length);
        contextPositionByIndexInGroup.set(
          expected.indexInGroup,
          allContextPositions.get(expected.indexInGroup)
        );
        notes.push(note);
        fingerprints.push(observed);
      }
    });
    return {
      scope,
      roots,
      track,
      group,
      target,
      notes,
      fingerprints,
      contextKind: "range",
      occurrence,
      targetGroupUuid: occurrence.targetGroupUuid,
      trackIndex: occurrence.trackIndex,
      groupIndex: occurrence.groupIndex,
      mutationScope,
      positionByIndexInGroup,
      contextPositionByIndexInGroup,
      targetNoteCount,
      groupNoteCount: mutationScope.groupNoteCount,
      bulkStats,
    };
  } catch (error) {
    await scope.releaseAll();
    if (isResolveError(error)) throw error;
    throw codedError(
      "STALE_CONTEXT",
      `could not resolve snapshot target: ${error instanceof Error ? error.message : String(error)}`
    );
  }
}

export function requireGroupContext(source: ContextSource, occurrence: number | undefined): SnapshotEntry {
  const stored = source?.kind === "snapshot" ? source.stored : null;
  if (source?.kind !== "snapshot") {
    throw codedError(
      "INVALID_ARGUMENTS",
      'source.kind must be "snapshot" or "plan_capsule"'
    );
  }
  if (!stored || !isEditableGroupSnapshotContext(stored.context)) {
    throw codedError("INVALID_CONTEXT", "context does not identify an editable note group");
  }
  if (occurrence !== undefined) {
    throw codedError(
      "INVALID_ARGUMENTS",
      "occurrence only applies to range contexts from sv_snapshot_range"
    );
  }
  return stored;
}

export function resolveRangeTargetScope(
  source: ScopeSource, requestedOrdinal: number | undefined, epoch: number, allowEmptyGroup: boolean,
) {
  const mutationScope = resolveMutationScope({
    source,
    occurrence: requestedOrdinal,
    expectedEpoch: epoch,
    allowEmptyGroup,
  });
  const occurrence = mutationScope.occurrence;
  if (typeof occurrence.targetGroupUuid !== "string" || occurrence.targetGroupUuid.length === 0) {
    throw codedError("INVALID_TARGET", "instrumental occurrences cannot be edited as note groups");
  }

  return mutationScope;
}

export function selectRangeFingerprints(
  mutationScope: ResolvedMutationScope,
  { noteIndicesInGroup }: Pick<ResolveContextTargetOptions, "noteIndicesInGroup">
): NoteFingerprint[] {
  if (!Array.isArray(noteIndicesInGroup) || noteIndicesInGroup.length === 0) {
    return [...mutationScope.noteByIndex.values()];
  }
  return [...new Set<number>(noteIndicesInGroup)].map((index, position) =>
    resolveNoteIndex(mutationScope, index, `/noteIndicesInGroup/${position}`)
  );
}

export function contextGroupNoteCount(
  stored: SnapshotEntry,
  fallback: number | null = null
): number | null {
  const candidates = [
    stored?.baseData?.group?.noteCount,
    stored?.baseData?.tracks?.[0]?.groups?.[0]?.noteCount,
    fallback,
  ];
  return candidates.find(
    (value): value is number => typeof value === "number" && Number.isSafeInteger(value) && value >= 0
  ) ?? null;
}

// range context 的共享 target 契约与 sv_edit_phrase 一致：commit 前扫描整个工程,
// 多 occurrence 且未显式确认时拒绝。group/selection 旧路径不经过这里,行为不变。
export async function ensureSharedTargetConfirmed(
  resolved: ResolvedTarget,
  input: SharedTargetInput
): Promise<void> {
  if (resolved.contextKind !== "range") return;
  const projectTargetOccurrences = await scanTargetOccurrences(
    resolved.scope,
    resolved.roots.project,
    resolved.occurrence!.targetGroupUuid as string
  );
  assertSharedTargetConfirmed(resolved.occurrence, input, projectTargetOccurrences);
}

export function assertSharedTargetConfirmed(
  occurrence: ResolvedTarget["occurrence"], input: SharedTargetInput, projectTargetOccurrences: TargetOccurrence[],
): void {
  const knownCount = Math.max(
    projectTargetOccurrences.length,
    occurrence?.sharedTargetOccurrences?.length ?? 0
  );
  if (knownCount > 1 && input.allowSharedTargetMutation !== true) {
    const error = codedError(
      "SHARED_TARGET_REQUIRES_CONFIRMATION",
      "the target NoteGroup has multiple project occurrences; set allowSharedTargetMutation:true to confirm a project-wide edit",
      { projectTargetOccurrences }
    ) as Error & {
      code: string;
      details: { projectTargetOccurrences: unknown[] };
      projectTargetOccurrences: unknown[];
    };
    error.projectTargetOccurrences = projectTargetOccurrences;
    throw error;
  }
}

export function appendSharedTargetDryRunWarnings(
  resolved: Pick<ResolvedTarget, "contextKind" | "occurrence">,
  input: SharedTargetInput,
  warnings: Warning[]
): void {
  if (resolved.contextKind !== "range") return;
  warnings.push({
    code: "SHARED_TARGET_CHECK_DEFERRED",
    message:
      "Project-wide shared-target scanning is deferred to commit; dry-run remains side-effect free.",
  });
  if (
    (resolved.occurrence!.sharedTargetOccurrences?.length ?? 0) > 1 &&
    input.allowSharedTargetMutation !== true
  ) {
    warnings.push({
      code: "SHARED_TARGET_DRY_RUN",
      message:
        "This dry-run is safe, but commit requires allowSharedTargetMutation:true because every occurrence shares one target NoteGroup.",
    });
  }
}

function isResolveError(error: unknown): boolean {
  return [
    "STALE_CONTEXT",
    "INVALID_CONTEXT",
    "INVALID_ARGUMENTS",
    "INVALID_TARGET",
    "UNKNOWN_OCCURRENCE",
    "AMBIGUOUS_CONTEXT",
  ].includes((error as { code?: string } | null)?.code ?? "");
}
