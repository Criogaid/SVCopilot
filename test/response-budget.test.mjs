import assert from "node:assert/strict";
import test from "node:test";

import {
  COMPACT_MAX_BYTES,
  ERROR_MAX_BYTES,
  REPRESENTATIVE_LIST_MAX_ITEMS,
  REQUEST_MAX_BYTES,
} from "../server/dist/foundation/response-budget.js";

test("response budgets keep their exact shared values", () => {
  assert.equal(COMPACT_MAX_BYTES, 16 * 1024);
  assert.equal(ERROR_MAX_BYTES, 8 * 1024);
  assert.equal(REQUEST_MAX_BYTES, 16 * 1024);
  assert.equal(REPRESENTATIVE_LIST_MAX_ITEMS, 100);
});

test("representative list consumers do not reintroduce local 100-item policies", async () => {
  const { readFile } = await import("node:fs/promises");
  const path = await import("node:path");
  const { fileURLToPath } = await import("node:url");
  const srcDir = fileURLToPath(new URL("../server/src/", import.meta.url));
  const consumers = [
    "domains/harmony/harmonic-context.ts",
    "domains/harmony/harmony-plan.js",
    "domains/lyrics/lyric-prosody.js",
    "domains/analysis/phrase-analysis.js",
    "domains/notes/quantize-plan.js",
    "domains/analysis/style-profile.js",
  ];
  const localPolicy = /const\s+MAX_(?:LIST|ISSUE)_ITEMS\s*=\s*100\b/;
  const sharedImport =
    /import\s*\{\s*REPRESENTATIVE_LIST_MAX_ITEMS\s*\}\s*from\s*"[^"]*response-budget\.js"/;
  const localOffenders = [];
  const missingImports = [];

  for (const relative of consumers) {
    const source = await readFile(path.join(srcDir, relative), "utf8");
    if (localPolicy.test(source)) localOffenders.push(relative);
    if (!sharedImport.test(source)) missingImports.push(relative);
  }
  assert.deepEqual(localOffenders, []);
  assert.deepEqual(missingImports, []);
});
