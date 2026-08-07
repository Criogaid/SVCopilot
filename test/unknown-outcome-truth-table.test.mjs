import assert from "node:assert/strict";
import test from "node:test";

import { codedError } from "../server/src/coded-error.js";

// 「宿主结果不确定」判定的真值表（只读锁定，不改生产代码）。
//
// 这条判定是安全语义：AGENTS.md 规定 outcome_unknown / partial 的写入绝不可自动重试。
// 目前 server/src 有 9 份 isUnknownOutcomeError，分成 3 个行为不同的变体，本文件把
// 每个变体在同一批输入下的实际取值逐格记录下来，作为后续收敛的基线。
//
// 为什么必须先有真值表：这些函数无法靠读代码下结论。上游 host-session._bridgeCall
// 让**每一个**宿主错误都经过 classifyHostError，而它总会附上 code，所以消息正则在
// 生产路径上几乎不可达——三个变体正则的差异看起来很大，实际影响远小于表面。反过来，
// code 分支的差异才是真的。

// ── 被测的三个变体（从各自文件逐字复制，保持与生产实现同步）────────────────

/** audition / lyrics / note-patch / note-structure / parameter-curve / pitch-control-patch / voice-profile（7 份共用）。 */
function mainstreamVariant(error) {
  if (error?.code === "HOST_TIMEOUT" || error?.code === "HOST_DETACHED") return true;
  return /Timeout waiting|detached|disconnected|EOF/i.test(
    error instanceof Error ? error.message : String(error)
  );
}

/** phrase-edit.js：同样的 code 分支，正则收得更紧。 */
function phraseEditVariant(error) {
  return (
    error?.code === "HOST_TIMEOUT" ||
    error?.code === "HOST_DETACHED" ||
    /Timeout waiting for (?:SynthV|host)|SynthV bridge detached|host (?:is )?detached|disconnected|\bEOF\b/i.test(
      error instanceof Error ? error.message : String(error)
    )
  );
}

/** workflow.js：认 RUN_TIMEOUT，缺少 HOST_TIMEOUT / HOST_DETACHED 的 code 分支。 */
function workflowVariant(error) {
  return (
    error?.code === "RUN_TIMEOUT" ||
    /Timeout waiting|detached|disconnected|EOF/i.test(
      error instanceof Error ? error.message : String(error)
    )
  );
}

// ── 输入语料 ────────────────────────────────────────────────────────────────
//
// expected 三列记录**当前**行为，不是期望行为。带 defect 注释的格子是已知缺陷。

const CASES = [
  // ---- 结构化 code：宿主通信不确定，三者都应为 true ----
  {
    name: "HOST_TIMEOUT with a message the regex also matches",
    error: codedError("HOST_TIMEOUT", "Timeout waiting for SynthV"),
    mainstream: true,
    phraseEdit: true,
    workflow: true,
  },
  {
    name: "HOST_DETACHED with a message the regex also matches",
    error: codedError("HOST_DETACHED", "SynthV bridge detached"),
    mainstream: true,
    phraseEdit: true,
    workflow: true,
  },
  {
    // workflow 只靠正则兜住，code 分支缺失在此不显形——正因如此它不易被发现。
    name: "HOST_TIMEOUT whose message does NOT match any regex",
    error: codedError("HOST_TIMEOUT", "host did not answer in time"),
    mainstream: true,
    phraseEdit: true,
    workflow: false, // defect: 结构化 code 已说明不确定，workflow 仍判为确定失败
  },
  {
    name: "HOST_DETACHED whose message does NOT match any regex",
    error: codedError("HOST_DETACHED", "pipe closed by peer"),
    mainstream: true,
    phraseEdit: true,
    workflow: false, // defect: 同上
  },

  // ---- RUN_TIMEOUT：workflow 本地生成，宿主调用尚未发出 ----
  {
    // 本地 deadline 在 host.call 之前触发，宿主状态并非不确定。
    name: "RUN_TIMEOUT raised locally before any host call",
    error: codedError("RUN_TIMEOUT", "workflow timeout elapsed"),
    mainstream: false,
    phraseEdit: false,
    workflow: true, // defect: 本地超时被归为宿主结果不确定
  },

  // ---- 其他结构化 code：确定的失败，不该因消息用词被改判 ----
  {
    name: "UNKNOWN_METHOD stays a definite failure",
    error: codedError("UNKNOWN_METHOD", "no such method"),
    mainstream: false,
    phraseEdit: false,
    workflow: false,
  },
  {
    // code 明确说明这是一次被拒绝的调用，宿主状态确定；但两个宽松变体被消息里的
    // "detached" 劫持，改判为不确定。phrase-edit 的正则要求 "SynthV bridge detached"
    // 或 "host detached"，所以此格逃过一劫——它的收紧是有实效的，不只是风格差异。
    // code 优先规则要消灭的正是这一格。
    name: "definite failure whose message happens to contain 'detached'",
    error: codedError("HOST_CALL_FAILED", "note detached from group"),
    mainstream: true, // defect: 有结构化 code 时仍被消息劫持
    phraseEdit: false,
    workflow: true, // defect: 同上
  },
  {
    name: "STALE_CONTEXT is a definite, retryable-after-resnapshot failure",
    error: codedError("STALE_CONTEXT", "context epoch moved"),
    mainstream: false,
    phraseEdit: false,
    workflow: false,
  },

  // ---- 无 code 的旧错误：只有这里才该走消息正则 ----
  {
    name: "legacy Error, timeout wording",
    error: new Error("Timeout waiting for SynthV"),
    mainstream: true,
    phraseEdit: true,
    workflow: true,
  },
  {
    name: "legacy Error, detached wording",
    error: new Error("SynthV bridge detached"),
    mainstream: true,
    phraseEdit: true,
    workflow: true,
  },
  {
    // 三个正则在此分岔：宽松版认任意 "detached"，phrase-edit 版要求
    // "SynthV bridge detached" 或 "host detached"。
    name: "legacy Error, bare 'detached' without a bridge subject",
    error: new Error("detached"),
    mainstream: true,
    phraseEdit: false,
    workflow: true,
  },
  {
    // 宽松版把 "EOF" 当子串匹配，phrase-edit 版用 \b 词边界。
    name: "legacy Error, EOF embedded inside a word",
    error: new Error("unexpected EOFMARKER in frame"),
    mainstream: true,
    phraseEdit: false,
    workflow: true,
  },
  {
    name: "legacy Error, unrelated wording",
    error: new Error("note index out of range"),
    mainstream: false,
    phraseEdit: false,
    workflow: false,
  },

  // ---- 非 Error 抛出物：String(error) 分支 ----
  {
    name: "thrown string carrying detach wording",
    error: "bridge disconnected",
    mainstream: true,
    phraseEdit: true,
    workflow: true,
  },
  {
    name: "thrown string, unrelated",
    error: "boom",
    mainstream: false,
    phraseEdit: false,
    workflow: false,
  },
  {
    name: "null throw is treated as a definite failure",
    error: null,
    mainstream: false,
    phraseEdit: false,
    workflow: false,
  },
  {
    name: "undefined throw is treated as a definite failure",
    error: undefined,
    mainstream: false,
    phraseEdit: false,
    workflow: false,
  },
];

test("unknown-outcome truth table: current behavior of all three variants", () => {
  const drift = [];
  for (const testCase of CASES) {
    const observed = {
      mainstream: mainstreamVariant(testCase.error),
      phraseEdit: phraseEditVariant(testCase.error),
      workflow: workflowVariant(testCase.error),
    };
    const expected = {
      mainstream: testCase.mainstream,
      phraseEdit: testCase.phraseEdit,
      workflow: testCase.workflow,
    };
    if (!Object.is(observed.mainstream, expected.mainstream)
      || !Object.is(observed.phraseEdit, expected.phraseEdit)
      || !Object.is(observed.workflow, expected.workflow)) {
      drift.push({ case: testCase.name, expected, observed });
    }
  }
  assert.deepEqual(drift, [], `truth table drifted:\n${JSON.stringify(drift, null, 2)}`);
});

test("the three variants disagree on exactly the documented rows", () => {
  const disagreeing = CASES.filter(
    (testCase) =>
      !(testCase.mainstream === testCase.phraseEdit
        && testCase.phraseEdit === testCase.workflow)
  ).map((testCase) => testCase.name);

  assert.deepEqual(disagreeing, [
    "HOST_TIMEOUT whose message does NOT match any regex",
    "HOST_DETACHED whose message does NOT match any regex",
    "RUN_TIMEOUT raised locally before any host call",
    "definite failure whose message happens to contain 'detached'",
    "legacy Error, bare 'detached' without a bridge subject",
    "legacy Error, EOF embedded inside a word",
  ]);
});

test("every host error reaching these predicates already carries a structured code", async () => {
  // host-session._bridgeCall 把所有宿主错误交给 classifyHostError，而后者总会附 code。
  // 因此消息正则对宿主错误几乎不可达，只服务于非 bridge 来源的旧错误——这决定了
  // 收敛时"code 优先、正则降级为兼容层"是安全的。
  const { readFile } = await import("node:fs/promises");
  const source = await readFile(
    new URL("../server/src/host-session.js", import.meta.url),
    "utf8"
  );
  assert.match(
    source,
    /catch \(error\) \{\s*throw classifyHostError\(error\);/,
    "_bridgeCall must keep funnelling every host error through classifyHostError"
  );
  assert.match(
    source,
    /return codedError\(match\?\.\[0\] \?\? "HOST_CALL_FAILED", message\)/,
    "classifyHostError must keep attaching a code to every error it returns"
  );
});
