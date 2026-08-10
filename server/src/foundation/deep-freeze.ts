/**
 * 冻结无环 JSON 形数据；已冻结对象视为调用方已封存，不再递归遍历。
 */
export function deepFreezeJsonValue<T>(value: T): T {
  if (!value || typeof value !== "object" || Object.isFrozen(value)) return value;
  for (const child of Object.values(value)) deepFreezeJsonValue(child);
  return Object.freeze(value);
}
