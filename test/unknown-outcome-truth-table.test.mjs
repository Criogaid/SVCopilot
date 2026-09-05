import assert from "node:assert/strict";
import test from "node:test";

import { codedError } from "../server/dist/foundation/coded-error.js";
import { isUnknownHostOutcomeError } from "../server/dist/host/protocol/host-outcome.js";

// 「宿主结果不确定」判定的活跃真值表。结构化 code 优先；只有无 code 的旧错误
// 才按消息兼容匹配。该判定决定写入能否重试，因此必须保持单一实现。
const CASES = [
  {
    name: "HOST_TIMEOUT with matching wording",
    error: codedError("HOST_TIMEOUT", "Timeout waiting for SynthV"),
    expected: true,
  },
  {
    name: "HOST_DETACHED with matching wording",
    error: codedError("HOST_DETACHED", "SynthV bridge detached"),
    expected: true,
  },
  {
    name: "HOST_TIMEOUT ignores message wording",
    error: codedError("HOST_TIMEOUT", "host did not answer in time"),
    expected: true,
  },
  {
    name: "HOST_DETACHED ignores message wording",
    error: codedError("HOST_DETACHED", "pipe closed by peer"),
    expected: true,
  },
  {
    name: "RUN_TIMEOUT is local and definite",
    error: codedError("RUN_TIMEOUT", "workflow timeout elapsed"),
    expected: false,
  },
  {
    name: "UNKNOWN_METHOD is definite",
    error: codedError("UNKNOWN_METHOD", "no such method"),
    expected: false,
  },
  {
    name: "structured failure is not overridden by detached wording",
    error: codedError("HOST_CALL_FAILED", "note detached from group"),
    expected: false,
  },
  {
    name: "STALE_CONTEXT is definite",
    error: codedError("STALE_CONTEXT", "context epoch moved"),
    expected: false,
  },
  {
    name: "legacy Error recognizes timeout wording",
    error: new Error("Timeout waiting for SynthV"),
    expected: true,
  },
  {
    name: "legacy Error recognizes detached bridge wording",
    error: new Error("SynthV bridge detached"),
    expected: true,
  },
  {
    name: "legacy Error rejects bare detached wording",
    error: new Error("detached"),
    expected: false,
  },
  {
    name: "legacy Error rejects EOF embedded in a word",
    error: new Error("unexpected EOFMARKER in frame"),
    expected: false,
  },
  {
    name: "legacy Error rejects unrelated wording",
    error: new Error("note index out of range"),
    expected: false,
  },
  {
    name: "thrown string recognizes disconnect wording",
    error: "bridge disconnected",
    expected: true,
  },
  { name: "unrelated thrown string is definite", error: "boom", expected: false },
  { name: "null throw is definite", error: null, expected: false },
  { name: "undefined throw is definite", error: undefined, expected: false },
];

test("the shared module classifies every representative host outcome", () => {
  for (const testCase of CASES) {
    assert.equal(
      isUnknownHostOutcomeError(testCase.error),
      testCase.expected,
      testCase.name
    );
  }
});

test("structured codes are never overridden by message wording", () => {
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
  const { readFile, readdir } = await import("node:fs/promises");
  const path = await import("node:path");
  const { fileURLToPath } = await import("node:url");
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
  // RUN_TIMEOUT 在宿主调用前由 workflow 本地生成，不能误报成“宿主可能已写入”。
  assert.equal(isUnknownHostOutcomeError(codedError("RUN_TIMEOUT", "workflow timeout elapsed")), false);
});

test("every host error reaching these predicates already carries a structured code", async () => {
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
