import assert from "node:assert/strict";
import test from "node:test";

import { assertKnownKeys } from "../server/dist/contracts/assert-known-keys.js";

// 共享的未知字段拒绝实现（11 份逐字节相同实现加 3 个已统一契约的调用方）。
//
// 这里锁定的是可见错误契约：code、消息文本、未知字段顺序。最初 11 个调用方迁移时
// 三者未变；后续 3 个调用方明确采用这里的一次性全量报告契约。

test("accepts an object whose keys are all allowed", () => {
  assert.doesNotThrow(() => assertKnownKeys({ a: 1, b: 2 }, ["a", "b", "c"], "target"));
});

test("accepts an empty object", () => {
  assert.doesNotThrow(() => assertKnownKeys({}, ["a"], "target"));
});

test("accepts an empty allowed list when the value is empty", () => {
  assert.doesNotThrow(() => assertKnownKeys({}, [], "target"));
});

test("rejects a single unknown key with the exact contract message", () => {
  assert.throws(
    () => assertKnownKeys({ a: 1, wrong: 2 }, ["a"], "target"),
    (error) => {
      assert.equal(error.code, "INVALID_ARGUMENTS");
      assert.equal(error.message, "target contains unknown field: wrong");
      return true;
    }
  );
});

test("reports every unknown key, comma-joined, in enumeration order", () => {
  // 顺序刻意不排序：消息文本是可见契约，排序会改变既有响应。
  assert.throws(
    () => assertKnownKeys({ zeta: 1, alpha: 2, mid: 3 }, ["mid"], "options"),
    (error) => {
      assert.equal(error.message, "options contains unknown field: zeta, alpha");
      return true;
    }
  );
});

test("the label is used verbatim as the message prefix", () => {
  assert.throws(
    () => assertKnownKeys({ x: 1 }, [], "/gestures/0/amounts"),
    (error) => {
      assert.equal(error.message, "/gestures/0/amounts contains unknown field: x");
      return true;
    }
  );
});

test("allowed may be any iterable of strings", () => {
  // 调用方一律传数组，但 Set 语义相同——这里只是固定该行为，不是鼓励混用。
  assert.doesNotThrow(() => assertKnownKeys({ a: 1 }, new Set(["a"]), "target"));
  assert.throws(() => assertKnownKeys({ b: 1 }, new Set(["a"]), "target"));
});

test("only own enumerable keys are inspected", () => {
  // Object.keys 不看原型链，因此继承来的属性不算未知字段。
  const parent = { inherited: 1 };
  const child = Object.create(parent);
  child.own = 2;
  assert.doesNotThrow(() => assertKnownKeys(child, ["own"], "target"));
});

test("keys whose value is undefined still count as present", () => {
  // 显式传 undefined 与省略字段不同：前者是调用方真的写了这个键。
  assert.throws(
    () => assertKnownKeys({ wrong: undefined }, ["a"], "target"),
    (error) => {
      assert.equal(error.message, "target contains unknown field: wrong");
      return true;
    }
  );
});

test("no local copy of this helper is reintroduced", async () => {
  // 只匹配函数声明与赋值，不匹配注释或调用——避免 surface-io-policy 那条门禁
  // 因注释提到文件名而误报的老问题。
  const { readFile, readdir } = await import("node:fs/promises");
  const path = await import("node:path");
  const { fileURLToPath } = await import("node:url");
  const srcDir = fileURLToPath(new URL("../server/src/", import.meta.url));

  // function assertKnownKeys(...) / const assertKnownKeys = (...) / = function (...)
  const declaration =
    /(?:^|\n)\s*(?:export\s+)?(?:async\s+)?function\s+assertKnownKeys\s*\(|(?:^|\n)\s*(?:const|let|var)\s+assertKnownKeys\s*=/;

  const offenders = [];
  const walk = async (dir) => {
    for (const entry of await readdir(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) {
        await walk(full);
        continue;
      }
      if (!entry.name.endsWith(".js") && !entry.name.endsWith(".ts")) continue;
      const relative = path.relative(srcDir, full).replace(/\\/g, "/");
      if (relative === "contracts/assert-known-keys.ts") continue;
      const source = await readFile(full, "utf8");
      if (declaration.test(source)) offenders.push(relative);
    }
  };
  await walk(srcDir);

  // 8 份行为不同的变体刻意留在原处（details.path、自定义 code、不同消息结构等）。
  // 这份名单是白名单：新增文件不得再手写一份。
  assert.deepEqual(offenders.sort(), [
    "domains/expression/expression-gestures.js",
    "domains/pitch/pitch-correction-plan.ts",
    "domains/pitch/pitch-gesture-plan.ts",
    "domains/pitch/pitch-technique-analysis.ts",
    "domains/pitch/techniques/known-keys.ts",
    "domains/pitch/techniques/pitch-delta-compiler.ts",
    "domains/pitch/techniques/time-grid.ts",
    "foundation/dense-codec.ts",
  ]);
});
