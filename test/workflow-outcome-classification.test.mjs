import assert from "node:assert/strict";
import test from "node:test";

import { WorkflowExecutor } from "../server/src/workflow.js";
import { codedError } from "../server/src/coded-error.js";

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
    call: async ({ method }) => {
      const result = await onCall({ method, callIndex });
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

test("a host timeout whose message lacks regex keywords is misclassified today", async () => {
  // 已知缺陷：workflow 没有 HOST_TIMEOUT 的 code 分支，消息又不含 "Timeout waiting"，
  // 于是一次真正不确定的写入被报成 partial 且 effects=may_remain。
  // 收敛后此处应变为 outcome_unknown / unknown / unknown。
  const host = createHost(({ method }) => {
    if (method === "setLyrics") throw codedError("HOST_TIMEOUT", "host did not answer in time");
    return null;
  });
  const executor = new WorkflowExecutor({ withExclusive: (task) => task(host) });

  const result = await executor.run(twoWritePlan(host.note));

  assert.equal(result.status, "partial", "defect: structured HOST_TIMEOUT is ignored");
  assert.equal(result.error.outcome, "partial");
  assert.equal(result.effects, "may_remain");
});

test("local timeout before the first host call is reported as an unknown outcome today", async () => {
  // 时钟在第一次 callHost 的 deadline 检查时已越界，宿主一次调用都没收到。
  // 已知缺陷：RUN_TIMEOUT 被 isUnknownOutcomeError 认作宿主结果不确定。
  // 注意 writeAttempted 此时为 false（还没走到写步骤），所以 outcome 落在 unchanged
  // 分支——RUN_TIMEOUT 的缺陷在这一格尚未显形。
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

test("local timeout after a completed write reports unknown, though the host state is known", async () => {
  // 第一个 setter 已成功返回，第二步在 deadline 检查处本地超时。宿主状态是确定的
  // （恰好一次写入已落盘），正确答案是 partial。
  // 已知缺陷：RUN_TIMEOUT 命中 isUnknownOutcomeError，于是报成 outcome_unknown，
  // 并把 effects 从 may_remain 抹成 unknown——丢失了"第一次写入确实存在"这一事实。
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
  assert.equal(result.status, "outcome_unknown", "defect: a locally-known state is reported unknown");
  assert.equal(result.error.outcome, "unknown");
  assert.equal(result.effects, "unknown", "defect: the completed first write is erased from effects");
});

test("a first-step local timeout is reported unknown despite zero host calls", async () => {
  // 两个缺陷在此叠加，后果最严重：
  //   1. workflow.js:75 在 callHost 之前置位 writeAttempted，而 deadline 检查在
  //      callHost 内部（workflow.js:54）——于是"尝试过写入"被记为 true。
  //   2. RUN_TIMEOUT 命中 isUnknownOutcomeError——于是 outcome 落进 unknown。
  // 结果是：宿主一次调用都没收到、工程绝无改动，却对外报 outcome_unknown +
  // effects=unknown + retryable=false。调用方被告知"可能写了什么，且不许重试"，
  // 而正确答案是 failed / none / retryable。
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
  assert.equal(result.status, "outcome_unknown", "defect: nothing was written, yet the outcome is unknown");
  assert.equal(result.error.outcome, "unknown");
  assert.equal(result.effects, "unknown", "defect: effects must be none when no call was issued");
  assert.equal(
    result.error.retryable,
    false,
    "defect: a plan that never reached the host is marked non-retryable"
  );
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
