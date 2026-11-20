import { createHash } from "node:crypto";

// evidence / host-profile 工具链的稳定序列化与 hash。
//
// host-behavior-profile.mjs 与 time-axis-evidence.mjs 此前各带一份逐字节相同的实现，
// 而它们产出的 hash 已经写进了受版本控制的 evidence 文件。两份实现一旦漂移，跨桥
// 证据就不再可比，所以这里只有一份。
//
// **这不是 server/src/foundation/canonical-json.js。** 那个模块是严格规范化：拒绝 undefined、
// 非有限数、非安全整数、稀疏数组与非 plain record，并输出合法 JSON。本模块没有这些
// 保证，且刻意保持原样——迁移到严格版会改变既有 evidence 的字节与 hash，那属于行为
// 强化，不是复用清理。两者的 hash 前缀也不同（这里是 sha256:，canonical-json 是
// sha256_），各自服务不同的消费者。
//
// 已知的"非合法 JSON"输出，逐条都是既有行为，不得顺手修正：
//   - 对象里的 undefined 值原样保留：{"a":undefined,"b":1}
//   - 数组里的 undefined / 空洞原样保留：[1,,2]
//   - 不调用 toJSON：Date 变成 {}，{toJSON(){}} 变成 {"toJSON":undefined}
//   - NaN / Infinity 变成 null（JSON.stringify 的既有行为）
//   - -0 变成 0
//   - 循环引用抛 RangeError（栈溢出），不是结构化错误
// 这些行为由 test/stable-json.test.mjs 的黄金测试逐格锁定。

/**
 * 按 key 升序递归序列化，数组顺序保持不变。
 *
 * @param {unknown} value
 * @returns {string} 稳定但**不保证是合法 JSON** 的字符串（见文件头说明）。
 */
export function stableStringify(value) {
  if (Array.isArray(value)) return `[${value.map(stableStringify).join(",")}]`;
  if (value && typeof value === "object") {
    return `{${Object.keys(value)
      .sort()
      .map((key) => `${JSON.stringify(key)}:${stableStringify(value[key])}`)
      .join(",")}}`;
  }
  return JSON.stringify(value);
}

/**
 * 对已序列化的文本求 SHA-256，返回 evidence 侧的 "sha256:<hex>" 格式。
 *
 * 前缀是冒号：evidence 文件与 host profile 里已有的值都是这个形状，不能改成
 * canonical-json 的下划线形式。
 *
 * @param {string} text - 通常是 stableStringify 的输出。
 * @returns {string}
 */
export function sha256ColonFromText(text) {
  return `sha256:${createHash("sha256").update(text).digest("hex")}`;
}
