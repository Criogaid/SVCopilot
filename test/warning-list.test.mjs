import assert from "node:assert/strict";
import fs from "node:fs";
import test from "node:test";

import { appendWarningOnce } from "../server/src/warning-list.js";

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
  const sourceRoot = new URL("../server/src/", import.meta.url);
  const duplicates = fs
    .readdirSync(sourceRoot, { withFileTypes: true })
    .filter((entry) => entry.isFile() && entry.name.endsWith(".js") && entry.name !== "warning-list.js")
    .filter((entry) => {
      const source = fs.readFileSync(new URL(entry.name, sourceRoot), "utf8");
      return /function (?:appendOnce|pushWarningOnce)\s*\(/.test(source)
        || /!warnings\.some\([\s\S]{0,120}warning\.code[\s\S]{0,80}warnings\.push\(warning\)/.test(source);
    })
    .map((entry) => entry.name);

  assert.deepEqual(duplicates, []);
});
