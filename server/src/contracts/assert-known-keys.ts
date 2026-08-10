// 未知字段拒绝的共享实现（AGENTS.md：公开 schema 必须拒绝未知字段）。
//
// 最初收敛 11 份逐字节相同的实现；audition-compare、selection、vocal-context
// 后续明确采用同一契约，让调用方一次看到全部未知字段，避免逐字段重试。
//
// 为什么不做成可配置的通用函数：server/src 里另有 8 份变体，分别用 details.path、
// 自定义错误码或不同消息结构。把它们全塞进一个带选项的函数只会得到一个
// 浅模块——调用方仍要理解每种模式才能用对，而错误契约的差异反而被参数藏了起来。
// 那些变体应当逐个评审，只在语义一致时局部收敛。
//
// 未知字段顺序沿用 Object.keys 的枚举顺序，不排序：消息文本是可见契约，排序会改变
// 既有响应。

import { codedError } from "../foundation/coded-error.js";

/**
 * 拒绝 value 上任何不在 allowed 内的键。
 *
 * @param {object} value - 待校验的对象。
 * @param {Iterable<string>} allowed - 允许的键；调用方一律传数组。
 * @param {string} label - 消息前缀，通常是被校验字段的名字。
 * @throws {Error} INVALID_ARGUMENTS，消息为
 *   `${label} contains unknown field: ${unknown.join(", ")}`。
 */
export function assertKnownKeys(
  value: Record<string, unknown>,
  allowed: Iterable<string>,
  label: string
): void {
  const allowedSet = new Set(allowed);
  const unknown = Object.keys(value).filter((key) => !allowedSet.has(key));
  if (unknown.length > 0) {
    throw codedError("INVALID_ARGUMENTS", `${label} contains unknown field: ${unknown.join(", ")}`);
  }
}
