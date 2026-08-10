import type { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { Ajv, type ErrorObject } from "ajv";
import { CallToolRequestSchema } from "@modelcontextprotocol/sdk/types.js";

import { apiManifestAvailable, describeApi, getApiClass, searchApi } from "../host/protocol/api-catalog.js";
import { encodeToolError, encodeToolResult } from "./mcp-result-encoder.js";
import { readArtifactOffsetPage } from "../artifacts/artifact-read.js";
import { DESCRIBE_OPERATION_TOOL } from "./compact-facade.js";
import type { ServiceContainer } from "./service-container.js";
import { TOOLS, compactFacade } from "./tool-registry.js";

type JsonRecord = Record<string, unknown>;
type CodedErrorRecord = { code?: unknown; details?: unknown; message?: unknown };

function callJs<T>(callback: (...args: never[]) => T, ...args: unknown[]): T {
  const runtimeCallback = callback as unknown as (...values: unknown[]) => T;
  return runtimeCallback(...args);
}

function errorRecord(error: unknown): CodedErrorRecord {
  return error !== null && typeof error === "object" ? (error as CodedErrorRecord) : {};
}

export function registerMcpDispatch(
  server: Server,
  container: ServiceContainer,
  doctorReport: () => unknown
): void {
  const {
    hostSession,
    artifactStore,
    serverSessionId,
    snapshotService,
    workflowExecutor,
    processingService,
    lyricsService,
    notePatchService,
    rangeSnapshotService,
    computedPitchCompareService,
    pitchTechniqueAnalysisService,
    expressionPlanService,
    pitchCorrectionPlanService,
    lyricAlignService,
    phraseAnalysisService,
    styleProfileService,
    lyricProsodyService,
    quantizePlanService,
    harmonyPlanService,
    vocalContextService,
    selectionService,
    auditionCompareService,
    parameterCurveService,
    phraseEditService,
    noteStructureService,
    pitchControlPatchService,
    pitchGesturePlanService,
    bakeComputedPitchService,
    auditionService,
    voiceProfileService,
  } = container;

  const schemaValidator = new Ajv({ allErrors: true, strict: false, discriminator: true });
  const toolArgumentValidators = new Map(
    TOOLS.map((tool) => [tool.name, schemaValidator.compile(tool.inputSchema)])
  );
  // facade 信封的校验器与业务 schema 分开：facade 只校验 operation/arguments 外壳，
  // 内层 arguments 仍然由上面这份 direct tool validator 校验。
  const facadeArgumentValidators = new Map(
    compactFacade.tools.map((tool) => [tool.name, schemaValidator.compile(tool.inputSchema)])
  );

  server.setRequestHandler(CallToolRequestSchema, async (request) => {
    const requestedName = request.params.name;
    // facade 是唯一 surface；direct tool 名不再可调用，否则 tools/list 与实际可达
    // 集合就会分叉，模型也无从知道哪一套名字才算契约。
    if (!compactFacade.isFacadeTool(requestedName)) {
      return toolError(
        "UNKNOWN_TOOL",
        `tool "${requestedName}" is not exposed; call one of ${compactFacade.toolNames.join(", ")}`
      );
    }

    const facadeArguments = request.params.arguments ?? {};
    const facadeValidator = facadeArgumentValidators.get(requestedName);
    if (!facadeValidator) return toolError("UNKNOWN_TOOL", requestedName);

    // sv_describe 是唯一不套 {operation, arguments} 信封的工具：它直接接受
    // operations 数组，因为 schema discovery 本身不是某个 operation。
    if (requestedName === DESCRIBE_OPERATION_TOOL) {
      if (!facadeValidator(facadeArguments)) {
        return toolError("INVALID_ARGUMENTS", formatSchemaErrors(facadeValidator.errors));
      }
      try {
        return toolResult(compactFacade.describe(facadeArguments.operations as string[]));
      } catch (error) {
        const caught = errorRecord(error);
        return toolError(
          typeof caught.code === "string" ? caught.code : "INTERNAL_ERROR",
          error instanceof Error ? error.message : String(error),
          caught.details
        );
      }
    }

    // facade 只做解析：把 facade 调用翻译成内部 handler 名 + arguments 之后，
    // 后续每一步（normalize、Ajv 校验、dispatch）与内部调用共用同一条路径。
    //
    // 先解析 operation，再校验信封。schema 里的 enum 是给模型的可见清单，
    // 但它对 unknown 与 cross-facade 都只报 INVALID_ARGUMENTS，无法告诉模型
    // 「这个 operation 存在，只是在另一个 facade 上」——先解析才能给出可行动的错误。
    // 缺失或非字符串 operation 属于信封本身的问题，交给下面的 schema 校验。
    let entry;
    if (typeof facadeArguments?.operation === "string") {
      try {
        entry = compactFacade.resolveOperation(requestedName, facadeArguments.operation);
      } catch (error) {
        const caught = errorRecord(error);
        return toolError(
          typeof caught.code === "string" ? caught.code : "INTERNAL_ERROR",
          error instanceof Error ? error.message : String(error),
          caught.details
        );
      }
    }
    if (!facadeValidator(facadeArguments)) {
      return toolError("INVALID_ARGUMENTS", formatSchemaErrors(facadeValidator.errors));
    }
    if (!entry) {
      return toolError("INVALID_ARGUMENTS", "operation must be a string");
    }
    const name = entry.tool;

    const args = normalizeToolArguments(
      name,
      (facadeArguments.arguments ?? {}) as JsonRecord
    );
    const argumentValidator = toolArgumentValidators.get(name);
    if (!argumentValidator) return toolError("UNKNOWN_TOOL", name);
    if (!argumentValidator(args)) {
      return toolError("INVALID_ARGUMENTS", formatSchemaErrors(argumentValidator.errors));
    }
    try {
      let result;
      switch (name) {
        case "sv_root":
          result = await hostSession.roots();
          break;
        case "sv_call":
          result = await hostSession.call({
            handle: args.handle,
            method: args.method,
            args: args.args ?? [],
          });
          break;
        case "sv_index":
          result = await hostSession.index({ handle: args.handle, field: args.field });
          break;
        case "sv_free":
          result = await hostSession.free(args.handle);
          break;
        case "sv_ping":
          result = await hostSession.ping();
          break;
        case "sv_doctor":
          result = doctorReport();
          break;
        case "sv_read_artifact":
          result = readArtifactOffsetPage({
            artifactStore,
            sessionId: serverSessionId,
            artifactId: args.artifactId as string,
            offset: typeof args.offset === "number" ? args.offset : 0,
          });
          break;
        case "sv_release_artifact":
          result = {
            ok: true,
            status: "succeeded",
            artifactId: args.artifactId,
            released: artifactStore.release({
              artifactId: args.artifactId as string,
              sessionId: serverSessionId,
            }),
          };
          break;
        case "sv_search_api":
          if (!apiManifestAvailable) return manifestUnavailableError();
          result = callJs(searchApi, args.query, { limit: args.limit });
          break;
        case "sv_describe":
          if (!apiManifestAvailable) return manifestUnavailableError();
          if (!getApiClass(args.class)) return toolError("UNKNOWN_CLASS", String(args.class));
          result = describeApi(args.class, args.method);
          if (!result) return toolError("UNKNOWN_METHOD", `${args.class}.${String(args.method)}`);
          break;
        case "sv_snapshot":
          result = await snapshotService.snapshot(args);
          break;
        case "sv_run":
          result = await workflowExecutor.run(args);
          break;
        case "sv_wait_for_processing":
          result = await processingService.wait(args);
          break;
        case "sv_set_lyrics":
          result = await lyricsService.setLyrics(args);
          break;
        case "sv_patch_notes":
          result = await notePatchService.patchNotes(args);
          break;
        case "sv_snapshot_range":
          result = await rangeSnapshotService.snapshot(args);
          break;
        case "sv_compare_computed_pitch":
          result = await computedPitchCompareService.compare(args);
          break;
        case "sv_analyze_pitch_techniques":
          result = await pitchTechniqueAnalysisService.analyze(args);
          break;
        case "sv_plan_expression":
          result = await expressionPlanService.plan(args);
          break;
        case "sv_plan_pitch_correction":
          result = await pitchCorrectionPlanService.plan(args);
          break;
        case "sv_align_lyrics":
          result = await lyricAlignService.align(args);
          break;
        case "sv_analyze_phrase":
          result = await phraseAnalysisService.analyze(args);
          break;
        case "sv_style_profile":
          result = await styleProfileService.profile(args);
          break;
        case "sv_validate_lyrics_prosody":
          result = await lyricProsodyService.validate(args);
          break;
        case "sv_quantize_notes":
          result = await quantizePlanService.plan(args);
          break;
        case "sv_generate_harmony":
          result = await harmonyPlanService.plan(args);
          break;
        case "sv_analyze_vocal_context":
          result = await vocalContextService.analyze(args);
          break;
        case "sv_set_selection":
          result = await selectionService.setSelection(args);
          break;
        case "sv_audition_compare":
          result = await auditionCompareService.compare(args);
          break;
        case "sv_get_audition_compare":
          result = await auditionCompareService.get(args);
          break;
        case "sv_stop_audition_compare":
          result = await auditionCompareService.stop(args);
          break;
        case "sv_get_parameter_curve":
          result = await parameterCurveService.getCurve(args);
          break;
        case "sv_patch_parameter_curves":
          result = await parameterCurveService.patchCurves(args);
          break;
        case "sv_edit_phrase":
          result = await phraseEditService.edit(args);
          break;
        case "sv_restructure_notes":
          result = await noteStructureService.restructureNotes(args);
          break;
        case "sv_patch_pitch_controls":
          result = await pitchControlPatchService.patch(args);
          break;
        case "sv_plan_pitch_gesture":
          result = await pitchGesturePlanService.plan(args);
          break;
        case "sv_bake_computed_pitch":
          result = await bakeComputedPitchService.bake(args);
          break;
        case "sv_start_audition":
          result = await auditionService.start(args);
          break;
        case "sv_get_audition":
          result = await auditionService.get(args);
          break;
        case "sv_stop_audition":
          result = await auditionService.stop(args);
          break;
        case "sv_restore_audition":
          result = await auditionService.restore(args);
          break;
        case "sv_get_voice_profile":
          result = await voiceProfileService.getProfile(args);
          break;
        case "sv_clone_track_from_template":
          result = await voiceProfileService.cloneTrackFromTemplate(args);
          break;
      }
      return toolResult(result);
    } catch (error) {
      const caught = errorRecord(error);
      return toolError(
        typeof caught.code === "string" ? caught.code : "INTERNAL_ERROR",
        error instanceof Error ? error.message : String(error),
        caught.details
      );
    }
  });


}

function normalizeToolArguments(name: string, args: JsonRecord): JsonRecord {
  if (
    ![
      "sv_get_parameter_curve",
      "sv_patch_parameter_curves",
      "sv_edit_phrase",
    ].includes(name)
  ) {
    return args;
  }
  return normalizeLegacyRatioPositions(args) as JsonRecord;
}

// v0.3 曾公开 position:{ratio};严格 schema 改用具名字段后继续接受旧请求。
function normalizeLegacyRatioPositions(value: unknown): unknown {
  if (Array.isArray(value)) return value.map(normalizeLegacyRatioPositions);
  if (value === null || typeof value !== "object") return value;
  const record = value as JsonRecord;
  const normalized: JsonRecord = Object.fromEntries(
    Object.entries(record).map(([key, item]) => [key, normalizeLegacyRatioPositions(item)])
  );
  const legacyPosition = record.position;
  if (
    legacyPosition !== null &&
    typeof legacyPosition === "object" &&
    !Array.isArray(legacyPosition) &&
    Object.keys(legacyPosition).length === 1 &&
    Number.isFinite((legacyPosition as JsonRecord).ratio) &&
    normalized.ratio === undefined
  ) {
    normalized.position = "ratio";
    normalized.ratio = (legacyPosition as JsonRecord).ratio;
  }
  return normalized;
}

function formatSchemaErrors(errors: ErrorObject[] | null | undefined = []): string {
  const schemaErrors = errors ?? [];
  return schemaErrors
    .map((error) => {
      const path = error.instancePath || "$";
      if (error.keyword === "additionalProperties") {
        return `${path}: unknown field ${error.params.additionalProperty}`;
      }
      if (error.keyword === "required") {
        return `${path}: missing required field ${error.params.missingProperty}`;
      }
      return `${path}: ${error.message}`;
    })
    .join("; ");
}

function toolResult(result: unknown) {
  return encodeToolResult(result);
}

function toolError(code: string, message: string, details?: unknown) {
  return encodeToolError(code, message, details);
}

function manifestUnavailableError() {
  return toolError(
    "API_MANIFEST_UNAVAILABLE",
    "The parsed SV API manifest is not loaded; run 'npm run parse:sv-api'."
  );
}
