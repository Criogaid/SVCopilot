import assert from "node:assert/strict";
import test from "node:test";

import { codedError } from "../server/dist/foundation/coded-error.js";
import { isUnknownHostOutcomeError } from "../server/dist/host/protocol/host-outcome.js";

// 「宿主结果不确定」判定的真值表。
//
// 这条判定是安全语义：AGENTS.md 规定 outcome_unknown / partial 的写入绝不可自动重试。
// 收敛前 server/src 有 9 份 isUnknownOutcomeError，分成 3 个行为不同的变体，同一个错误
// 在不同写面得到不同结论。现在只剩 host-outcome.js 一份。
//
// 本文件保留两个作用：
//   1. shared 列是活的回归防线，逐格锁定 host-outcome.js 的判定；
//   2. 三个 legacy 列不再对应任何生产代码，只作为收敛前的历史记录，说明每一格
//      为什么这样取值——尤其是那些"分歧曾经存在"的行，避免将来有人凭直觉把
//      宽松正则改回去。
//
// 关键背景：上游 host-session._bridgeCall 让**每一个**宿主错误都经过
// classifyHostError，而它总会附上 code，所以消息正则在生产路径上几乎不可达。三个变体
// 正则的差异看着大，实际影响远小于表面；code 分支的差异才是真的。

// ── 收敛前的三个变体（历史记录，逐字保留；生产代码里已不存在）────────────────

/** 收敛前 7 份共用：audition / lyrics / note-patch / note-structure / parameter-curve / pitch-control-patch / voice-profile。 */
function legacyMainstreamVariant(error) {
  if (error?.code === "HOST_TIMEOUT" || error?.code === "HOST_DETACHED") return true;
  return /Timeout waiting|detached|disconnected|EOF/i.test(
    error instanceof Error ? error.message : String(error)
  );
}

/** 收敛前的 phrase-edit.js：同样的 code 分支，正则收得更紧——它是现行实现的来源。 */
function legacyPhraseEditVariant(error) {
  return (
    error?.code === "HOST_TIMEOUT" ||
    error?.code === "HOST_DETACHED" ||
    /Timeout waiting for (?:SynthV|host)|SynthV bridge detached|host (?:is )?detached|disconnected|\bEOF\b/i.test(
      error instanceof Error ? error.message : String(error)
    )
  );
}

/** 收敛前的 workflow.js：认 RUN_TIMEOUT，缺少 HOST_TIMEOUT / HOST_DETACHED 的 code 分支。 */
function legacyWorkflowVariant(error) {
  return (
    error?.code === "RUN_TIMEOUT" ||
    /Timeout waiting|detached|disconnected|EOF/i.test(
      error instanceof Error ? error.message : String(error)
    )
  );
}

// ── 输入语料 ────────────────────────────────────────────────────────────────
//
// shared 列 = 现行 host-outcome.js 的行为（活的断言）。
// mainstream / phraseEdit / workflow 三列 = 收敛前各变体的行为（历史记录）。
// 带 defect 注释的格子是收敛所修掉的缺陷。

const CASES = [
  // ---- 结构化 code：宿主通信不确定，三者都应为 true ----
  {
    name: "HOST_TIMEOUT with a message the regex also matches",
    error: codedError("HOST_TIMEOUT", "Timeout waiting for SynthV"),
    mainstream: true,
    phraseEdit: true,
    workflow: true,
    shared: true,
  },
  {
    name: "HOST_DETACHED with a message the regex also matches",
    error: codedError("HOST_DETACHED", "SynthV bridge detached"),
    mainstream: true,
    phraseEdit: true,
    workflow: true,
    shared: true,
  },
  {
    // workflow 只靠正则兜住，code 分支缺失在此不显形——正因如此它不易被发现。
    name: "HOST_TIMEOUT whose message does NOT match any regex",
    error: codedError("HOST_TIMEOUT", "host did not answer in time"),
    mainstream: true,
    phraseEdit: true,
    workflow: false, // defect: 结构化 code 已说明不确定，workflow 仍判为确定失败
    shared: true,
  },
  {
    name: "HOST_DETACHED whose message does NOT match any regex",
    error: codedError("HOST_DETACHED", "pipe closed by peer"),
    mainstream: true,
    phraseEdit: true,
    workflow: false, // defect: 同上
    shared: true,
  },

  // ---- RUN_TIMEOUT：workflow 本地生成，宿主调用尚未发出 ----
  {
    // 本地 deadline 在 host.call 之前触发，宿主状态并非不确定。
    name: "RUN_TIMEOUT raised locally before any host call",
    error: codedError("RUN_TIMEOUT", "workflow timeout elapsed"),
    mainstream: false,
    phraseEdit: false,
    workflow: true, // defect: 本地超时被归为宿主结果不确定
    shared: false,
  },

  // ---- 其他结构化 code：确定的失败，不该因消息用词被改判 ----
  {
    name: "UNKNOWN_METHOD stays a definite failure",
    error: codedError("UNKNOWN_METHOD", "no such method"),
    mainstream: false,
    phraseEdit: false,
    workflow: false,
    shared: false,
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
    shared: false,
  },
  {
    name: "STALE_CONTEXT is a definite, retryable-after-resnapshot failure",
    error: codedError("STALE_CONTEXT", "context epoch moved"),
    mainstream: false,
    phraseEdit: false,
    workflow: false,
    shared: false,
  },

  // ---- 无 code 的旧错误：只有这里才该走消息正则 ----
  {
    name: "legacy Error, timeout wording",
    error: new Error("Timeout waiting for SynthV"),
    mainstream: true,
    phraseEdit: true,
    workflow: true,
    shared: true,
  },
  {
    name: "legacy Error, detached wording",
    error: new Error("SynthV bridge detached"),
    mainstream: true,
    phraseEdit: true,
    workflow: true,
    shared: true,
  },
  {
    // 三个正则在此分岔：宽松版认任意 "detached"，phrase-edit 版要求
    // "SynthV bridge detached" 或 "host detached"。
    name: "legacy Error, bare 'detached' without a bridge subject",
    error: new Error("detached"),
    mainstream: true,
    phraseEdit: false,
    workflow: true,
    shared: false,
  },
  {
    // 宽松版把 "EOF" 当子串匹配，phrase-edit 版用 \b 词边界。
    name: "legacy Error, EOF embedded inside a word",
    error: new Error("unexpected EOFMARKER in frame"),
    mainstream: true,
    phraseEdit: false,
    workflow: true,
    shared: false,
  },
  {
    name: "legacy Error, unrelated wording",
    error: new Error("note index out of range"),
    mainstream: false,
    phraseEdit: false,
    workflow: false,
    shared: false,
  },

  // ---- 非 Error 抛出物：String(error) 分支 ----
  {
    name: "thrown string carrying detach wording",
    error: "bridge disconnected",
    mainstream: true,
    phraseEdit: true,
    workflow: true,
    shared: true,
  },
  {
    name: "thrown string, unrelated",
    error: "boom",
    mainstream: false,
    phraseEdit: false,
    workflow: false,
    shared: false,
  },
  {
    name: "null throw is treated as a definite failure",
    error: null,
    mainstream: false,
    phraseEdit: false,
    workflow: false,
    shared: false,
  },
  {
    name: "undefined throw is treated as a definite failure",
    error: undefined,
    mainstream: false,
    phraseEdit: false,
    workflow: false,
    shared: false,
  },
];

test("historical record: the three pre-consolidation variants behaved as documented", () => {
  const drift = [];
  for (const testCase of CASES) {
    const observed = {
      mainstream: legacyMainstreamVariant(testCase.error),
      phraseEdit: legacyPhraseEditVariant(testCase.error),
      workflow: legacyWorkflowVariant(testCase.error),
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

test("historical record: the variants disagreed on exactly these rows", () => {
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

test("the shared module answers the host-outcome question for every row", () => {
  // shared 列是收敛后的目标行为。与三个旧变体的分歧都是有意为之：
  //   - 结构化 HOST_TIMEOUT / HOST_DETACHED 一律 true，不再依赖消息措辞；
  //   - 其他结构化 code 一律 false，不再被消息里的 "detached" 劫持；
  //   - RUN_TIMEOUT 是本地 deadline，不属于宿主结果不确定（由 workflow 自行判断）。
  const drift = [];
  for (const testCase of CASES) {
    const observed = isUnknownHostOutcomeError(testCase.error);
    if (!Object.is(observed, testCase.shared)) {
      drift.push({ case: testCase.name, expected: testCase.shared, observed });
    }
  }
  assert.deepEqual(drift, [], `shared module drifted:\n${JSON.stringify(drift, null, 2)}`);
});

test("structured codes are never overridden by message wording", () => {
  // 这条单独立测，因为它是收敛的核心安全收益：确定的失败不会因为文案用词
  // 被误锁成不可重试。
  for (const code of ["HOST_CALL_FAILED", "UNKNOWN_METHOD", "STALE_CONTEXT", "RUN_TIMEOUT"]) {
    for (const message of [
      "Timeout waiting for SynthV",
      "SynthV bridge detached",
      "disconnected",
      "EOF",
    ]) {
      assert.equal(
        isUnknownHostOutcomeError(codedError(code, message)),
        false,
        `${code} must stay definite even when the message reads "${message}"`
      );
    }
  }
  for (const code of ["HOST_TIMEOUT", "HOST_DETACHED"]) {
    assert.equal(
      isUnknownHostOutcomeError(codedError(code, "anything at all")),
      true,
      `${code} must be unknown regardless of message`
    );
  }
});

test("host-outcome.js is the only home for this judgement", async () => {
  // 防回归：谁再在写面里手写一份局部判定，这条就会失败。上面的 legacy 列是历史
  // 记录，不是可以复制回去的模板。
  const { readFile, readdir } = await import("node:fs/promises");
  const path = await import("node:path");
  const { fileURLToPath } = await import("node:url");
  // fileURLToPath 而不是手工剥 URL.pathname：仓库路径里含空格，pathname 会留下 %20。
  const srcDir = fileURLToPath(new URL("../server/src/", import.meta.url));

  const offenders = [];
  let scanned = 0;
  const walk = async (dir) => {
    for (const entry of await readdir(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) {
        await walk(full);
        continue;
      }
      if (!entry.name.endsWith(".js") && !entry.name.endsWith(".ts")) continue;
      const relative = path.relative(srcDir, full).replace(/\\/g, "/");
      if (relative === "host/protocol/host-outcome.ts") continue;
      scanned += 1;
      const source = await readFile(full, "utf8");
      if (/function\s+isUnknown\w*OutcomeError\s*\(/.test(source)) {
        offenders.push(relative);
      }
    }
  };
  await walk(srcDir);
  assert.ok(scanned > 0);

  assert.deepEqual(
    offenders,
    [],
    `unknown-outcome judgement must live only in host-outcome.js; found local copies in: ${offenders.join(", ")}`
  );
});

test("RUN_TIMEOUT stays out of the shared module", () => {
  // RUN_TIMEOUT 是 workflow 的本地 deadline，在宿主调用发出之前抛出，宿主状态确定。
  // 把它并进宿主结果不确定性判定，会让"什么都没写"被报成"可能写了且不许重试"。
  assert.equal(isUnknownHostOutcomeError(codedError("RUN_TIMEOUT", "workflow timeout elapsed")), false);
});

test("every host error reaching these predicates already carries a structured code", async () => {
  // host-session._bridgeCall 把所有宿主错误交给 classifyHostError，而后者总会附 code。
  // 因此消息正则对宿主错误几乎不可达，只服务于非 bridge 来源的旧错误——这决定了
  // 收敛时"code 优先、正则降级为兼容层"是安全的。
  const { readFile } = await import("node:fs/promises");
  const source = await readFile(
    new URL("../server/src/host/protocol/host-session.ts", import.meta.url),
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
