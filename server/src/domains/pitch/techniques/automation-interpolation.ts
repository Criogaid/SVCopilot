// 宿主 Automation 当前可验证的三种插值法；运行时校验与公开 schema 必须共用此词表。
export const AUTOMATION_INTERPOLATION_METHODS = Object.freeze([
  "linear",
  "cosine",
  "cubic",
] as const);

export type AutomationInterpolationMethod =
  (typeof AUTOMATION_INTERPOLATION_METHODS)[number];
