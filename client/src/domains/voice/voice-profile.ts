import { DirectHostSession } from "../../host/direct/direct-session.js";
import { requireUiCapture } from "../../host/direct/ui-music-programs.js";
import {
  createHostScope,
  type ExclusiveSession,
  type HostScope,
  type HostValue,
} from "../../context/snapshot.js";
import { getVocalModeNames, normalizeVoiceParameters } from "./voice-parameters.js";
import { toExternalHostIndex } from "../../host/protocol/host-index.js";
import { codedError } from "../../foundation/coded-error.js";
import { isRecord } from "../../contracts/value-shape.js";
import { isUnknownHostOutcomeError } from "../../host/protocol/host-outcome.js";

// 官方 API 无 singer 枚举/身份/分配接口；这里只暴露可观测的 voice 参数，
// singer 身份一律报告 unobservable / host_opaque，不伪造。
interface Warning { code: string; message: string }
interface TrackInfo { handle: HostValue; name: HostValue; groupCount: HostValue }
interface TargetOccurrence { trackIndex: number; groupIndex: number }
interface SharedTargetGroup {
  groupIndex: number;
  targetGroupUuid: HostValue;
  projectOccurrenceCount: number;
  sharedOutsideClone: boolean;
}

const CLONE_SHARES_NOTE_GROUPS = {
  code: "CLONE_SHARES_NOTE_GROUPS",
  message: "The cloned track's group references share NoteGroup targets with the template; structural or note edits on the clone mutate the template too. A visual track clone is not an isolated musical-data fork.",
};
const CLONE_POSTCONDITION_FAILED = {
  code: "POSTCONDITION_FAILED",
  message: "The cloned track did not match the template after read-back.",
  outcome: "partial",
  retryable: false,
};

function describeVoice(raw: unknown) {
  const voice = normalizeVoiceParameters(raw);
  return { identityStatus: "unobservable", parameters: voice, vocalModeNames: getVocalModeNames(voice) };
}

export class VoiceProfileService {
  session: ExclusiveSession | DirectHostSession;
  now: () => number;
  constructor(
    session: ExclusiveSession | DirectHostSession,
    { now = () => Date.now() }: { now?: () => number } = {}
) {
    this.session = session;
    this.now = now;
  }

  async getProfile(request: unknown) {
    const input = normalizeProfileRequest(request);
    if (this.session instanceof DirectHostSession) {
      return this.session.withExclusive(async (host) => {
        const { data } = await host.read("readVoiceV1", {
          mode: "profile", trackIndex: input.trackIndex,
          ...(input.groupIndex === undefined ? {} : { groupIndex: input.groupIndex }),
        });
        const profile = requireUiCapture(data);
        if (profile.kind !== "profile") throw codedError("HOST_CALL_FAILED", "expected voice profile read-back");
        const groups = profile.groups.map((group) => group.instrumental
          ? { index: group.index, instrumental: true, voice: null }
          : { index: group.index, instrumental: false, isMain: group.isMain, voice: describeVoice(group.voice) });
        return this.describeProfile(input.trackIndex, profile.name, profile.groupCount, groups);
      });
    }
    return this.session.withExclusive(async (host) => {
      const capture = createHostScope(host);
      try {
        const roots = await capture.roots();
        const track = await resolveTrack(capture, roots, input.trackIndex);
        const groupCount = track.groupCount;
        const groupIndices =
          input.groupIndex !== undefined ? [input.groupIndex] : [...Array(groupCount).keys()];
        if (input.groupIndex !== undefined && input.groupIndex >= groupCount) {
          throw codedError(
            "GROUP_INDEX_OUT_OF_RANGE",
            `groupIndex ${input.groupIndex} is outside 0-${Math.max(0, groupCount - 1)} (native index ${input.groupIndex + 1})`
          );
        }
        const groups: Array<Record<string, unknown>> = [];
        for (const groupIndex of groupIndices) {
          const reference = await capture.call(track.handle, "getGroupReference", [groupIndex + 1], {
            inferredType: "NoteGroupReference",
          });
          const instrumental = await capture.call(reference, "isInstrumental");
          if (instrumental) {
            groups.push({ index: groupIndex, instrumental: true, voice: null });
            continue;
          }
          const voice = describeVoice(await capture.call(reference, "getVoice", [], { resultFormat: "typed-v2" }));
          groups.push({
            index: groupIndex,
            instrumental: false,
            isMain: await capture.call(reference, "isMain"),
            voice,
          });
        }
        return this.describeProfile(input.trackIndex, track.name, groupCount, groups);
      } finally {
        await capture.releaseAll();
      }
    });
  }

  private describeProfile(trackIndex: number, trackName: string, groupCount: number, groups: Record<string, unknown>[]) {
    return {
      ok: true,
      status: "succeeded",
      observedAt: new Date(this.now()).toISOString(),
      data: {
        trackIndex,
        trackName,
        groupCount,
        groups,
        capabilities: {
          singerIdentity: "unobservable",
          installedCatalog: "unobservable",
          assignment: "unobservable",
        },
      },
      warnings: [],
    };
  }

  private cloneTrackDirect(session: DirectHostSession, input: ReturnType<typeof normalizeCloneRequest>) {
    return session.withExclusive(async (host) => {
      const startedAt = this.now();
      const warnings: Warning[] = [];
      const failed = (error: { code: string; message: string }, status: "failed" | "partial" | "outcome_unknown",
        boundaryCallsCompleted = 0, newTrackIndex: number | null = null) => ({
        ok: false,
        status,
        effects: status === "outcome_unknown" ? "unknown" : status === "partial" ? "may_remain" : "none",
        error: { ...error, outcome: status === "outcome_unknown" ? "unknown" : status === "partial" ? "partial" : "unchanged", retryable: false },
        data: { templateTrackIndex: input.templateTrackIndex, newTrackIndex },
        undo: { boundaryCallsCompleted, expectedUserUndoSteps: null, automaticRollback: false },
        verification: { attempted: false, passed: null },
        warnings,
      });
      try {
        const { project, data } = await host.read("readVoiceV1", { mode: "template", trackIndex: input.templateTrackIndex });
        const observed = requireUiCapture(data);
        if (observed.kind !== "template") throw codedError("HOST_CALL_FAILED", "expected template track read-back");

        const report = await host.commit("commitCloneTrackV1", {
          project, trackIndex: input.templateTrackIndex, template: observed.template,
          ...(input.name === undefined ? {} : { name: input.name }),
        });
        if (report.status === "rejected") return failed(report.error, "failed");
        if (report.closeError) warnings.push({ code: "UNDO_BOUNDARY_CLOSE_FAILED", message: report.closeError });
        if (report.status === "partial") return failed(report.error, "partial", report.boundaries, report.newTrackIndex ?? null);

        const { trackCountAfter, newTrackIndex, observedName, observedGroupCount } = report;
        const trackCountBefore = observed.template.trackCount;
        const verified = report.status === "verified";
        const sharedTargetGroups = report.sharedTargetGroups ?? null;
        const isIsolatedEditableTarget = sharedTargetGroups && !sharedTargetGroups.some((group) => group.sharedOutsideClone);
        if (report.scanError) warnings.push({ code: "SHARED_TARGET_SCAN_FAILED", message: report.scanError });
        if (isIsolatedEditableTarget === false) warnings.push(CLONE_SHARES_NOTE_GROUPS);
        return {
          ok: verified,
          status: verified ? "succeeded" : "verification_failed",
          effects: verified ? "verified" : "may_remain",
          ...(verified ? {} : { error: CLONE_POSTCONDITION_FAILED }),
          data: {
            templateTrackIndex: input.templateTrackIndex,
            newTrackIndex,
            trackCountBefore,
            trackCountAfter,
            name: observedName,
            groupCount: observedGroupCount,
            identityPreservation: "host_opaque",
            sharedTargetGroups,
            isIsolatedEditableTarget,
          },
          undo: {
            boundaryCallsCompleted: report.boundaries,
            expectedUserUndoSteps: report.boundaries === 2 ? 1 : null,
            automaticRollback: false,
          },
          verification: {
            attempted: true,
            passed: verified,
            evidence: { trackCountBefore, trackCountAfter, observedName, observedGroupCount },
          },
          warnings,
          timing: { elapsedMs: this.now() - startedAt },
        };
      } catch (error) {
        return failed({
          code: errorCode(error) ?? "HOST_CALL_FAILED",
          message: error instanceof Error ? error.message : String(error),
        }, isUnknownHostOutcomeError(error) ? "outcome_unknown" : "failed");
      }
    });
  }

  async cloneTrackFromTemplate(request: unknown) {
    const input = normalizeCloneRequest(request);
    if (this.session instanceof DirectHostSession) return this.cloneTrackDirect(this.session, input);
    return this.session.withExclusive(async (host) => {
      const capture = createHostScope(host);
      let boundaryCalls = 0;
      let writeAttempted = false;
      let addedExternalIndex = null;
      const warnings: Warning[] = [];
      const startedAt = this.now();
      let rootsRef = null;
      try {
        const roots = await capture.roots();
        rootsRef = roots;
        const template = await resolveTrack(capture, roots, input.templateTrackIndex);
        const trackCountBefore = await capture.call(roots.project, "getNumTracks");

        await capture.call(roots.project, "newUndoRecord", []);
        boundaryCalls += 1;
        writeAttempted = true;
        const clone = await capture.call(template.handle, "clone", [], { inferredType: "Track" });
        const hostIndex = await capture.call(roots.project, "addTrack", [clone]);
        addedExternalIndex = toExternalHostIndex(hostIndex, "Project.addTrack");
        if (input.name !== undefined) {
          await capture.call(clone, "setName", [input.name]);
        }
        try {
          await capture.call(roots.project, "newUndoRecord", []);
          boundaryCalls += 1;
        } catch (error) {
          warnings.push({
            code: "UNDO_BOUNDARY_CLOSE_FAILED",
            message: error instanceof Error ? error.message : String(error),
          });
        }

        const trackCountAfter = await capture.call(roots.project, "getNumTracks");
        const observedName = await capture.call(clone, "getName");
        const observedGroupCount = await capture.call(clone, "getNumGroups");
        const verified =
          trackCountAfter === trackCountBefore + 1 &&
          (input.name === undefined || observedName === input.name) &&
          observedGroupCount === template.groupCount;

        // F-03（黑盒审计）：Track.clone 的 group reference 通常仍指向模板的同一
        // NoteGroup——视觉上的新轨不是可安全独立编辑的音乐数据分支。这里做一次
        // 只读全工程扫描如实报告共享情况；真正的数据分叉（detachTargets）待宿主
        // setTarget 语义验证后再提供。扫描失败只降级为 null + 警告，绝不改动
        // 已提交且已验证的 clone 结果。
        let sharedTargetGroups: SharedTargetGroup[] | null = null;
        let isIsolatedEditableTarget: boolean | null = null;
        if (verified) {
          try {
            const cloneTrackIndex = addedExternalIndex;
            const occurrencesByUuid = new Map<HostValue, TargetOccurrence[]>();
            for (let trackIndex = 0; trackIndex < trackCountAfter; trackIndex += 1) {
              const scanTrack = await capture.call(roots.project, "getTrack", [trackIndex + 1], {
                inferredType: "Track",
              });
              const scanGroupCount = await capture.call(scanTrack, "getNumGroups");
              for (let groupIndex = 0; groupIndex < scanGroupCount; groupIndex += 1) {
                const reference = await capture.call(
                  scanTrack,
                  "getGroupReference",
                  [groupIndex + 1],
                  { inferredType: "NoteGroupReference" }
                );
                if (await capture.call(reference, "isInstrumental")) continue;
                const target = await capture.call(reference, "getTarget", [], {
                  inferredType: "NoteGroup",
                });
                const uuid = await capture.call(target, "getUUID");
                const occurrences = occurrencesByUuid.get(uuid) ?? [];
                occurrences.push({ trackIndex, groupIndex });
                occurrencesByUuid.set(uuid, occurrences);
              }
            }
            sharedTargetGroups = [];
            isIsolatedEditableTarget = true;
            for (const [uuid, occurrences] of occurrencesByUuid) {
              const onClone = occurrences.filter((item) => item.trackIndex === cloneTrackIndex);
              if (onClone.length === 0) continue;
              const sharedOutsideClone = occurrences.length > onClone.length;
              if (sharedOutsideClone) isIsolatedEditableTarget = false;
              for (const item of onClone) {
                sharedTargetGroups.push({
                  groupIndex: item.groupIndex,
                  targetGroupUuid: uuid,
                  projectOccurrenceCount: occurrences.length,
                  sharedOutsideClone,
                });
              }
            }
            sharedTargetGroups.sort((left, right) => left.groupIndex - right.groupIndex);
            if (!isIsolatedEditableTarget) {
              warnings.push(CLONE_SHARES_NOTE_GROUPS);
            }
          } catch (scanError) {
            sharedTargetGroups = null;
            isIsolatedEditableTarget = null;
            warnings.push({
              code: "SHARED_TARGET_SCAN_FAILED",
              message: scanError instanceof Error ? scanError.message : String(scanError),
            });
          }
        }

        return {
          ok: verified,
          status: verified ? "succeeded" : "verification_failed",
          effects: verified ? "verified" : "may_remain",
          ...(verified
            ? {}
            : {
                error: CLONE_POSTCONDITION_FAILED,
              }),
          data: {
            templateTrackIndex: input.templateTrackIndex,
            newTrackIndex: addedExternalIndex,
            trackCountBefore,
            trackCountAfter,
            name: observedName,
            groupCount: observedGroupCount,
            // Track.clone 只承诺深拷贝；隐藏 singer 状态是否随 clone 保留宿主不透明。
            identityPreservation: "host_opaque",
            sharedTargetGroups,
            isIsolatedEditableTarget,
          },
          undo: {
            boundaryCallsCompleted: boundaryCalls,
            expectedUserUndoSteps: boundaryCalls === 2 ? 1 : null,
            automaticRollback: false,
          },
          verification: {
            attempted: true,
            passed: verified,
            evidence: { trackCountBefore, trackCountAfter, observedName, observedGroupCount },
          },
          warnings,
          timing: { elapsedMs: this.now() - startedAt },
        };
      } catch (error) {
        const unknown = isUnknownHostOutcomeError(error);
        // 已开启但未关闭的 Undo 边界尽力关闭；addTrack 已生效时返回新轨索引供恢复。
        if (boundaryCalls === 1 && !unknown && rootsRef) {
          try {
            await capture.call(rootsRef.project, "newUndoRecord", []);
            boundaryCalls += 1;
          } catch (closeError) {
            warnings.push({
              code: "UNDO_BOUNDARY_CLOSE_FAILED",
              message: closeError instanceof Error ? closeError.message : String(closeError),
            });
          }
        }
        return {
          ok: false,
          status: writeAttempted ? (unknown ? "outcome_unknown" : "partial") : "failed",
          effects: writeAttempted ? (unknown ? "unknown" : "may_remain") : "none",
          error: {
            code: errorCode(error) ?? "HOST_CALL_FAILED",
            message: error instanceof Error ? error.message : String(error),
            outcome: writeAttempted ? (unknown ? "unknown" : "partial") : "unchanged",
            retryable: false,
          },
          data: {
            templateTrackIndex: input.templateTrackIndex,
            // 仅发布宿主已确认合法的索引；非法返回值不能伪造成可定位的新轨。
            newTrackIndex: addedExternalIndex,
          },
          undo: {
            boundaryCallsCompleted: boundaryCalls,
            expectedUserUndoSteps: null,
            automaticRollback: false,
          },
          verification: { attempted: false, passed: null },
          warnings,
        };
      } finally {
        await capture.releaseAll();
      }
    });
  }
}

async function resolveTrack(
  capture: HostScope,
  roots: HostValue,
  trackIndex: number
): Promise<TrackInfo> {
  const trackCount = await capture.call(roots.project, "getNumTracks");
  if (trackIndex >= trackCount) {
    throw codedError(
      "TRACK_INDEX_OUT_OF_RANGE",
      `trackIndex ${trackIndex} is outside 0-${Math.max(0, trackCount - 1)} (native index ${trackIndex + 1})`
    );
  }
  const handle = await capture.call(roots.project, "getTrack", [trackIndex + 1], {
    inferredType: "Track",
  });
  return {
    handle,
    name: await capture.call(handle, "getName"),
    groupCount: await capture.call(handle, "getNumGroups"),
  };
}

function normalizeProfileRequest(request: unknown): { trackIndex: number; groupIndex?: number } {
  if (!isRecord(request)) throw codedError("INVALID_ARGUMENTS", "request must be an object");
  if (
    typeof request.trackIndex !== "number"
    || !Number.isSafeInteger(request.trackIndex)
    || request.trackIndex < 0
  ) {
    throw codedError("INVALID_ARGUMENTS", "trackIndex must be a non-negative integer (0-based)");
  }
  if (
    request.groupIndex !== undefined &&
    (typeof request.groupIndex !== "number"
      || !Number.isSafeInteger(request.groupIndex)
      || request.groupIndex < 0)
  ) {
    throw codedError("INVALID_ARGUMENTS", "groupIndex must be a non-negative integer (0-based)");
  }
  return { trackIndex: request.trackIndex, groupIndex: request.groupIndex };
}

function normalizeCloneRequest(request: unknown): { templateTrackIndex: number; name?: string } {
  if (!isRecord(request)) throw codedError("INVALID_ARGUMENTS", "request must be an object");
  if (
    typeof request.templateTrackIndex !== "number"
    || !Number.isSafeInteger(request.templateTrackIndex)
    || request.templateTrackIndex < 0
  ) {
    throw codedError(
      "INVALID_ARGUMENTS",
      "templateTrackIndex must be a non-negative integer (0-based)"
    );
  }
  if (request.name !== undefined && (typeof request.name !== "string" || !request.name)) {
    throw codedError("INVALID_ARGUMENTS", "name must be a non-empty string");
  }
  return {
    templateTrackIndex: request.templateTrackIndex,
    name: request.name as string | undefined,
  };
}

function errorCode(error: unknown): string | null {
  return isRecord(error) && typeof error.code === "string" ? error.code : null;
}
