import type { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { ListResourcesRequestSchema, ListResourceTemplatesRequestSchema, ReadResourceRequestSchema } from "@modelcontextprotocol/sdk/types.js";

import { apiManifest, apiManifestAvailable, getApiClass } from "../host/protocol/api-catalog.js";
import { RANGE_CAPTURE_LIMITS, RANGE_PAGE_LIMITS, RANGE_REQUEST_LIMITS } from "../context/musical-range.js";
import { BUILTIN_AUTOMATION_PARAMETERS } from "../domains/pitch/parameter-curve.js";
import { PITCH_CONTROL_LIMITS } from "../domains/pitch/pitch-control.js";
import { FIT_WORKER_NODE_ENGINE } from "../domains/pitch/techniques/fit-worker.js";
import { TECHNIQUE_IR_MODEL_VERSION, TECHNIQUE_IR_SCHEMA_VERSION, TECHNIQUE_IR_TIME_DOMAIN } from "../domains/pitch/techniques/ir.js";
import { musicWorkflowGuideIndex, musicWorkflowGuideRecipe, musicWorkflowGuideRecipeIds } from "./workflow-guide.js";
import { MAX_PROJECT_PAGE_ITEMS } from "../context/snapshot.js";
import { resolvePipePaths } from "../host/protocol/transport-pipe.js";
import { MAX_PIPE_FRAME_BYTES } from "../host/protocol/pipe-frame.js";
import { DEFAULT_ARTIFACT_PAGE_BYTES, MAX_ARTIFACT_DIRECT_READ_BYTES, MAX_ARTIFACT_PAGE_BYTES, MIN_ARTIFACT_PAGE_BYTES, artifactReference, artifactResourceView } from "../artifacts/artifact-store.js";
import { DESCRIBE_OPERATION_TOOL } from "./compact-facade.js";
import { jsonContentHash } from "../contracts/schema-identity.js";
import { terminologyCatalog, terminologyEntry } from "./terminology.js";
import { collectDoctorReport, summarizeHostProfiles } from "../host/protocol/doctor.js";
import type { ServiceContainer } from "./service-container.js";
import { TOOLS, compactFacade, enabledTools } from "./tool-registry.js";

type JsonRecord = Record<string, unknown>;
type CodedErrorRecord = { code?: unknown; details?: unknown; message?: unknown };
type RuntimeHostProfile = { profileId: string; evidenceSha256: string; hostSelector: JsonRecord };
type HostStatus = { state?: unknown; [key: string]: unknown };

type ResourceRuntimeOptions = {
  interfaceVersion: string;
  moduleDir: string;
  hostProfileDir: string;
  container: ServiceContainer;
};

function errorRecord(error: unknown): CodedErrorRecord {
  return error !== null && typeof error === "object" ? (error as CodedErrorRecord) : {};
}

export function registerMcpResources(
  server: Server,
  options: ResourceRuntimeOptions
): { doctorReport: () => unknown } {
  const INTERFACE_VERSION = options.interfaceVersion;
  const moduleDir = options.moduleDir;
  const HOST_PROFILE_DIR = options.hostProfileDir;
  const {
    bridge,
    hostSession,
    runtimeHostProfiles,
    serverSessionId,
    snapshotService,
    artifactStore,
    selectProfileForHostStatus,
  } = options.container;

  server.setRequestHandler(ListResourcesRequestSchema, async () => ({
    resources: [
      {
        uri: "svapi://manifest",
        name: "Synthesizer V official API manifest",
        description: "The complete API catalog parsed from the local official documentation mirror.",
        mimeType: "application/json",
      },
      {
        uri: "svcopilot://capabilities",
        name: "SV Copilot runtime capabilities",
        description: "Connection state, limits, workflow features, and explicit host capability gaps.",
        mimeType: "application/json",
      },
      {
        uri: "svcopilot://terminology",
        name: "SV Copilot terminology",
        description: "Plain-language titles and descriptions for stable machine codes.",
        mimeType: "application/json",
      },
      {
        uri: "svcopilot://guide/music-workflows",
        name: "SV Copilot music workflow guide",
        description:
          "Recipe index for combining the tools into safe musical workflows: what to capture, which planner to call, how to commit, which errors are retryable, and where a human must judge. Read svcopilot://guide/music-workflows/{recipe} for full steps.",
        mimeType: "application/json",
      },
      {
        uri: "svcopilot://operations",
        name: "SV Copilot compact operation catalog",
        description:
          "Facade-to-operation routing with stable schemaHash cache identities. Call sv_describe only for an operation whose hash is not cached.",
        mimeType: "application/json",
      },
      {
        uri: "svcopilot://schemas/music-workflow",
        name: "SV Copilot music workflow schema index",
        description:
          "Small index of per-tool schemas for composite music tools whose nested fields may be collapsed by MCP clients.",
        mimeType: "application/json",
      },
      // 从 WORKFLOW_SCHEMA_TOOL_NAMES 派生，不手抄工具名（见该常量的注释）。
      ...[...WORKFLOW_SCHEMAS.keys()].map((name) => ({
        uri: `svcopilot://schemas/${name}`,
        name: `${name} input schema`,
        description: `Exact JSON input schema used to validate ${name}.`,
        mimeType: "application/json",
      })),
      {
        uri: "svcopilot://artifacts",
        name: "SV Copilot immutable artifact store",
        description:
          "Read-only container for large results and sealed plans. Detail descriptors provide an exact short sv_artifact(read) handoff; hash-bound resource URIs remain available for compatibility.",
        mimeType: "application/json",
      },
    ],
  }));

  server.setRequestHandler(ListResourceTemplatesRequestSchema, async () => ({
    resourceTemplates: [
      {
        uriTemplate: "svapi://class/{class}",
        name: "Synthesizer V API class",
        description: "One API class and all documented methods, indexed by exact official class name.",
        mimeType: "application/json",
      },
      {
        uriTemplate: "svcopilot://guide/music-workflows/{recipe}",
        name: "SV Copilot music workflow recipe",
        description:
          "One workflow recipe with full steps, minimal request templates, acceptable and non-retryable states, human gates, and capability-blocked branches.",
        mimeType: "application/json",
      },
      {
        uriTemplate: "svcopilot://schemas/{tool}",
        name: "SV Copilot tool input schema",
        description: "Exact runtime input schema for a supported composite music tool.",
        mimeType: "application/json",
      },
      {
        uriTemplate: "svcopilot://artifacts/{artifactId}/{contentHash}",
        name: "SV Copilot artifact",
        description: "Compatibility resource for an immutable artifact descriptor or inline payload.",
        mimeType: "application/json",
      },
      {
        uriTemplate: "svcopilot://artifacts/{artifactId}/{contentHash}/pages/{cursor}",
        name: "SV Copilot artifact page",
        description: "Compatibility cursor page; new clients should use sv_artifact(read) with artifactId and nextOffset.",
        mimeType: "application/json",
      },
    ],
  }));

  server.setRequestHandler(ReadResourceRequestSchema, async (request) => {
    const payload = readResourceWithCodedMessage(request.params.uri);
    return {
      contents: [
        {
          uri: request.params.uri,
          mimeType: "application/json",
          text: serializeResource(request.params.uri, payload),
        },
      ],
    };
  });

  // resources/read 与 tools/call 的错误通道不对称，这个包装就是为了补上这个差别。
  //
  // 工具调用的失败经 encodeToolError 返回，`error.code` 是结构化字段，客户端直接读它。
  // 而 resources/read 的失败是**抛出**的：SDK 只把它转成 JSON-RPC `{code: -32603,
  // message}`，那个数字 code 恒为 InternalError，没有任何位置承载我们的语义 code。
  // 因此 ARTIFACT_NOT_FOUND 与 ARTIFACT_EXPIRED 在这条路径上会退化成同一个错误——
  // 而这两者的正确下一步完全不同（重新捕获 vs 换 artifact）。
  //
  // 所以只在这一条边界把 code 前缀进 message。这不是恢复旧的 `[CODE] ` 全局前缀：
  // codedError 仍然只写 error.code，前缀在此处按需合成，因此 tools/call 的响应
  // 不会因为它而把同一个 code 说两遍。
  function readResourceWithCodedMessage(uri: string): unknown {
    try {
      return readResource(uri);
    } catch (error) {
      const caught = errorRecord(error);
      if (typeof caught.code === "string" && error instanceof Error) {
        if (!error.message.startsWith(`[${caught.code}]`)) {
          error.message = `[${caught.code}] ${error.message}`;
        }
      }
      throw error;
    }
  }

  function readResource(uri: string): unknown {
    let parsed;
    try {
      parsed = new URL(uri);
    } catch {
      throw new Error(`Invalid resource URI: ${uri}`);
    }
    if (parsed.protocol === "svcopilot:" && parsed.hostname === "capabilities") {
      return capabilities();
    }
    if (parsed.protocol === "svcopilot:" && parsed.hostname === "terminology") {
      return terminologyCatalog();
    }
    // 指南：目录页与单 recipe 页共用一个 hostname，用 pathname 区分。
    if (parsed.protocol === "svcopilot:" && parsed.hostname === "guide") {
      const segments = parsed.pathname.replace(/^\//, "").split("/");
      if (segments[0] !== "music-workflows" || segments.length > 2) {
        throw new Error(`Unsupported resource URI: ${uri}`);
      }
      if (segments.length === 1) return musicWorkflowGuideIndex(INTERFACE_VERSION);
      const recipeId = decodeURIComponent(segments[1]);
      const recipe = musicWorkflowGuideRecipe(recipeId, INTERFACE_VERSION);
      if (!recipe) {
        throw new Error(
          `Unknown workflow recipe: ${recipeId}; available: ${musicWorkflowGuideRecipeIds().join(", ")}`
        );
      }
      return recipe;
    }
    if (parsed.protocol === "svcopilot:" && parsed.hostname === "operations") {
      return compactFacade.catalog(INTERFACE_VERSION);
    }
    if (
      parsed.protocol === "svcopilot:" &&
      parsed.hostname === "schemas" &&
      parsed.pathname === "/music-workflow"
    ) {
      return musicWorkflowSchemaIndex();
    }
    if (parsed.protocol === "svcopilot:" && parsed.hostname === "schemas") {
      const toolName = decodeURIComponent(parsed.pathname.replace(/^\//, ""));
      return toolInputSchema(toolName);
    }
    if (parsed.protocol === "svcopilot:" && parsed.hostname === "artifacts") {
      return readArtifactResource(parsed, uri);
    }
    if (parsed.protocol !== "svapi:") throw new Error(`Unsupported resource URI: ${uri}`);
    if (parsed.hostname === "manifest" && (parsed.pathname === "" || parsed.pathname === "/")) {
      return apiManifest;
    }
    if (parsed.hostname === "class") {
      if (!apiManifestAvailable) throw new Error("API_MANIFEST_UNAVAILABLE");
      const className = decodeURIComponent(parsed.pathname.replace(/^\//, ""));
      if (!className || className.includes("/")) throw new Error(`Invalid API class resource: ${uri}`);
      const apiClass = getApiClass(className);
      if (!apiClass) throw new Error(`Unknown API class: ${className}`);
      return {
        schemaVersion: apiManifest.schemaVersion,
        generatedAt: apiManifest.generatedAt,
        sourceMirror: apiManifest.sourceMirror,
        class: apiClass,
      };
    }
    throw new Error(`Unsupported resource URI: ${uri}`);
  }

  function readArtifactResource(parsed: URL, uri: string): unknown {
    const rawPath = parsed.pathname.replace(/^\/+|\/+$/g, "");
    if (!rawPath) {
      // 返回当前 store 元数据摘要，不暴露 payload。
      return {
        schemaVersion: INTERFACE_VERSION,
        sessionId: serverSessionId,
        artifactCount: artifactStore.entries.size,
        totalBytes: artifactStore.totalBytes,
      };
    }
    const segments = rawPath.split("/").map((segment) => decodeURIComponent(segment));
    const [artifactId, contentHash] = segments;
    const isPage = segments.length === 4 && segments[2] === "pages";
    if (
      !artifactId ||
      !contentHash ||
      (!isPage && segments.length !== 2) ||
      (isPage && !segments[3])
    ) {
      throw new Error(`Invalid artifact resource URI: ${uri}`);
    }
    if (isPage) {
      const unknownQueryFields = [...parsed.searchParams.keys()].filter(
        (field) => field !== "byteBudget"
      );
      if (unknownQueryFields.length > 0) {
        throw new Error(`Invalid artifact page query: ${unknownQueryFields.join(", ")}`);
      }
      const byteBudgetText = parsed.searchParams.get("byteBudget");
      const byteBudget =
        byteBudgetText === null ? DEFAULT_ARTIFACT_PAGE_BYTES : Number(byteBudgetText);
      if (
        !Number.isSafeInteger(byteBudget) ||
        byteBudget < MIN_ARTIFACT_PAGE_BYTES ||
        byteBudget > MAX_ARTIFACT_PAGE_BYTES
      ) {
        throw new Error(
          `artifact page byteBudget must be ${MIN_ARTIFACT_PAGE_BYTES}-${MAX_ARTIFACT_PAGE_BYTES}`
        );
      }
      const result = artifactStore.readPage({
        artifactId,
        expectedContentHash: contentHash,
        sessionId: serverSessionId,
        cursor: segments[3],
        byteBudget,
      });
      const reference = artifactReference(result.artifact);
      return {
        artifact: reference,
        page: {
          ...result.page,
          nextPageUri: result.page.cursor
            ? `${reference.resourceUri}/pages/${encodeURIComponent(
                result.page.cursor
              )}?byteBudget=${byteBudget}`
            : null,
        },
      };
    }
    const artifact = artifactStore.resolve({
      artifactId,
      expectedContentHash: contentHash,
      sessionId: serverSessionId,
    });
    return artifactResourceView(artifact);
  }

  function capabilities() {
    return {
      interfaceVersion: INTERFACE_VERSION,
      connection: hostSession.getStatus(),
      manifest: {
        available: apiManifestAvailable,
        generatedAt: apiManifest.generatedAt,
      },
      pitchTechniques: {
        releaseStatus: "mvp",
        model: {
          schemaVersion: TECHNIQUE_IR_SCHEMA_VERSION,
          modelVersion: TECHNIQUE_IR_MODEL_VERSION,
          timeDomain: TECHNIQUE_IR_TIME_DOMAIN,
        },
        solver: FIT_WORKER_NODE_ENGINE,
        compiler: {
          name: "pitch-delta",
          version: "1",
        },
        operations: {
          plan: "sv_plan_pitch_gesture",
          analyze: "sv_analyze_pitch_techniques",
          correctOnce: "sv_plan_pitch_correction",
          apply: "sv_patch_parameter_curves",
        },
        supportedTechniques: [
          "richards_transition",
          "linear_transition",
          "overshoot",
          "preparation",
          "explicit_pitch_delta_vibrato",
          "host_envelope_vibrato",
        ],
        units: {
          techniqueTime: "seconds",
          vibratoRate: "hertz",
          gesturePitch: "semitone",
          automationPitch: "cent",
          hostTime: "blick",
        },
        writeSurfaces: {
          pitchDelta: "enabled_primary",
          vibratoEnv: "enabled_auxiliary",
          PitchControlCurve: "capability_gated",
        },
        capabilityGates: {
          PitchControlCurve: {
            status: "disabled",
            reasonCode: "PITCH_CONTROL_CURVE_HOST_SEMANTICS_INCOMPLETE",
            explanation: terminologyEntry("PITCH_CONTROL_CURVE_HOST_SEMANTICS_INCOMPLETE").description,
            evidence: [
              { id: "H3a", status: "unknown" },
              { id: "H3b", status: "partially_observed" },
            ],
          },
          boundedClosedLoop: {
            status: "disabled",
            reasonCode: "BOUNDED_CLOSED_LOOP_SAFETY_GATES_DISABLED",
            explanation: terminologyEntry("BOUNDED_CLOSED_LOOP_SAFETY_GATES_DISABLED").description,
          },
        },
        acceptedHostProfiles: runtimeHostProfiles.map((profile) => ({
          profileId: profile.profileId,
          hostSelector: profile.hostSelector,
        })),
        perception: "human_only",
      },
      limits: {
        maxFrameBytes: MAX_PIPE_FRAME_BYTES,
        maxQueuedCalls: 64,
        maxWorkflowSteps: 128,
        maxSnapshotPageSize: 200,
        maxProjectPageItems: MAX_PROJECT_PAGE_ITEMS,
        projectPageUnit: "traversalItems",
        rangeCapture: RANGE_CAPTURE_LIMITS,
        rangeRequest: RANGE_REQUEST_LIMITS,
        rangePage: RANGE_PAGE_LIMITS,
        pitchControl: PITCH_CONTROL_LIMITS,
        snapshotContextTtlMs: snapshotService.store.ttlMs,
        artifacts: {
          ...artifactStore.quotas,
          activeEntries: artifactStore.entries.size,
          activeBytes: artifactStore.totalBytes,
          cursorIntegrity: "hmac-sha256",
          sessionScoped: true,
        },
        singleInFlight: true,
      },
      interfaces: {
        raw: ["sv_root", "sv_call", "sv_index", "sv_free"],
        workflow: ["sv_snapshot", "sv_snapshot_range", "sv_run", "sv_wait_for_processing"],
        music: [
          "sv_set_lyrics",
          "sv_patch_notes",
          "sv_restructure_notes",
          "sv_get_parameter_curve",
          "sv_patch_parameter_curves",
          "sv_patch_pitch_controls",
          "sv_plan_pitch_correction",
          "sv_plan_pitch_gesture",
          "sv_bake_computed_pitch",
          "sv_edit_phrase",
          "sv_compare_computed_pitch",
          "sv_analyze_pitch_techniques",
          "sv_plan_expression",
          "sv_align_lyrics",
          "sv_analyze_phrase",
          "sv_style_profile",
          "sv_validate_lyrics_prosody",
          "sv_quantize_notes",
          "sv_generate_harmony",
          "sv_analyze_vocal_context",
        ],
        audition: [
          "sv_start_audition",
          "sv_get_audition",
          "sv_stop_audition",
          "sv_restore_audition",
          "sv_audition_compare",
          "sv_get_audition_compare",
          "sv_stop_audition_compare",
        ],
        voice: ["sv_get_voice_profile", "sv_clone_track_from_template"],
        editorState: ["sv_set_selection"],
        artifact: {
          index: "svcopilot://artifacts",
          preferredRead: { tool: "sv_artifact", operation: "read" },
          resourceTemplate: "svcopilot://artifacts/{artifactId}/{contentHash}",
          pageTemplate: "svcopilot://artifacts/{artifactId}/{contentHash}/pages/{cursor}",
          releaseTool: "sv_release_artifact",
          pageBytes: {
            default: DEFAULT_ARTIFACT_PAGE_BYTES,
            minimum: MIN_ARTIFACT_PAGE_BYTES,
            maximum: MAX_ARTIFACT_PAGE_BYTES,
          },
          directReadMaxBytes: MAX_ARTIFACT_DIRECT_READ_BYTES,
        },
        // facade 是唯一 surface，没有 profile 可选：facade 只做 operation 路由，
        // 前置条件、事务语义和失败模型与内部 handler 完全一致。
        surface: {
          facades: compactFacade.toolNames,
          operations: compactFacade.operationCount,
          describeTool: DESCRIBE_OPERATION_TOOL,
          catalog: "svcopilot://operations",
        },
        typedResultFormat: "typed-v2",
        guide: {
          musicWorkflows: "svcopilot://guide/music-workflows",
          recipeTemplate: "svcopilot://guide/music-workflows/{recipe}",
          recipes: musicWorkflowGuideRecipeIds(),
        },
        schemas: {
          musicWorkflowIndex: "svcopilot://schemas/music-workflow",
          toolTemplate: "svcopilot://schemas/{tool}",
          cacheIdentity: "schemaHash",
        },
        terminology: "svcopilot://terminology",
      },
      // context 兼容矩阵：哪些工具接受哪种 contextId。range context 由 sv_snapshot_range 签发。
      contextCompatibility: {
        producers: {
          sv_snapshot: ["selection", "group", "project"],
          sv_snapshot_range: ["range"],
        },
        consumers: {
          sv_set_lyrics: ["selection", "group"],
          sv_patch_notes: ["selection", "group", "range"],
          sv_restructure_notes: ["selection", "group", "range"],
          sv_wait_for_processing: ["selection", "group", "range"],
          sv_get_parameter_curve: ["range", "direct_target"],
          sv_patch_parameter_curves: ["range", "direct_target"],
          sv_patch_pitch_controls: ["range"],
          sv_edit_phrase: ["range"],
          sv_compare_computed_pitch: ["range"],
          sv_analyze_pitch_techniques: ["range"],
          sv_plan_expression: ["range"],
          sv_plan_pitch_correction: ["range"],
          sv_plan_pitch_gesture: ["range"],
          sv_bake_computed_pitch: ["range"],
          sv_align_lyrics: ["range"],
          sv_analyze_phrase: ["range"],
          sv_style_profile: ["range"],
          sv_validate_lyrics_prosody: ["range"],
          sv_quantize_notes: ["range"],
          sv_generate_harmony: ["range"],
          sv_analyze_vocal_context: ["range"],
        },
        rangeSharedTargetConfirmation: [
          "sv_patch_notes",
          "sv_restructure_notes",
          "sv_patch_parameter_curves",
          "sv_patch_pitch_controls",
          "sv_bake_computed_pitch",
          "sv_edit_phrase",
        ],
      },
      knownLimits: {
        snapshotConsistency: "best-effort",
        genericRollback: false,
        nativeMutationReturnValues:
          "Host-native booleans are preserved and may not describe whether state changed; use read-back assertions or high-level tools.",
        singer: {
          installedCatalogObservable: false,
          activeIdentityObservable: false,
          assignmentObservable: false,
        },
        audioRendering: {
          status: "capability_blocked",
          reason: "official_script_api_has_no_audio_bytes_or_offline_render_primitive",
          uiAutomationFallback: false,
        },
        automationParameters: {
          builtIn: BUILTIN_AUTOMATION_PARAMETERS,
          caseSensitive: false,
          vocalModes: "dynamic_from_target_voice",
        },
      },
    };
  }

  // Doctor 只读采集：不连接宿主、不写盘，宿主未连接时如实报当前状态。
  function doctorReport() {
    const host = hostSession.getStatus();
    const profile = selectProfileForHostStatus(host);
    return collectDoctorReport({
      interfaceVersion: INTERFACE_VERSION,
      moduleDir,
      protoVersion: bridge.proto,
      pipePaths: resolvePipePaths(),
      host,
      manifest: {
        available: apiManifestAvailable,
        generatedAt: apiManifest.generatedAt,
        schemaVersion: apiManifest.schemaVersion ?? null,
      },
      // profile 列表与运行时选择共享目录；不精确匹配时 planner 仍保持 fail-closed。
      surface: {
        facades: compactFacade.toolNames,
        facadeCount: enabledTools.length,
        operationCount: compactFacade.operationCount,
      },
      stores: {
        artifacts: {
          entries: artifactStore.entries.size,
          bytes: artifactStore.totalBytes,
        },
        // accountedBytes 是逻辑驻留字节，不是 V8 heap 实测值；evictions 让配额
        // 生效与否可观测，而不是只能看条数。
        snapshotContexts: snapshotService.store.stats(),
      },
      hostProfiles: summarizeHostProfiles(HOST_PROFILE_DIR),
      runtimeHostProfile: summarizeRuntimeHostProfile(profile, host),
    });
  }

  function summarizeRuntimeHostProfile(
    profile: RuntimeHostProfile | null,
    host: HostStatus
  ) {
    if (profile) {
      return {
        status: "matched",
        profileId: profile.profileId,
        evidenceSha256: profile.evidenceSha256,
      };
    }
    return {
      status: host.state === "attached" ? "unmatched" : "not_evaluated",
      profileId: null,
      evidenceSha256: null,
    };
  }

  // 逐 tool schema resource 的可达集合，三处消费者的唯一来源：ListResources 的公布
  // 清单、svcopilot://schemas/music-workflow 索引、以及单 tool 资源的可达白名单。
  // 抄成多份后，往其中一份加名字就会公布一个另两份不认识、一读就报错的 URI。
  //
  // 数组顺序即 surface 顺序（索引资源按它逐项返回），因此这里是有序的清单而不是 Set。
  //
  // schemaHash 在启动时算一次并留着：inputSchema 在 dedupeSchema 之后不再变，
  // 而每次 readResource 重新 stringify + sha256 整份 schema（最大约 18 KiB）是纯浪费。
  const WORKFLOW_SCHEMA_TOOL_NAMES = [
    "sv_align_lyrics",
    "sv_analyze_phrase",
    "sv_analyze_pitch_techniques",
    "sv_analyze_vocal_context",
    "sv_bake_computed_pitch",
    "sv_compare_computed_pitch",
    "sv_edit_phrase",
    "sv_generate_harmony",
    "sv_patch_parameter_curves",
    "sv_patch_pitch_controls",
    "sv_plan_expression",
    "sv_plan_pitch_correction",
    "sv_plan_pitch_gesture",
    "sv_quantize_notes",
    "sv_style_profile",
    "sv_validate_lyrics_prosody",
  ];

  const WORKFLOW_SCHEMAS = new Map(
    WORKFLOW_SCHEMA_TOOL_NAMES.map((name) => {
      const tool = TOOLS.find((candidate) => candidate.name === name);
      if (!tool) throw new Error(`workflow schema list references unknown tool "${name}"`);
      return [name, { inputSchema: tool.inputSchema, schemaHash: jsonContentHash(tool.inputSchema) }];
    })
  );

  function musicWorkflowSchemaIndex() {
    return {
      schemaVersion: INTERFACE_VERSION,
      description:
        "Read one per-tool resource to avoid client truncation of a combined schema payload.",
      tools: [...WORKFLOW_SCHEMAS.entries()].map(([name, { schemaHash }]) => ({
        name,
        uri: `svcopilot://schemas/${name}`,
        schemaHash,
      })),
    };
  }

  function toolInputSchema(name: string) {
    const entry = WORKFLOW_SCHEMAS.get(name);
    if (!entry) throw new Error(`Unsupported workflow schema: ${name}`);
    return {
      schemaVersion: INTERFACE_VERSION,
      tool: name,
      schemaHash: entry.schemaHash,
      inputSchema: entry.inputSchema,
    };
  }

  function serializeResource(_uri: string, payload: unknown): string | undefined {
    // resource 与 tool result 一律紧凑编码，避免 pretty-print 抵消 artifact/dense 的传输收益。
    return JSON.stringify(payload);
  }

  return { doctorReport };
}
