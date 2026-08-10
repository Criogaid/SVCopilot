import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import {
  checkedInteger,
  checkedNumber,
} from "../server/dist/foundation/request-number.js";

test("checkedNumber preserves fallback, inclusive bounds, and error identity", () => {
  const fallback = { default: true };
  assert.equal(checkedNumber(undefined, 0.25, 8, fallback, "ratio"), fallback);
  assert.equal(checkedNumber(0.25, 0.25, 8, fallback, "ratio"), 0.25);
  assert.equal(checkedNumber(8, 0.25, 8, fallback, "ratio"), 8);

  for (const value of [null, "1", Number.NaN, Number.POSITIVE_INFINITY, 0.24, 8.01]) {
    assert.throws(
      () => checkedNumber(value, 0.25, 8, fallback, "ratio"),
      {
        code: "INVALID_ARGUMENTS",
        message: "ratio must be a number between 0.25 and 8",
      }
    );
  }
});

test("checkedInteger requires inclusive safe-integer bounds", () => {
  assert.equal(checkedInteger(undefined, 1, 32, 12, "count"), 12);
  assert.equal(checkedInteger(1, 1, 32, 12, "count"), 1);
  assert.equal(checkedInteger(32, 1, 32, 12, "count"), 32);

  for (const value of [1.5, 0, 33]) {
    assert.throws(
      () => checkedInteger(value, 1, 32, 12, "count"),
      {
        code: "INVALID_ARGUMENTS",
        message: "count must be an integer between 1 and 32",
      }
    );
  }
  assert.throws(
    () => checkedInteger(
      Number.MAX_SAFE_INTEGER + 1,
      1,
      Number.MAX_SAFE_INTEGER + 2,
      12,
      "wideCount"
    ),
    {
      code: "INVALID_ARGUMENTS",
      message: `wideCount must be an integer between 1 and ${Number.MAX_SAFE_INTEGER + 2}`,
    }
  );
});

test("bounded request numbers have one production owner", () => {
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
    .filter((file) => path.relative(sourceRoot, file).replace(/\\/g, "/") !== "foundation/request-number.ts")
    .filter((file) => /function checked(?:Number|Integer)\s*\(/.test(fs.readFileSync(file, "utf8")))
    .map((file) => path.relative(sourceRoot, file).replace(/\\/g, "/"));

  assert.deepEqual(duplicates, []);
});
