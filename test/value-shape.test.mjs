import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import test from "node:test";
import { fileURLToPath } from "node:url";

import { deepFreezeJsonValue } from "../server/dist/foundation/deep-freeze.js";
import { isPlainRecord, isRecord } from "../server/dist/contracts/value-shape.js";

test("object predicates keep their loose and plain-record contracts distinct", () => {
  const nullPrototype = Object.create(null);
  const customInstance = new (class Example {})();
  const cases = [
    { value: null, record: false, plain: false },
    { value: undefined, record: false, plain: false },
    { value: [], record: false, plain: false },
    { value: {}, record: true, plain: true },
    { value: nullPrototype, record: true, plain: true },
    { value: new Date(0), record: true, plain: false },
    { value: new Map(), record: true, plain: false },
    { value: /x/, record: true, plain: false },
    { value: new Error("x"), record: true, plain: false },
    { value: customInstance, record: true, plain: false },
  ];

  for (const entry of cases) {
    assert.equal(isRecord(entry.value), entry.record);
    assert.equal(isPlainRecord(entry.value), entry.plain);
  }
});

test("deep JSON freezing retains the established recursive contract", () => {
  const value = {
    nested: { count: 1 },
    items: [{ id: "a" }],
  };

  assert.strictEqual(deepFreezeJsonValue(value), value);
  assert.equal(Object.isFrozen(value), true);
  assert.equal(Object.isFrozen(value.nested), true);
  assert.equal(Object.isFrozen(value.items), true);
  assert.equal(Object.isFrozen(value.items[0]), true);
  for (const primitive of [null, undefined, false, 0, ""]) {
    assert.strictEqual(deepFreezeJsonValue(primitive), primitive);
  }

  const trustedChild = {};
  const trustedRoot = Object.freeze({ trustedChild });
  assert.strictEqual(deepFreezeJsonValue(trustedRoot), trustedRoot);
  assert.equal(Object.isFrozen(trustedChild), false);
});

test("deep JSON freezing has one owner and one intentional host-profile variant", () => {
  const consumers = [
    "artifacts/artifact-store.ts",
    "domains/pitch/pitch-gesture-plan.ts",
    "mcp/terminology.js",
    "domains/pitch/techniques/automation-baseline.ts",
    "domains/pitch/techniques/compose.ts",
    "domains/pitch/techniques/fit-worker.ts",
    "domains/pitch/techniques/host-interpolation.ts",
    "domains/pitch/techniques/ir.ts",
    "domains/pitch/techniques/pitch-delta-compiler.ts",
  ];
  const offenders = [];
  for (const file of consumers) {
    const source = readFileSync(
      fileURLToPath(new URL(`../server/src/${file}`, import.meta.url)),
      "utf8",
    );
    if (!source.includes("foundation/deep-freeze.js")) offenders.push(`${file}:missing-import`);
    if (/^function\s+deepFreeze\s*\(/m.test(source)) offenders.push(`${file}:local-copy`);
  }

  const hostProfileSource = readFileSync(
    fileURLToPath(new URL("../server/src/host/protocol/runtime-host-profile.ts", import.meta.url)),
    "utf8",
  );
  assert.deepEqual(offenders, []);
  assert.match(hostProfileSource, /^function\s+deepFreeze(?:<[^>]+>)?\s*\(/m);
  assert.doesNotMatch(hostProfileSource, /deep-freeze\.js/);
  assert.ok(
    hostProfileSource.indexOf("Object.freeze(value)") < hostProfileSource.indexOf("Object.values(value")
  );

  const toolConsumers = [
    "api-surface.mjs",
    "fit-worker-benchmark.mjs",
    "host-behavior-profile.mjs",
    "time-axis-evidence.mjs",
  ];
  const toolOffenders = [];
  for (const file of toolConsumers) {
    const source = readFileSync(
      fileURLToPath(new URL(`../tools/lib/${file}`, import.meta.url)),
      "utf8",
    );
    if (!source.includes("server/dist/foundation/deep-freeze.js")) toolOffenders.push(`${file}:missing-import`);
    if (/^function\s+deepFreeze\s*\(/m.test(source)) toolOffenders.push(`${file}:local-copy`);
  }
  assert.deepEqual(toolOffenders, []);

  const testConsumers = [
    "helpers/pitch-technique-corpus.mjs",
    "helpers/pitch-technique-release-specimen.mjs",
    "pitch-techniques-pitch-delta-compiler.test.mjs",
  ];
  const testOffenders = [];
  for (const file of testConsumers) {
    const source = readFileSync(
      fileURLToPath(new URL(`../test/${file}`, import.meta.url)),
      "utf8",
    );
    if (!source.includes("server/dist/foundation/deep-freeze.js")) {
      testOffenders.push(`${file}:missing-import`);
    }
    if (/^function\s+deepFreeze\s*\(/m.test(source)) {
      testOffenders.push(`${file}:local-copy`);
    }
  }
  assert.deepEqual(testOffenders, []);
});
