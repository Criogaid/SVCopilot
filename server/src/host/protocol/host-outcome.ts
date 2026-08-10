// 「宿主写入结果是否不确定」的唯一判定。
//
// 这是安全语义，不是普通工具函数：AGENTS.md 规定 outcome_unknown 的写入绝不可自动
// 重试。此前有 9 份同名实现分成 3 个变体，同一个错误在不同写面得到不同结论。
//
// 判定的问题只有一个：**setter 已经发出去了，宿主到底落没落盘？**
// 只有通信本身断掉（超时 / 断连）才回答不了。其余一切——方法不存在、索引越界、
// 上下文过期——宿主状态都是确定的，哪怕消息里恰好带了 "detached" 字样。
//
// 因此规则是 code 优先，且**有 code 就到此为止**：
//
//   HOST_TIMEOUT / HOST_DETACHED  -> true（通信中断，落盘与否不可知）
//   其他任何结构化 code            -> false（宿主给出了确定答复）
//   完全没有 code 的旧错误          -> 退回消息正则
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
//
// 不属于这里的：workflow 的 RUN_TIMEOUT。它是本地 deadline，在宿主调用发出**之前**
// 抛出，宿主状态完全确定，因此由 workflow.js 自己判断，不进本模块。

/** 通信中断类的结构化 code —— 唯一让宿主结果变得不可知的两种。 */
const UNKNOWN_OUTCOME_CODES = new Set(["HOST_TIMEOUT", "HOST_DETACHED"]);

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
