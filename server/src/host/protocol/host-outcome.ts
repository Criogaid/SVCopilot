// 「宿主写入结果是否不确定」的唯一判定。
//
// 这是安全语义，不是普通工具函数：AGENTS.md 规定 outcome_unknown 的写入绝不可自动
// 重试。此前有 9 份同名实现分成 3 个变体，同一个错误在不同写面得到不同结论。
//
// PIPE 的旧规则以结构化 code 为先，只有无 code 的旧错误才回退到正则。
// 直连另外结合调用意图、传输阶段和经过验证的执行标记。
//
// 为什么"有 code 就到此为止"是安全的：host-session._bridgeCall 让每一个宿主错误都
// 经过 classifyHostError，而它总会附 code（兜底 HOST_CALL_FAILED）。所以正则对宿主
// 错误几乎不可达，只服务于非 bridge 来源的旧抛出物。反过来，让正则在有 code 时仍能
// 改判，会把 HOST_CALL_FAILED("note detached from group") 这类确定失败误判为不确定，
// 从而把一次本可安全重试的失败锁成不可重试。
//
// 正则沿用 phrase-edit.js 的收紧版本而非宽松版：它要求 "SynthV bridge detached" 或
// "host detached" 这样的桥接主语，并用 \bEOF\b 词边界，因此不会被业务文案里的
// "detached" / "EOFMARKER" 劫持。真值表逐格记录了这些差异。

const UNKNOWN_OUTCOME_CODES = new Set(["HOST_TIMEOUT", "HOST_DETACHED", "HOST_RESPONSE_UNCERTAIN"]);

/**
 * 旧 Bridge 兼容层：仅用于完全没有结构化 code 的抛出物。
 * 要求桥接主语与词边界，避免被业务文案误伤。
 */
const LEGACY_UNKNOWN_OUTCOME_PATTERN =
  /Timeout waiting for (?:SynthV|host)|SynthV bridge detached|host (?:is )?detached|disconnected|\bEOF\b/i;

/**
 * 判断一次已发出的宿主调用，其写入结果是否无法确定。
 *
 * @param {unknown} error - 捕获到的抛出物（可能不是 Error）。
 * @returns {boolean} true 表示宿主是否落盘不可知，调用方必须按 outcome_unknown 处理
 *   且绝不可自动重试。
 */
export function isUnknownHostOutcomeError(error: unknown): boolean {
  if (error instanceof DirectHostError && error.intent === "read") return false;
  if (
    error !== null &&
    typeof error === "object" &&
    "code" in error &&
    typeof error.code === "string"
  ) {
    return UNKNOWN_OUTCOME_CODES.has(error.code);
  }
  return LEGACY_UNKNOWN_OUTCOME_PATTERN.test(
    error instanceof Error ? error.message : String(error)
  );
}

export type DirectIntent = "read" | "write";
export type DirectTool = "sv_host_info" | "sv_eval";
export type DirectMethod = "initialize" | "tools/list" | "tools/call" | "ping";

export type DirectFailure =
  | { kind: "before-connect" | "timeout" | "detached" | "response"; detail: string }
  | { kind: "http"; status: number }
  | { kind: "rpc"; method: DirectMethod; code: number; detail: string }
  | { kind: "tool"; tool: DirectTool; luaExecuted: boolean; detail: string }
  | { kind: "local"; code: "INVALID_ARGUMENTS" | "FRAME_TOO_LARGE" | "STALE_CONTEXT"
      | "HOST_BUILD_UNSUPPORTED" | "UNSUPPORTED_HOST_CAPABILITY" | "HOST_UNAVAILABLE"; detail: string };

function directErrorCode(failure: DirectFailure, intent: DirectIntent): string {
  switch (failure.kind) {
    case "local": return failure.code;
    case "before-connect": return "HOST_UNAVAILABLE";
    case "timeout": return "HOST_TIMEOUT";
    case "detached": return "HOST_DETACHED";
    case "response": return "HOST_RESPONSE_UNCERTAIN";
    case "http": return failure.status === 413 ? "FRAME_TOO_LARGE" : "HOST_RESPONSE_UNCERTAIN";
    case "rpc":
      // 上游仅在 tools/call 找不到对应工具时返回 -32602。
      if (failure.code === -32601 || (failure.method === "tools/call" && failure.code === -32602)) {
        return "UNSUPPORTED_HOST_CAPABILITY";
      }
      if (failure.code === -32700 || failure.code === -32600) return "INVALID_ARGUMENTS";
      return "HOST_RESPONSE_UNCERTAIN";
    case "tool":
      return intent === "write" && failure.luaExecuted ? "HOST_RESPONSE_UNCERTAIN" : "HOST_CALL_FAILED";
  }
}

export class DirectHostError extends Error {
  readonly code: string;

  constructor(readonly failure: DirectFailure, readonly intent: DirectIntent) {
    super(failure.kind === "http" ? `Direct host HTTP ${failure.status}` : failure.detail);
    this.code = directErrorCode(failure, intent);
  }
}

export function classifyDirectFailure(failure: DirectFailure, intent: DirectIntent): DirectHostError {
  return new DirectHostError(failure, intent);
}
