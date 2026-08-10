import { codedError } from "../../../foundation/coded-error.js";

// Pitch Techniques 深层结构用 path/rule 提供机器可读诊断；该契约与根级请求校验不同。
export function assertKnownKeys(
  value: Record<string, unknown>,
  allowed: readonly string[],
  path: string,
) {
  const allowedSet = new Set(allowed);
  const unknown = Object.keys(value).filter((key) => !allowedSet.has(key));
  if (unknown.length === 0) return;
  throw codedError("INVALID_ARGUMENTS", `unknown field: ${unknown.join(", ")}`, {
    path,
    rule: `one of ${[...allowedSet].join(", ")}`,
  });
}
