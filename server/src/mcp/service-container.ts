import { randomUUID } from "node:crypto";
import { HostSession } from "../host/protocol/host-session.js";
import { AuditionCompareService } from "../domains/audition/audition-compare.js";
import { AuditionService } from "../domains/audition/audition.js";
import { BakeComputedPitchService } from "../domains/notes/bake-computed-pitch.js";
import { ComputedPitchCompareService } from "../domains/pitch/computed-pitch-compare.js";
import { PitchTechniqueAnalysisService } from "../domains/pitch/pitch-technique-analysis.js";
import { ExpressionPlanService } from "../domains/expression/expression-plan.js";
import { HarmonyPlanService } from "../domains/harmony/harmony-plan.js";
import { LyricAlignService } from "../domains/lyrics/lyric-align.js";
import { LyricProsodyService } from "../domains/lyrics/lyric-prosody.js";
import { LyricsService } from "../domains/lyrics/lyrics.js";
import { RangeSnapshotService } from "../context/musical-range.js";
import { NotePatchService } from "../domains/notes/note-patch.js";
import { NoteStructureService } from "../domains/notes/note-structure.js";
import { ParameterCurveService } from "../domains/pitch/parameter-curve.js";
import { PitchControlPatchService } from "../domains/pitch/pitch-control-patch.js";
import { PitchCorrectionPlanService } from "../domains/pitch/pitch-correction-plan.js";
import { PitchGesturePlanService } from "../domains/pitch/pitch-gesture-plan.js";
import { ProcessingService } from "../execution/processing.js";
import { PhraseEditService } from "../domains/notes/phrase-edit.js";
import { PhraseAnalysisService } from "../domains/analysis/phrase-analysis.js";
import { QuantizePlanService } from "../domains/notes/quantize-plan.js";
import { SelectionService } from "../context/selection.js";
import { VocalContextAnalysisService } from "../context/vocal-context.js";
import { SnapshotService } from "../context/snapshot.js";
import { StyleProfileService } from "../domains/analysis/style-profile.js";
import { PipeRelay } from "../host/protocol/transport-pipe.js";
import { VoiceProfileService } from "../domains/voice/voice-profile.js";
import { WorkflowExecutor } from "../execution/workflow.js";
import { ArtifactStore } from "../artifacts/artifact-store.js";
import { PlanExecutionLedger } from "../execution/plan-ledger.js";
import { loadRuntimeHostProfiles, selectRuntimeHostProfile } from "../host/protocol/runtime-host-profile.js";


type JsonRecord = Record<string, unknown>;
type RuntimeHostProfile = { profileId: string; evidenceSha256: string; hostSelector: JsonRecord };
type HostStatus = { state?: unknown; [key: string]: unknown };

function constructJs<T>(
  Constructor: abstract new (...args: never[]) => T,
  ...args: unknown[]
): T {
  const RuntimeConstructor = Constructor as unknown as new (...values: unknown[]) => T;
  return new RuntimeConstructor(...args);
}

export function createServiceContainer(hostProfileDir: string) {
  const bridge = new PipeRelay();
  const hostSession = new HostSession(bridge);
  const runtimeHostProfiles = loadRuntimeHostProfiles(hostProfileDir);
  // ArtifactStore 与 SnapshotStore 分离：artifact 是只读数据，可跨 context 过期后继续读取。
  // 使用进程级 session id 让同一 server 实例内的 tool/resource 共享 artifact。
  const serverSessionId = `sess_${randomUUID()}`;

  const snapshotService = new SnapshotService(hostSession);
  const workflowExecutor = new WorkflowExecutor(hostSession);
  // Plan 执行 ledger：同一个 planRef 至多 commit 一次（§4.3.1）。挂在 ArtifactStore 上，
  // 因为 seal 是"计划开始存在"的唯一时刻，登记放在别处就会漏掉某条封存路径。
  const planLedger = new PlanExecutionLedger();
  const artifactStore = constructJs(ArtifactStore, { planLedger });
  const processingService = new ProcessingService(hostSession, snapshotService);
  const lyricsService = new LyricsService(hostSession, snapshotService);
  const notePatchService = constructJs(NotePatchService, hostSession, snapshotService, {
    artifactStore,
    sessionId: serverSessionId,
  });
  const rangeSnapshotService = constructJs(RangeSnapshotService, hostSession, {
    snapshotService,
    artifactStore,
    sessionId: serverSessionId,
  });
  const parameterCurveService = constructJs(ParameterCurveService, hostSession, {
    snapshotService,
    artifactStore,
    sessionId: serverSessionId,
  });
  const noteStructureService = constructJs(NoteStructureService, hostSession, snapshotService, {
    artifactStore,
    sessionId: serverSessionId,
  });
  const pitchControlPatchService = constructJs(
    PitchControlPatchService,
    hostSession,
    snapshotService,
    { artifactStore, sessionId: serverSessionId }
  );
  const bakeComputedPitchService = new BakeComputedPitchService(
    hostSession,
    snapshotService,
    pitchControlPatchService
  );
  const auditionService = new AuditionService(hostSession);
  const auditionCompareService = new AuditionCompareService(auditionService);
  const voiceProfileService = new VoiceProfileService(hostSession);
  const phraseEditService = new PhraseEditService(hostSession, snapshotService);
  // 纯内存分析服务：与 range snapshot 共享同一 SnapshotStore，不访问宿主。
  const computedPitchCompareService = constructJs(ComputedPitchCompareService, {
    store: snapshotService.store,
  });
  const pitchTechniqueAnalysisService = constructJs(PitchTechniqueAnalysisService, {
    store: snapshotService.store,
    artifactStore,
    sessionId: serverSessionId,
  });
  const pitchCorrectionPlanService = constructJs(PitchCorrectionPlanService, {
    store: snapshotService.store,
    artifactStore,
    sessionId: serverSessionId,
  });
  const expressionPlanService = constructJs(ExpressionPlanService, {
    store: snapshotService.store,
    artifactStore,
    sessionId: serverSessionId,
  });
  const lyricAlignService = constructJs(LyricAlignService, {
    store: snapshotService.store,
    artifactStore,
    sessionId: serverSessionId,
  });
  const phraseAnalysisService = constructJs(PhraseAnalysisService, { store: snapshotService.store });
  const styleProfileService = constructJs(StyleProfileService, { store: snapshotService.store });
  const lyricProsodyService = constructJs(LyricProsodyService, { store: snapshotService.store });
  const quantizePlanService = constructJs(QuantizePlanService, {
    store: snapshotService.store,
    artifactStore,
    sessionId: serverSessionId,
  });
  const harmonyPlanService = constructJs(HarmonyPlanService, {
    store: snapshotService.store,
    artifactStore,
    sessionId: serverSessionId,
  });
  const vocalContextService = constructJs(VocalContextAnalysisService, {
    store: snapshotService.store,
    artifactStore,
    sessionId: serverSessionId,
  });
  const pitchGesturePlanService = constructJs(PitchGesturePlanService, {
    store: snapshotService.store,
    artifactStore,
    sessionId: serverSessionId,
    hostProfileProvider: () => selectProfileForHostStatus(hostSession.getStatus()),
  });
  const selectionService = constructJs(SelectionService, hostSession, { snapshotService });

  function selectProfileForHostStatus(host: HostStatus): RuntimeHostProfile | null {
    return selectRuntimeHostProfile(runtimeHostProfiles, {
      ...host,
      platform: process.platform,
    }) as RuntimeHostProfile | null;
  }

  return {
    bridge,
    hostSession,
    runtimeHostProfiles,
    serverSessionId,
    snapshotService,
    workflowExecutor,
    artifactStore,
    processingService,
    lyricsService,
    notePatchService,
    rangeSnapshotService,
    parameterCurveService,
    noteStructureService,
    pitchControlPatchService,
    bakeComputedPitchService,
    auditionService,
    auditionCompareService,
    voiceProfileService,
    phraseEditService,
    computedPitchCompareService,
    pitchTechniqueAnalysisService,
    pitchCorrectionPlanService,
    expressionPlanService,
    lyricAlignService,
    phraseAnalysisService,
    styleProfileService,
    lyricProsodyService,
    quantizePlanService,
    harmonyPlanService,
    vocalContextService,
    pitchGesturePlanService,
    selectionService,
    selectProfileForHostStatus,
  };
}

export type ServiceContainer = ReturnType<typeof createServiceContainer>;
