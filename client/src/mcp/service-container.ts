import { randomUUID } from "node:crypto";
import { DirectHostSession } from "../host/direct/direct-session.js";
import { HostSession } from "../host/protocol/host-session.js";
import { AuditionService } from "../domains/audition/audition.js";
import { BakeComputedPitchService } from "../domains/notes/bake-computed-pitch.js";
import { ComputedPitchCompareService } from "../domains/pitch/computed-pitch-compare.js";
import { PitchTechniqueAnalysisService } from "../domains/pitch/pitch-technique-analysis.js";
import { ExpressionPlanService } from "../domains/expression/expression-plan.js";
import { HarmonyPlanService } from "../domains/harmony/harmony-plan.js";
import { LyricAlignService } from "../domains/lyrics/lyric-align.js";
import { LyricProsodyService } from "../domains/lyrics/lyric-prosody.js";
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
import { ArtifactStore } from "../artifacts/artifact-store.js";
import { PlanExecutionLedger } from "../execution/plan-ledger.js";
import { loadRuntimeHostProfiles, selectRuntimeHostProfile } from "../host/protocol/runtime-host-profile.js";


type JsonRecord = Record<string, unknown>;
type RuntimeHostProfile = { profileId: string; evidenceSha256: string; hostSelector: JsonRecord };
type HostStatus = { state?: unknown; [key: string]: unknown };

export function createServiceContainer(hostProfileDir: string) {
  const bridge = new PipeRelay();
  const hostSession = new HostSession(bridge);
  const runtimeHostProfiles = loadRuntimeHostProfiles(hostProfileDir);
  // ArtifactStore 与 SnapshotStore 分离：artifact 是只读数据，可跨 context 过期后继续读取。
  // 使用进程级 session id 让同一 server 实例内的 tool/resource 共享 artifact。
  const serverSessionId = `sess_${randomUUID()}`;

  const snapshotService = new SnapshotService(hostSession);
  // Plan 执行 ledger：同一个 planRef 至多 commit 一次（§4.3.1）。挂在 ArtifactStore 上，
  // 因为 seal 是"计划开始存在"的唯一时刻，登记放在别处就会漏掉某条封存路径。
  const planLedger = new PlanExecutionLedger();
  const artifactStore = new ArtifactStore({ planLedger });
  const processingService = new ProcessingService(hostSession, snapshotService);
  const notePatchService = new NotePatchService(hostSession, snapshotService, {
    artifactStore,
    sessionId: serverSessionId,
  });
  const rangeSnapshotService = new RangeSnapshotService(hostSession, {
    snapshotService,
    artifactStore,
    sessionId: serverSessionId,
  });
  const parameterCurveService = new ParameterCurveService(hostSession, {
    snapshotService,
    artifactStore,
    sessionId: serverSessionId,
  });
  const noteStructureService = new NoteStructureService(hostSession, snapshotService, {
    artifactStore,
    sessionId: serverSessionId,
  });
  const pitchControlPatchService = new PitchControlPatchService(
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
  const voiceProfileService = new VoiceProfileService(hostSession);
  const phraseEditService = new PhraseEditService(hostSession, snapshotService);
  // 纯内存分析服务：与 range snapshot 共享同一 SnapshotStore，不访问宿主。
  const computedPitchCompareService = new ComputedPitchCompareService({
    store: snapshotService.store,
  });
  const pitchTechniqueAnalysisService = new PitchTechniqueAnalysisService({
    store: snapshotService.store,
    artifactStore,
    sessionId: serverSessionId,
  });
  const pitchCorrectionPlanService = new PitchCorrectionPlanService({
    store: snapshotService.store,
    artifactStore,
    sessionId: serverSessionId,
  });
  const expressionPlanService = new ExpressionPlanService({
    store: snapshotService.store,
    artifactStore,
    sessionId: serverSessionId,
  });
  const lyricAlignService = new LyricAlignService({
    store: snapshotService.store,
    artifactStore,
    sessionId: serverSessionId,
  });
  const phraseAnalysisService = new PhraseAnalysisService({ store: snapshotService.store, artifactStore, sessionId: serverSessionId });
  const styleProfileService = new StyleProfileService({ store: snapshotService.store });
  const lyricProsodyService = new LyricProsodyService({ store: snapshotService.store, artifactStore, sessionId: serverSessionId });
  const quantizePlanService = new QuantizePlanService({
    store: snapshotService.store,
    artifactStore,
    sessionId: serverSessionId,
  });
  const harmonyPlanService = new HarmonyPlanService({
    store: snapshotService.store,
    artifactStore,
    sessionId: serverSessionId,
  });
  const vocalContextService = new VocalContextAnalysisService({
    store: snapshotService.store,
    artifactStore,
    sessionId: serverSessionId,
  });
  const pitchGesturePlanService = new PitchGesturePlanService({
    store: snapshotService.store,
    artifactStore,
    sessionId: serverSessionId,
    hostProfileProvider: () => selectProfileForHostStatus(hostSession.getStatus()),
  });
  const selectionService = new SelectionService(hostSession, { snapshotService });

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
    artifactStore,
    processingService,
    notePatchService,
    rangeSnapshotService,
    parameterCurveService,
    noteStructureService,
    pitchControlPatchService,
    bakeComputedPitchService,
    auditionService,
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

export function createDirectServiceContainer(
  hostSession = new DirectHostSession(),
  { now = () => Date.now(), serverSessionId = `sess_${randomUUID()}` }: {
    now?: () => number;
    serverSessionId?: string;
  } = {}
) {
  const snapshotService = new SnapshotService(hostSession, { now });
  const artifactStore = new ArtifactStore({ planLedger: new PlanExecutionLedger() });
  const pitchControlPatchService = new PitchControlPatchService(hostSession, snapshotService, { artifactStore, sessionId: serverSessionId, now });
  return {
    backend: "direct" as const,
    pitchControlPatchService,
    bakeComputedPitchService: new BakeComputedPitchService(hostSession, snapshotService, pitchControlPatchService, { now }),
    notePatchService: new NotePatchService(hostSession, snapshotService, { artifactStore, sessionId: serverSessionId, now }),
    hostSession,
    snapshotService,
    artifactStore,
    serverSessionId,
    rangeSnapshotService: new RangeSnapshotService(hostSession, { snapshotService, artifactStore, sessionId: serverSessionId, now }),
    processingService: new ProcessingService(hostSession, snapshotService, { now }),
  };
}

export type DirectServiceContainer = ReturnType<typeof createDirectServiceContainer>;
