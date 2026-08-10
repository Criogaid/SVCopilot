import assert from "node:assert/strict";
import test from "node:test";

import { WorkflowExecutor, validatePlan } from "../server/dist/execution/workflow.js";
import { codedError } from "../server/dist/foundation/coded-error.js";

// WorkflowExecutor 的 outcome 分类集成测试（只读锁定当前行为）。
//
// 与 unknown-outcome-truth-table 的分工：那份锁定谓词本身，这份锁定谓词在真实执行
// 路径上产生的对外 outcome / status / effects / retryable 四元组。收敛安全语义时，
// 谓词可以换，但这四个字段对每种场景的取值必须是有意为之的选择，而不是顺带的副作用。
//
// 关键背景（见 host-session.js:245）：所有宿主错误都经 classifyHostError 附上 code，
// 因此 workflow 缺少 HOST_TIMEOUT / HOST_DETACHED 的 code 分支时，只能靠消息正则
// 兜底——消息一旦不含关键词就会漏判。

function handle(id, type) {
  return { __handle__: id, __type__: type, __epoch__: 1 };
}

/**
 * 构造一个可编程假宿主。
 * @param {(context: {method: string, callIndex: number}) => unknown} onCall
 *   返回值即 host.call 的结果；抛出即模拟宿主错误。
 */
function createHost(onCall) {
  const project = handle(1, "Project");
  const note = handle(2, "Note");
  let callIndex = 0;
  return {
    project,
    note,
    epoch: () => 1,
    roots: async () => ({ project }),
    call: async (command) => {
      const result = await onCall({ ...command, callIndex });
      callIndex += 1;
      return result;
    },
    index: async () => null,
    free: async () => {},
  };
}

/** 两个写步骤的计划；undoBoundary none 让 host.call 序列只含真正的业务调用。 */
function twoWritePlan(note) {
  return {
    mode: "write",
    undoBoundary: "none",
    inputs: { note },
    timeoutMs: 1000,
    steps: [
      { id: "first", op: "call", target: { $ref: "#/inputs/note" }, method: "setLyrics", args: ["a"] },
      { id: "second", op: "call", target: { $ref: "#/inputs/note" }, method: "setLyrics", args: ["b"] },
    ],
  };
}

test("setter communication timeout is outcome_unknown", async () => {
  // setter 已发出，宿主是否落盘无从判断——这是 outcome_unknown 的正例。
  const host = createHost(({ method }) => {
    if (method === "setLyrics") throw codedError("HOST_TIMEOUT", "Timeout waiting for SynthV");
    return null;
  });
  const executor = new WorkflowExecutor({ withExclusive: (task) => task(host) });

  const result = await executor.run(twoWritePlan(host.note));

  assert.equal(result.ok, false);
  assert.equal(result.status, "outcome_unknown");
  assert.equal(result.error.outcome, "unknown");
  assert.equal(result.error.retryable, false, "unknown outcome must never be auto-retryable");
  assert.equal(result.effects, "unknown");
});

test("setter disconnect is outcome_unknown", async () => {
  const host = createHost(({ method }) => {
    if (method === "setLyrics") throw codedError("HOST_DETACHED", "SynthV bridge detached");
    return null;
  });
  const executor = new WorkflowExecutor({ withExclusive: (task) => task(host) });

  const result = await executor.run(twoWritePlan(host.note));

  assert.equal(result.status, "outcome_unknown");
  assert.equal(result.error.outcome, "unknown");
  assert.equal(result.error.retryable, false);
  assert.equal(result.effects, "unknown");
});

test("a structured host timeout is unknown regardless of message wording", async () => {
  // 回归防线：workflow 曾缺少 HOST_TIMEOUT 的 code 分支，只靠消息正则兜底，于是
  // 消息不含 "Timeout waiting" 的真正不确定写入被报成 partial / may_remain。
  // 现在 code 优先，措辞不再影响判定。
  const host = createHost(({ method }) => {
    if (method === "setLyrics") throw codedError("HOST_TIMEOUT", "host did not answer in time");
    return null;
  });
  const executor = new WorkflowExecutor({ withExclusive: (task) => task(host) });

  const result = await executor.run(twoWritePlan(host.note));

  assert.equal(result.status, "outcome_unknown");
  assert.equal(result.error.outcome, "unknown");
  assert.equal(result.effects, "unknown");
  assert.equal(result.error.retryable, false);
});

test("local timeout before even roots is a clean failure", async () => {
  // 时钟在第一次 callHost 的 deadline 检查时已越界，连 roots 都没发出去。
  let hostCalled = false;
  const host = createHost(() => {
    hostCalled = true;
    return null;
  });
  // #1（roots 的 deadline 检查）即越界，连 roots 都发不出去。
  let ticks = 0;
  const executor = new WorkflowExecutor(
    { withExclusive: (task) => task(host) },
    { now: () => (ticks++ === 0 ? 0 : 10_000) }
  );

  const result = await executor.run(twoWritePlan(host.note));

  assert.equal(hostCalled, false, "no host call may be issued after the deadline");
  assert.equal(result.status, "failed");
  assert.equal(result.error.outcome, "unchanged");
  assert.equal(result.effects, "none");
  assert.equal(result.error.retryable, true, "nothing was written, so retry is safe");
});

test("local timeout after a completed write is partial, because the host state is known", async () => {
  // 第一个 setter 已成功返回，第二步在 deadline 检查处本地超时。宿主状态确定
  // （恰好一次写入已落盘），因此是 partial —— RUN_TIMEOUT 不再被当作宿主结果不确定。
  const observedCalls = [];
  const host = createHost(({ method }) => {
    observedCalls.push(method);
    return null;
  });
  // now() 消耗顺序：#0 startedAt、#1 roots 检查、#2 首个 setter 检查、#3 次个 setter 检查。
  // 放行到 #2，令 #3 越界，于是恰好一次写入落盘后本地超时。
  const stamps = [0, 0, 0, 10_000];
  let index = 0;
  const executor = new WorkflowExecutor(
    { withExclusive: (task) => task(host) },
    { now: () => stamps[Math.min(index++, stamps.length - 1)] }
  );

  const result = await executor.run(twoWritePlan(host.note));

  assert.deepEqual(observedCalls, ["setLyrics"], "exactly one write must have reached the host");
  assert.equal(result.status, "partial");
  assert.equal(result.error.outcome, "partial");
  assert.equal(result.effects, "may_remain", "the completed first write must stay visible");
  assert.deepEqual(
    result.completedSteps,
    ["first"],
    "completedSteps carries which writes landed; effects only carries certainty"
  );
});

test("a first-step local timeout is a clean failure, because zero host calls were issued", async () => {
  // 这是两个缺陷曾叠加之处，后果最严重：writeAttempted 在 deadline 检查之前置位，
  // 且 RUN_TIMEOUT 被当作宿主结果不确定——于是宿主一次调用都没收到、工程绝无改动，
  // 却对外报 outcome_unknown + effects=unknown + retryable=false，等于告诉调用方
  // "可能写了什么，且不许重试"。
  // 现在 writeAttempted 只在 deadline 通过后由 callHost 置位，此处保持 false。
  const observedCalls = [];
  const host = createHost(({ method }) => {
    observedCalls.push(method);
    return null;
  });
  // now() 的消耗顺序：#0 startedAt、#1 roots 的 deadline 检查、#2 首个 setter 的检查。
  // 让 #2 越界，首个写步骤便在 deadline 处失败，宿主收不到任何 setter。
  const stamps = [0, 0, 10_000];
  let index = 0;
  const executor = new WorkflowExecutor(
    { withExclusive: (task) => task(host) },
    { now: () => stamps[Math.min(index++, stamps.length - 1)] }
  );

  const result = await executor.run(twoWritePlan(host.note));

  assert.deepEqual(observedCalls, [], "no setter may reach the host");
  assert.equal(result.status, "failed");
  assert.equal(result.error.outcome, "unchanged");
  assert.equal(result.effects, "none", "nothing was sent, so nothing may remain");
  assert.equal(result.error.retryable, true, "a plan that never reached the host is safe to retry");
});

test("the undo boundary is not a business write", async () => {
  // newUndoRecord 由执行器自己发出，不是调用方的写入意图。它失败时不能把计划记为
  // "可能改了工程"——所以 callHost 的 write 标记不覆盖 Undo 边界。
  const host = createHost(({ method }) => {
    if (method === "newUndoRecord") throw codedError("HOST_CALL_FAILED", "boundary refused");
    return null;
  });
  const executor = new WorkflowExecutor({ withExclusive: (task) => task(host) });

  const result = await executor.run({
    mode: "write",
    undoBoundary: "single",
    inputs: { note: host.note },
    timeoutMs: 1000,
    steps: [
      { id: "only", op: "call", target: { $ref: "#/inputs/note" }, method: "setLyrics", args: ["a"] },
    ],
  });

  assert.equal(result.error.outcome, "unchanged", "a failed undo boundary wrote nothing");
  assert.equal(result.effects, "none");
});

test("a read-only step failure never counts as a write", async () => {
  const host = createHost(({ method }) => {
    if (method === "getFileName") throw codedError("HOST_CALL_FAILED", "refused");
    return null;
  });
  const executor = new WorkflowExecutor({ withExclusive: (task) => task(host) });

  const result = await executor.run({
    mode: "read",
    timeoutMs: 1000,
    steps: [
      { id: "name", op: "call", target: { $ref: "#/roots/project" }, method: "getFileName" },
    ],
  });

  assert.equal(result.error.outcome, "unchanged");
  assert.equal(result.effects, "none");
});

test("a definite failure stays definite and retryable-as-failed", async () => {
  const host = createHost(({ method }) => {
    if (method === "setLyrics") throw codedError("UNKNOWN_METHOD", "no such method");
    return null;
  });
  const executor = new WorkflowExecutor({ withExclusive: (task) => task(host) });

  const result = await executor.run(twoWritePlan(host.note));

  assert.equal(result.status, "partial");
  assert.equal(result.error.outcome, "partial");
  assert.equal(result.effects, "may_remain");
});

test("historical contract: workflow validation coerces or forwards invalid wire shapes", () => {
  const validation = validatePlan({
    mode: "read",
    steps: [
      {
        id: "read",
        op: "call",
        method: "getFileName",
        resultFormat: "typo",
        resultShape: "object",
      },
    ],
  });

  assert.equal(validation.ok, true);
  assert.equal(validation.plan.steps[0].resultFormat, "legacy");
  assert.equal(validation.plan.steps[0].resultShape, "object");
});

test("historical contract: workflow timeout defaults and clamps stay exact", () => {
  const request = {
    mode: "read",
    steps: [{ id: "read", op: "call", method: "getFileName" }],
  };
  const timeoutFor = (timeoutMs) => validatePlan({
    ...request,
    ...(timeoutMs === undefined ? {} : { timeoutMs }),
  }).plan.timeoutMs;

  assert.equal(timeoutFor(undefined), 30_000);
  assert.equal(timeoutFor(100), 100);
  assert.equal(timeoutFor(99), 100);
  assert.equal(timeoutFor(60_001), 60_000);
  assert.equal(timeoutFor(100.5), 30_000);
});

test("historical contract: an invalid expectation operator fails after its write", async () => {
  const methods = [];
  const host = createHost(({ method }) => {
    methods.push(method);
    return null;
  });
  const executor = new WorkflowExecutor({ withExclusive: (task) => task(host) });
  const result = await executor.run({
    mode: "write",
    undoBoundary: "none",
    inputs: { note: host.note },
    steps: [
      {
        id: "set",
        op: "call",
        target: { $ref: "#/inputs/note" },
        method: "setLyrics",
        args: ["written"],
        expect: { operator: "typo" },
      },
    ],
  });

  assert.deepEqual(methods, ["setLyrics"]);
  assert.equal(result.ok, false);
  assert.equal(result.status, "partial");
  assert.equal(result.effects, "may_remain");
  assert.equal(result.error.code, "INVALID_EXPECTATION");
  assert.equal(result.error.outcome, "partial");
});
