import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import { appendWarningOnce } from "../server/dist/foundation/warning-list.js";

test("appendWarningOnce preserves first-wins warning identity and order", () => {
  const first = { code: "A", detail: 1 };
  const duplicate = { code: "A", detail: 2 };
  const second = { code: "B", detail: 3 };
  const warnings = [];

  assert.equal(appendWarningOnce(warnings, first), undefined);
  assert.equal(appendWarningOnce(warnings, duplicate), undefined);
  assert.equal(appendWarningOnce(warnings, second), undefined);
  assert.deepEqual(warnings, [first, second]);
  assert.equal(warnings[0], first);
});

test("warning-code deduplication has one production owner", () => {
  const sourceRoot = fileURLToPath(new URL("../server/src/", import.meta.url));
  const sourceFiles = [];
  const walk = (dir) => {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      const full = path.join(dir, entry.name);
      if (entry.isDirectory()) walk(full);
      else if (entry.name.endsWith(".js") || entry.name.endsWith(".ts")) sourceFiles.push(full);
    }
  };
  walk(sourceRoot);
  assert.ok(sourceFiles.length > 0);
  const duplicates = sourceFiles
    .filter((file) => path.relative(sourceRoot, file).replace(/\\/g, "/") !== "foundation/warning-list.ts")
    .filter((file) => {
      const source = fs.readFileSync(file, "utf8");
      return /function (?:appendOnce|pushWarningOnce)\s*\(/.test(source)
        || /!warnings\.some\([\s\S]{0,120}warning\.code[\s\S]{0,80}warnings\.push\(warning\)/.test(source);
    })
    .map((file) => path.relative(sourceRoot, file).replace(/\\/g, "/"));

  assert.deepEqual(duplicates, []);
});
