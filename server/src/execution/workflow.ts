import { isDeepStrictEqual } from "node:util";

import { isReadOnlyMethod } from "../host/protocol/host-session.js";
import { collectHandleRefs as collectRuntimeHandleRefs } from "../host/protocol/wire-codec.js";
import { codedError } from "../foundation/coded-error.js";
import { isUnknownHostOutcomeError } from "../host/protocol/host-outcome.js";
import { undoEvidence } from "../contracts/transaction-evidence.js";
import { isRecord as isRuntimeRecord } from "../contracts/value-shape.js";

type MutableRecord = Record<string, unknown>;
type HandleRef = { __handle__: number; __type__?: string; __epoch__?: number; [key: string]: unknown };
type HandleMap = Map<number, HandleRef>;
type WorkflowMode = "read" | "write";
type WorkflowUndoBoundary = "none" | "before" | "before-and-after";
type WorkflowBaseStep = {
  id: string;
  target: unknown;
  expect?: unknown;
  verifiesStep?: string;
  retainResult?: boolean;
  resultFormat: string;
  resultShape?: unknown;
  resultLength?: unknown;
  [key: string]: unknown;
};
type WorkflowCallStep = WorkflowBaseStep & { op: "call"; method: string; args: unknown[] };
type WorkflowIndexStep = WorkflowBaseStep & { op: "index"; field: string; args: unknown[] };
type WorkflowStep = WorkflowCallStep | WorkflowIndexStep;
type WorkflowPlan = {
  mode: WorkflowMode;
  steps: WorkflowStep[];
  inputs: MutableRecord;
  exports: MutableRecord;
  timeoutMs: number;
  undoBoundary: WorkflowUndoBoundary;
};
type ValidationResult =
  | { ok: true; plan: WorkflowPlan }
  | { ok: false; error: Error & { code: string; details?: object } };
type HostRoots = { project?: unknown; [key: string]: unknown };
type WorkflowHost = {
  roots: () => Promise<HostRoots>;
  call: (request: MutableRecord) => Promise<unknown>;
  index: (request: MutableRecord) => Promise<unknown>;
  free: (handle: number) => Promise<unknown>;
};
type WorkflowSession = {
  withExclusive: <T>(task: (host: WorkflowHost) => T | Promise<T>) => Promise<T>;
};
type WorkflowContext = {
  inputs: MutableRecord;
  roots: HostRoots | null;
  steps: Record<string, { result: unknown }>;
};
type StepReport = {
  id: string;
  status: "succeeded" | "failed";
  verified: boolean;
  observed?: unknown;
  assertion?: MutableRecord;
  verifiesStep?: string;
  resultRef?: string;
  result?: unknown;
  error?: SerializedError;
};
type WorkflowWarning = { code: string; message: string; stepId?: string };
type ExecutionFailure = { step: WorkflowStep | null; error: unknown };
type SerializedError = { code: string; message: string; details?: unknown };

const STEP_ID_PATTERN = /^[A-Za-z][A-Za-z0-9_-]{0,63}$/;
export const MAX_WORKFLOW_STEPS = 128;
export const WORKFLOW_TIMEOUT_POLICY = Object.freeze({
  minimum: 100,
  maximum: 60_000,
  default: 30_000,
});
export const WORKFLOW_MODES = Object.freeze(["read", "write"]);
export const WORKFLOW_STEP_OPERATIONS = Object.freeze(["call", "index"]);
export const WORKFLOW_RESULT_FORMATS = Object.freeze(["legacy", "typed-v2"]);
export const WORKFLOW_EXPECTATION_OPERATORS = Object.freeze([
  "equals",
  "notEquals",
  "exists",
  "nonEmpty",
  "lengthEquals",
  "everyNonEmptyString",
  "coverageAtLeast",
]);
export const WORKFLOW_UNDO_BOUNDARIES = Object.freeze([
  "none",
  "before",
  "before-and-after",
]);
const ROOT_NAMES = new Set([
  "sv",
  "project",
  "timeAxis",
  "mainEditor",
  "arrangement",
  "playback",
]);

export class WorkflowExecutor {
  private readonly session: WorkflowSession;
  private readonly now: () => number;

  constructor(
    session: WorkflowSession,
    { now = () => Date.now() }: { now?: () => number } = {}
  ) {
    this.session = session;
    this.now = now;
  }

  async run(request: unknown) {
    const validation = validatePlan(request);
    if (!validation.ok) {
      return failureReport(validation.error, {
        outcome: "not-started",
        inputHandleCount: collectHandleRefs(isRecord(request) ? request.inputs : undefined).size,
      });
    }
    return this.session.withExclusive((host) => this._execute(host, validation.plan));
  }

  private async _execute(host: WorkflowHost, plan: WorkflowPlan) {
    const startedAt = this.now();
    const deadline = startedAt + plan.timeoutMs;
    const context: WorkflowContext = {
      inputs: plan.inputs,
      roots: null,
      steps: Object.create(null) as Record<string, { result: unknown }>,
    };
    const stepReports: StepReport[] = [];
    const warnings: WorkflowWarning[] = [];
    const pendingWriteVerifications = new Map<string, string>();
    const directResultExports = findDirectResultExports(plan.exports);
    let hostCalls = 0;
    let undoBoundaryCalls = 0;
    let writeAttempted = false;
    let failed: ExecutionFailure | null = null;

    // writeAttempted 只在这里置位，且必须在 deadline 检查**之后**：本地超时时宿主
    // 一次调用都没收到，工程绝无改动，那样的失败是 unchanged 而不是 partial。
    // 由 callHost 统一负责，调用方不再自己赋值——否则赋值顺序很容易再写错一次。
    // write:true 只标业务写入；Undo 边界与读回验证不算（前者不是调用方的意图，
    // 后者是只读的）。
    const callHost = async <T>(
      operation: () => T | Promise<T>,
      { write = false }: { write?: boolean } = {}
    ): Promise<T> => {
      if (this.now() > deadline) throw codedError("RUN_TIMEOUT", "workflow timeout elapsed");
      if (write) writeAttempted = true;
      hostCalls += 1;
      return operation();
    };

    try {
      const roots = await callHost(() => host.roots());
      context.roots = roots;
      if (plan.mode === "write" && plan.undoBoundary !== "none") {
        await callHost(() =>
          host.call({ handle: roots.project, method: "newUndoRecord", args: [] })
        );
        undoBoundaryCalls += 1;
      }

      for (const step of plan.steps) {
        const resolvedTarget = resolveTarget(resolveReferences(step.target, context));
        const report: StepReport = { id: step.id, status: "succeeded", verified: false };
        let result: unknown;
        try {
          if (step.op === "call") {
            const resolvedArgs = resolveReferences(step.args, context);
            result = await callHost(
              () =>
                host.call({
                  handle: resolvedTarget,
                  method: step.method,
                  args: resolvedArgs,
                  resultFormat: step.resultFormat,
                  resultShape: step.resultShape,
                  resultLength: step.resultLength,
                }),
              { write: !isReadOnlyMethod(step.method) }
            );
            if (!isReadOnlyMethod(step.method)) {
              pendingWriteVerifications.set(step.id, step.method);
            }
          } else {
            result = await callHost(() => host.index({ handle: resolvedTarget, field: step.field }));
          }

          if (step.expect) {
            const assertion = evaluateExpectation(
              result,
              resolveReferences(step.expect, context)
            );
            report.verified = assertion.ok;
            report.observed = summarizeObserved(assertion.observed);
            if (assertion.details) report.assertion = assertion.details;
            if (!assertion.ok) {
              const error = Object.assign(
                codedError("POSTCONDITION_FAILED", assertion.message),
                { details: assertion.details }
              );
              throw error;
            }
            if (step.verifiesStep) {
              pendingWriteVerifications.delete(step.verifiesStep);
              report.verifiesStep = step.verifiesStep;
            }
          }

          context.steps[step.id] = { result };
          if (step.retainResult === true) {
            const exportName = directResultExports.get(step.id);
            if (exportName !== undefined) {
              report.resultRef = `#/exports/${escapePointerSegment(exportName)}`;
            }
            else report.result = result;
          }
          stepReports.push(report);
        } catch (error) {
          report.status = "failed";
          report.error = serializeError(error);
          stepReports.push(report);
          failed = { step, error };
          break;
        }
      }
    } catch (error) {
      failed = { step: null, error };
    } finally {
      if (
        plan.mode === "write" &&
        plan.undoBoundary === "before-and-after" &&
        undoBoundaryCalls > 0 &&
        context.roots?.project
      ) {
        try {
          hostCalls += 1;
          await host.call({
            handle: context.roots.project,
            method: "newUndoRecord",
            args: [],
          });
          undoBoundaryCalls += 1;
        } catch (error) {
          warnings.push({
            code: "UNDO_BOUNDARY_CLOSE_FAILED",
            message: error instanceof Error ? error.message : String(error),
          });
        }
      }
    }

    for (const [stepId, method] of pendingWriteVerifications) {
      warnings.push({
        code: "UNVERIFIED_WRITE",
        stepId,
        message: `${method} completed without a linked read-back assertion.`,
      });
    }

    const exports: MutableRecord = Object.create(null) as MutableRecord;
    if (!failed) {
      try {
        for (const [name, ref] of Object.entries(plan.exports)) {
          exports[name] = resolveReferences(ref, context);
        }
      } catch (error) {
        failed = { step: null, error };
      }
    }

    const inputHandles = collectHandleRefs(plan.inputs);
    const responseHandles = collectHandleRefs(exports);
    for (const step of stepReports) {
      if (step.result !== undefined) collectHandleRefs(step.result, responseHandles);
    }
    // 只有进入响应的句柄才转移给调用方；inputs 中的句柄继续由原调用方持有。
    const retainedHandles: HandleMap = new Map(inputHandles);
    collectHandleRefs(exports, retainedHandles);
    for (const step of stepReports) {
      if (step.result !== undefined) collectHandleRefs(step.result, retainedHandles);
    }
    const generatedHandles = collectHandleRefs({ roots: context.roots, steps: context.steps });
    const autoFreedHandles: HandleRef[] = [];
    const cleanupFailedHandles: HandleRef[] = [];
    for (const [handle, handleRef] of generatedHandles) {
      if (retainedHandles.has(handle)) continue;
      try {
        hostCalls += 1;
        await host.free(handle);
        autoFreedHandles.push(handleRef);
      } catch (error) {
        cleanupFailedHandles.push(handleRef);
        warnings.push({
          code: "HANDLE_CLEANUP_FAILED",
          message: `Could not release handle ${handle}: ${error instanceof Error ? error.message : String(error)}`,
        });
      }
    }
    const handleOwnership = buildHandleOwnership({
      inputHandles,
      generatedHandles,
      responseHandles,
      autoFreedHandles,
      cleanupFailedHandles,
    });

    const elapsedMs = this.now() - startedAt;
    if (failed) {
      const error = serializeError(failed.error);
      // RUN_TIMEOUT 刻意不进 isUnknownHostOutcomeError：它是本地 deadline，在宿主
      // 调用发出之前抛出，宿主状态因此完全确定。三种情形各自落位：
      //   首次写入前本地超时      -> writeAttempted 仍为 false -> unchanged
      //   已发出至少一次写入后超时 -> writeAttempted 为 true    -> partial
      //   写入调用中通信中断      -> 宿主是否落盘不可知        -> unknown
      const outcome = writeAttempted
        ? isUnknownHostOutcomeError(failed.error)
          ? "unknown"
          : "partial"
        : "unchanged";
      return {
        ok: false,
        status: outcome === "unknown" ? "outcome_unknown" : outcome === "partial" ? "partial" : "failed",
        error: {
          ...error,
          phase: failed.step ? "execute" : "prepare",
          outcome,
          retryable: outcome !== "unknown" && !writeAttempted,
          ...(failed.step ? { failedStep: failed.step.id } : {}),
        },
        completedSteps: stepReports.filter((step) => step.status === "succeeded").map((step) => step.id),
        steps: stepReports,
        effects: outcome === "unknown" ? "unknown" : writeAttempted ? "may_remain" : "none",
        undo: undoEvidence(undoBoundaryCalls),
        handleOwnership,
        warnings,
        timing: { elapsedMs, hostCalls },
      };
    }

    return {
      ok: true,
      status: "succeeded",
      // effects 只有矩阵（§4.5）里的取值，且它回答的是「宿主里还剩什么」。
      // 纯读取根本没有写入语义，因此按 §10.2.1 省略 effects，而不是谎报 "none"
      // （那会读成"曾尝试写入但什么都没留下"）。
      // 写入路径确实完成了，所以是 verified；缺少读回断言由 UNVERIFIED_WRITE
      // warning 单独表达，不篡改 effects——以前这里的 "verified_or_warned" 既不在
      // 矩阵内，又把一条 warning 的存在混进了 effects 的判断。
      ...(writeAttempted ? { effects: "verified" } : {}),
      exports,
      steps: stepReports,
      undo: undoEvidence(undoBoundaryCalls),
      handleOwnership,
      warnings,
      timing: { elapsedMs, hostCalls },
    };
  }
}

export function validatePlan(request: unknown): ValidationResult {
  if (!isRecord(request)) return invalidPlan("workflow request must be an object");
  const rawMode = request.mode;
  if (!WORKFLOW_MODES.some((candidate) => candidate === rawMode)) {
    return invalidPlan("mode must be read or write");
  }
  const mode = rawMode as WorkflowMode;
  if (
    !Array.isArray(request.steps)
    || request.steps.length < 1
    || request.steps.length > MAX_WORKFLOW_STEPS
  ) {
    return invalidPlan(`steps must contain 1-${MAX_WORKFLOW_STEPS} entries`);
  }

  const inputs = isRecord(request.inputs) ? request.inputs : {};
  const seen = new Set<string>();
  const steps: WorkflowStep[] = [];
  for (const rawStep of request.steps) {
    if (!isRecord(rawStep) || typeof rawStep.id !== "string" || !STEP_ID_PATTERN.test(rawStep.id)) {
      return invalidPlan("every step needs a valid id");
    }
    if (seen.has(rawStep.id)) return invalidPlan(`duplicate step id: ${rawStep.id}`);
    if (!WORKFLOW_STEP_OPERATIONS.some((candidate) => candidate === rawStep.op)) {
      return invalidPlan(`unsupported op in step ${rawStep.id}: ${String(rawStep.op)}`);
    }
    if (Object.hasOwn(rawStep, "return")) {
      return invalidPlan(`step ${rawStep.id} field return was removed; use retainResult`);
    }
    if (rawStep.retainResult !== undefined && typeof rawStep.retainResult !== "boolean") {
      return invalidPlan(`step ${rawStep.id} retainResult must be a boolean`);
    }
    if (rawStep.op === "call") {
      if (typeof rawStep.method !== "string" || !rawStep.method) {
        return invalidPlan(`step ${rawStep.id} needs a method`);
      }
      if (mode === "read" && !isReadOnlyMethod(rawStep.method)) {
        return invalidPlan(`READ_ONLY_VIOLATION: ${rawStep.method} is not classified as read-only`);
      }
      if (rawStep.args !== undefined && !Array.isArray(rawStep.args)) {
        return invalidPlan(`step ${rawStep.id} args must be an array`);
      }
    } else if (typeof rawStep.field !== "string" || !rawStep.field) {
      return invalidPlan(`step ${rawStep.id} needs a field`);
    }
    if (rawStep.verifiesStep !== undefined) {
      if (typeof rawStep.verifiesStep !== "string" || !STEP_ID_PATTERN.test(rawStep.verifiesStep)) {
        return invalidPlan(`step ${rawStep.id} has an invalid verifiesStep`);
      }
      const mutation = steps.find((step) => step.id === rawStep.verifiesStep);
      if (!mutation) {
        return invalidPlan(`step ${rawStep.id} verifies a forward or unknown step`);
      }
      if (mutation.op !== "call" || isReadOnlyMethod(mutation.method)) {
        return invalidPlan(`step ${rawStep.id} verifies a step that is not a mutation`);
      }
      if (!rawStep.expect) {
        return invalidPlan(`step ${rawStep.id} needs expect when verifiesStep is present`);
      }
      if (
        rawStep.op === "call"
        && typeof rawStep.method === "string"
        && !isReadOnlyMethod(rawStep.method)
      ) {
        return invalidPlan(`step ${rawStep.id} must be read-only when verifiesStep is present`);
      }
    }
    const referenceError = validateReferences(rawStep, seen, inputs);
    if (referenceError) return invalidPlan(referenceError);
    seen.add(rawStep.id);
    const common = {
      ...rawStep,
      id: rawStep.id,
      args: Array.isArray(rawStep.args) ? rawStep.args : [],
      target: rawStep.target ?? "SV",
      resultFormat: WORKFLOW_RESULT_FORMATS.some(
        (candidate) => candidate === rawStep.resultFormat
      )
        ? (rawStep.resultFormat as string)
        : WORKFLOW_RESULT_FORMATS[0],
      ...(typeof rawStep.verifiesStep === "string"
        ? { verifiesStep: rawStep.verifiesStep }
        : {}),
      ...(typeof rawStep.retainResult === "boolean"
        ? { retainResult: rawStep.retainResult }
        : {}),
    };
    const normalized: WorkflowStep = rawStep.op === "call"
      ? { ...common, op: "call", method: rawStep.method as string }
      : { ...common, op: "index", field: rawStep.field as string };
    steps.push(normalized);
  }

  const exports = isRecord(request.exports) ? request.exports : {};
  const exportError = validateReferences(exports, seen, inputs);
  if (exportError) return invalidPlan(exportError);
  const timeoutMs = typeof request.timeoutMs === "number" && Number.isInteger(request.timeoutMs)
    ? Math.max(
        WORKFLOW_TIMEOUT_POLICY.minimum,
        Math.min(WORKFLOW_TIMEOUT_POLICY.maximum, request.timeoutMs)
      )
    : WORKFLOW_TIMEOUT_POLICY.default;
  const undoBoundary: WorkflowUndoBoundary =
    mode === "write"
      ? WORKFLOW_UNDO_BOUNDARIES.some((candidate) => candidate === request.undoBoundary)
        ? (request.undoBoundary as WorkflowUndoBoundary)
        : "before-and-after"
      : "none";

  return {
    ok: true,
    plan: {
      mode,
      steps,
      inputs,
      exports,
      timeoutMs,
      undoBoundary,
    },
  };
}

function validateReferences(
  value: unknown,
  previousSteps: Set<string>,
  inputs: MutableRecord
): string | null {
  for (const pointer of collectReferences(value)) {
    const segments = parsePointer(pointer);
    if (!segments) return `invalid reference: ${pointer}`;
    if (!["steps", "roots", "inputs"].includes(segments[0])) {
      return `reference must start with #/steps, #/roots, or #/inputs: ${pointer}`;
    }
    if (segments.some((segment) => ["__proto__", "prototype", "constructor"].includes(segment))) {
      return `unsafe reference segment: ${pointer}`;
    }
    if (segments[0] === "steps") {
      if (!previousSteps.has(segments[1])) {
        return `forward or unknown step reference: ${pointer}`;
      }
      if (segments[2] !== "result") {
        return `step reference must select its result: ${pointer}`;
      }
    } else if (segments[0] === "roots") {
      if (!ROOT_NAMES.has(segments[1])) return `unknown root reference: ${pointer}`;
    } else {
      try {
        resolvePointer({ inputs }, pointer);
      } catch {
        return `input reference does not exist: ${pointer}`;
      }
    }
  }
  return null;
}

function collectReferences(value: unknown, output: string[] = []): string[] {
  if (Array.isArray(value)) {
    for (const item of value) collectReferences(item, output);
  } else if (isRecord(value)) {
    if (Object.keys(value).length === 1 && typeof value.$ref === "string") {
      output.push(value.$ref);
    } else {
      for (const nested of Object.values(value)) collectReferences(nested, output);
    }
  }
  return output;
}

function resolveReferences(value: unknown, context: WorkflowContext): unknown {
  if (Array.isArray(value)) return value.map((item) => resolveReferences(item, context));
  if (!isRecord(value)) return value;
  if (Object.keys(value).length === 1 && typeof value.$ref === "string") {
    return resolvePointer(context, value.$ref);
  }
  const output: MutableRecord = Object.create(null) as MutableRecord;
  for (const [key, nested] of Object.entries(value)) {
    output[key] = resolveReferences(nested, context);
  }
  return output;
}

function resolvePointer(context: MutableRecord | WorkflowContext, pointer: string): unknown {
  const segments = parsePointer(pointer);
  if (!segments) throw codedError("INVALID_REFERENCE", `invalid reference: ${pointer}`);
  let current: unknown = context;
  for (const segment of segments) {
    if (!isRecord(current) && !Array.isArray(current)) {
      throw codedError("REF_NOT_FOUND", `reference does not exist: ${pointer}`);
    }
    if (["__proto__", "prototype", "constructor"].includes(segment)) {
      throw codedError("INVALID_REFERENCE", `unsafe reference segment: ${segment}`);
    }
    if (!Object.hasOwn(current, segment)) {
      throw codedError("REF_NOT_FOUND", `reference does not exist: ${pointer}`);
    }
    current = (current as MutableRecord)[segment];
  }
  return current;
}

function parsePointer(pointer: unknown): string[] | null {
  if (typeof pointer !== "string" || !pointer.startsWith("#/")) return null;
  const segments = pointer
    .slice(2)
    .split("/")
    .map((segment) => segment.replace(/~1/g, "/").replace(/~0/g, "~"));
  return segments.length > 0 ? segments : null;
}

function resolveTarget(value: unknown): MutableRecord | undefined {
  if (value === "SV" || value === undefined || value === null) return undefined;
  if (isRecord(value) && Number.isSafeInteger(value.__handle__)) return value;
  throw codedError("REF_TYPE_MISMATCH", "target must resolve to SV or a handle reference");
}

function evaluateExpectation(value: unknown, expectation: unknown) {
  if (!isRecord(expectation) || typeof expectation.operator !== "string") {
    throw codedError("INVALID_EXPECTATION", "expect must contain an operator");
  }
  const observed = expectation.select
    ? resolvePointer({ value }, `#/value${expectation.select}`)
    : value;
  if (!WORKFLOW_EXPECTATION_OPERATORS.some((candidate) => candidate === expectation.operator)) {
    throw codedError("INVALID_EXPECTATION", `unsupported operator: ${expectation.operator}`);
  }
  let ok = false;
  let details: MutableRecord | null = null;
  switch (expectation.operator) {
    case "equals":
      ok = isDeepStrictEqual(observed, expectation.value);
      break;
    case "notEquals":
      ok = !isDeepStrictEqual(observed, expectation.value);
      break;
    case "exists":
      ok = observed !== undefined && observed !== null;
      break;
    case "nonEmpty":
      ok =
        (typeof observed === "string" || Array.isArray(observed))
          ? observed.length > 0
          : isRecord(observed) && Object.keys(observed).length > 0;
      break;
    case "lengthEquals":
      ok = valueLength(observed) === expectation.value;
      break;
    case "everyNonEmptyString":
      ok =
        Array.isArray(observed) &&
        observed.length > 0 &&
        observed.every((item) => typeof item === "string" && item.length > 0);
      break;
    case "coverageAtLeast": {
      const threshold = Number(expectation.value);
      if (!Number.isFinite(threshold) || threshold < 0 || threshold > 1) {
        throw codedError("INVALID_EXPECTATION", "coverageAtLeast value must be between 0 and 1");
      }
      const covered = Array.isArray(observed)
        ? observed.filter((item) => item !== null && item !== undefined).length
        : 0;
      const observedCoverage = Array.isArray(observed) && observed.length > 0
        ? covered / observed.length
        : 0;
      details = {
        observedCoverage,
        requiredCoverage: threshold,
        coveredItems: covered,
        totalItems: Array.isArray(observed) ? observed.length : 0,
      };
      ok = Array.isArray(observed) && observed.length > 0 && observedCoverage >= threshold;
      break;
    }
    default:
      throw codedError("INVALID_EXPECTATION", `unsupported operator: ${expectation.operator}`);
  }
  return {
    ok,
    observed,
    details,
    message: ok
      ? "expectation passed"
      : `expectation ${expectation.operator} did not match the observed result`,
  };
}

function failureReport(
  error: unknown,
  { outcome, inputHandleCount = 0 }: { outcome: string; inputHandleCount?: number }
) {
  return {
    ok: false,
    status: "failed",
    error: { ...serializeError(error), phase: "validate", outcome, retryable: true },
    completedSteps: [],
    steps: [],
    effects: "none",
    undo: undoEvidence(0),
    handleOwnership: emptyHandleOwnership(inputHandleCount),
    warnings: [],
    timing: { elapsedMs: 0, hostCalls: 0 },
  };
}

function buildHandleOwnership({
  inputHandles,
  generatedHandles,
  responseHandles,
  autoFreedHandles,
  cleanupFailedHandles,
}: {
  inputHandles: HandleMap;
  generatedHandles: HandleMap;
  responseHandles: HandleMap;
  autoFreedHandles: HandleRef[];
  cleanupFailedHandles: HandleRef[];
}) {
  const returnedHandles = [...responseHandles.values()]
    .map(summarizeHandleRef)
    .sort((left, right) => left.__handle__ - right.__handle__);
  const failedHandles = cleanupFailedHandles
    .map(summarizeHandleRef)
    .sort((left, right) => left.__handle__ - right.__handle__);
  return {
    policy: "caller_frees_returned_handles",
    inputHandleCount: inputHandles.size,
    observedHandleCount: generatedHandles.size,
    autoFreedHandleCount: autoFreedHandles.length,
    returnedHandles,
    cleanupFailedHandles: failedHandles,
    callerMustFree: returnedHandles.length > 0 || failedHandles.length > 0,
  };
}

function emptyHandleOwnership(inputHandleCount = 0) {
  return {
    policy: "caller_frees_returned_handles",
    inputHandleCount,
    observedHandleCount: 0,
    autoFreedHandleCount: 0,
    returnedHandles: [],
    cleanupFailedHandles: [],
    callerMustFree: false,
  };
}

function summarizeHandleRef(value: HandleRef): HandleRef {
  const output: HandleRef = { __handle__: value.__handle__ };
  if (typeof value.__type__ === "string") output.__type__ = value.__type__;
  if (typeof value.__epoch__ === "number" && Number.isSafeInteger(value.__epoch__)) {
    output.__epoch__ = value.__epoch__;
  }
  return output;
}

function invalidPlan(message: string): ValidationResult {
  return { ok: false, error: codedError("INVALID_PLAN", message) };
}

function serializeError(error: unknown): SerializedError {
  const record = isRecord(error) ? error : null;
  return {
    code: typeof record?.code === "string" ? record.code : "HOST_CALL_FAILED",
    message: error instanceof Error ? error.message : String(error),
    ...(record?.details !== undefined ? { details: record.details } : {}),
  };
}

function findDirectResultExports(exports: MutableRecord): Map<string, string> {
  const result = new Map<string, string>();
  for (const [name, value] of Object.entries(exports)) {
    if (!isRecord(value) || Object.keys(value).length !== 1 || typeof value.$ref !== "string") {
      continue;
    }
    const segments = parsePointer(value.$ref);
    if (segments?.length === 3 && segments[0] === "steps" && segments[2] === "result") {
      if (!result.has(segments[1])) result.set(segments[1], name);
    }
  }
  return result;
}

function summarizeObserved(value: unknown): unknown {
  if (!Array.isArray(value) || value.length <= 32) return value;
  const finiteNumbers = value.filter((item) => typeof item === "number" && Number.isFinite(item));
  return {
    valueShape: "array",
    count: value.length,
    populatedCount: value.filter((item) => item !== null && item !== undefined).length,
    numericCount: finiteNumbers.length,
    ...(finiteNumbers.length > 0
      ? { min: Math.min(...finiteNumbers), max: Math.max(...finiteNumbers) }
      : {}),
  };
}

function escapePointerSegment(value: string): string {
  return value.replace(/~/g, "~0").replace(/\//g, "~1");
}

function isRecord(value: unknown): value is MutableRecord {
  return isRuntimeRecord(value);
}

function collectHandleRefs(value: unknown, output?: HandleMap): HandleMap {
  return collectRuntimeHandleRefs(value, output) as HandleMap;
}

function valueLength(value: unknown): unknown {
  if (typeof value === "string" || Array.isArray(value)) return value.length;
  return isRecord(value) ? value.length : undefined;
}
