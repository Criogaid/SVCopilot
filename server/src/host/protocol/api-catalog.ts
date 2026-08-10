import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { isRecord } from "../../contracts/value-shape.js";

type UnknownRecord = Record<string, unknown>;

interface ApiParameter {
  name: string;
  type: string;
  optional?: boolean;
  repeatable?: boolean;
}

export interface ApiOverload {
  signature: string;
  description?: string | null;
  parameters: ApiParameter[];
  returns: string[];
  supportedSince?: string[];
}

export interface ApiClass {
  description?: string | null;
  methods: Record<string, ApiOverload[]>;
  extends?: string[];
}

interface ApiManifest extends UnknownRecord {
  classes: Record<string, ApiClass>;
  available?: boolean;
}

type ResolveHandleType = (handle: number) => string | null;

interface ValidateApiCallOptions {
  className?: unknown;
  method?: unknown;
  args?: unknown;
  hostVersion?: unknown;
  resolveHandleType?: ResolveHandleType;
}

export type ApiValidationResult =
  | { ok: true; skipped?: string; overloads?: ApiOverload[] }
  | { ok: false; code: string; message: string };

interface SearchMatch {
  className: string;
  method: string;
  overloads: ApiOverload[];
  score: number;
}

function isUnknownRecord(value: unknown): value is UnknownRecord {
  return isRecord(value);
}

const sourceDir = path.dirname(fileURLToPath(import.meta.url));
const manifestPath = path.resolve(
  sourceDir,
  "..",
  "..",
  "..",
  "..",
  "api-docs",
  "api-manifest.json"
);
export const API_SEARCH_LIMIT_POLICY = Object.freeze({
  minimum: 1,
  maximum: 50,
  default: 25,
});

// manifest 是生成产物(`npm run parse:sv-api`)。当它缺失、读不出、不是合法 JSON,
// 或结构不对(如 `null`、`{}`、`classes` 不是对象)时,优雅降级而不是在 import 期崩掉:
// search/describe/资源报告不可用、调用预检跳过,但 dispatcher(sv_ping/sv_call/sv_root/…)
// 照常工作。
function unavailableStub(): Readonly<ApiManifest> {
  return Object.freeze({
    schemaVersion: 0,
    generatedAt: null,
    sourceMirror: null,
    summary: {},
    creatableTypes: [],
    classes: {},
    available: false,
  });
}

function isApiParameter(value: unknown): value is ApiParameter {
  return (
    isUnknownRecord(value) &&
    typeof value.name === "string" &&
    typeof value.type === "string"
  );
}

function isApiOverload(value: unknown): value is ApiOverload {
  return (
    isUnknownRecord(value) &&
    typeof value.signature === "string" &&
    Array.isArray(value.parameters) &&
    value.parameters.every(isApiParameter) &&
    Array.isArray(value.returns) &&
    value.returns.every((item) => typeof item === "string") &&
    (value.supportedSince === undefined ||
      (Array.isArray(value.supportedSince) &&
        value.supportedSince.every((item) => typeof item === "string")))
  );
}

function isApiClass(value: unknown): value is ApiClass {
  return (
    isUnknownRecord(value) &&
    isUnknownRecord(value.methods) &&
    Object.values(value.methods).every(
      (overloads) => Array.isArray(overloads) && overloads.every(isApiOverload)
    ) &&
    (value.extends === undefined ||
      (Array.isArray(value.extends) && value.extends.every((item) => typeof item === "string")))
  );
}

function isPlausibleManifest(value: unknown): value is ApiManifest {
  if (!isUnknownRecord(value) || !isUnknownRecord(value.classes)) return false;
  if (!isApiClass(value.classes.SV)) return false;
  return Object.values(value.classes).every(isApiClass);

}

// 导出供测试:把解析后的 JSON 转成可用的 manifest;结构不是合法 API 目录时返回 stub。
export function normalizeManifest(parsed: unknown): Readonly<ApiManifest> {
  return isPlausibleManifest(parsed) ? Object.freeze(parsed) : unavailableStub();
}

function manifestWarning(reason: unknown): string {
  return (
    `[sv-copilot] API manifest unavailable at ${manifestPath} (${String(reason)}). ` +
    "Run 'npm run parse:sv-api'. API search/describe and call pre-validation are disabled; the dispatcher still works."
  );
}

function loadManifest(): Readonly<ApiManifest> {
  let parsed: unknown;
  try {
    parsed = JSON.parse(readFileSync(manifestPath, "utf8")) as unknown;
  } catch (error) {
    const reason =
      error !== null && typeof error === "object" && "code" in error
        ? error.code
        : error instanceof Error
          ? error.message
          : error;
    console.error(manifestWarning(reason));
    return unavailableStub();
  }
  const manifest = normalizeManifest(parsed);
  if (manifest.available === false) {
    console.error(manifestWarning("manifest is not a valid API catalog (missing or non-object `classes`)"));
  }
  return manifest;
}

export const apiManifest = loadManifest();

// manifest 真正加载成功时为 true;降级 stub 时为 false。让调用方区分
// “API 里没有”和“manifest 不可用”。
export const apiManifestAvailable = apiManifest.available !== false;

export function getApiClass(className: unknown): ApiClass | null {
  if (typeof className !== "string" || !Object.hasOwn(apiManifest.classes, className)) return null;
  return apiManifest.classes[className];
}

export function getMethodOverloads(className: unknown, method: unknown): ApiOverload[] | null {
  const apiClass = getApiClass(className);
  if (!apiClass || typeof method !== "string" || !Object.hasOwn(apiClass.methods, method)) return null;
  return apiClass.methods[method];
}

export function describeApi(className: unknown, method?: unknown): unknown {
  const apiClass = getApiClass(className);
  if (!apiClass) return null;
  if (method === undefined || method === null || method === "") return apiClass;

  const overloads = getMethodOverloads(className, method);
  if (!overloads) return null;
  return {
    className,
    method,
    overloads,
  };
}

export function searchApi(
  query: unknown,
  { limit = API_SEARCH_LIMIT_POLICY.default }: { limit?: unknown } = {}
 ) {
  if (typeof query !== "string" || !query.trim()) {
    throw new Error("query must be a non-empty string");
  }

  const normalizedQuery = query.trim().toLocaleLowerCase();
  const maxResults = Math.max(
    API_SEARCH_LIMIT_POLICY.minimum,
    Math.min(
      API_SEARCH_LIMIT_POLICY.maximum,
      typeof limit === "number" && Number.isInteger(limit)
        ? limit
        : API_SEARCH_LIMIT_POLICY.default
    )
  );
  const matches: SearchMatch[] = [];

  for (const [className, apiClass] of Object.entries(apiManifest.classes)) {
    const classText = `${className} ${apiClass.description ?? ""}`.toLocaleLowerCase();
    for (const [method, overloads] of Object.entries(apiClass.methods)) {
      const methodText = [
        className,
        method,
        ...overloads.flatMap((overload) => [
          overload.signature,
          overload.description,
          ...overload.parameters.map((parameter) => `${parameter.name} ${parameter.type}`),
          ...overload.returns,
        ]),
      ]
        .filter(Boolean)
        .join(" ")
        .toLocaleLowerCase();
      const methodIndex = methodText.indexOf(normalizedQuery);
      const classIndex = classText.indexOf(normalizedQuery);
      if (methodIndex < 0 && classIndex < 0) continue;

      const score =
        (method.toLocaleLowerCase() === normalizedQuery ? 100 : 0) +
        (className.toLocaleLowerCase() === normalizedQuery ? 80 : 0) +
        (methodIndex >= 0 ? 40 - Math.min(methodIndex, 30) : 0) +
        (classIndex >= 0 ? 20 - Math.min(classIndex, 15) : 0);
      matches.push({ className, method, overloads, score });
    }
  }

  matches.sort(
    (left, right) =>
      right.score - left.score ||
      left.className.localeCompare(right.className) ||
      left.method.localeCompare(right.method)
  );

  return {
    query: query.trim(),
    total: matches.length,
    results: matches.slice(0, maxResults).map(({ score, ...match }) => match),
  };
}

export function validateApiCall({
  className,
  method,
  args = [],
  hostVersion = null,
  resolveHandleType = () => null,
}: ValidateApiCallOptions): ApiValidationResult {
  if (!Array.isArray(args)) {
    return invalid("INVALID_ARGUMENTS", "args must be an array");
  }
  if (!className) {
    return { ok: true, skipped: "The target handle type is not known to this MCP session." };
  }

  const apiClass = getApiClass(className);
  if (!apiClass) {
    return invalid("UNKNOWN_TARGET_TYPE", `No API class named ${className}.`);
  }
  const overloads = getMethodOverloads(className, method);
  if (!overloads) {
    return invalid("UNKNOWN_METHOD", `${className}.${String(method)} is not in the official API manifest.`);
  }

  const versioned = overloads.map((overload) => ({
    overload,
    supported: isSupportedByHost(overload, hostVersion),
  }));
  const available = versioned.filter((entry) => entry.supported).map((entry) => entry.overload);
  if (available.length === 0) {
    const required = [...new Set(overloads.flatMap((overload) => overload.supportedSince ?? []))];
    return invalid(
      "VERSION_UNSUPPORTED",
      `${className}.${method} requires Synthesizer V ${required.join(", ")} or later; connected host is ${hostVersion}.`
    );
  }

  const compatible: ApiOverload[] = [];
  const failures: Array<{ signature: string; reason: string }> = [];
  for (const overload of available) {
    const failure = validateOverloadArguments(overload, args, resolveHandleType);
    if (failure) failures.push({ signature: overload.signature, reason: failure });
    else compatible.push(overload);
  }
  if (compatible.length === 0) {
    const signatures = available.map((overload) => overload.signature).join(" or ");
    const details = failures.map((failure) => `${failure.signature}: ${failure.reason}`).join("; ");
    return invalid(
      "ARGUMENT_MISMATCH",
      `${className}.${method} does not accept ${args.length} argument(s). Expected ${signatures}. ${details}`
    );
  }

  return { ok: true, overloads: compatible };
}

export function inferReturnedHandleType(
  className: unknown,
  method: unknown,
  args: unknown[],
  overloads: ApiOverload[] | null = null
): string | null {
  if (className === "SV" && method === "create" && typeof args[0] === "string") {
    return getApiClass(args[0]) ? args[0] : null;
  }

  const candidates = overloads ?? getMethodOverloads(className, method) ?? [];
  for (const overload of candidates) {
    for (const returnType of overload.returns ?? []) {
      if (getApiClass(returnType)) return returnType;
    }
  }
  return null;
}

function invalid(code: string, message: string): ApiValidationResult {
  return { ok: false, code, message };
}

function isSupportedByHost(overload: ApiOverload, hostVersion: unknown): boolean {
  if (!hostVersion || !overload.supportedSince?.length) return true;
  return overload.supportedSince.every((requiredVersion) =>
    compareVersions(hostVersion, requiredVersion) >= 0
  );
}

function compareVersions(left: unknown, right: unknown): number {
  const parsedLeft = parseVersion(left);
  const parsedRight = parseVersion(right);
  if (!parsedLeft || !parsedRight) return 0;

  for (let index = 0; index < 3; index += 1) {
    if (parsedLeft.parts[index] !== parsedRight.parts[index]) {
      return parsedLeft.parts[index] - parsedRight.parts[index];
    }
  }
  if (parsedLeft.suffix === parsedRight.suffix) return 0;
  if (!parsedLeft.suffix) return 1;
  if (!parsedRight.suffix) return -1;
  return parsedLeft.suffix.localeCompare(parsedRight.suffix, undefined, { numeric: true });
}

function parseVersion(value: unknown): { parts: number[]; suffix: string } | null {
  if (typeof value !== "string") return null;
  // 宿主可能上报 "2.2.1-beta" / "2.2.1 Pro" 这类带分隔符的后缀；解析失败会让最低
  // 版本预检整体 fail-open，所以后缀允许以空格/./-/_/+ 开头。
  const match = value.trim().match(/^(\d+)(?:\.(\d+))?(?:\.(\d+))?([\s._+-]?[A-Za-z].*)?$/);
  if (!match) return null;
  return {
    parts: [Number(match[1]), Number(match[2] ?? 0), Number(match[3] ?? 0)],
    suffix: (match[4] ?? "").trim().replace(/^[._+-]/, "").toLocaleLowerCase(),
  };
}

function validateOverloadArguments(
  overload: ApiOverload,
  args: unknown[],
  resolveHandleType: ResolveHandleType
): string | null {
  const parameters = overload.parameters ?? [];
  const requiredCount = parameters.filter((parameter) => !parameter.optional && !parameter.repeatable).length;
  const repeatable = parameters.at(-1)?.repeatable === true;
  if (args.length < requiredCount || (!repeatable && args.length > parameters.length)) {
    return `expects ${formatArity(parameters)}, received ${args.length}`;
  }

  for (let index = 0; index < args.length; index += 1) {
    const parameter = parameters[Math.min(index, parameters.length - 1)];
    const mismatch = validateValue(args[index], parameter.type, resolveHandleType);
    if (mismatch) return `argument ${index + 1} (${parameter.name}): ${mismatch}`;
  }
  return null;
}

function formatArity(parameters: ApiParameter[]): string {
  const requiredCount = parameters.filter((parameter) => !parameter.optional && !parameter.repeatable).length;
  if (parameters.at(-1)?.repeatable) return `at least ${requiredCount}`;
  if (requiredCount === parameters.length) return String(requiredCount);
  return `${requiredCount}-${parameters.length}`;
}

function validateValue(
  value: unknown,
  expectedType: string,
  resolveHandleType: ResolveHandleType
): string | null {
  const alternatives = expectedType.split(/\s*\|\s*/);
  const failures = alternatives
    .map((type) => validateSingleType(value, type, resolveHandleType))
    .filter(Boolean);
  return failures.length === alternatives.length ? failures.join(" or ") : null;
}

function validateSingleType(
  value: unknown,
  expectedType: string,
  resolveHandleType: ResolveHandleType
): string | null {
  if (expectedType === "any") return null;
  if (expectedType === "number") {
    return typeof value === "number" && Number.isFinite(value) ? null : "must be a finite number";
  }
  if (expectedType === "string" || expectedType === "boolean") {
    return typeof value === expectedType ? null : `must be ${expectedType}`;
  }
  if (expectedType === "function") {
    return "requires a Lua function, which JSON arguments cannot represent";
  }
  if (expectedType === "array") {
    return Array.isArray(value) ? null : "must be an array";
  }
  if (expectedType === "object" || expectedType === "attributes") {
    return isRecord(value) ? null : "must be an object";
  }

  const arrayMatch = expectedType.match(/^Array\.<(.+)>$/);
  if (arrayMatch) {
    if (!Array.isArray(value)) return `must be ${expectedType}`;
    for (const item of value) {
      const mismatch = validateValue(item, arrayMatch[1], resolveHandleType);
      if (mismatch) return `must be ${expectedType} (${mismatch})`;
    }
    return null;
  }

  if (getApiClass(expectedType)) {
    const handle = getHandleId(value);
    if (handle === null) return `must be a ${expectedType} handle`;
    const actualType = resolveHandleType(handle);
    if (actualType && !isAssignable(actualType, expectedType)) {
      return `expects ${expectedType} handle, but handle ${handle} is ${actualType}`;
    }
  }
  return null;
}


function getHandleId(value: unknown): number | null {
  if (!isUnknownRecord(value) || typeof value.__handle__ !== "number" || !Number.isSafeInteger(value.__handle__)) return null;
  return value.__handle__;
}

// 沿 extends 链递归判断可赋值性;visited 集合防止环导致死循环。
export function isAssignable(
  actualType: string,
  expectedType: string,
  visited: Set<string> = new Set()
): boolean {
  if (actualType === expectedType) return true;
  if (visited.has(actualType)) return false;
  visited.add(actualType);
  const parents = getApiClass(actualType)?.extends ?? [];
  return parents.some((parent) => isAssignable(parent, expectedType, visited));
}
