import type { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { Ajv, type ErrorObject } from "ajv";
import { CallToolRequestSchema } from "@modelcontextprotocol/sdk/types.js";

import { apiManifestAvailable, describeApi, getApiClass, searchApi } from "../host/protocol/api-catalog.js";
import { codedError } from "../foundation/coded-error.js";
import { encodeToolError, encodeToolResult } from "./mcp-result-encoder.js";
import { readArtifactOffsetPage } from "../artifacts/artifact-read.js";
import { DESCRIBE_OPERATION_TOOL } from "./compact-facade.js";
import type { ServiceContainer } from "./service-container.js";
import { TOOLS, compactFacade } from "./tool-registry.js";

type JsonRecord = Record<string, unknown>;
type CodedErrorRecord = { code?: unknown; details?: unknown; message?: unknown };
type ToolHandler = (args: JsonRecord) => unknown | Promise<unknown>;

function errorRecord(error: unknown): CodedErrorRecord {
  return error !== null && typeof error === "object" ? (error as CodedErrorRecord) : {};
}

function caughtToolError(error: unknown) {
  const caught = errorRecord(error);
  return toolError(
    typeof caught.code === "string" ? caught.code : "INTERNAL_ERROR",
    error instanceof Error ? error.message : String(error),
    caught.details
  );
}

export function createToolHandlers(
  container: ServiceContainer,
  doctorReport: () => unknown
): ReadonlyMap<string, ToolHandler> {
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
  const toolHandlers = new Map<string, ToolHandler>([
    ["sv_root", () => hostSession.roots()],
    ["sv_call", (args) => hostSession.call({
      handle: args.handle,
      method: args.method,
      args: args.args ?? [],
    })],
    ["sv_index", (args) => hostSession.index({ handle: args.handle, field: args.field })],
    ["sv_free", (args) => hostSession.free(args.handle)],
    ["sv_ping", () => hostSession.ping()],
    ["sv_doctor", () => doctorReport()],
    ["sv_read_artifact", (args) => readArtifactOffsetPage({
      artifactStore,
      sessionId: serverSessionId,
      artifactId: args.artifactId as string,
      offset: typeof args.offset === "number" ? args.offset : 0,
    })],
    ["sv_release_artifact", (args) => ({
      ok: true,
      status: "succeeded",
      artifactId: args.artifactId,
      released: artifactStore.release({
        artifactId: args.artifactId as string,
        sessionId: serverSessionId,
      }),
    })],
    ["sv_search_api", (args) => searchApi(args.query, { limit: args.limit })],
    ["sv_describe", (args) => describeApi(args.class, args.method)],
    ["sv_snapshot", (args) => snapshotService.snapshot(args)],
    ["sv_run", (args) => workflowExecutor.run(args)],
    ["sv_wait_for_processing", (args) => processingService.wait(args)],
    ["sv_set_lyrics", (args) => lyricsService.setLyrics(args)],
    ["sv_patch_notes", (args) => notePatchService.patchNotes(args)],
    ["sv_snapshot_range", (args) => rangeSnapshotService.snapshot(args)],
    ["sv_compare_computed_pitch", (args) => computedPitchCompareService.compare(args)],
    ["sv_analyze_pitch_techniques", (args) => pitchTechniqueAnalysisService.analyze(args)],
    ["sv_plan_expression", (args) => expressionPlanService.plan(args)],
    ["sv_plan_pitch_correction", (args) => pitchCorrectionPlanService.plan(args)],
    ["sv_align_lyrics", (args) => lyricAlignService.align(args)],
    ["sv_analyze_phrase", (args) => phraseAnalysisService.analyze(args)],
    ["sv_style_profile", (args) => styleProfileService.profile(args)],
    ["sv_validate_lyrics_prosody", (args) => lyricProsodyService.validate(args)],
    ["sv_quantize_notes", (args) => quantizePlanService.plan(args)],
    ["sv_generate_harmony", (args) => harmonyPlanService.plan(args)],
    ["sv_analyze_vocal_context", (args) => vocalContextService.analyze(args)],
    ["sv_set_selection", (args) => selectionService.setSelection(args)],
    ["sv_audition_compare", (args) => auditionCompareService.compare(args)],
    ["sv_get_audition_compare", (args) => auditionCompareService.get(args)],
    ["sv_stop_audition_compare", (args) => auditionCompareService.stop(args)],
    ["sv_get_parameter_curve", (args) => parameterCurveService.getCurve(args)],
    ["sv_patch_parameter_curves", (args) => parameterCurveService.patchCurves(args)],
    ["sv_edit_phrase", (args) => phraseEditService.edit(args)],
    ["sv_restructure_notes", (args) => noteStructureService.restructureNotes(args)],
    ["sv_patch_pitch_controls", (args) => pitchControlPatchService.patch(args)],
    ["sv_plan_pitch_gesture", (args) => pitchGesturePlanService.plan(args)],
    ["sv_bake_computed_pitch", (args) => bakeComputedPitchService.bake(args)],
    ["sv_start_audition", (args) => auditionService.start(args)],
    ["sv_get_audition", (args) => auditionService.get(args)],
    ["sv_stop_audition", (args) => auditionService.stop(args)],
    ["sv_restore_audition", (args) => auditionService.restore(args)],
    ["sv_get_voice_profile", (args) => voiceProfileService.getProfile(args)],
    ["sv_clone_track_from_template", (args) => voiceProfileService.cloneTrackFromTemplate(args)],
  ]);
  assertToolHandlerCoverage(toolHandlers);
  return toolHandlers;
}

export function registerMcpDispatch(
  server: Server,
  container: ServiceContainer,
  doctorReport: () => unknown
): void {
  const toolHandlers = createToolHandlers(container, doctorReport);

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
        return caughtToolError(error);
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
        return caughtToolError(error);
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
      if (
        (name === "sv_search_api" || name === "sv_describe") &&
        !apiManifestAvailable
      ) {
        return manifestUnavailableError();
      }
      if (name === "sv_describe" && !getApiClass(args.class)) {
        return toolError("UNKNOWN_CLASS", String(args.class));
      }
      const result = await toolHandlers.get(name)!(args);
      if (name === "sv_describe" && !result) {
        return toolError("UNKNOWN_METHOD", `${args.class}.${String(args.method)}`);
      }
      return toolResult(result);
    } catch (error) {
      return caughtToolError(error);
    }
  });

}

function assertToolHandlerCoverage(handlers: ReadonlyMap<string, ToolHandler>): void {
  const tools = new Set(TOOLS.map((tool) => tool.name));
  const missing = [...tools].filter((name) => !handlers.has(name));
  const stale = [...handlers.keys()].filter((name) => !tools.has(name));
  if (missing.length > 0 || stale.length > 0) {
    // codedError 而非裸 Error：这条不变量在 registerMcpDispatch 里检查，而后者在
    // stdio transport 连上之前就跑完了。真炸的时候进程直接退出，客户端只看到握手
    // 中途断开——把 code 带上，至少 stderr 与任何包装它的调用方拿到的是同一套
    // 结构化归属，和这条路径上其他所有错误一致。
    throw codedError(
      "MCP_DISPATCH_HANDLER_MISMATCH",
      `MCP dispatch handler mismatch; missing: ${missing.join(", ") || "none"}; ` +
        `stale: ${stale.join(", ") || "none"}`,
      { missing, stale }
    );
  }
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
